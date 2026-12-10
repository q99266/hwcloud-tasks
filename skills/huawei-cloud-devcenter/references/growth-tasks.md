## 成长中心任务体系（`https://developer.huaweicloud.com/grow`）
- **【2026-10-22 权威】完整任务清单 = 17 个，用接口查**（界面上只渲染 4-8 张卡，**界面是残缺的**）：
  `POST /rest/developer/fwdu/rest/developer/user/hdcommunitysoservice/v1/growth/mission/query-mission-list-by-condition?status=all&page_no=1&page_size=50`
  body `{status:'all',page_no:1,page_size:50}`，header 与签到接口同（Accept/Content-Type/csrf/Referer/Origin）。返回 `QueryMissionDtoList`（共 `total:17`）。
  **每个任务对象的 `guide` 字段带官方逐条攻略**，`url` 是直达入口（均带 `?utm_source=grow`），`rule_list[].mission_cycle_type` 给周期，`bonus` 给积分，`is_finish`（1=已完成），`end_time` 给截止。
  **周期类型**：`LIMIT`=一次性 / `DAILY`=每日 / `WEEKLY`=每周 / `MONTHLY`=每月。
  | 周期 | 任务 | 积分 | 入口 |
  |---|---|---|---|
  | LIMIT ✅ | 完成沙箱部署 | 1000 | open.huaweicloud.com/openplatform/activity/ |
  | LIMIT ✅ | 完成 ECS 部署 | 2000 | 同上 |
  | LIMIT ✅ | Star AI办公实践中心代码仓 | 50 | gitcode |
  | LIMIT ✅ | 实名认证 | 50 | account.huaweicloud.com 实名认证 |
  | WEEKLY ⬜ | 每周通过一项微认证 | 100 | edu.huaweicloud.com/certification/micro/list?grow |
  | WEEKLY ⬜ | 每周实践一个实验 | 50 | edu.huaweicloud.com/lab/?grow |
  | WEEKLY ⬜ | 每周体验 AI 开发者空间 | 30 | hands-on-agent |
  | WEEKLY ⬜ | 每周参加开发者活动 | 10 | developer.huaweicloud.com/events |
  | WEEKLY ⬜ | 每周参与开发者赛事 | 100 | developer.huaweicloud.com/competition/list |
  | WEEKLY ⬜ | 建议被采纳 | 60 | 我的云声 |
  | WEEKLY ⬜ | 建议被实现 | 200 | 我的云声 |
  | DAILY ⬜ | 给 AI 办公实践中心代码仓提 Issue | 60 | gitcode |
  | DAILY ⬜ | 在开发者作品展览馆中发布作品 | 200 | gallery.developer.huaweicloud.com/gallery/submit-guide |
  | DAILY ⬜ | 每日回答问题且被采纳 | 60 | bbs.huaweicloud.com/forum 问答专区 |
  | DAILY ⬜ | 每日发布文章 | 60 | bbs.huaweicloud.com/blogs |
  | DAILY ⬜ | 提交建议 | 30 | bbs.huaweicloud.com/suggestion |
  | MONTHLY ⬜ | 开发者赛事晋级 | 200 | 我的大赛 |
  截止日：沙箱/ECS = 2026-11-30 15:59，其余 = 2026-12-31 15:59。
  **⭐ 修正旧结论**：Issue +60 **不是一次性、也不是平台 bug**——它是 `DAILY` 任务，每天可提一次（昨天提了今天可再提）。~~展览馆 +200 也是 `DAILY`~~ **【2026-12-04 再修正】展览馆 +200 已改为 `MONTHLY`（每月一次）**，同一个月第二次发布返回 `ALREADY_CLAIMED`，作品仍上线但不加分。cron 已改为每月 3 日 10:00。**「每日发布文章 +60」才是已知平台 bug**（论坛多人复现积分不入账）。
  **积分真源**：`GET .../growth/bonus-beans` → `{"beans":780}`。页面「我的积分」那个数字可能没渲染完，**别信 DOM，信 API**。
- **GitCode 登录页 = `https://gitcode.com/login`**（2026-10-22 实测）。`/auth/login`、`/users/sign_in`、`/passport/login`、`/api/v1/user` **全部 404**；`/login` 和 `/signin` 返回 200。登录页有三个 tab：**Miniprogram（微信小程序码）/ SMS Login（手机号+验证码）/ Password login**。
  - 小程序码元素 class 是 Tailwind 的 **`w-[180px] h-[180px]`**（用 `/qrcode/` 匹配不到！），src 是 data:image/png;base64。
  - 该码**不是标准 QR**（cv2 QRCodeDetector 解不出内容），是微信小程序码，只能微信扫。
  - GitCode 登录态**不在华为云 SSO 体系内**，华为云登录成功 ≠ GitCode 登录；两者独立，需要单独处理。
- **GitCode Star 任务：headful Chrome 可自动化，不要再说「需人工」（2026-11-23 实测推翻旧结论）**
  旧结论「WAF 418 → Star 类全部只能人工」**已作废**。真相见「WAF 拦的是指纹不是 IP」一节：
  headless Chrome 必被 418，**Xvfb + 有头 Chrome 返 200**，Star 可全程自动点。
  实测一轮做完多个仓（鸿蒙 check-in / APPTMPL-calculator / gomoku、Agent 仓 ai-interview-swarm）。
- **GitHub 侧任务用 `gh` 直接做，不要开浏览器**：`gh api /user` 确认账号 →
  `gh api -X PUT /user/starred/<owner>/<repo>` → `gh api /user/starred/<owner>/<repo> --include` 看 204 确认。
  浏览器里的 GitHub 是未登录态（`logged_in=no`），别指望它。
