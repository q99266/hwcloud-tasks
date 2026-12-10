#!/usr/bin/env python3.12
"""华为云代金券到期监控（只读）。

职责：
1. 用 BSS API 汇总账号所有代金券：余额、到期日。
2. 从每日签到 cron 的输出里解析当前成长中心积分（不抢浏览器）。
3. 当某张有余额的券进入到期窗口（<=14 天）时，按档位只提醒一次。

输出：非空则作为提醒正文投递；空字符串表示本次无需打扰。
"""
import os
import re
import json
import math
import glob
import datetime

for line in open('/root/.hw-activity.env'):
    line = line.strip()
    if line.startswith('export '):
        line = line[7:]
    k, _, v = line.partition('=')
    os.environ[k.strip()] = v.strip()

from huaweicloudsdkcore.auth.credentials import GlobalCredentials
from huaweicloudsdkbss.v2 import BssClient, ListCustomerOrdersRequest, ListOrderCouponsByOrderIdRequest
from huaweicloudsdkbss.v2.region.bss_region import BssRegion

PROD_RESOURCE_ID = '6ad1cb230a044a42a808bf1f'   # 生产 Flexus L 实例（hcss_ecs_0231）
PROD_EXPIRE_FALLBACK = '2028-01-16'             # 2026-10-22 用券续费 9 个月后的到期日
RENEW_MONTH_PRICE = 32.94                       # 续费单价：元/月
POINTS_PER_YUAN = 10                            # 10 积分 = 1 元等比代金券
STATE_FILE = '/root/.hermes/state/coupon_watch_state.json'
SIGNIN_DIR = '/root/.hermes/cron/output/d17d6b1a807b'
BUCKETS = [7]                                   # 到期提醒档位（天）：用户要求「还剩 7 天时再提醒」


def read_points():
    """从签到 cron 最新输出里解析积分，避免额外开浏览器。"""
    files = sorted(glob.glob(SIGNIN_DIR + '/*.md'), key=os.path.getmtime, reverse=True)
    for f in files[:3]:
        try:
            txt = open(f, encoding='utf-8', errors='ignore').read()
        except OSError:
            continue
        # 只取 Response 段，避免命中 Prompt 里嵌的示例文本
        tail = txt.rsplit('## Response', 1)[-1]
        m = re.search(r'当前总积分[：:]\s*(\d+)', tail)
        if m:
            src = os.path.basename(f)
            return int(m.group(1)), src
    return None, None


def read_state():
    try:
        with open(STATE_FILE, encoding='utf-8') as fh:
            data = json.load(fh)
        if isinstance(data, dict) and isinstance(data.get('notices'), list):
            return data
    except (OSError, ValueError):
        pass
    return {'notices': []}


def write_state(st):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, 'w', encoding='utf-8') as fh:
        json.dump(st, fh, ensure_ascii=False)


def claimed(st, key):
    """标记并返回：该 key 是否首次出现（用于每档只提醒一次）。"""
    if key in st.get('notices', []):
        return False
    st.setdefault('notices', []).append(key)
    # 只保留最近 50 条，避免状态文件无限增长
    st['notices'] = st['notices'][-50:]
    return True


def collect_coupons():
    """遍历订单，汇总每张券的余额与到期日（同一券可能在多单出现，去重取最后值）。"""
    cli = BssClient.new_builder().with_credentials(
        GlobalCredentials(os.environ['HW_ACCESS_KEY'], os.environ['HW_SECRET_KEY'])
    ).with_region(BssRegion.value_of('cn-north-1')).build()
    orders = cli.list_customer_orders(ListCustomerOrdersRequest(limit=50, offset=0))
    coupons = {}
    for od in (getattr(orders, 'order_infos', None) or []):
        try:
            r = cli.list_order_coupons_by_order_id(
                ListOrderCouponsByOrderIdRequest(order_id=od.order_id))
        except Exception:
            continue
        for c in (getattr(r, 'user_coupons', None) or []):
            if c.status != 2:          # 2 = 待使用
                continue
            coupons[c.coupon_id] = {
                'face': float(c.face_value or 0),
                'balance': float(c.balance or 0),
                'expire': (c.expire_time or '')[:10],
            }
    return coupons


def prod_expire():
    try:
        cli = BssClient.new_builder().with_credentials(
            GlobalCredentials(os.environ['HW_ACCESS_KEY'], os.environ['HW_SECRET_KEY'])
        ).with_region(BssRegion.value_of('cn-north-1')).build()
        from huaweicloudsdkbss.v2 import ListCustomerselfResourceRecordsRequest
        cycle = datetime.date.today().strftime('%Y-%m')
        r = cli.list_customerself_resource_records(
            ListCustomerselfResourceRecordsRequest(cycle=cycle, limit=500, offset=0))
        best = ''
        for rec in (getattr(r, 'fee_records', None) or []):
            d = rec.to_dict()
            if d.get('id') != PROD_RESOURCE_ID:
                continue
            exp = (d.get('expire_time') or '')[:10]
            if exp > best:
                best = exp
        return best or PROD_EXPIRE_FALLBACK
    except Exception:
        return PROD_EXPIRE_FALLBACK


def main():
    now = datetime.datetime.now()
    today = now.date()

    try:
        coupons = collect_coupons()
    except Exception as exc:
        print(f'⚠️ 华为云代金券监控：查询券余额失败（{exc}），稍后重试。')
        return

    points, src = read_points()
    st = read_state()

    def days_left(c):
        try:
            d = datetime.date.fromisoformat(c['expire'])
            return (d - today).days
        except ValueError:
            return 9999

    # 只统计未过期且有余额的券
    live = [c for c in coupons.values() if c['balance'] > 0.01 and days_left(c) >= 0]
    live.sort(key=days_left)
    total_cash = sum(c['balance'] for c in live)
    months_cover = int(total_cash // RENEW_MONTH_PRICE)
    prod = prod_expire()

    lines = []
    fired = False

    # ---- 触发：最近到期券进入「还剩 7 天」窗口（每张券只提醒一次）----
    if live:
        soonest = live[0]
        dleft = days_left(soonest)
        if dleft <= BUCKETS[0]:
            key = f"expire:{soonest['expire']}"
            if claimed(st, key):
                fired = True
                lines.append('💰 华为云代金券还有 7 天到期')
                lines.append(f'到期日：{soonest["expire"]}（还有 {dleft} 天）')
                lines.append(f'当前券余额合计 {total_cash:.2f} 元')
                lines.append(f'续费 {RENEW_MONTH_PRICE} 元/月，现有券只够续 {months_cover} 个月')
                if points is not None:
                    lines.append(f'成长中心积分 {points} 分（10 积分 = 1 元，可兑约 {points // POINTS_PER_YUAN} 元）')
                else:
                    lines.append('成长中心积分数暂未读到')

    if not fired:
        return                                     # 本次无需打扰

    lines.append(f'生产 ECS 到期日：{prod}')
    lines.append('去成长中心把积分换成代金券')
    lines.append('只换 100 / 200 / 500 面额（50 元档不要换）')
    lines.append('换到后回我「券已兑换」')
    lines.append('我用券直接给生产机续上，不花现金')
    write_state(st)
    # 微信端每行之间要空行，每行 ≤45 字
    print('\n\n'.join(lines))


if __name__ == '__main__':
    main()
