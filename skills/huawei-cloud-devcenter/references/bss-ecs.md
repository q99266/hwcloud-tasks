## ECS 按量实例创建与代金券自动抵扣（华为云资源运维）

成长中心闯关、微认证实验需要按量实例时，用 BSS 代金券自动抵扣起一台最小规格机器，用完即删（按小时扣费，释放后 30–40 分钟入账）。

### 前置条件
- Python 环境：**`/usr/bin/python3.12`**（系统 Python，`/usr/local/lib/python3.12/dist-packages` 有 `huaweicloudsdk*`）；**不要用 `/root/hw-activity/venv`（`ModuleNotFoundError`）**。
- 凭证：`/root/.hw-activity.env`（`HW_ACCESS_KEY` / `HW_SECRET_KEY`），读取后注入 `os.environ`，不落盘到对话。
- 区域：`cn-north-4`，`EcsRegion.CN_NORTH_4`。ECS 客户端用 `BasicCredentials(AK, SK)`（**`GlobalCredentials` 会报 `credential type error`**）。

### 实例配置（可复用模板）
```python
from huaweicloudsdkecs.v2.model.post_paid_server import PostPaidServer
from huaweicloudsdkecs.v2.model.post_paid_server_root_volume import PostPaidServerRootVolume
from huaweicloudsdkecs.v2.model.post_paid_server_nic import PostPaidServerNic
from huaweicloudsdkecs.v2.model.post_paid_server_security_group import PostPaidServerSecurityGroup
from huaweicloudsdkecs.v2.model.post_paid_server_publicip import PostPaidServerPublicip
from huaweicloudsdkecs.v2.model.post_paid_server_eip import PostPaidServerEip
from huaweicloudsdkecs.v2.model.post_paid_server_eip_bandwidth import PostPaidServerEipBandwidth

server = PostPaidServer(
    availability_zone='cn-north-4a',
    image_ref='48de6f82-7ba1-459b-8c46-8888379e5d7f',   # Ubuntu 24.04 server 64bit
    flavor_ref='c6.large.2',
    name='huaweicloud-lab-01',
    admin_pass='<强密码>',
    vpcid='a44805b9-5a09-48b3-bf8c-8760e4eac8ff',
    nics=[PostPaidServerNic(subnet_id='9b40c366-be97-4513-83e3-49b9626a3800')],
    security_groups=[PostPaidServerSecurityGroup(id='8c510419-aabe-4ac7-a35f-a4c1fef20048')],
    root_volume=PostPaidServerRootVolume(volumetype='SSD', size=40),
    publicip=PostPaidServerPublicip(
        delete_on_termination=True,
        eip=PostPaidServerEip(
            iptype='5_bgp',
            bandwidth=PostPaidServerEipBandwidth(size=1, sharetype='PER', chargemode='traffic')  # 按流量，适合短期实验
        )
    ),
    user_data=base64.b64encode(cloud_init.encode()).decode(),  # cloud-init：设密码、开 ssh_pwauth、装 docker
    count=1
)
```

### 坑与规则
- **`x_client_token` 必须是 UUID**（`uuid.uuid4()`），传任意字符串会 400 `The X-Client-Token is not UUID`。
- **代金券自动抵扣**：按量实例按小时扣费，账户余额不足时按量实例会停机。UGP/JARK 型券（`limit_key=None`）无使用范围限制，可用于按量。**保留券 `CP261016065504C19B`（¥2.36）不得用于实例续费/新建，除非用户明确授权。**券余额查法见 BSS 节：`ListOrderCouponsByOrderId` 作"券钱包"，`ListCustomerCouponChangeRecords(balance_type='BALANCE_TYPE_COUPON')` 的 `balance_after_change` 更可靠（`SOURCE_OPERAIION_USAGE`=按量扣费）。
- 实例创建返回 `job_id`，用 `show_job(job_id=...)` 轮询 `job_status`（`SUCCESS`/`FAIL`）确认创建结果，别只信同步返回。
- 实验用完后删除实例并释放 EIP，避免闲置计费；删除前断言操作对象不是生产 ECS（`hcss_ecs_0231` / ID `67cae39d-...`）和生产 EIP（`119.3.216.63`）。

---