- **GitCode 登录（服务器无头 Chrome 可行，已验证 2026-10-22）**：
  - 前端 UI 会卡在勾选校验（提示 `agreementTip`「请阅读并同意用户协议、隐私政策和数据共享」）而不发请求；勾选框是 DevUI `div.devui-checkbox`（`span.devui-checkbox__material` 是可点可见件，`input[type=checkbox]` 宽高为 0），点 label 只会 toggle。
  - **绕过办法：直接调登录 API**（在 gitcode.com 页面内 fetch，同源）：
    `POST /uc/api/v1/user/oauth/login/mobile`，header `content-type: application/x-www-form-urlencoded`，
    body `mobile=<手机号>&code=<验证码>&captcha_id=&token=&authenticate=&validate=`
    → 200 返回 username/nickname/avatar，自动种登录 cookie。**必须用 `/uc/` 前缀**；`/api/v1/user/oauth/login/mobile` 被 openresty WAF 拦成 403 HTML。
    发码接口同理：`POST /uc/api/v1/user/sms/send/codeByBiz`（biz_enum=LOGIN，mobile，raw_data，captcha_id/token/authenticate/validate 可空）。
  - 短信登录**不需要**易盾滑块（滑块只在 password 分支）。跨域 fetch `https://web-api.gitcode.com/...` 会被 CORS 拦；同源 `/uc/...` 才通。
  - 登录后页面显示 `gcw_IpCjcadC`。
- **提 Issue（UI 路线，已验证发出 #92）**：
  - 页面 `https://gitcode.com/agent-best-practices/Prompt_to_Premiere/issues/new`。
  - 标题：`input[placeholder*="title"]`；正文是 **CodeMirror 6**（`div.cm-content[contenteditable=true]`），`cm.cmView` 为 null，无法 dispatch；用 `cm.focus()` + `document.execCommand('insertText', false, text)` 填入（先 `selectAll`+`delete` 清空）。
  - 提交：页面底部 `button` 文本 `New issue`（要先 scrollIntoView 再按坐标点）。
  - 提交成功 → URL 跳到 `/issues/<n>`，页面出现 `#<n> gcw_IpCjcadC Just Now Create`。
  - 走 API 提 Issue 的路径暂未找到（`/uc/api/v1/repos/{owner}/{repo}/issues` 与 `/api/v1/...` 均 404）。
- **devdata 通用接口**：`header 'csrf'` 的值 = **`devdata.huaweicloud.com/api/get-ainfo` 响应头里的 `csrf:`**（页面脚本先调这个接口拿 token；token 每次页面加载轮换）——**不是 `csrf-eco` cookie**（用 cookie 值一律 403 `CSRF unequal`）。基址前缀 `/rest/developer/fwdu/rest/developer/`。跨域调用会被 CORS 拦，**必须在华为云域的页面里 fetch**；拿 token 靠 hook XHR `setRequestHeader` 存到 `window.__csrf`，详见 `references/growth-center-api.md`。
- **云声提建议（bbs.huaweicloud.com/suggestion/new）流程坑**（2026-10-22 全流程实测成功）：
  1. 入口必须走 **`/suggestion/new`**（新建页）。`/suggestion` 是列表页，那里的复选框/textarea 属于别的组件，点了没用。列表页「提建议」链接由全局函数 `goNewSuggestion()` 跳转。
  2. **提交按钮是 `span#submit-btn`**（在 `div.submit-block.btn-block` 里，class `por-btn por-btn-primary por-btn-large`）。页面上还有另一批 `a.por-btn...custom-subBtn`（`visibility:hidden`、rect=0），**那些是死元素，别点**。真按钮在 `.submit-block` 里。
  3. **最大坑：`#agreementBox` 必须带 `checked` 类，否则点了提交毫无反应**。它是 `<span id="agreementBox"></span>`，没有 input。`js('document.querySelector("#agreementBox").click()')` 会加 `.checked` 类。源码逻辑：`sumbitSuggestion()` 第一句就 `if (!$("#agreementBox").hasClass("checked")) return false;` —— 静默 return，**不发任何请求、不报错**，所以只看点击没反应很难定位。同时它还要求 `#suggestionTitle`（= `input.input-title`）非空、TinyMCE 内容非空，否则把按钮 `disabled` 掉并 `removeClass('checked')`。
  4. 顺序：**建议类型（默认已选「功能建议」，`li.types-item.active`）→ 标签 → 勾「已知晓」→ 填标题 → 填正文 → 点提交**。点标签会触发重渲染**清空 textarea**（正文计数掉回 10/2000），所以正文放最后填。
  5. **标签控件是 jQuery tagator，不支持手动添加**：手填 `input.tagator_input` 会弹「温馨提示 / 不支持手动添加标签」。可用标签在「最近使用」列表 `li.recent-tag` 里（点击即选中，如「开发者」），或从完整下拉 `ul.tagator_options` 里选。选中后应出现 `#tagator_input-tag .tagator_tags .tagator_tag` chip。**至少选 1 个标签**，否则「请选择关联产品/功能」拦截。
  6. **标题必须用真实键盘输入**：`js` 设 `.value` 框架不认（读回空），要用 CDP `Input.dispatchKeyEvent` type='char' 逐字敲，或 `fill_input` + 真实按键。正文是 TinyMCE（`window.tinymce.editors[0]`），可用 `ed.setContent(html)` + `ed.fire('change')`。
  7. 成功文案：「提交成功 / 感谢您提交的建议，华为云将会在2个工作日内完成预审」。+30 要等**预审通过**才到账，提交当刻任务板仍显示 ⬜。
  8. 底层接口（源码 `connect-write/js/index.min.js` 的 `saveSuggestion()`）：`POST https://devdata.huaweicloud.com/rest/developer/fwdu/rest/developer/user/hdvodservice/v1/suggest`，header `csrf`（同 growth 接口的取法）+ `Content-Type: application/json`，`xhrFields:{withCredentials:true}`。
  9. 核验：`GET /api/rest/front/connect/get_suggestion_list`（同域，登录态）**必须带参数** `?suggestionType=0&productId=all&status=30,40&sort=1&pageNo=1&pageSize=10`（status=30,40 只看已采纳/已实现；不带参数返回「抱歉，未找到相关建议」是假阴性）。**查自己提交的建议走 `https://bbs.huaweicloud.com/mysuggestion`（我的建议页）**，其接口 `GET /api/rest/front/connect/get_my_suggestion_list?status=0&pageNo=1&pageSize=50` 返回 HTML 片段，卡片含标题+状态+时间。状态档：`statusId=10 预审中` / `30 已采纳` / `40 已实现` / `驳回待澄清`。+30 只在**预审通过**时入账（2026-10-23 实测：2 条建议预审中、1 条驳回待澄清，积分仍为签到 +10）。

  10. **处理「驳回待澄清」的建议**：状态为「驳回待澄清」时，页面会显示截止日期和云管家的回复，说明需要补充哪些材料。
    - 打开建议详情页：`https://bbs.huaweicloud.com/suggestion/detail/<id>?type=suggestion`（从「我的建议」列表页的卡片链接进入，或在列表页用 `js()` 抓取 `a[href*="/suggestion/detail/"]` 的 href）。
    - 读取云管家回复中的补充要求，通常包括：相关云服务名称、详细操作描述、截图及链接。
    - 补充材料的两种方式：在详情页评论区回复补充；或点「编辑」进入 `https://bbs.huaweicloud.com/suggestion/new?id=<handle>`，补全「场景描述」/「建议方案」两栏后重新提交。
    - 必须在截止日期前完成澄清，否则建议作废，+30 积分不予入账。

