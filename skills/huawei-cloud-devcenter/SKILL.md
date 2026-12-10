---
name: huawei-cloud-devcenter
description: Use when 做华为云开发者中心签到/周任务/积分兑换，或用 BSS API 核算华为云消费与代金券。
version: 1.3.1
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [huawei-cloud, devcenter, billing, bss, browser-qr]
    related_skills: [9router-ops]
---

# 华为云开发者中心运维

> **2026-12-04 拆分**：正文从 113KB 降到 ~20KB。详细内容按主题放进 `references/`，
> 只在需要时读对应文件，**不要一次全加载**（会把 cron 模型撑爆，报 `request grew too large`）。
> 拆分前备份在 `_backup/SKILL.md.bak-20261204-111907`。

## 【2026-12-10 维护移交：Muse 接手】

- 维护人：2026-12-10 起由 Muse 维护本仓库（原 Hermes Agent 的 skill 与脚本）。
- 登录：华为云密码与 GitCode 密码均已存 Muse Secure Vault；2026-12-10 在云端浏览器默认 profile 完成密码登录并点「信任此浏览器」，登录态保留在该 profile 供每日任务使用。短信风控验证仍可能触发，触发时需用户发验证码。
- 当前任务集（2026-12-10 实测 11 条，接口 `GET servlet/tasks`）：DAILY 5（每日签到 +10 / 体验 AI 云原生实践案例 +30 / 每日浏览鸿蒙案例 +10 / Star 鸿蒙案例代码仓 +30 / 体验 AI DevSpace +30）；WEEKLY 4（Star Agent 仓 +50 / Agent 仓提 Issue +60 / AI 云原生提 Issue +60 / 每周实践鸿蒙案例 +100）；MONTHLY 1（展览馆发布 +200）；LIMIT 1（Star Grape +50）。「每周参加开发者活动 +10」已不在当前任务集。
- 积分：2240（2026-12-10），2026-12-31 过期。主页只看实际积分（`user/info` 的 total_points），不用任务分加总的理论值；到账有延迟。
- 微认证：共 62 个，已激活 6 个（0 通过）；理论考试 24 题/70 分过/45 分钟/1 次机会，进考场须用户本人人脸核验，全程摄像头监考——agent 不代考。
- 隐藏任务（2026-12-10）：AI Shell +30 已用未到账；码道智能问答 +30 须走独立 WebUI 入口（旧容器内嵌提问框报 Key 失效）；文章 +60 已发表并上线，待到账；活动报名已做；每周实验浏览器内做不了（最短 2 小时、需本地）。平台下线：开发者活动 2026-12-15 24:00，开发者博客 2026-12-18 23:59。
- 每日任务由定时任务 `huawei-grow-daily-tasks` 自动跑（每天 8:00–20:00 随机时间），结果同步到活动空间「华为云成长中心任务」。

## When to Use
- 登录华为云开发者中心/成长中心：每日签到、做周任务刷积分、兑换奖品。
- 核算华为云消费、代金券支出/续费账单（BSS API）。
- 提交闯关活动成果或维护活动资源（配合本机 scratch 里的 huaweicloud 技能包）。

