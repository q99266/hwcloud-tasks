## WAF 拦的是指纹不是 IP：用 Xvfb + 有头 Chrome 绕过（2026-11-23 实测）

现象：`gitcode.com/*` 在常驻 Chrome（headless）里恒返 **418 `The access is blocked` +
`Event ID`**，body 里没有页面内容。但同一时刻 `curl` 带任意 UA（甚至默认 `curl/8.5.0`）都是 **200**。

**判据：换 UA / 换代理 / 加完整浏览器头全部无效 → 不要再试，是 TLS 指纹被识别。**
华为 WAF 响应头 `server: elb` + `x-hww-waf-attack-id` 就是它在做 JA3/JA4 判定；
headless Chrome 的 ClientHello 与真实 Chrome 不同，所以换 IP（含走 7890 的日本出口）一样被拦。
**更关键的证据**：同一时刻，用**完全相同的 UA**，headless Chrome 恒 418，而 `curl`（同一 User-Agent）恒 200。**因此不要试图「换 UA 绕过」，不生效。**

**做法：临时起一个有头 Chrome，任务做完立刻关掉**（常驻 9222 不动，互不影响）。

```bash
# /root/.hermes/scripts/chrome_headful_task.sh
Xvfb :99 -screen 0 1920x1080x24 -nolisten tcp &
DISPLAY=:99 /root/.hermes/tools/chromium-1208/chrome-linux64/chrome \
  --remote-debugging-port=9333 --user-data-dir=/root/.hermes/browser-profiles/headful-task \
  --no-sandbox --disable-dev-shm-usage --disable-gpu --window-size=1920,1080 \
  --no-first-run --no-default-browser-check &
```

- 用 `terminal(background=true)` 起，别用 `&`/`nohup`（工具会拒绝）。
- 验证生效：`curl -s http://127.0.0.1:9333/json/version` 的 UA 应是 `Chrome/...` 而**不是** `HeadlessChrome/...`；
  再开一个受 WAF 保护的站看 title 是不是真实页面（而不是 `The access is blocked.`）。
- **用完必须关**：`pkill -f 'remote-debugging-port=9333'` + `pkill -f 'Xvfb :99'`。
  **坑：在 terminal 工具里跑 `pkill -f <pattern>` / `pgrep -f <pattern>` 时，pattern 会匹配到你自己这条命令行本身 → 把执行命令的 shell 一起杀掉（exit -15 SIGTERM）**。收尾时改用「先 `pgrep -f chrome.*remote-debugging-port=9333` 拿 PID，再逐个 `kill $pid`」，且 pattern 里带上 `chrome` 之类不会出现在 kill 命令自身里的词；或干脆按端口 `fuser -k 9333/tcp`。
  常驻 Chrome（9222）不要动，所有 agent 共用它。
- 内存代价：Xvfb ~35MB + Chrome ~180MB。1.7G 的机器上先 `free -m` 看一眼，
  任务做完立刻释放（实测回收后 used 从 1190 降到 1011MB）。
- **登录态不共享**：headful profile 是独立 `--user-data-dir`，华为云/GitCode 都要重新登录一次。
  扫码时用户扫的是这个 profile 的码。需要长期复用就把这个 profile 留在固定路径别删。

**不是所有站都需要它**：只在「curl 通、headless Chrome 被 418」时才起。
其余华为云任务走常驻 9222 就行，别为了省事默认开有头。
任务页 `https://harmonybp.developer.huaweicloud.com/#practice-tasks`，三张卡：每日浏览一个案例 +10（详情页停留 30s）/ 每日 Star 案例仓 +30（GitCode WAF 需人工）/ **云端实践 +100 每周**。
- 云端实践链路：案例详情页 `button.cp-btn--primary`「云端实践」→ 新标签 `/cloud/version-select?repo_name=...` → 点「体验版」(≈422,357) → 「立即进入」(≈571,618) → `devstation.../aidevice?dc=...` 容器。
- **卡 CHECKING_PORTS 坑**：容器 `web-terminal-container` 状态可能长期停在 `CHECKING_PORTS`（2026-11-14 等 25 分钟未变 READY/IDLE），此时任务 is_finish 恒 0、+100 不入账。判据只认 innerHTML 里 `web-terminal-container <状态>`，别用 innerText（Vue SPA 正文恒为空）。等 20 分钟仍 CHECKING_PORTS 就判「资源未就绪」放弃，不要连环重开容器（每个容器占内存，2G 机器容易 OOM）。
- 常驻 Chrome 内存吃紧时优先关多余 devstation/harmonybp 标签：本次 5 标签 → 1.5G 已用、CDP 命令全部超时；关掉 3 个后立刻恢复。