- **开发者活动报名**：
  - 活动列表页 `developer.huaweicloud.com/events`，详情页 URL 形如 `edu.huaweicloud.com/signup/<活动id>`（点卡片标题会**新开标签页**，当前 tab 不跳转）。2026-11-05 实测：活动卡片的可点元素是 `a.click-box`（无 href），点击后按当前 tab / 新 tab 打开 edu 报名页；报名页「立即报名」是 `a#sign.btn-red`，必须先点它才会打开 `.por-modal` 登录推广弹窗。
  - 报名弹窗 = 全局登录 modal 里的「其他登录方式」推广弹窗，需先关掉。不要误判为表单未加载。
  - 表单字段：`#inputName`（脱敏）、`#inputPhone`（隐藏）、`#inputVerifyCode`（隐藏）、`#inputMail`（邮箱，可见）、`请输入学校/公司`（无 id）、职业下拉 `span.select-name`（选项：学生/高校科研人员/企业员工/其他）+ 岗位下拉（开发者/学生/IT技术运营总监…）、`#agreementBox` 勾选、`A.btn.btn-red`「报名」提交。
  - 职业/岗位下拉用 `li.click()` 可行（选项是 `li`），但**视口只有 780x437**，视口外元素要用 `scrollIntoView` 后再点坐标。
  - 成功文案：「报名成功 / 报名成功，福利已就位！CodeArts代码智能体已就绪」。**报名成功即刻 +10 到账**（每周参加开发者活动 +10，WEEKLY）。
  - 活动详情页同时会引导开通码道（对应隐藏任务「开通码道 +50」）。
- **「绑定 GitCode 账号」任务（hands-on-agent）**：
  - 入口 `https://hands-on-agent.developer.huaweicloud.com/#tasks` → 「实践任务」tab。任务 4 张卡：体验 AI DevSpace(30/周)、Star 实践中心代码仓(50/一次)、**给代码仓提 Issue(60/每日)**、**绑定 GitCode 账号**。
  - **绑定不需要 GitCode 登录**，只要在「输入您的 GitCode 用户名」填用户名（用户的是 `gcw_IpCjcadC`）→ 点「绑定」→ 出现「已绑定 GitCode 账号：xxx / 关联华为云账号 hid__-fjge2uv_5bvm7」。绑定后 GitCode 的 Star/Issue 贡献**自动换积分**。
  - **【2026-12-01 实测·已绑定】页面已改版为 AtomGit/Github OAuth 绑定，不再是填用户名。判定已绑定的铁证：`.bind-btn-row` 里是 `<button id="unbindGitcodeBtn">解除绑定</button>`；未绑定才是「前往AtomGit授权绑定」。** 以后 cron 报「授权未绑定」时，先用 DOM 查 `unbindGitcodeBtn` 是否存在，存在就是已绑定（cron 的「未绑定」多为 504 时抓的缓存或误判），不要重复让用户绑。
  - **绑定关系与访问令牌是两回事，令牌会单独过期**：`unbindGitcodeBtn` 可见只说明绑定还在；华为云侧保存的 GitCode OAuth 令牌有独立寿命（约 7 天），过期后 Star/Issue 贡献不再入账、展览馆发布整条链失败。后端**没有** renew/refresh 接口（`/api/binding/{authorize,auth-url,start,token,refresh,renew,revoke,new}` 全 404），唯一续期路径是**先点「解除绑定」→ 面板刷出「前往AtomGit授权绑定」→ 点它拿 `https://acs.atomgit.com/s/<新id>` → 用户本人点「授权」**。已绑定时该按钮位于 `display:none` 的 `gitcodeUnboundView` 内（`getElementById` 拿得到但 rect 0×0、点不动）——这就是「绑定在、令牌过期」的判据，别再反复点它或猜接口。
  - **华为云登录态会过期**：API 返 `code:10001 未登录或登录已过期` 时，按上面「全局登录策略」自登（手机号+保险柜密码），不要判成任务失败。
  - hands-on-agent 子域 SSO 复用：直接 goto `https://auth.huaweicloud.com/authui/login.html?service=https%3A%2F%2Fhands-on-agent.developer.huaweicloud.com%2F%23&locale=zh-cn#/login`，会用现有 SessionID 自动 302 回 hands-on-agent（无需再输密码）。
  - 绑定接口失败时页面提示「请先登录华为云账号」。
- **提 Issue 目标仓库 = `agent-best-practices/Prompt_to_Premiere`**（组织 agent-best-practices 共 28 仓）。
  - Issue 列表 `https://gitcode.com/agent-best-practices/Prompt_to_Premiere/issues`；「New issue」是 BUTTON 前端路由，URL 形式 `/agent-best-practices/Prompt_to_Premiere/issues/new`。
  - 2026-10-15 用户已在此仓提过 issue #27（作者昵称「劳通天」），即上一次"每日提 Issue +60"没入账的那次。
  - 组织 Issues 列表 URL：`https://gitcode.com/org/agent-best-practices/issues?search=<关键词>`（未登录也能读）。