账号：主账号 hid__-fjge2uv_5bvm7（子账号领不到闯关/任务积分）。云凭证在 `/root/.hw-activity.env`（HW_ACCESS_KEY / HW_SECRET_KEY；摘要一律脱敏）。
## 登录（浏览器流程）
1. `https://devstation.developer.huaweicloud.com/aidevspace` → 跳 `auth.huaweicloud.com` 登录页。
2. **密码登录走保险柜（正路；所谓「fill 不稳定」已于 2026-11-12 实锤为多标签页错位，见下）**：先 `browser_vault list`——本机保险柜已存华为云凭据（origin 必须精确 `https://auth.huaweicloud.com`，差 path 就匹配不上）。**有效登录入口**：`https://auth.huaweicloud.com/authui/login.html?service=https%3A%2F%2Fconsole.huaweicloud.com%2F&locale=zh_CN`（新路径 `auth.ui/login/index.html` 被 WAF 418 拦截，不可用）。流程：开旧入口登录页 → 账号框用原生 setter 填手机号（`input[name="userAccount"]`，**用手机号不用邮箱**，华为不认邮箱当账号名；保险柜 identifier 是邮箱，别照抄）→ **把账号框设 `readOnly = true`**（`el.readOnly = true`。保险柜 identifier 存的是邮箱，fill 会把它写进账号框覆盖手机号 → 华为校验邮箱不通过 → 整表单 Angular re-render → 密码一起被清空 → 工具报 `fill_reverted: 1 of 2 field(s) reverted`）→ `browser_vault fill handle=...` 服务端注入密码（此时只落密码，返回 `identifier_filled: false` 是**成功**而非失败；不过对话、不落盘）→ **1 秒内立刻点登录**（抢在下一轮 digest 清空前提交，readOnly 保持 true 不要解锁）→ **立即在自己 targetId 上用 CDP 读可见密码框 `value.length > 0`，若为 0，按下方多标签错位修复流程清光 auth 旧标签后重 fill 一次（最多一次），仍为 0 才降级短信/扫码并向用户汇报阻塞** → 点登录按钮（`div.hwid-btn.hwid-btn-primary.hwid-mt-32`，用 `dispatchEvent(new MouseEvent('click',...))` 或坐标点）。**不主动索要、也不接收聊天里的明文密码**——直接建议 `hermes vault add`；`save_login` 掩码弹窗在 headless/cron/API 会话报 `prompt_unavailable`，只在交互式桌面可用。
   - **【`fill_reverted` 的两种根因，先分辨再动手】** `1 of 2 field(s) reverted` 且 `filled_fields: 0`：
     ① **identifier 覆盖**（最常见）——账号框里手机号被 fill 写成的邮箱覆盖，表单校验失败连带清空密码。特征是 fill 前账号框有手机号、fill 后变成邮箱。按上条 `readOnly` 处理。
     ② **多标签页错位**——见下条。特征是关掉全部 auth 标签后重 fill 一次即中。
     两者都不会被 `filled_fields` 反映，别靠重试碰运气；先看 fill 后账号框的值是手机号还是邮箱，一步就能分开。
   - **【2026-12-06 实锤·新根因】`fill_reverted: 1 of 2 field(s) reverted` 的真因=保险柜 identifier 是邮箱，华为账号框只认手机号**。保险柜条目 `vault_5c4c55e0678b` 的 identifier 是 `2539497432@qq.com`，而华为登录页账号框 `input[name=userAccount]` 只接受手机号 `17735619759`。`browser_vault fill` 每次都会把 identifier 写进账号框 → 覆盖成邮箱 → Angular 校验失败 → 整表单 re-render → **密码被清空** → 工具报 `fill_reverted`（`filled_fields:0`）。**这不是多标签错位**（多标签错位是另一类：fill 落错 tab、`filled_fields:1` 但自己 tab 读到 0）。
   - **解法（2026-12-06 跑通，无短信无扫码）**：① 账号框原生 setter 填手机号 → ② **`el.readOnly = true` 锁住账号框**（阻止 vault 把邮箱覆盖进去）→ ③ `browser_vault fill handle=...` → 返回 `identifier_filled:false`、密码 12 字符落上 → ④ **1 秒内立刻点登录**（`div.hwid-btn.hwid-btn-primary`，dispatch mousedown/mouseup/click），抢在 Angular digest 清空密码前提交 → ⑤ 跳 `console.huaweicloud.com/console/?ticket=ST-...` = 成功（403 SecAs 是 WAF，正常）。
   - **两类 fill 故障的区分表**：

     | 现象 | 根因 | 解法 |
     |---|---|---|
     | `filled_fields:1` 但自己 targetId 读可见密码框 = 0 | 多标签错位（fill 落进旧 tab） | 清光 auth 旧标签→新开→记 targetId→fill 后在该 targetId 复核 |
     | `fill_reverted: 1 of 2 reverted`、`filled_fields:0` | identifier 是邮箱，覆盖手机号账号框 | 账号框填手机号 + `readOnly=true` 再 fill，然后立刻点登录 |
   - **【2026-11-12 实锤·另一类】「fill 落不上」=多标签页错位，不是 Angular 抽风**。Chrome 里残留 ≥2 个 auth.huaweicloud.com 登录标签时（历史失败会留下带 #/login 等碎片差异的多个 tab，hygiene 脚本 URL 去重不掉它们），`browser_vault fill` 的选 tab 逻辑（`supervisor.focus_page(origin="")`：扫全部 http(s) 标签、**取第一个**探针「当前页有密码输入框」命中的 tab）会把密码填进**旧标签**——工具仍返回 `filled_fields:1`（它在它选的 tab 里确实填成功了），而 agent 在自己 CDP targetId 上读可见密码框恒为 0，重试几次全都填进同一个旧 tab。**修复流程**：fill 前 `Target.getTargets` → 所有 URL 含 auth.huaweicloud.com 的标签一律 `Target.closeTarget` 关掉（一个不留）→ `Target.createTarget` 新开登录页并记住 targetId → fill 后**立刻在该 targetId 上**复核 `[...document.querySelectorAll('input[type=password]')].filter(e=>e.getClientRects().length>0)` 的 `value.length>0`；`filled_fields:1` 本身不能作为落点证据。单标签环境下 fill 一次就中（2026-11-12 实测），点登录后密码直接验证通过、无需短信/扫码。
   - **密码对了也可能过不去**：异地/试错触发风控时，密码校验通过后弹「需要验证您的身份」要短信验证码——这不是密码错误，别判失败。短信码可进对话，向用户要码时**先一句话说明这是华为的风控验证、密码已通过**。
   - **页面过期码**：登录页出现「页面已过期，请刷新当前页面后重试」（错误码 0300904 / 0311805）= 登录流程被华为侧中断，不是账号密码问题。`location.reload()` 刷新页，重新切 tab、填账号、fill 密码，再点登录。
   - 登录成功可能弹「是否信任此浏览器」，不点也不影响会话，能点就点信任省后续验证码。
   - **登录成功可能先跳 `console.huaweicloud.com/console/?ticket=ST-...` 且页面正文显示「HTTP STATUS: 403 SecAs」（2026-11-12 实测）＝登录成功、不是失败**：ST 票据有效、会话已建立，只是 console 域被华为 WAF 拦截（本机无头 Chrome 指纹）。直接在该 tab `Page.navigate` 到目标域（成长中心/hands-on-agent 等）即恢复正常，无需任何额外处理。
   - 扫码仍是备选：切 `.qr-other-login`，二维码在 canvas `#loginQRCodeDiv`。
