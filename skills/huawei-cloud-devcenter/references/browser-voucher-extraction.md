# 浏览器抓取代金券详情（华为云账号中心）

## 入口
`https://account.huaweicloud.com/usercenter/?region=cn-north-4#/userindex/coupons`

需在常驻 Chrome（9222，已登录态）里打开。页面为 SPA，需 `wait_for_load()` 后等 3–5 秒再读取 `document.body.innerText`。

## 页面字段
每张券显示：代金券/ID、余额(¥)、面值(¥)、金额限制、生效/失效时间、适用范围、适用产品、计费模式、其他限制、来源、备注。

字段顺序在 DOM 文本里是连续的，可按行号解析：ID 行 → 余额/面值/金额限制行 → 生效时间行 → 失效时间行 → 适用范围行 → 其他限制行。

## 页面已知问题
- 页面初始只渲染部分券，点击“查看全部”可展开剩余；文本长度约 2300 字时可能被截断，需分段读取或截图确认。
- 券的“其他限制”常显示“21个产品类型不可用”，需点进详情看明细，页面不直接展开。

## 优势
能直接读出每张券的**精确失效时间**（`expire_time`），BSS API 的 `ListCustomerCouponChangeRecords` 不返回过期时间，只有网页或 `ListOrderCouponsByOrderId` 能补全。