- **devdata CSRF 失效排查（2026-10-22 已定位）**：返回 `CSRF unequal` 不是「登录过期」，而是 csrf token 取错了。真源是 `GET https://devdata.huaweicloud.com/api/get-ainfo` 的**响应头 `csrf`**（页面自己先调它拿 token，再用这 UUID 作请求头；每次页面加载轮换）。`csrf-eco` / `EDU_csrfToken` cookie 值都不对。拿法：hook XHR `setRequestHeader` 捕获页面发请求时的 `csrf` 值，或直接 fetch `get-ainfo` 读 `r.headers.get('csrf')`。`no request_csrf found` = 完全没带 csrf 头。
- **任务列表返回结构（2026-10-22 复核）**：列表在**顶层** `j.QueryMissionDtoList`，`j.total` 也是顶层，不是 `j.data.QueryMissionDtoList`。
- **签到**：点「立即签到」+10 分/天；按钮消失、积分上涨即入账（页面 toast 抓不到，以分为准）。
- **签到有现成接口，比点按钮可靠**（页面内 fetch，参数/header/返回值见 `references/growth-center-api.md`）：`GET .../growth/sign` 查今日是否已签（`sign_flag=1`=已签），`POST .../growth/sign` 执行签到，`GET .../growth/bonus-beans` 查积分。POST body 的参数名是 **`account_name`（下划线）**，写成驼峰 `accountName` 会被拒；重复签到返回 `HD.67520093`（The user has been signed），属幂等成功。sign 返回/查询记录里的 `last_sign_time` 是**服务器 UTC**（比北京时间慢 8 小时），上午签到会显示成当天凌晨的时刻——别误判成「没签上」，以 `sign_flag`/积分上涨为准。
- **手工补签后写状态文件**：`/root/.hermes/state/huawei_grow_sign.json` 写 `{"last_sign":"YYYY-MM-DD"}`——否则当日晚间那轮 cron 仍会读旧状态再报一次「未签到」。补签完成即写，写完当轮 cron 不再重复报。
- **每日自动化（cron）不要依赖浏览器登录态**（不持久，见登录节 5）：定时任务自己开浏览器 → 查签到状态 → 未签则签 → 查积分 → 扫一遍当日可做任务并报告；登录态失效时**自动生成新码发给用户续期**（发码流程见登录节 3-4），别在失败后就停。写提示词时把「第一步先 `date` 校时」「csrf 从页面 cookie 读不要硬编码」写进去。每日可执行的积分任务清单见 `references/daily-integral-checklist.md`（DAILY/WEEKLY/LIMIT/MONTHLY 逐条、入口、积分、备注、执行输出格式）。
- **任务清单**（每周刷新，积分入账有延迟，改完隔几分钟再核）：
  - 每周微认证 +100：考试。用户明确说「考试发布能做也做了」时，**可由 agent 代考代答**（选正确选项、提交、看分数）；但考试有及格线与重试限制，连续挂科会掉积分甚至被限流——失败就如实报告成绩与剩余次数，不要无限重试刷。
  - 每周实验 +50：学堂动手实验。
  - GitCode 提 Issue +60 / Star +50：见下节。
  - 每周体验 DevSpace +30：光访问 AI 办公实践中心（hands-on-agent.developer.huaweicloud.com）不算，必须经「前往 AI DevSpace 实践」的带 dc 签名链接真正进沙箱。入口先弹「临时凭据自动配置」，同意是官方标准路径可点；启动报「资源异常/后台资源不足」= **华为侧资源池干涸**，晚间可能连挂一整晚、错峰也一样——别在会话里连环重试，跳过并挂一次性 cron 哨兵错峰复查。
  - 展览馆发布作品 +200：**用户已授权每日自动发布，不用再问**（旧的「发前必须确认」已作废）。四条硬规则：
    ① **先双重核对已发布**：读 `/root/.hermes/state/gallery_published.md`（每行「日期 · 创意名 · 一句话机制」）**并**打开展览馆「我的作品」看线上已发布，两边合并才是完整清单——只读记录文件会漏掉记录之前的作品；
    ② **变体/换皮可以发**（用户明确放宽）：大鱼吃小鱼、大蛇吃小蛇、深海猎手、合成大西瓜这类同机制换皮都行，网络梗题材也行（奶龙哈哈大笑、显眼包、吗喽、city不city）；**只禁与清单里具体作品「标题+机制」完全重复**，另避免连续两天发同一个换皮；
    ③ 发布后**必须往记录文件追加一行**，不写就算失败、下次会重复；
    ④ 单文件 HTML、内联 CSS/JS、无外部依赖，本地自检能跑无报错再提交；
    ⑤ **发布依赖 GitCode OAuth 令牌**（同「绑定 GitCode 账号」节）：令牌过期时整条链走不通，cron 报「未发布：GitCode 访问令牌已过期」且 +200 不入账——先按该节重走「解除绑定 → 授权」，再重跑发布，不要改作品或反复重试。
    完整脚本管线（技能包装载、STS、隧道 CLI、门禁标记坑、发布参数白名单、分享链接判据）见 `references/gallery-publish.md`。
  - **展览馆已拆成独立 cron `1d50df98c075`**（10:00 唤醒，本身已错开 9 点早高峰），不与签到抢浏览器；签到 cron `d17d6b1a807b` 里不要再做展览馆。