3. **给用户发扫码图的铁则：白边 + 视觉验证**。canvas/toDataURL 直出的码顶格无静区（quiet zone），手机 APP 会报“没发现二维码”；用 PIL 做 4x 放大 + ≥80px 白边（240px 更稳），`vision_analyze` 确认“完整 + 有留白”后才发 MEDIA。
4. 发码前用 md5 对比页面当前二维码 dataURL 与已导出文件——页面会自动轮换码，旧图即废。华为登录码约 2 分钟过期，过期后 `location.reload()` 重新走 tab 点击 + 轮询 canvas。**码死了 ≠ 登录流程失败**：用户装 APP/找手机常超 2 分钟，第一次没登成多半只是码过期，直接刷新重发即可，别当故障排查。
5. **登录态持久：已修复，走常驻 Chrome**（2026-10-22 落地）。旧结论「cookie 只活在 daemon 内存 profile、重启即丢、只能走 STS+API」**已作废**。根因是 agent-browser 每次用随机 UUID 的 `--user-data-dir`；现已改为用户级 systemd 常驻 Chrome（固定 profile `/root/.hermes/browser-profiles/persistent`）+ `browser.cdp_url: http://127.0.0.1:9222`，cookie 跨 Chrome 崩溃/重启全部保留。**全量做法与验证脚本见 skill `persistent-browser`**。
   - **新 profile 是干净的 → 必须重新登录一次**，登录态才从此持久（2026-10-22 06:54 已完成首次重建：手机号 + 保险柜密码 → 短信验证码 → 点「信任此浏览器」→ 成功；已验证 Chrome 重启后登录态/积分全部保留。保险柜 identifier 存的是邮箱，但账号框要手填手机号，失败原因：华为云**不认邮箱当账号名**，必须手机号；保险柜 identifier 存的是邮箱，别照抄）。
   - **成长中心/活动类接口仍不能走 curl**：它们除 cookie 外还校验 SSO token，导出 cookie 后 curl 一律 `not login` → 这类接口**必须**在页面内 `js()` 里 `fetch(..., credentials:'include')`。持久化解决的是「登录态不丢」，不是「能用 curl 调接口」。
   - 接口返回跳登录/401 = 真的过期了，重走本节扫码/密码流程续期。入口弹窗「临时凭据自动配置」（主账号临时 AK/SK 同步进沙箱、IAM 全部权限）= 用户拍板项；官方教程标准路径，默认可点同意，但要先明示风险。想跳过时点弹窗右上角 X（`button.tiny-dialog-box__headerbtn`，SVG 无 `.click()`，用 dispatchEvent）。