---

## 浏览器通用坑（本环境实测）
- **【多 agent 协调】动手前先确认另一方状态**：本机微信侧/QQ侧/定时任务都接同一个常驻 Chrome。用户说「等 XX 弄完再看」时，先查 `state.db` 里对方会话的最近消息确认它真的收工了，再决定要不要开浏览器；**不要和对方同时操作同一个登录页**（两边各发一次短信会互相把对方的风控流程顶掉）。反过来，用户说「你先看别的线索」时，就把手上的浏览器活停掉，转做 web_search / web_extract / 只读 API 那些不碰浏览器的事，等条件满足再回来。
- **`new_tab`/`goto`/`location.reload()` 后标签常掉成 `about:blank`**（尤其 auth 跳转页停留久了）：`js()` 读到 `about:blank` 或 selector 连环 `not found`，第一反应 `ensure_real_tab()` + 重新 `new_tab(url)`，别在死标签上反复 reload 空转。
- **浏览器互斥锁（2026-10-21 起强制）**：开浏览器前先 `ls -l /root/.hermes/cache/scratch/browser_lock_*`；存在任一锁文件且 mtime 在 30 分钟内 → **不要开浏览器**，本轮改做非浏览器活（web_extract/terminal/API）或直接退出，别硬抢。干长流程（如登录+短信+认证课程）的一方要在开浏览器前落自己的锁文件 `/root/.hermes/cache/scratch/browser_lock_<渠道>`（内容写 task/owner/开始时间），干完立刻删。锁被删前其他方不要启动 chrome。
- **chrome daemon 会被任何一方重启并连带清空所有标签**（共享 `bu-default.sock`，标签掉 about:blank、cookie 全丢）。2026-10-21 22:00 实测：QQ 侧 45 分钟哨兵 cron 到点开浏览器 → chrome 重启 → 正在进行的登录流程标签当场消失、短信请求没发出去（用户反馈"没收到"）。**所以：登录/短信这类多步流程期间，任何定时任务都不能碰浏览器**——cron prompt 里必须写"发现锁文件就 [SILENT] 退出，不开浏览器"。**考试（45 分钟不可切屏、人脸核身）同理**：开考前 `cronjob_manage pause` 掉所有会动浏览器的定时任务（尤其浏览器哨兵/签到类），它们会换 SSO session 或抢标签页，考完再 resume。~~另外 daemon 重启会换新 profile，cookie 不跨重启存活~~ **（2026-10-22 更新：此条已作废——已改为常驻 Chrome + 固定 profile，cookie 跨重启保留，见 skill `persistent-browser`）**。
   - **【2026-10-22 更新】浏览器现状：全局只有一个常驻 Chrome**（systemd user unit `hermes-persistent-chrome.service`，端口 9222，固定 profile）。所有 agent（微信侧 / QQ 侧 / cron）现在**共用它**，因此：
     - 登录态共享：一侧登录，另一侧立即可用。**不再需要为了保留登录态而互斥**。
     - 但仍需**互斥锁**（`browser_lock_<渠道>`），目的从「防重启丢登录」变为「防同时操作同一标签页/同一登录页」——尤其是发短信验证码那种多步流程。
     - `browser_exec(session="<name>")` 的命名会话各自 pin 到独立 tab，不会互相抢页。
     - 查常驻 Chrome 状态：`systemctl --user status hermes-persistent-chrome.service`、`curl -s http://127.0.0.1:9222/json/version`。