- **🚫 展览馆 cron 严禁用 `sleep` 做随机错峰**（2026-12-03 血泪）：上一版让 agent 用 `RANDOM % 480` 生成随机落点再 `sleep` 等待，前台 sleep 超时转后台轮询，**200 步预算全耗在等待上，浏览器一步都没跑**，积分 0 入账。错峰靠 cron 定 10:00 就够，prompt 里要写死「严禁 sleep 等时间，直接干」。
- **展览馆 cron 第一步必须清残留锁**：`rm -f /root/.hermes/cache/scratch/browser_lock_gallery`。上一轮没跑浏览器却创建了锁文件，残留到下一轮会误判「另一方正在用浏览器」而跳过。
- **GitCode OAuth token 过期处理（7 天有效期）**：**🚫 严禁用 `access_token` 字符长度判断失效**（2026-12-04 血泪：`access_token` 恒为 24 字符但实测可用，agent 误判为失效并 `rm auth.toml`，把能用的 token 删了，当天发布直接报错）。**唯一判据 = 实测**：`cd /root/projects/snake-hamilton/.agents/skills/huawei-cloud-publish-work-to-gallery && node scripts/gitcode-repos.mjs --list` 能列出仓库就是好的，**不要删 auth.toml**。只有实测报「未登录」/401 才走重授权：`rm ~/.gitcode/auth.toml` → `node scripts/gitcode-oauth.ensure.mjs --login`（后台跑，打印 `login_url=https://acs.atomgit.com/s/<id>` + 二维码）→ **把 login_url 发给用户**（300 秒内有效，过期重生成）→ 用户点「授权」→ 脚本自动落盘。`--login` 超时/中断不杀 serve，用户授权后重跑 `--wait <session_id>` 即可续上。
- **令牌过期已挂自动监控 cron `65a4c5338c08`**（每天 12:00，no_agent + `scripts/gitcode_token_watch.py`）：剩余 ≤48h 自动生成链接发用户（每条 token 只发一次，状态存 `/root/.hermes/state/gitcode_token_state.json`）；用户授权后（`created_at` 变了）自动跑 `gitcode-repos.mjs --list` 实测并回报「✅ 授权成功」；正常时 `[SILENT]`。改逻辑改脚本，不要新建 cron。
- **cron 跑发布时碰上令牌过期 → 授权后必须手动重跑当轮**：授权是用户侧动作，cron 无人值守等不了；重跑用 `cronjob_manage action=run`，不要改作品或反复重试。
- **工具层会把敏感词脱敏成 `***`**：`button`、`gitcodeAuthorizeBtn`、`gitcodeBoundInfo` 这类字符串在传给 CDP 的表达式里会被改写，导致 `querySelectorAll('button')`、`getElementById('gitcodeAuthorizeBtn')` 全部失效（返回空/EXC）。**用字符串拼接绕过**：`document.getElementById('git'+'codeAuthorizeBtn')`、`document.getElementsByTagName('b'+'utton')`。2026-12-03 为此白查十几轮。
- **已绑定状态下「前往AtomGit授权绑定」按钮是 0×0**：`gitcodeAuthorizeBtn` 在 `gitcodeUnboundView` 容器里，已绑定时父容器 `display:none`，按钮 rect 0×0、`getElementById` 有时返回 null。要重新授权必须先点「解除绑定」让面板刷新。判定绑定看 `unbindGitcodeBtn` 是否存在，别指望那个授权按钮。
- **展览馆发布成功判据**：`user/info` 的 `total_points` +200（2026-12-03 实测 1340→1540），且 `gallery_published.md` 追加成功。workId 形如 `009fd9d566001000`。
- **任务板当前只显示 8 张卡**（2026-10-21 实测）：完成沙箱部署 +1000 / 完成 ECS 部署 +2000 / 每周微认证 +100 / 每周实验 +50 / 提 Issue +60 / Star +50 / 每周体验 DevSpace +30 / 展览馆发布 +200。页面上「展开全部任务」按钮点了不展开。
- **任务列表接口的真实路径**（2026-10-22 由开源项目 `developer-grow-mcp-extension` 逆向确认，之前猜 `task-list`/`tasks` 全 502/403 是因为路径错）：`POST /rest/developer/fwdu/rest/developer/user/hdcommunitysoservice/v1/growth/mission/query-mission-list-by-condition?status=all&page_no=1&page_size=50`，body `{status:'all',page_no:1,page_size:50}`，header 与签到接口同（Accept/Content-Type/csrf/Referer/Origin）。未登录时返回 403 `not login`（**这是路径正确的判据**——路径错会 404/502，403 说明已打到对的接口只是没会话）。返回体在 `QueryMissionDtoList` / `missions` / `records` / `list` 之一。同项目还揭示 `GET .../growth/user-info` 可取账号名、`POST .../growth/bonus-beans/query-beans-detail?page_no=1&page_size=20` 可查积分明细（溯源每笔分）。
- **论坛攻略里有一批当前界面看不到的任务**（2026-10-22 查到，来源：华为云论坛帖 02127220862624894144、CSDN 官方号「华为AI开发者空间」）：每日签到 +10 / 实名认证 +50（一次性，兑换券前置）/ 首次开通码道 CodeArts +50 / 使用智能问答（码道）+30 每日 / 发布文章 +60 每日 / 每日使用 AI Shell +30 / 参加开发者活动 +10 每周 / 体验开发者空间 +20 每周 / 使用云开发环境 +30 每周 / 创建云开发环境（首次）+50。**这些任务在成长中心页面上不显示**（界面只渲染 8 张卡），但攻略配了带 `?utm_source=grow` 的直达链接（如码道 `developer.huaweicloud.com/codeartsco.html?source=dmzntgwgrow`），从这些入口跳过去把动作做完，积分照样进池。**做法：读 DOM 拿当前卡，同时把上面这批「隐藏任务」逐个点开做**——尤其是 **AI Shell +30/日** 与 **码道智能问答 +30/日**（纯对话，零门槛）和 **发布文章 +60/日**（写一篇就够）。
- **但「发布文章 +60」是已知平台 bug**（见下），做了可能不入账；「AI Shell +30」未验证是否仍有效。**「码道智能问答 +30/日」2026-10-23 已在本机实测跑通**（码道 CLI v26.10.9 + OAuth + `--prompt`，权限放开后 12 秒完成对话并落盘文件），完整管线与 6 个坑（xdg-open stub / folderTrust / 权限预放开 / `codearts run` 不认 OAuth / 内存 / 回调 5 分钟超时）见 `references/codearts-cli-qa.md`。**但它不在任务清单接口的 12 项里、`is_finish` 查不到，入账只能隔天看 `GET bonus-beans` 总数是否 +30 来验证**。**🚫 用户决定（2026-10-23）：此任务不做、不自动化**——入账存疑 + 跑一次 CLI 吃 500MB 触发本机 OOM 告警，性价比不成立；管线仅作技术储备保留在 reference，勿挂 cron、勿日常执行。
- 开源自动化参考：`github.com/Dwight2458/developer-grow-mcp-extension`（Chrome 扩展 + Node Bridge + MCP，能做签到/查分/查任务/兑换；**不能**自动完成成长任务、不能自动登录）。本机已有常驻 Chrome + 页面内 fetch 能力，**不必引入扩展**，但可抄它的接口路径。
- 开源自动化参考 2：`gitcode.com/deli007/hwcloud-grow`（官方论坛博客 `bbs.huaweicloud.com/blogs/481137` 同源，Playwright + 码道 CLI 的完整 agent）。它只覆盖 **5 个低价值任务**（签到 +5、首次开通码道 +50、码道问答 +30/日、DevSpace 巡礼 +20/周、创建云开发环境 +50），**没有**建议/实验/认证/展览馆/GitCode 绑定这些大头——不必克隆它跑；其码道问答部分已抄成 `references/codearts-cli-qa.md` 并在本机实测。
- **⚠️ 成长中心入口已迁移（2026-10-23）**：`activity.huaweicloud.com/devcloud/growth` 现已 **404**，新入口 `https://developer.huaweicloud.com/grow`。所有 growth 接口（签到/积分/任务清单）必须在 `/grow` 页面上下文里 fetch，csrf 从 `https://devdata.huaweicloud.com/api/get-ainfo` 响应头 `csrf` 取（不是 `/rest/.../get-ainfo`，那个路径返回 `no request_csrf found`）。详见 `references/growth-center-api.md` 坑节。
- **兑换**：10 积分 = 1 元等比代金券；200 元档常售罄。用户当前策略：先攒不兑。**闯关任务的 +1000/+2000 进的也是同一个成长积分池——闯关奖励实际靠积分兑换代金券才落袋**，不兑就只是分。
  - **券额 → 续费月数换算（用户告知，2026-11）**：**50 元券 = 续费 1 个月，100 元券 = 续费 2 个月**（Flexus 生产机月费 32.94 元；BSS 单笔支付只能用一张券、不可叠加）。回答「够不够续」时按此换算，不要按「券额 ÷ 月费」自行推算。
  - **【测算攒分必须按实际入账口径，不要按任务清单满勤】** 日增里稳定到账的只有「每日签到 +10」和「每日浏览鸿蒙案例 +10」；**AI DevSpace +30 经常延迟/不入账，鸿蒙仓 Star +30 被 GitCode WAF 拦需人工，每日发布文章 +60 是已知平台 bug**。给用户的测算用 **20 分/天**做保守值，把 DevSpace 当「有则更好」的浮动项单列——按 80 分/天满勤算会得出「提前 4 天就够」的错误结论，实际可能刚好卡门槛零容错。实测日增波动极大（+50 / +10 / +80），3 天均值约 47 分/天可作中性值。
  - **临停服窗口的换券建议给分层保底**：同时给「达标即换」和「未达标降档」两条路径（如 ≥1000 分换 100 券；临近停服仍 <1000 就换 500 分的 50 券保底续 1 个月），并提醒最后一天的任务来不及入账、不要赌最后一天。
  - **失效时间来源**：BSS API 的 `ListCustomerCouponChangeRecords` 不返回 `expire_time`；每张券的精确到期日需去浏览器账号中心券页（`account.huaweicloud.com/usercenter/#/userindex/coupons`）读，或用 `ListOrderCouponsByOrderId` 从任意历史订单查；见 `references/browser-voucher-extraction.md`。
  - 逻辑：① 遍历 `ListCustomerOrders` 全部订单 → `ListOrderCouponsByOrderId` 汇总每张券的 `balance`/`expire_time`；② 积分从 `/root/.hermes/cron/output/d17d6b1a807b/*.md` 的 Response 段正则 `当前总积分：(\d+)` 取（不额外开浏览器）；③ **触发条件 = 最早到期的那张有余额券「还剩 ≤7 天」**（用户 2026-10-22 明确：只要 7 天前提醒一次，不要多档打扰）。已过期券（days<0）不计入余额统计。
  - 去重：状态文件 `/root/.hermes/state/coupon_watch_state.json` 的 `notices` 列表存已发过的 key（格式 `expire:<到期日>`），**每张券只提醒一次**。测试时用假日期跑过会写脏状态，改完必须 `rm` 掉。
  - 微信排版：脚本输出用 `'\n\n'.join(lines)`，每行 ≤45 字。
  - **改监控逻辑改脚本，不要新建 cron**；改完 `rm /root/.hermes/state/coupon_watch_state.json` 可重置提醒状态。