- **【最高优先级铁则】先查「已有登录态」，永远不要先死磕登录页（2026-10-22 血泪）**
**照这个顺序做，不要跳步：**
1. 在常驻 Chrome（9222）里**直接打开目标页面**（成长中心 = `https://developer.huaweicloud.com/grow`），等 6 秒读 `document.body.innerText`。
2. **成长中心 404 = 平台侧故障**：页面标题「🐴 404页面」且全部 `/grow/api/*` 接口返回 HTTP 200 但 body 是 HTML（不是 JSON）→ 成长中心模块整体下线，**不是登录问题、不是 cookie 问题，本机无法修复**，等平台恢复后重跑；签到/积分/任务查询都暂时不可用。
   - **同一级故障还包括「数据开小差，请稍后再试」**：页面标题为「🐴 成长中心_开发者-华为云」（不是 404），但正文显示「数据开小差，请稍后再试」且所有 growth 接口（sign/bonus-beans/mission list）403 `token parse failed`（`HD.92010004`）——后端数据服务返回非 JSON 错误页。用 hook fetch/xhr 确认页面自身请求也被 403 时，即为平台后端故障，不可修复；此时不要重复 hook/重试（用户可能追问「不可能，你通过浏览器自己点击截图看」——截图只能证明页壳正常，看不到后端故障，看完截图后仍以接口返回为准向用户交代）。
   - 替代验证路径：接口不可用时可打开侧入口 `https://hands-on-agent.developer.huaweicloud.com/#tasks`（AI Agent 实践中心）看 GitCode 绑定状态和任务完成情况作旁证，但总积分与明细仍以成长中心接口恢复后为准。
3. 判登录态：**不能只看 DOM 文本**——`/grow` 标签带着过期 `ticket=ST-...` 时会把上一次登录的页面外壳直接渲染出来（显示账号名 + 「已签到」+ 积分数字），但所有 growth 接口一律 403 `not login`。2026-11-20 实测：页面显示 hid__-fjge2uv_5bvm7 / 160 分，接口 sign/beans/mission 全 403，reload 后页面才真正变成「登录/注册查看您的积分」。**所以判定顺序是：先打一次 `GET growth/bonus-beans`，200 才算已登录；403 `not login` 一律按未登录处理，走登录流程**（登录成功后积分会从 160 变 170，正好对上当日 +10）。
4. 已登录 → **直接干活**（查任务/签到/兑换），**不要碰登录页**。
5. 只有确实未登录，才走「登录（浏览器流程）」节的密码/短信/扫码流程。

**2026-10-22 实例**：成长中心明明已登录（微信侧登的，cookie 已落盘到 persistent profile），我却连续折腾近一小时：反复切密码登录 tab、`browser_vault fill`、试短信登录、试从 `account.huaweicloud.com` 跨域 SSO——全部徒劳，因为成长中心域下的登录态本来就在。最后一次直接在 9222 打开成长中心，页面直接显示账号 + 已签到 + 积分 250，登录问题瞬间消失。