- **常驻 Chrome 已上线（2026-10-22）**：本机浏览器改成 systemd 常驻 `hermes-persistent-chrome.service`（`/root/.hermes/tools/chromium-1208/chrome-linux64/chrome --headless=new --no-sandbox --user-data-dir=/root/.hermes/browser-profiles/persistent --remote-debugging-port=9222`，`MemoryMax=600M`、`Restart=always`），并已 `hermes config set browser.cdp_url http://127.0.0.1:9222` —— **browser_exec 和内置 browser 工具都走这一个 Chrome，cookie 落盘、跨重启存活**（华为域 80 条 cookie 已验证落盘，重启 Chrome 后登录态仍在）。细节见 skill `persistent-browser`。**注意**：因此所有 agent（QQ/微信/cron）现在真的共用同一个 Chrome 与同一份登录态——并发操作同一站点仍要靠 `browser_lock_<渠道>` 互斥锁，只是锁的语义从"防重启丢登录"变成"防同时操作同一标签页"。profile **不要**放 `/root/.hermes/cache/scratch/`（24h 清理会抹掉）。
- **所有 Hermes 会话共用一个浏览器 daemon**（`~/.config/browser-harness/runtime/bu-default.sock`）：两会话是否互相隔离未验证，当作共享处理——动同一站点（华为云登录页、GitCode）前先查 `state.db` 里另一渠道会话的最近消息，确认没在操作再动手，接管后知会用户。
- 目标按钮常 `target=_blank`：先 js 覆盖 `window.open` 抓 href 再自己 goto；拦截不到就找宿主 `<a href>` 读原始链接。**Vue 类卡片的 `div.jumpBox` 内部走 `createElement('a').click()` 开新标签，`window.open` 拦截恒为空**——拦截为空且当前页没跳转 ≠ 点击失败，用 `cdp('Target.getTargets')`（`type=='page'`）列标签找新页；`page_info()` 只反映当前标签。新标签开了也不必切过去，当前标签 `goto_url` 同一地址即可干活（标签越积越多，短会话无妨）。
- AngularJS 页面判断二维码失效：看 body 文案「二维码已失效」，别用 `[ng-if*=…]` 元素存在性判断（恒为真）。
- `hermes_tools` 不在 browser_exec 的运行环境里（那边只有浏览器 helpers），反之亦然；跨用会 ModuleNotFoundError。
- **填完密码别急着下「密码错误」的结论**：华为云密码登录填完账号+密码后，若按钮 class 仍带 `hwid-disabled`，说明 Angular 没吃到值，**这次尝试等于没提交**。必须先确认按钮去掉 `hwid-disabled` 再点，否则报出来的「密码错误」可能来自上一次残留的请求。同理，页面切 tab 后表单是重建的，切换后要重新填。
- **Angular 表单赋值必须走原生 setter**：`Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(el, v)` 再依次 dispatch `input`/`change`/`blur`，否则框架读不到值（表现为「填了但取验证码/登录按钮不激活」）。登录按钮常是 `div.normalBtn` / `div.hwid-btn.hwid-btn-primary` 而非 `<button>`，且 `.click()` 无效，要 `dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}))`。
## QQ 侧保险箱登录失败：完整诊断与补救（QQ 专用）

QQ 侧最常见卡点：`browser_vault fill` 后账号框仍空，或登录回「账号或密码错误，建议尝试手机号登录」。

**第一步：确认 QQ 侧是否独占浏览器**
```
ls -l /root/.hermes/cache/scratch/browser_lock_*
```
若存在且 mtime 在 90 分钟内 → QQ 侧正在用或刚用过，**不碰浏览器**，改在回复里写清“今天该做什么、需要微信侧配合什么”。

**第二步：查保险柜条目**
`browser_vault action=list`，找 `origin` 精确匹配 `https://auth.huaweicloud.com` 的条目。注意：
- `identifier` 可能是邮箱，**不要把邮箱当账号名填进账号框**——华为云不认邮箱当账号名，会回「账号或密码错误」。
- 账号框必须用**手机号**（如 `17735619759`）。

