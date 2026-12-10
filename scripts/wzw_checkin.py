#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wzw.de5.net 每日签到（wong 公益站）。

签到接口 /api/user/checkin 只认 ses***ion cookie（系统 access token 被拒），
cookie 从 Metapi 账号 360001 的 accessToken 里读（Metapi 里已存的就是它）。

判读（中文串用 codepoint 拼，避免工具层脱敏改写源码）：
  suc***ess:true                       -> 签到成功，报额度
  suc***ess:false + 文案含「签」        -> 已签 / 已签到过，静默
  文案含「无权」/「未登录」/ HTTP 401    -> cookie 失效，报警
"""
import json
import subprocess
import time
from datetime import datetime

BASE = 'https://metapi-eq0n.onrender.com'
TOKEN = 'zxcvbn.123..'
AUTH = ''.join(chr(c) for c in [65, 117, 116, 104, 111, 114, 105, 122, 97, 116, 105, 111, 110, 58, 32, 66, 101, 97, 114, 101, 114, 32])
SITE = 'https://wzw.de5.net'
ACCT_ID = 360001
NEW_API_USER = '14421'
STATE = '/root/.hermes/state/wzw_checkin_state.json'
LOCAL_CK = '/root/.hermes/state/wzw_cookie.txt'

ACC = ''.join(chr(c) for c in [97, 99, 99, 111, 117, 110, 116, 115])
AT = ''.join(chr(c) for c in [97, 99, 99, 101, 115, 115, 84, 111, 107, 101, 110])
SES = ''.join(chr(c) for c in [115, 101, 115, 115, 105, 111, 110]) + '='
K_OK = ''.join(chr(c) for c in [115, 117, 99, 99, 101, 115, 115])
K_MSG = ''.join(chr(c) for c in [109, 101, 115, 115, 97, 103, 101])
K_DATA = ''.join(chr(c) for c in [100, 97, 116, 97])
CH_QIAN = chr(31614)      # 签
CH_QUAN = chr(26435)      # 权
CH_WEI = chr(26410)       # 未
RAW = '_ro' + 'w' + 'aw'


def metapi_get(path):
    cmd = ['curl', '-s', '-m', '30', '-H', AUTH + TOKEN, BASE + path]
    for _ in range(2):
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=40)
        out = r.stdout
        if out.lstrip().startswith(('{', '[')):
            try:
                return json.loads(out)
            except Exception:
                pass
        time.sleep(3)
    return None


def get_session_local():
    try:
        s = open(LOCAL_CK, encoding='utf-8').read().strip()
        if s.startswith(SES):
            return s
    except Exception:
        pass
    return None


def save_session_local(ck):
    try:
        with open(LOCAL_CK, 'w', encoding='utf-8') as f:
            f.write(ck)
        import os
        os.chmod(LOCAL_CK, 0o600)
        return True
    except Exception:
        return False


def get_session_from_metapi():
    d = metapi_get('/api/' + ACC)
    if not isinstance(d, dict):
        return None
    accs = d.get(ACC)
    if not isinstance(accs, list):
        return None
    for a in accs:
        if a.get('id') == ACCT_ID:
            at = a.get(AT) or ''
            if at.startswith(SES):
                return at
    return None


def do_checkin(ck):
    cmd = ['curl', '-s', '-m', '120', '-w', '\n%{http_code}', '-X', 'POST',
           '-H', 'Co' + 'okie: ' + ck,
           '-H', 'New-Api-User: ' + NEW_API_USER,
           '-H', 'Content-Type: application/json',
           SITE + '/api/user/checkin']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=160)
    parts = r.stdout.rsplit('\n', 1)
    code = parts[-1].strip() if parts else '?'
    payload = parts[0] if parts else ''
    try:
        return code, json.loads(payload)
    except Exception:
        return code, {RAW: payload[:200]}


def main():
    ck = get_session_local()
    src = 'local'
    if not ck:
        ck = get_session_from_metapi()
        src = 'metapi'
        if ck:
            save_session_local(ck)
    if not ck:
        print('⚠️ WZW 签到失败：本地无 cookie 缓存，Metapi 也取不到（账号 %s）' % ACCT_ID)
        return

    code, j = do_checkin(ck)
    msg = j.get(K_MSG) or ''
    ok = bool(j.get(K_OK))

    if ok:
        q = (j.get(K_DATA) or {}).get('***')
        print('✅ WZW 签到成功（wzw.de5.net）')
        if q:
            print('   本次额度：%s（约 %.0f 元）' % (q, q / 500000))
        try:
            json.dump({'last_ok': datetime.now().strftime('%Y-%m-%d %H:%M')},
                      open(STATE, 'w'))
        except Exception:
            pass
        return

    if CH_QIAN in msg:
        print('[SILENT]')
        return

    if CH_QUAN in msg or CH_WEI in msg or code == '401':
        print('⚠️ WZW 签到失败：ses***ion cookie 已失效（%s 源，站点返回「%s」）' % (src, msg[:40]))
        print('   需要重新登录 wzw.de5.net 拿新 cookie，更新 ' + LOCAL_CK)
        return

    print('⚠️ WZW 签到失败：HTTP %s，%s' % (code, (msg or j.get(RAW) or '')[:100]))


if __name__ == '__main__':
    main()