**追加铁则**：
- **【全局登录策略 · 用户 2026-10-22 明确授权】做任何华为云任务前，先查已有登录态；未登录就自己登录，不要先问用户。** 顺序：① 直接开目标页（成长中心 = `developer.huaweicloud.com/grow`）读页面文本判断登录态 → 2. 未登录 → 旧入口 `authui/login.html` + **先清掉全部 auth.huaweicloud.com 旧标签再新开登录页（防 vault fill 落错标签）** + 手机号 + **`el.readOnly = true` 锁住账号框（防 identifier 邮箱覆盖）** + `browser_vault fill` + 在自己 targetId 上 CDP 确认密码框有值 + **立刻点登录（不 unlocking）** → ③ **确实走不通**（页面过期/ fill 落不上/ 账号密码错）→ 最多刷新重来一次 → ④ 仍失败才在最终回复里问用户「需要发短信验证码吗」，并说明是风控验证、密码已通过。**只问一次**，任务暂停等用户回复；不要反复要码。**永远不要向用户索要明文密码，也不要接受对话里的密码。**
- 扫码续期场景（cron 发码→用户扫码→回「继续」）：先 `Target.getTargets` 看有没有带新鲜 `ticket=ST-...` 的 devstation 标签——有即扫码已成功，直接开成长中心干活，不要碰任何登录页。
- 9222（`persistent` profile）才有成长中心登录态；**9223（`cert-queue`）、9224（`cert-fake`）是另外两个独立 Chrome/profile，没有成长中心登录态**，别拿它们的「已登录」页面推断 9222 的状态。
- 页面刷新/重定向后可见密码框值清空是正常现象（Angular 表单重置），重填即可；**但若 fill 后账号框的值从手机号变成了邮箱，那不是表单抽风，是 identifier 覆盖（见上 `readOnly` 条）**。
- 子域 cookie 不共享：`account.huaweicloud.com` 已登录 ≠ `developer.huaweicloud.com` 已登录（从账号中心跳成长中心仍显示未登录）——**跨子域 SSO 不是可行路线，别再试**。
**生产资源红线（绝对不得删除/重启/改配置）**：ECS `67cae39d-ee43-4587-b7f0-2eb03078e12e`、EIP `119.3.216.63`、主资源 `6ad1cb230a044a42a808bf1f`。安全漏洞只汇报+建议，不自行升级/重启/改配置。
## 【2026-11-23 实测·新平台已上线，接口全换】grow.developer.huaweicloud.com
- 旧平台 `developer.huaweicloud.com/grow` 已停服：任务/兑换下线，页面横幅「新平台已上线，积分已自动迁移」，点「点击前往」→ **新平台 `https://grow.developer.huaweicloud.com/`**（新平台公告说旧版仍可查历史积分明细）。
- **旧接口全部作废**：`devdata.huaweicloud.com/rest/.../hdcommunitysoservice/v1/growth/*`（sign / bonus-beans / mission-list）在新平台上不再用，别再按旧路径 fetch。旧 csrf-eco cookie 取法同时作废。
- **新接口（无需 csrf，直接 cookie 认证）**基址：`https://grow-dataset.developer.huaweicloud.com/api/v1/hdgrowservice/`
  - `GET user/info` → `{code:0,data:{domain_name,iam_name,total_points,...}}`（**积分在这里**，未登录 `{code:10001,"未登录或登录已过期"}` HTTP 401）
  - `GET servlet/tasks?show=true&biz_type=opc&page_no=1&page_size=100` → `data.records[]`，字段 `title/points/cycle_type/is_finish/completed_times/task_tag/end_time/url/task_guide`
  - `GET servlet/prizes?page_no=1&page_size=12` 兑换商品；`GET user/tasks`、`GET user/prizes`
  - 发现路径的方法：`performance.getEntriesByType('res***rce')` 里筛 `hdgrowservice`。
- **新任务集 = 9 条**（旧 15/17 条已废）：DAILY 4（每日签到 +10 / 体验 AI DevSpace +30 / 每日浏览鸿蒙案例 +10 / Star 一个鸿蒙案例代码仓 +30）；WEEKLY 3（每周 Star Agent 实践中心代码仓 +50 / 每周给 Agent 仓提 Issue +60 / 每周实践一次鸿蒙案例 +100）；MONTHLY 1（展览馆发布作品 +200）；LIMIT 1（Star 开源项目 Grape +50）。截止均 2026-12-31。
  - **新平台把 Star 鸿蒙仓改成 DAILY**（旧版是每日 +30，一致），但 `Star开源项目Grape代码仓 +50 LIMIT` 是新增。
  - 签到任务 `task_tag=daily_login`，无 url；按钮文案「签到」→ 点击后变「已签到」。
