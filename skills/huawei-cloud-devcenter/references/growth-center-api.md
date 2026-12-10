## 调用前两条硬前提（不照做会拿到 200 + HTML，极难发现）

1. **必须在 `/grow` 标签里 fetch**。接口是相对路径 `/rest/developer/...`，
   在别的域页面（如 `hands-on-agent...`、`harmonybp...`）里 fetch 会落到那个域上，
   返回 **200 + `text/html`**（SPA 的 index.html），不是 404——看着像接口坏了，
   实际是落错域。选标签要**优先挑 URL 含 `/grow` 的那个**。
2. **growth 接口的绝对基址是 `https://devdata.huaweicloud.com/rest/developer/fwdu/rest/developer/user/hdcommunitysoservice/v1/growth/`**。

**不确定页面真调了哪些接口时，用 `performance.getEntriesByType('res***rce')` 反查**：
它列出页面自己发过的全部请求 URL，比读前端 JS 或猜路径可靠。实测靠它才发现
真实请求是绝对 URL、且主机是 `devdata.huaweicloud.com`。

## 任务列表接口（任务集会改版，每次以接口为准）

**别背总数**。这个数在改版中变过多次（12 → 14 → 15 → 17），任务名也跟着换
（鸿蒙案例、AI DevSpace、Agent 仓提 Issue、展览馆、赛事……）。每次先做任务前先跑一次
接口拿到当前 `total` 与逐条 `bonus`/`mission_cycle_type`，再决定做哪些。

实测（近期）包含：每日浏览鸿蒙案例 +10（DAILY）、每日 Star 鸿蒙仓 +30（DAILY）、
每周实践鸿蒙案例 +100、每周微认证 +200、每周实验 +50、每周 Agent 仓提 Issue +60 /
Star +50、每周开发者活动 +10、每周赛事 +100、赛事晋级 +200（MONTHLY）、
展览馆发布作品 +200（MONTHLY）、建议被采纳 +60 / 被实现 +200、每日发文章 +60。

**旧条目里写死的任务名/分值不要照抄**，同上：跑接口。
`POST .../growth/mission/query-mission-list-by-condition?status=all&page_no=1&page_size=50`，body `{status:'all',page_no:1,page_size:50}` → **顶层** `j.QueryMissionDtoList`（不是 `j.data.`）+ 顶层 `j.total`。
每条字段：`title` / `bonus`（分值）/ `is_finish`（1=已完成）/ `is_send_bonus` / `start_time` / `end_time` / `url` / `guide`（**攻略原文，平台自己写的完成步骤**）/ `categoryName` / `degree` / `bonus_limit` / `icon` / `type` / `id`。
**周期在 `rule_list[0].mission_cycle_type`**（DAILY/WEEKLY/LIMIT/MONTHLY），`rule_list[0].bonus` 是分项分值。没有顶层 `missionName`/`missionType`/`status`/`finishFlag` 这些字段——写错只会拿到 undefined。

2026-10-22 22:05 实测全量 **12 条**（`total=12`，`status=all/ALL/空` 三种传法结果一致，`page_size` 提到 100 也不变多）：
| # | 任务 | 积分 | 周期 | 状态 |
|---|---|---|---|---|
| 1 | 每周通过一项微认证 | 200 | WEEKLY | ⬜ |
| 2 | 每周实践一个实验 | 50 | WEEKLY | ✅ |
| 3 | 在开发者作品展览馆中发布作品 | 200 | MONTHLY | ✅ |
| 4 | 每日回答问题且被采纳 | 60 | DAILY | ⬜ |
| 5 | 每日发布文章 | 60 | DAILY | ⬜ |
| 6 | 每周参加开发者活动 | 10 | WEEKLY | ✅ |
| 7 | 每周参与开发者赛事 | 100 | WEEKLY | ⬜ |
| 8 | 开发者赛事晋级 | 200 | MONTHLY | ⬜ |
| 9 | 实名认证 | 50 | LIMIT | ✅ |
| 10 | 提交建议 | 30 | DAILY | ⬜ |
| 11 | 建议被采纳 | 60 | WEEKLY | ⬜ |
| 12 | 建议被实现 | 200 | WEEKLY | ⬜ |

**接口不返回沙箱/ECS/Star/Issue/DevSpace/码道 那些「界面上看不到」的任务**

**⚠️ 旧文档写的「17 个任务」「微认证 +100」已过时**——2026-10-22 实测 total=12、微认证实为 **+200**（不是 +100）。报数字前先跑一次接口核对，别照抄本节。
**`guide` 字段是平台自己的攻略原文**（含"任务周期""积分将在 30 分钟内到账"等），比论坛攻略可信，直接照着做。

## 积分明细接口
`POST .../growth/bonus-beans/query-beans-detail?page_no=1&page_size=20` → 2026-10-22 实测返回结构与文档不同（拿不到条目），要看明细优先用 `GET bonus-beans` 的 beans 总数 + `GET sign` 的 `bonus`/`sign_continuity_count` 交叉验证。