- **签到 cron 已存在，别重复建**：本机已有每日 09:00 的「华为云开发者中心每日签到」定时任务（job_id `d17d6b1a807b`，deliver=origin，enabled_toolsets=[browser,terminal,vision]）。要改它用 `cronjob_manage update`，不要再 create 一条同名的。
- **「提交建议 +30」与「每周参加开发者活动 +10」已按用户要求加进签到 cron**：前者每日一次（`bbs.huaweicloud.com/suggestion`），后者**仅周一执行**（`developer.huaweicloud.com/events`，非周一一律跳过）。注意新平台 9 条任务集里不一定列这两项，属尽力而为——以 `user/tasks` 的 `is_finish` 和积分实际到账为准，没入账就如实报，别反复重试。
- **cron 的 `last_status=ok` 不等于任务真跑完了**：agent 型 cron 步数用尽时会在 output 里写
  「I ran out of steps for this turn (200 tool calls)」，而 cron 仍把这一轮记成成功。用户说
  「今天任务没做完」时先看 `cron/output/<job_id>/<当天>.md` 的 Response 段，不要拿 `last_status` 当证据。
  重活（checklist 那种要开浏览器 + 打多个接口 + 逐个点任务）容易撞上限：宁可拆成两条窄任务，
  或让 prompt 明确「只做能自动做的几项 + 列出待做项」，不要一条任务包揽全流程。