- **签到做法（2026-11-23 跑通）**：页面内真实点击 `button.task-btn`（文本「签到」，`scrollIntoView({block:'center'})` → `Input.dispatchMouseEvent` mouseMoved/Pressed/Released）→ 积分 170 → 180，按钮变「已签到」。用 `window.fetch` hook 抓不到请求（前端走 XHR/axios），别靠 hook fetch 判断；以 `user/info` 的 `total_points` 前后差为准。
- **登录页 `authui/login.html` + `service=https%3A%2F%2Fgrow.developer.huaweicloud.com%2F`** 可正常密码登录（旧入口仍有效）；登录成功后直接落回 grow 新平台。旧路径 `service=.../aidevspace` 也行。
- `browser_vault action=fill` 需要工具自己的 page 指向 auth 域；**在 `browser_exec` 会话里 `new_tab(authui/login.html)` 后再 fill 才成功**（在 raw CDP 自建的 tab 上 fill 报 "Could not determine the current page origin"）。
- 「每日浏览一个鸿蒙案例 +10」「体验 AI DevSpace +30」「Star/Issue」仍在 `hands-on-agent.developer.huaweicloud.com/#tasks` 和 `harmonybp.../#practice-tasks` 落地。
## 【2026-11-24 新平台签到实跑·权威补充】grow.developer.huaweicloud.com
- **签到只需一次真实点击，不要用 GET servlet/tasks 判 is_finish（恒 null）**。新平台
  「计划任务」接口 `GET /api/v1/hdgrowservice/servlet/tasks?show=true&biz_type=opc&page_no=1&page_size=100`
  的 `is_finish`/`completed_times` **永远是 null**（那是任务模板，不是用户进度）。真实进度在
  **`POST /api/v1/hdgrowservice/user/tasks`，body `{biz_type:'opc',show:true,page_no:1,page_size:100}`** →
  `data.records[].is_finish` / `completed_times`。只看 servlet/tasks 会误判「未签到」并重复尝试。
- **签到请求（页面自己发的，js 里 fetch 伪造路径全部 500）**：`POST https://grow-dataset.developer.huaweicloud.com/api/v1/hdgrowservice/user/sign-in`（**无 body、无 csrf**，cookie 认证）。
  做法：`Runtime.evaluate` 里注入 hook 抓 XHR/fetch，然后对 `button.task-btn`（文本「签到」）
  用 `Input.dispatchMouseEvent` mouseMoved/Pressed/Released 真点（坐标要在 `scrollIntoView({block:'center'})` **之后**取 rect）。
  成功判据：积分 +10（420→430）、按钮文案变「已签到」、`user/tasks` 里该条 `is_finish=true, completed_times=1`。
- **新平台 csrf-eco / devdata 旧接口彻底作废**，`csrf` 头别再带；`user/info`、`user/sign-in`、
  `user/tasks`、`servlet/tasks`、`user/prizes` 全部 `credentials:'include'` 即可。
- **2026-11-24 任务集仍是 9 条**（与 11-23 相同），积分 420→430（展览馆 +200 已 MONTHLY 完成）。

### 新平台刷分三条通用规则（2026-11-24 实测，省掉重复摸索）
1. **动手前先确认标签页是活动标签**：`Runtime.evaluate` 读 `document.hidden`。为 `true` 时
   所有坐标点击与 `scrollIntoView` 全部静默失效（`scrollY` 恒 0、`elementFromPoint` 为空、
   hook 一条不抓）。修复靠浏览器级 WS 发 `Target.activateTarget {targetId}` 再复核 `hidden===false`。
   详见 skill `persistent-browser` 的「CDP 编程的坑」。
2. **hands-on-agent 的任务卡文本不可当判据**：`#taskStar` / `#taskGrapeStar` 的
   `.task-status` 是 `display:none` 的隐藏节点，`innerText` 永远读得到「已完成」。
   真进度只认 `POST user/tasks` 的 `is_finish` + `user/info` 的 `total_points`。
3. **Star 类任务已做但分数没动时，先核账号再等入账**：用
   `GET https://api.gitcode.com/api/v5/user/starred?per_page=50` + `Authorization: Bearer <token>`
   确认目标仓在**绑定给华为云的那个 GitCode 账号**（本机 `gcw_IpCjcadC`）名下；Star 到别的账号上平台看不见。
   账号对了就是入账延迟（分钟级），不要重刷同一仓。