## 成长中心签到/积分接口

在**已登录的页面上下文**里用 `fetch` 调用（`js()` 执行）。域名 `devdata.huaweicloud.com`。

## 接口

基址：
```
https://devdata.huaweicloud.com/rest/developer/fwdu/rest/developer/user/hdcommunitysoservice/v1/growth/
```

| 用途 | 方法 | 路径 | 返回要点 |
|---|---|---|---|
| 查今日签到状态 | GET | `sign` | `sign_flag=1` = 今日已签 |
| 执行签到 | POST | `sign` | 成功入账；重复签返回 `HD.67520093` |
| 查积分总数 | GET | `bonus-beans` | 当前积分 |
| 查全部任务列表 | POST | `mission/query-mission-list-by-condition?status=all&page_no=1&page_size=50` | body 同 query；列表在 `QueryMissionDtoList`/`missions`/`records`/`list` 之一 |
| 查积分明细 | POST | `bonus-beans/query-beans-detail?page_no=1&page_size=20` | 每笔分的来源，用于溯源「做了到底没入账」 |
| 查账号名 | GET | `user-info` | `accountName`/`account_name`/`userName` 之一 |

备用前缀 `fwdo/.../servlet/hdcommunitysoservice/v1/growth/`：GET 能拿到奖励表，POST 报 405，不用于签到。

## 必需 header

```
Accept: application/json, text/plain, */*
Content-Type: application/json
csrf: <UUID>
```

`csrf` 值来自 **`devdata.huaweicloud.com/api/get-ainfo` 的响应头 `csrf:`**（2026-10-22 实测更正：旧文档说读 `csrf-eco` cookie 是错的，那样做一律 403 `CSRF unequal`）。页面脚本自己先发 `GET /api/get-ainfo`，取响应头 `csrf` 的 UUID，再用它作所有 devdata 请求的 `csrf` 请求头；token 每次页面加载轮换。

拿 token 三种办法（按可靠度）：
1. hook XHR `setRequestHeader` 抓页面自己发请求时带的 `csrf` 值 → 存到 `window.__csrf`（需 `Page.addScriptToEvaluateOnNewDocument` 注入后再 `goto_url` 重载页面）；
2. hook `getAllResponseHeaders()`，找 `get-ainfo` 那条响应的 `csrf:` 响应头；
3. 直接 `fetch('https://devdata.huaweicloud.com/api/get-ainfo',{credentials:'include'})` 后读 `r.headers.get('csrf')`。

## POST body

```json
{"account_name": "hid__-fjge2uv_5bvm7"}
```

参数名是下划线的 `account_name`；写成驼峰 `accountName` 会被当成缺参数而拒。值 = 主账号名。

## 主账号名从哪来

两条路都行：`GET .../growth/user-info` → `accountName`/`account_name`/`userName`；或 `GET .../hdcommunityservice/v1/member/get-personal-info` → `memName`（如 `hid__-fjge2uv_5bvm7`）。子账号名取不到任务积分。

## 调用模板（页面内）

```javascript
(async () => {
  const csrf = window.__csrf; // 见上：来自 get-ainfo 响应头，勿用 csrf-eco cookie
  const hdrs = {'Accept':'application/json, text/plain, */*',
                'Content-Type':'application/json', 'csrf': csrf};
  const base = 'https://devdata.huaweicloud.com/rest/developer/fwdu/rest/developer/user/hdcommunitysoservice/v1/growth/';
  const s = await fetch(base+'sign', {
    method:'POST', credentials:'include', headers:hdrs,
    body: JSON.stringify({account_name: 'hid__-fjge2uv_5bvm7'})
  });
  return await s.text();
})()
```

## 坑