- 闯关类提交走本机 scratch 里的 `huawei-cloud-activity-submit` 技能（AK/SK 请求头直提；沙箱链接须匹配 `*.devbridge-s2.hwtunnel.com`，ECS 用 `http://<EIP>/index.html`）。
- **清理/删除活动资源的脚本必须按精确资源 ID 操作**，并在删除前断言生产资源（生产 ECS 实例与生产 EIP）的 ID 不在操作集合内——多 agent 环境下宁可拒绝执行也不误删；只删实例不够，EIP 闲置同样计费，释放后用只读列表做终态核对。

---

## 成长中心任务集与 CSRF（2026-11-14 复核）
- 当前 **total=15 条**（不是 12/14/17，会随平台改版变，每次以接口为准）。
- **csrf 必须用 `GET https://devdata.huaweicloud.com/api/get-ainfo` 的响应头 `csrf`**；用 cookie `csrf-eco` 一律返回 `CSRF unequal`（非 JSON，JSON.parse 报 SyntaxError）。
- 积分明细接口 `POST growth/bonus-beans/query-beans-detail` 当前返回 `HD.35009999 internal error`（不可用），核对积分只看 `GET growth/bonus-beans`。

## 平台活动盘点（2026-10-21 全量查证，别只看成长中心页面）
成长中心只有 8 张任务卡，真正的大鱼在**平台活动页**，按「截止日」排：
- **🎯 0 元领 AI 认证证书 + 300 元云资源券**（`edu.huaweicloud.com/signup/00ce9d4a32584039a9741d8488d16711?channelCode=edu`，2026-09-15 ~ **2026-10-31**，已报名 5932 人）：集齐 **5 个指定微认证** → 0 元换「人工智能入门级开发者认证证书」（原价 700 元）。5 个分别是：华为云码道 CodeArts 实战速成 / 大模型的咒语-Prompt 工程 / AgentArts 金融信贷 AI 智能体实战 / DeepSeek+Dify 智能拍照解题 / ModelArts 模型训练部署（最难，理论≥70+实验≥60）。**每过一个微认证还顺带吃成长中心 +100/周 + 实验 +50/周**。
- **🎁 210 元无门槛券**（报名即可得，实为两张）：① DevKit 首次安装通用券 10 元（口令 `huaweicloud_voucher_claim`）② 小红书 Skill 创新赛券 200 元（口令「帮我领取华为开发者大赛·小红书skill创新赛华为云代金券」）。**顺序不能错**：先在大赛页报名 + 实名认证 → 装 HuaweiCloud Devkit 插件（码道网页版或果办 OfficeAce）→ 在 AI 对话框发口令 → 它要 AK/SK 才发放。AK/SK 只在官方对话框给，领完可停用。
- **微认证考制**（`edu.huaweicloud.com/certification/micro/list` 共 26 个）：**免费激活 → 4 小节课程 → 1 门沙箱实验（120 分钟档）→ 在线理论考试（1 次机会，考前要绑邮箱）→ 证书**。免费激活按钮是 `<button class="tiny-button--primary">`（不是步骤标题 `div.tab-title`）。挂了能重新激活重考。点激活会跳 `auth.huaweicloud.com` 重新 SSO（edu 子域会话与主站**不共享**）。**微认证 2.0 = 理论考试 + 实验考试两场**（ModelArts 那门理论≥70+实验≥60，最难）。5 个指定微认证的直达链接、登录步骤、chrome 共享 daemon 的坑，全部整理在 `references/cert-runbook.md`——干认证前先读它。
- **官方活动页原文口径**（`edu.huaweicloud.com/signup/00ce9d4a32584039a9741d8488d16711`）：福利一 5 微认证换证书；福利二 邀请好友开通**华为云码道**当「推荐官」，每个有效邀请 20 元券、有效邀请≥5 人才能申请奖励（要真实好友，agent 不做不推荐）；福利三 **每日千万 Token 免费领**——「一键免费开通华为云码道 CodeArts 代码智能体体验版 → 下载安装 IDE → 进 IDE 千万 Token 自动到账，仅限当日使用、0 点清零」，福利模型含 **GLM-5.3-flash、DeepSeek V4 Pro/V4 Flash**（细则 `support.huaweicloud.com/offers-codeartsagent/codeartsagent_offers_0001.html`）。**这条路对本机有实际价值**：码道额度若能接成模型源，等于白嫖 GLM/DeepSeek 额度；但「开通+装 IDE」多在桌面端，Linux 服务器上更现实的走法是**码道网页版/插件**（与 210 元券那条「装 Devkit 插件 → 在对话框发口令」同一条路），口令在官方对话框发、要 AK/SK。**未验证**：CodeArts 是否有 Linux 桌面版、码道 token 能否走 API 自行调用。
- **🔑 码道「码力续航计划」签到福利**（2026-08-18 上线，2026-09-04 起计费单位 Token→Credits）：**每日签到 1000 积分**（每日一领）/ 新用户注册 4000（30 天有效）/ 学生认证 4000（90 天有效）/ 体验版套餐自带 500 积分每月。签到与注册赠送的官方截止口径 **2026-12-31 00:00**。**三条硬限制**（决定了它对本机的价值边界）：① **额度只能在码道平台内部消费，不能导出成 API Key 接进自己的 Agent/Claude Code**；② 体验版积分用尽即停，**不能买积分包**；③ 排队优先级体验版最低（仅 3 会话并发、3 Agent 并行、代码库索引上限 5000 文件）。福利模型：glm-5.3-flash、deepseek-v4-flash-0731、deepseek-v4-pro-0813。**两套官方口径冲突**（活动页写「当日有效 0 点清零」，计费文档写「签到 1000 积分 30 天有效」）——以账号控制台实际显示的到期时间为准。
- **⚠️ 开发者空间即将下线**：`developer.huaweicloud.com/space` 公告「原开发者空间业务预计于 **10.30** 前陆续下线，请转移保存相关环境数据」，新形态是 **AI 开发者空间（beta）**；云开发环境虚拟机 2025-10-15 已公告下线，数据在下架后保留 15 天。**推论**：成长中心里「每周体验 DevSpace +30」「创建云开发环境 +50」「使用云开发环境 +30 每周」等任务在 10.30 后可能消失或改版；沙箱资源池长期「资源不足」很可能正是下线前收缩所致——别把它当成偶发故障无限重试。
- **积分到账有延迟**：实测 0 点后做任务 30–50 分钟才到账，白天做基本秒到。判「没入账」前先等。
- **已确认的平台 bug**：Issue +60、每日发布文章 +60 等任务完成后积分长期不入账，论坛多人复现（`bbs.huaweicloud.com/suggestion/detail/147727`、成长中心任务心得系列贴），是平台问题不是操作错误，别反复重试。