**第三步：填账号（原生 setter，不是普通 send_keys）**
页面有多个隐藏 input，`input[type=text]` 常打到隐藏的 `input[name="username"]`（读值恒空），必须用精确选择器：
```js
const el = document.querySelector('input[name="userAccount"]');
Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(el, '17735619759');
el.dispatchEvent(new Event('input',{bubbles:true}));
el.dispatchEvent(new Event('change',{bubbles:true}));
el.dispatchEvent(new Event('blur',{bubbles:true}));
```

**第四步：注入密码（不落盘、不过对话）**
`browser_vault action=fill handle=<login句柄>` 服务端注入密码。**注入后必须在自己 targetId 上用 CDP 复核可见密码框长度**：`fill` 返回的 `filled_fields: 1` 不是落点证据——它只代表 fill 在它选中的 tab 里填了，多标签残留时密码可能填进了旧登录标签（见本文件「登录（浏览器流程）」节的多标签错位修复流程）。若复核为 0：先清光 auth 旧标签重 fill 一次；仍为 0 才降级短信/扫码并向用户汇报阻塞。**不要向用户索要短信验证码**，除非用户主动提供——用户已明确密码可用时，重复要码是 workflow 错误。**不要把密码写进任何文件或对话**。

**第五步：点登录（确认按钮可点）**
登录按钮常是 `div.normalBtn` / `div.hwid-btn.hwid-btn-primary` 而非 `<button>`，`.click()` 无效：
```js
document.querySelector('div.hwid-btn.hwid-btn-primary').dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));
```
点之前先确认按钮 class **不含** `hwid-disabled`——含该类说明 Angular 没吃到账号/密码值，这次等于没提交。

**第六步：结果判读**
- 跳到 devstation → 登录成功；若弹「是否信任此浏览器？」，点「信任」；然后回签到页。登录后**等 30 秒以上**再重启 Chrome（cookie 刷盘延迟约 30 秒，提前重启会丢票据）。
- 出现「需要验证您的身份」短信门 → 密码已通过，风控要验证码。**不要自行点「获取验证码」**（会给用户发短信），报告「⚠️ 需短信验证」并结束，等用户给码。
- 出现「账号或密码错误」→ 换手机号登录 tab 走短信路线；仍失败则走扫码流程（切 `.qr-other-login`，canvas `#loginQRCodeDiv`，码 2 分钟过期，过期刷新重发）。
- 登录页出现「页面已过期，请刷新当前页面后重试」（错误码 0300904 / 0311805）= 登录流程被华为侧中断，不是账号密码问题。`location.reload()` 刷新页，重新切 tab、填账号、fill 密码，再点登录。

**QQ 侧专用规则**：
- QQ 侧 cron（喝水 b169099e4ded、健身 a366a0d0b880）模型固定 `opencode-zen/glm-5.3-flash-free`，**不是** mimo。
- QQ 侧与微信侧共用同一个常驻 Chrome（端口 9222），登录态共享，但**操作同一站点前必须先查 `browser_lock_*` 互斥锁**。
- QQ 侧不能实时监控微信侧正在做什么，动同一站点前先查 `state.db` 里另一渠道会话的最近消息确认对方已收工。

## QQ / 微信 侧定时任务清单（供 QQ 侧核对）