- **任务列表返回结构（2026-10-22 复核）**：列表在**顶层** `j.QueryMissionDtoList`，`j.total` 也是顶层；不是 `j.data.QueryMissionDtoList`（写错会拿到 undefined）。
- **任务列表接口的真实路径是 `mission/query-mission-list-by-condition`**（不是 `task-list`/`tasks`——那些会 404/502）：`POST .../growth/mission/query-mission-list-by-condition?status=all&page_no=1&page_size=50`，body `{status,page_no,page_size}`，header 与签到接口同。**判断路径对不对看返回码**：403 `not login` = 路径正确只是没会话；404/502 = 路径错了别再盲猜。
- **接口与界面不一致，DOM 仍要读**：接口给的是任务全量，页面只渲染 8 张卡。DOM 抓法：遍历 `div`，取同时含 `积分\+\d+` 且文本 < 200 字的元素，能直接拿到「任务名 + 积分 + 去完成」文案。任务名在卡片内第一个子 div，链接需从宿主 `<a>` 读 href。
- **2026-10-23 接口变更**：任务列表 **GET 已废**（带不带参数都返回 `HD.35009999 internal error`），必须 **POST + JSON body** `{"status":"all","page_no":1,"page_size":50}`（query 参数仍要带 status=all&page_no=1&page_size=50）；`bonus-beans/query-beans-detail`（积分明细）持续 35009999 拿不到条目；`sign` GET/POST 正常（已签返回 `HD.67520093`，幂等）。
- **2026-10-23 复核：`bonus-beans` GET 恢复可用**（`{"beans":260}`）——前提是页面域对。**成长中心入口已从 `activity.huaweicloud.com/devcloud/growth`（现已 404）迁到 `https://developer.huaweicloud.com/grow`**；在 `/grow` 页面内 `fetch(base+'bonus-beans', {credentials:'include', headers:{csrf}})` 即 200。在旧 activity 域页面里调一律 403 `no request_csrf found`（跨域拿不到会话）。**所有 growth 接口先 `goto developer.huaweicloud.com/grow` 再在页内 fetch**。
- **csrf 最稳取法（2026-10-23 实测）**：页面内 `fetch('https://devdata.huaweicloud.com/api/get-ainfo', {credentials:'include'})` → 读响应头 `csrf`（直接放行，不需要先 hook XHR）。注意路径是 `/api/get-ainfo`，不是 `/rest/developer/.../get-ainfo`（后者返回 `no request_csrf found`）。
- **任务周期以 `rule_list[0].mission_cycle_type` 为准**：「在开发者作品展览馆中发布作品」是 **MONTHLY**（当月领过 is_finish=1 就不再重复做）；「开发者赛事晋级」也是 MONTHLY；微认证/实验/活动/赛事/建议相关为 WEEKLY，回答采纳/发布文章/提交建议为 DAILY，实名认证 LIMIT。
- **js() 里 URL 带 `&` 会截断字符串**（SyntaxError: Unexpected end of input）：browser_exec 拼 devdata/bbs URL 用 `String.fromCharCode(38)` 代替 `&` 字面量，或干脆不带多余参数走 POST body。
- **导出的 cookie 走 curl 不通**：即使带上全部 huaweicloud cookie + Referer/Origin/UA 伪装，返回仍是 `not login`——这些接口还校验 SSO token，只有页面内 fetch 才有。
- **用 `csrf-eco` cookie 值一律 403**：csrf 真源是 `fetch(get-ainfo).headers.get('csrf')` 响应头，不是 cookie。2026-11-06 实测：cookie 值误用导致签到 403 `not login`，改走响应头后 200。
- **403 本身是登录态过期信号**：接口返回 403 `not login` 即登录态已过期，走 SSO 刷新（devstation 登录页 5s），不要直接开密码登录/扫码一整套。实测 SSO 刷新是正确、最快的自我恢复路径。
- 不带 `csrf` → 403；带旧 csrf → 403。
- `POST sign` 报 `HD.67520093`（The user has been signed）= 今天已签，幂等，**不是故障**。
- 接口域名从前端资源里挖：`performance.getEntriesByType('resource')` 拿 `devdata.huaweicloud.com`，再拉 `res-hd.hc-cdn.cn/HDGrowthPortal/<ver>/static/js/app.*.js` 搜 `growth/sign`。

## 界面上看不到的任务（论坛/官方号攻略，积分照样进池）

成长中心页面只渲染 8 张卡，但攻略里还有一批任务卡（来源：华为云论坛成长中心实操帖、CSDN 华为AI开发者空间官方号）。**从带 `?utm_source=grow` 的直达入口跳过去把动作做完，积分照进同一个池**：

| 任务 | 周期 | 积分 | 直达入口 |
|---|---|---|---|
| 每日签到 | 每日 | +10 | `/grow` 右上角签到 |
| 实名认证 | 一次性 | +50 | 账号中心实名认证（兑换券的前置条件） |
| 首次开通码道 CodeArts | 一次性 | +50 | `developer.huaweicloud.com/codeartsco.html?source=dmzntgwgrow` |
| 使用智能问答（码道） | 每日 | +30 | 码道对话框聊几句 |
| 每日使用 AI Shell | 每日 | +30 | 码道 AI Shell 对话框 |
| 发布文章 | 每日 | +60 | 社区创作→写文章（**已知平台 bug，可能不入账**） |
| 参加开发者活动 | 每周 | +10 | 活动页报名 |
| 体验开发者空间 | 每周 | +20 | `developer.huaweicloud.com/space` |
| 使用云开发环境 | 每周 | +30 | space/devportal/platform/devEnvironment 开机 |
| 创建云开发环境（首次） | 一次性 | +50 | 同上，创建 |

零门槛优先做 **AI Shell +30** 与 **码道智能问答 +30**（纯对话）。注意开发者空间 **10.30 前下线**，相关任务可能提前消失。
