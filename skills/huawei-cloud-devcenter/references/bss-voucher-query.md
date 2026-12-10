# BSS API 代金券查询（实践笔记）

## 可用接口
- `ListCustomerCouponChangeRecords(balance_type='BALANCE_TYPE_COUPON')` —— 按券 ID 分组，取最新一条的 `balance_after_change` 作当前可用余额。`trade_time_begin`/`trade_time_end` 必须用 `YYYY-MM-DD` 格式（ISO 8601 会报 `size must be between 0 and 10`）。
- `ListCustomerOrders(limit=50)` → `order_infos` → 任意历史订单号 → `ListOrderCouponsByOrderId(order_id=...)` 可当“券钱包”查每张券的 `balance`/`face_value`/`expire_time`/`use_limits`。

## 不可用/不要尝试的接口
- `ListIssuedCouponQuotas` / `ListCouponQuotasRecords` → 返回 `401 domain_id has no access to this api.`，权限不足，不要重试。
- `ListCustomerAccountChangeRecords` → `balance_type` 只接受 `BALANCE_TYPE_DEBIT|BALANCE_TYPE_CREDIT`，积分类型不可查；积分只能从成长中心页面/API 查，成长中心若已 404 则无法查。
- `ListFreeResourceInfos` → 返回 `total_count: 0`，无免费资源包。

## 环境
- 区域：`cn-north-1`（BSS 只此一个接入点）
- 凭证：`GlobalCredentials(AK, SK)`（BasicCredentials 会报 credential type error）
- SDK：系统 Python 3.12，`/usr/local/lib/python3.12/dist-packages`；不要用 `/root/hw-activity/venv`（无 SDK）
- 凭证文件：`/root/.hw-activity.env`（HW_ACCESS_KEY / HW_SECRET_KEY）

## 余额计算
按券 ID 分组 `ListCustomerCouponChangeRecords` 的记录，取每张券最新一条的 `balance_after_change` 即为当前可用余额。总余额 = 各券余额之和。

## 错误
- `CBC.0100 parameter error`：参数名或格式不对（如 `cycle` 字段、日期格式、balance_type 取值）
- `CBC.0999 ...SystemError`：重复 cancel 已取消订单，单已终结，不是失败
- `CBC.30010036`：仅支持主资源，Flexus 续费要传 `list_service_resources` 里 `is_main_resource=1` 的 ID，子资源 ID 传进去会报此错