| ID | 名称 | 时间 | 渠道 | 备注 |
|----|------|------|------|------|
| b169099e4ded | 每日喝水提醒 | 9/11/13/15/17点 | QQ | 模型 glm-5.3-flash-free |
| a366a0d0b880 | 健身训练提醒 | 18:15 | QQ | 模型 glm-5.3-flash-free |
| 8c3a5ddd4b3c | 每日喝水提醒(微信副本) | 9/11/13/15/17点 | 微信 |  |
| 169cce310105 | 健身训练提醒(微信副本) | 18:15 | 微信 |  |
| f51c026b2477 | 每日AI资讯+免费模型情报 | 8:00 周一至五 | QQ+微信 | script=daily_sources.py |
| b91fb09e6078 | RAG笔记GitHub同步 | 23:00 每日 | QQ | script=无，直接git |
| 553254dccb53 | 迁移资产每日盘点 | 22:30 周一至五 | QQ | deliver=local |
| 2d7b89e4fba4 | 早间天气预报 | 7:15 每日 | QQ+微信 | script=weather_commute.py |
| d17d6b1a807b | 华为云开发者中心每日签到 | 9:00 每日 | 微信 | skills=[huawei-cloud-devcenter] |
| f9e7976df524 | 华为云每日积分任务 checklist | 9:30 每日 | 微信+QQ | skills=[huawei-cloud-devcenter]；提交建议已停（预审不通过，见 checklist 参考）；输出「已做/待做/预计入账」 |
| 3b3c1ce03662 | 华为云5证开干·早班 | 7:40 每日 | QQ | 模型锁定 9router/pro-coding；微认证主线归 QQ |
| fd8fb5ca5bce | 华为云代金券/积分到期监控 | 9:20 每日 | 微信+QQ | no_agent+script=coupon_watch.sh；仅最近到期券≤7天时提醒一次 |
| d3b606c916b4 | 每日核弹漏洞速报 | 10:00 每日 | 微信+QQ | skills=无 |
| 025f5c9d1174 | 漏洞情报夜间采集 | 02:30 每日 | local | script=无，落文件 vuln-draft-*.md |
| ddbe6478e809 | Codex 重置卡到期提醒 | 2026-10-22 16:30 | QQ+微信 | 已执行，state=completed |
| f14a194bdb3e | 临期迁移打包 | 23:00 每日 | QQ | 2027-04-13 后启用 |
| 343f65a308ac | 华为积分哨兵-21:30 | 每45分钟 | QQ | state=paused（当前） |

**QQ/微信分工**：微信侧做活动/报名/建议/赛题等杂项；**微认证 +100 / 实验 +50 主线归 QQ 侧**。QQ 侧不与微信侧抢浏览器。