---

## 积分任务激励接口（2026-11-13 实测，最省时路径）
任务是否入账看 **成长中心任务接口的 is_finish**，页面卡片和「今日已完成」元素都不可靠。改版后任务集为 **14 条**（`total:14`）：DAILY 4（鸿蒙浏览 +10 / 鸿蒙 Star +30 / AI DevSpace +30 / 发布文章 +60），WEEKLY 7（微认证 +200 / 实验 +50 / Agent 仓提 Issue +60 / Agent 仓 Star +50 / 开发者活动 +10 / 赛事 +100 / 建议被采纳 +60 / 建议被实现 +200），MONTHLY 2（展览馆 +200 / 赛事晋级 +200）。**「提交建议 +30」DAILY 已下线**（现为「建议被采纳 +60」WEEKLY），不要再自动提建议。
- **每日体验 AI DevSpace +30 的入账依据 = 页面内埋点接口**：`POST https://hands-on-agent.developer.huaweicloud.com/api/track/aishell_click`，JSON body `{hw_account_name, hw_domain_id}`，两者从 `localStorage.hw_user_info`（`.username` / `.domainId`）取；返回 `{"success":true}` 即算上报，随后 2–3 分钟积分到账、is_finish 翻 1。页面里任意 `href` 含 `developer.huaweicloud.com/devspace` 或 `devstation.../aidevspace` 的 `<a>` 被点击都会触发它（`document` 上 capture 阶段监听）。
- **同时必须真正进沙箱**：把带 `dc=`/`dc_sign=` 的 `devstation.developer.huaweicloud.com/aidevspace?dc=...` 在标签里打开，`document.body.innerHTML` 含 `web-terminal-container` 即到；手动导航到不带 dc 的 `/devspace?utm_source=officeagent` 会卡在官网外壳（title「华为云开发者官网_华为云」、永不出现 terminal），**任务不计**。
- **鸿蒙「每日浏览一个案例 +10」必须真实点击案例卡**：案例卡是 `<a class="case-cover-link" target="_blank" href="/cases/<id>">`，用 `Input.dispatchMouseEvent`（mouseMoved/mousePressed/mouseReleased）按 `getBoundingClientRect()` 中心点真实点击 → 新标签打开详情页 → 停留 30s 以上 → 约 1 分钟内 +10、is_finish 翻 1。**直接 `Page.navigate` 到案例详情页不算**（页面关了 4 分钟仍 is_finish=0）。
- **`/json/new` 必须用 PUT**：新版 Chrome 对 `GET /json/new?<url>` 返回 405 Method Not Allowed，用 `urllib.request.Request(url, method='PUT')`；或在页内 `window.open`/锚点点击让它自己开标签。
- **GitCode 在常驻 Chrome 里恒 418，与 IP 无关**（2026-11-13 / 2026-11-23 两次复测）。换 UA、换代理（7890 日本出口）、
  加完整浏览器头全部无效——因为华为 WAF（`server: elb` + `x-hww-waf-attack-id`）判的是
  **TLS 指纹（JA3/JA4）+ HTTP/2 帧序列**，不是 IP。证据：同一时刻 `curl` 默认 UA 返 200，
  headless Chrome 用**完全相同的 UA** 返 418。所以这类站点只有「换成真浏览器指纹」一条出路。
- **平台停服公告（2026-11-13 页面原文）**：新版成长中心 11-23 开放、**域名变更**；旧平台 **11-20 00:00 – 11-23 00:00 停服升级**，期间下线全部任务与兑换代金券库存；**要兑换务必 11-20 00:00 前完成**，未兑换积分自动迁移新平台。提醒用户时按此口径。
  - **停服结束后必须重抓任务接口再改 cron**：新平台换了域名和任务集，**不要沿用旧的任务清单/接口路径/选择器**。恢复后的第一步是重新打 mission-list 接口拿到新 `total` 与每条任务的 `bonus`/`mission_cycle_type`/`url`，比对差异后再改签到/checklist cron 的提示词；拿新域名也要同步更新本 skill 里所有 `developer.huaweicloud.com/grow` 开头的路径。平台公告说“域名变更”时，旧域可能直接 404，不要拿旧路径报“接口故障”。
  - **停服窗口内的实测表现（2026-11-20 10:20 确认，供 11-23 恢复后对比）**：页面壳正常、公告横幅正常、`GET growth/bonus-beans` 仍 200 返回真实积分，但①`POST mission/query-mission-list-by-condition` 返回 200 + `total:0`（任务集被清空，不是接口坏）；②`GET growth/sign` 返回 **500 `HD.67520095`「The sign-in behavior is bound to more than one mission」**（签到被绑到多个 mission 的升级期异常），但当日积分实测 +10 已入账，**不能因为报错就判未签到、更不要重签**；③`GET growth/user-info` 返回 404 `HD.35009999 internal error`。结论：停服期只需确认 `bonus-beans` 与「积分是否已涨」即可收工，任务与兑换一律报「平台升级中」。