## BSS 账单核算（脚本在 `/root/hw-activity/query_bills2.py`）
- **SDK 装在系统 python3.12**（`/usr/bin/python3.12`，`/usr/local/lib/python3.12/dist-packages`），**`/root/hw-activity/venv` 里没有**——用 venv 会 ModuleNotFoundError。
- **查自消费记录必须只传 `cycle='YYYY-MM'`**：`ListCustomerselfResourceRecordsRequest(cycle='2026-10', limit=200, offset=0)`。**混用 `bill_date_begin/end` 会报 400**（"Parameter is not valid for operation ...queryResFeeRecords. Parameter is [cycle]"）——该接口一个账期一次查，别拿日期区间。可用脚本：`/root/hw-activity/bills_cycle.py <YYYY-MM>`、`/root/hw-activity/audit_readonly.py`（只读资源审计：ECS/EIP/VPC/子网/安全组）。
- BSS 只有 **cn-north-1** 接入点：`region_of(BssRegion, 'cn-north-1')`；凭证必须 `GlobalCredentials(AK, SK)`（BasicCredentials 会报错）。
- 查自消费用 `ListCustomerselfResourceRecordsRequest`，参数用 `cycle='YYYY-MM'`（bill_date_begin/end 组合返回空）；关键字段：`amount`=实付、`cash_amount`=现金、`coupon_amount`=代金券抵扣、`resource_name`/`resource_id`。聚合时注意生产 Flexus 资源一个订单拆多条子资源记录。
- `ListCouponQuotasRecords` / `ListCustomerCouponChangeRecords` / `ShowCustomerAccountBalances` 里的券额度类接口都返回 401/400（domain_id 无权限）——**但 `ListOrderCouponsByOrderId(order_id=...)` 能列出该订单可用券及每张券的 `balance`/`face_value`/`expire_time`/`use_limits`**，用任意历史订单号即可当"券钱包"查（2026-10-22 验证：`CS2610161458JTLBW` 能列出 4 张体验代金券及余额）。查不到订单时用 `ListCustomerOrdersRequest(limit=50)` 列全部订单（`total_count` 在顶层，订单在 `order_infos`）。
- **续费包年包月资源的完整 API 流程（2026-10-22 全程跑通，生产 ECS 实测）**：
  1. 询价：`BssClient.list_renew_rate_on_period(ListRenewRateOnPeriodRequest(body=ListRenewRateOnPeriodReq(resource_ids=[主资源ID], period_type=2, period_num=N)))` —— **period_type=2=月、3=年；period_num 月最多 1-11**；返回 `renew_inquiry_results[0].amount`。
  2. 下单：`renewal_resources(RenewalResourcesRequest(body=RenewalResourcesReq(resource_ids=[RID], period_type=2, period_num=N, is_auto_pay=0)))` → 返回 `order_ids`。
  3. 支付：`pay_orders(PayOrdersRequest(body=PayCustomerOrderV3Req(order_id=OID, use_coupon='YES', use_discount='NO', coupon_infos=[CouponSimpleInfoOrderPayV3(id=<coupon_id>, type=301)])))` —— **`use_discount` 必填（不传报 useDiscount must not be null）**；coupon type 301=促销代金券。
  4. **关键限制：一次支付只能用一张券**。传多张券 → `CBC.0100 parameter error`；单张券余额不足 → `CBC.99005003 Your balance is insufficient`。**解法是拆单**：按每张券的余额分别下不同周期的订单（例：200 券付 6 个月、100 券付 3 个月），总覆盖期相加。
  5. 撤销未支付订单：`cancel_customer_order(CancelCustomerOrderRequest(body=CancelCustomerOrderReq(order_id=OID)))` —— 注意是 **body 不是 query**，直接传 order_id= 会 TypeError。**取消后该订单会残留一条 coupon_amount 的占用记录（amount_after_discount 被改写），但券 balance 不变**。⚠️ **已取消单再调 cancel 会报 `CBC.0999 other error..framwork.remote.SystemError`（重试无用）**——这不是失败，而是单子本来就已取消/已终结；要确认真实状态去控制台「我的订单」页看（文案为「已取消」并带取消时间）。
  5b. **Flexus L 实例（hcss/轻量）续费可走 BSS API，不必开浏览器**（2026-10-22 生产实践通过）。主资源 ID 不是子资源 ECS ID：用 `list_service_resources(service_type_code='hws.service.type.hcss')` 查，取 `is_main_resource=1` 的 ID（本机生产机主资源 `6ad1cb230a044a42a808bf1f`，子资源 `67cae39d-...` 直接传会报 `CBC.30010036 仅支持主资源`）。续费是包含附属资源的整体订单，续主资源即带上流量包和 SMB 盘，不会漏：
    1. `renewal_resources(RenewalResourcesRequest(body=RenewalResourcesReq(resource_ids=[主资源ID], period_type=2, period_num=N, is_auto_pay=0)))` → `order_ids`（period_type=2=月，int；is_auto_pay=0 先生成待支付单）。
    2. `pay_orders(PayOrdersRequest(body=PayCustomerOrderV3Req(order_id=OID, use_coupon='YES', use_discount='NO', coupon_infos=[CouponSimpleInfoOrderPayV3(id=<券ID>, type=301)])))` —— **一次支付只能用一张券**：`coupon_infos` 只放一张；传多张 → `CBC.0100 parameter error`；单张余额不足单价 → `CBC.99005003 Your balance is insufficient`。
    3. 查券真余额：`ListCustomerCouponChangeRecords(balance_type='BALANCE_TYPE_COUPON')` 按券分组 `balance_after_change`，比 `ListOrderCouponsByOrderId` 更可靠。
    4. `cancel_customer_order(CancelCustomerOrderRequest(body=CancelCustomerOrderReq(order_id=OID)))` 撤未支付单——重复 cancel 会报 `CBC.0999 ...SystemError`，那是单已终结，不是失败。
    5. 结果核对：`ListCustomerOrders` 里 `status=5`（已支付完成），`ListCustomerselfResourceRecords(cycle='YYYY-MM')` 的 `expire_time` 取新到期日（本机：续 1 个月，到期日延至 2028-02-16，实付 0 元）。
  5c. **剩余小额券**：20元/10元/5元券单张都 < 月单价 32.94 元，且单订单单张券，**无法组合续费此 Flexus**（到期日 2026-11-21，监控 cron `fd8fb5ca5bce` 会在 11-14 提醒）。Read-only 探测结论（可直接复用，不必重踩）：
    - `list_rate_on_period_detail(RateOnPeriodReq)` → 400 `CBC.0100`：`productInfos.size` 必须在 1-100 之间，空 body 不行。
    - `list_resource_specs(ResourceSpecsQueryReq)` → 400 `CBC.0100`：`resourceType` 不能为 null，模型里无 `resource_type_code` 关键字参数。
    - `list_on_demand_resource_ratings(RateOnDemandReq)` → 400 `CBC.0100`：同需要非空 `productInfos`。
    - `list_free_resource_infos(ListFreeResourceInfosReq)` → 返回 `total_count: 0`，无免费资源包可领。
    - `list_resource_types` / `list_service_types` → 正常返回（2512 / 903 条），可用于遍历找 hcss 相关商品。
    - SDK 路径坑：`huaweicloudsdkbss.v2.model.list_resource_types_req` 不存在；`RateOnPeriodProductInfoV2` / `RateOnDemandProductInfoV2` 导入名不对，按实际文件 `rate_on_period_req.py` / `rate_on_demand_req.py` 里的类名来。
    用剩余券前要先找一个 ≤ 单张余额（20/10/5 元）的包周期商品，否则券到期浪费。
  6b. **验证续费结果**：`ListCustomerOrders` 里看新订单 `status`（5=已支付完成）＋ `order_line_items[].effective_time/expire_time`（每条附属资源各自的时间轴），以及 `ListCustomerCouponChangeRecords` 里 `trade_id`=新订单号的核销明细。**新到期日 = 各续费单时段首尾相接的终点**，别只看第一张单的 expire_time。
  6. 验证到期：`ListCustomerselfResourceRecordsRequest(cycle='YYYY-MM')` 的 `fee_records` 里该资源会有新记录，带 `effective_time`/`expire_time`，看 `expire_time` 即新到期日。
- **续费前必查的券使用限制**（`use_limits`）：`cycleNum`（允许的周期数，如 `1,2,...,12`）、`cycleType`（`2|5`）、`regionCode`（必须含目标地域）、`serviceTypeBlackList`（含 `hws.service.type.hcss` 就不能用）、`usageTimes=0`（不限次数）。
- 按需实例费用约在释放后 30-40 分钟才入账；刚删的实例查不到账单属正常，别当遗漏。

## BSS 代金券查询与续费（参考文件）
- BSS API 代金券查询的可用/不可用接口、日期格式、环境配置、错误码：见 `references/bss-voucher-query.md`。
- 浏览器抓取账号中心券页、提取每张券失效时间：见 `references/browser-voucher-extraction.md`；券页入口 `https://account.huaweicloud.com/usercenter/#/userindex/coupons`（需先登录，失效时间、适用产品、计费模式均在页面可见；单张券余额可多次用，单订单只能用一张普通代金券，不可叠加）。