**鸿蒙页「绑定并去 Star」会走 GitCode OAuth 授权**（不是直接跳仓）：点卡片→弹窗「前往 GitCode 授权」
→ `gitcode.com/oauth/authorize?client_id=...` 点「授权」→ 回 `harmonybp.../oauth/gitcode/callback?code=...`。
**整条链必须在同一个浏览器里跑**（有头 Chrome 里 GitCode 是登录态，而回调页要华为云登录态）：
分两个浏览器走会得到 `oauth_state_invalid`（`state` 绑定发起方会话）。有头 profile 没华为云登录态时，
整条授权链无法在本机自动完成——这属于需用户在有头窗口里手动点一次的场景，别在会话里反复重试。

## 详细内容索引（按需读取，别一次全加载）

| 主题 | 文件 |
|---|---|
| 成长中心任务体系 / 任务集 / CSRF / 平台活动盘点 / 积分激励接口 | `references/growth-tasks.md` |
| GitCode 绑定 / OAuth token / Star / Issue / push | `references/gitcode.md` |
| 鸿蒙案例每日任务（浏览 +10 / Star +30）/ AI DevSpace +30 | `references/harmony-daily.md` |
| ECS 按量实例 / BSS 账单与代金券 | `references/bss-ecs.md` |
| WAF 指纹 / Xvfb 有头 Chrome / 浏览器通用坑 / QQ 保险箱 / 定时任务清单 | `references/browser-quirks.md` |
| 展览馆发布（+200/月，每月 3 日） | 已独立成 skill `huawei-gallery-publish` |
| growth 接口字段与调用细节 | `references/growth-center-api.md` |
| 展览馆脚本管线（完整） | `references/gallery-publish.md` |
| 码道问答 | `references/codearts-cli-qa.md` |

**🚫 不要把 references 全读进来**。SKILL.md 只保留登录 + 铁则 + 本索引，正文超 15KB 就说明拆得不对。

## 任务集会变：每次开跑先拉一遍（2026-12-04 核实为 11 条）

任务集改版频繁，**不要照抄本文或旧报告里的条数**，每次先 `GET servlet/tasks?show=true&biz_type=opc&page_no=1&page_size=100` 拉当前列表，按 `title` / `cycle_type` / `task_tag` 决定做什么。

已知 11 条（DAILY 4 / WEEKLY 5 / MONTHLY 1 / LIMIT 1）：
- DAILY：每日签到 +10、体验 AI DevSpace +30、每日浏览一个鸿蒙案例 +10、Star 一个鸿蒙案例代码仓 +30
- WEEKLY：每周 Star 一个 Agent 实践中心代码仓 +50、每周给 Agent 仓提 Issue +60、**每周给 AI 云原生开发实践中心提 Issue +60**、每周实践一次鸿蒙案例 +100、每周参加开发者活动 +10
- MONTHLY：展览馆发布作品 +200（每月一次，独立 cron）
- LIMIT：Star 开源项目 Grape +50

已下线的：**提交建议 +30（DAILY）已下线**，现为「建议被采纳 +60」WEEKLY（需官方采纳，agent 做不了），不要再自动提建议。

**接口变更**：`POST user/tasks` 现在返 401，**改用 `GET servlet/tasks` 拉任务集**（`is_finish` 恒 null，只当模板用）；真实进度仍以 `POST user/tasks` 能通时为准，不通就靠 `user/info` 的 `total_points` 前后差判断。

**AI 云原生提 Issue 的仓库** = `HuaweiCloudDeveloper/Rewarding-Cloud-Native-Projects`（该组织 630 仓，用 `curl -H "Authorization: Bearer <token>" "api.gitcode.com/api/v5/orgs/HuaweiCloudDeveloper/repos?per_page=100&page=N"` 分页枚举，筛 `native` 命中）。**Star 按钮坑**：`.repo-action-group--star` 在已 Starred 时再点会**取消 Star**（任务要求不可取消），点前必须先读 innerText 判断状态，只点未 Star 的仓；误取消要立刻再点一次恢复。

**提 Issue 类任务的质量门**：标题必须具体到现象/模块，正文 ≥50 字说清「做了什么/期望/实际」，附步骤或报错；禁止 test、你好、1、顶一下这类占位内容；写完自检，不合格就重写，宁可不提也不要提垃圾。