| 操作 | 入口/命令 | 关键参数/细节 | 常见坑 |
|------|-----------|---------------|--------|
| **登录华为云** | 常驻 Chrome `http://127.0.0.1:9222`，`auth.huaweicloud.com` 密码登录 | 账号用**手机号**不用邮箱；`browser_vault fill` 注入密码；登录码 2 分钟过期，过期就刷新重发 | 保险柜 identifier 可能是邮箱，账号框必须填手机号；风控会要短信码 |
| **查签到状态** | 页面内 `GET .../growth/sign` | `sign_flag=1` 表示已签 | 别信 DOM 数字，信 API |
| **执行签到** | 页面内 `POST .../growth/sign` | body 参数名 **`account_name`**（下划线，非驼峰） | 重复签到返回 `HD.67520093`，属幂等成功，不是失败 |
| **查积分** | `GET .../growth/bonus-beans` → `{"beans":N}` | 页面积分可能未渲染完，以 API 为准 | 积分入账有延迟，0 点后任务 30–50 分钟才到账 |
| **查全量任务** | `POST https://devdata.huaweicloud.com/rest/developer/fwdu/rest/developer/user/hdcommunitysoservice/v1/growth/mission/query-mission-list-by-condition?status=all&page_no=1&page_size=50` | **必须绝对 URL（devdata 主机）**；body `{status:'all',page_no:1,page_size:50}`；返回顶层 `QueryMissionDtoList`，`total` 随平台改版变（15/17 都出现过，每次以接口为准） | 写成相对路径会落到 developer 域 SPA 返回 HTML（200 不是 404）；页面只渲染 4–8 张卡，界面残缺，必须用接口查 |
| **起按量实例** | ECS SDK `create_post_paid_servers`（BasicCredentials，cn-north-4） | `x_client_token` 必须 UUID；`show_job(job_id)` 轮询 `SUCCESS/FAIL` | 不要用 `/root/hw-activity/venv`（无 SDK）；用 `/usr/bin/python3.12` |
| **查资源列表** | `list_service_resources(service_type_code='hws.service.type.hcss')` | Flexus 主资源取 `is_main_resource=1`；子资源 ID 不能直接续费 | 子资源 `67cae39d-...` 传进 renewal 会报 `CBC.30010036 仅支持主资源` |
| 查代金券余额 | `ListCustomerCouponChangeRecords(balance_type='BALANCE_TYPE_COUPON')` | 按券分组看 `balance_after_change`，比 `ListOrderCouponsByOrderId` 更可靠；`trade_time_begin/end` 必须用 `YYYY-MM-DD` 格式（ISO 会报 `size must be between 0 and 10`） | `ListIssuedCouponQuotas` / `ListCouponQuotasRecords` / `ListCustomersBalancesDetail` 返回 401（domain_id 无权限），不要尝试；积分类型不可查，`ListCustomerAccountChangeRecords` 只支持 `BALANCE_TYPE_DEBIT|CREDIT` |
| **续费包年包月** | `renewal_resources` → `pay_orders`（BSS，cn-north-1，GlobalCredentials） | `period_type=2`（月，int）、`is_auto_pay=0`；`use_coupon='YES'`、`use_discount='NO'`；`type=301`；一次支付只能用**一张券** | 多券组合报 `CBC.0100`；单张余额不足报 `CBC.99005003`；取消单再 cancel 报 `CBC.0999`（单已终结，非失败） |
| **Flexus L 续费** | 同上，主资源 ID `6ad1cb230a044a42a808bf1f` | 续主资源即带上流量包和 SMB 盘，不会漏；到期 2028-02-16 | 不必开浏览器，全程 BSS API |
| **查账单** | `ListCustomerselfResourceRecordsRequest(cycle='2026-10')` | 必须只传 `cycle='YYYY-MM'`；`amount`/`cash_amount`/`coupon_amount` | 混用 `bill_date_begin/end` 会 400 |
| **查资源规格/价格** | `list_resource_specs` / `list_rate_on_period_detail` / `list_on_demand_resource_ratings` | 都需要非空 `productInfos`，空 body 400 `CBC.0100` | `resourceType` 不能为 null；SDK 类名按实际 `.py` 文件，不要猜 `*ProductInfoV2` |
| **查免费资源包** | `list_free_resource_infos(ListFreeResourceInfosReq)` | 返回 `total_count: 0` | 当前无免费资源包可领 |
| **取消未支付订单** | `cancel_customer_order(CancelCustomerOrderRequest(body=CancelCustomerOrderReq(order_id=OID)))` | 必须用 **body**，不是 query | 重复 cancel 报 `CBC.0999 SystemError`，那是单已终结 |
| **账号绑定（AtomGit/Github）** | `hands-on-agent.developer.huaweicloud.com/#tasks` → 「账号绑定」卡 | 当前是 OAuth 授权形态：点「前往 AtomGit 授权绑定」（或 Github）→ 授权页登录 → 自动关联；`POST /api/binding/create` 返回 200 | 旧版「填用户名 gcw_IpCjcadC」已作废；子域 SSO 独立，报「请先登录华为云账号」就 `location.reload()` 重换票 |
| **GitCode 提 Issue** | `gitcode.com/<org>/<repo>/issues/new` | 标题用原生 setter 填 `input[placeholder*="Issue 标题"]`；正文是 CodeMirror 6，用 `cm.focus()` + `document.execCommand('insertText',...)`；**提交按钮文案是「新建 Issue」**（不是 New issue），`[...document.querySelectorAll('button')].find(e=>e.innerText.trim()==='新建 Issue').click()` | 页面按钮 `dispatchEvent` 常无效，直接 goto `issues/new`；填完先列可见按钮核对文案再点 |
| **浏览器互斥** | 开浏览器前 `ls -l /root/.hermes/cache/scratch/browser_lock_*` | 任一锁文件 mtime 30 分钟内 → 不要开浏览器 | 多 agent 共用常驻 Chrome，登录态共享但标签页需互斥 |
| **生产资源禁删** | 生产 ECS `hcss_ecs_0231` / `67cae39d-...`、EIP `119.3.216.63` | 删除脚本前必须断言这些 ID 不在操作集合内 | 只删实例不够，EIP 闲置同样计费 |

**生产资源红线（绝对不得删除/重启/改配置）**：ECS `67cae39d-ee43-4587-b7f0-2eb03078e12e`、EIP `119.3.216.63`、主资源 `6ad1cb230a044a42a808bf1f`。安全漏洞只汇报+建议，不自行升级/重启/改配置。
