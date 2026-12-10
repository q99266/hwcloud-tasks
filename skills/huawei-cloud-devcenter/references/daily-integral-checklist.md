# 每日积分任务执行清单

适用场景：每日固定签到 + 积分任务批次执行。按顺序过一遍，输出“已做/待做/需用户确认/预计入账”。

## 执行原则
1. 先查签到状态（`GET .../growth/sign`，`sign_flag=1`=已签），未签则签（`POST .../growth/sign`，参数名 **`account_name`**（下划线，非驼峰）；重复签到返回 `HD.67520093` 属幂等成功，不是失败）。
2. 再查积分（`GET .../growth/bonus-beans` → `{"beans":N}`，以 **API** 为准，不信页面 DOM；页面积分可能未渲染完）。**⚠️ 所有 `.../growth/` 接口必须先 `goto https://developer.huaweicloud.com/grow` 再在页内 fetch**（2026-10-23 起旧入口 `activity.huaweicloud.com/devcloud/growth` 已 404，在旧域页面调用一律 403 `no request_csrf found`）；csrf 从 `https://devdata.huaweicloud.com/api/get-ainfo` 响应头取（2026-11-12 实测：cookie 的 csrf-eco 值会过期报 CSRF unequal，get-ainfo 请求须带 credentials:'include'，读响应头 csrf）。
3. 按周期过任务：DAILY → WEEKLY → LIMIT → MONTHLY。
4. 积分入账有延迟：0 点后任务需等 30–50 分钟再核；白天做基本秒到，判“没入账”前先等。
5. “每日发布文章 +60”是已知平台 bug，可能不入账，统计时不计。
6. “在开发者作品展览馆中发布作品 +200”是公开署名动作，发前必须用户确认。
7. 任务列表必须用接口查（**2026-10-22 22:05 实测 total=12；2026-11-12 实测 total=14 且清单改版**（新增鸿蒙浏览+10/鸿蒙Star+30/赛事晋级+200(MONTHLY)/参与赛事+100，旧「提交建议+30」等 DAILY 项已从清单消失，**勿再每日提交建议**；任务结构随平台改版，每次跑以接口实时结果为准），返回顶层 `QueryMissionDtoList`，字段是 `title`/`bonus`/`is_finish`，周期在 `rule_list[0].mission_cycle_type`），页面只渲染 4–8 张卡，界面残缺，不能只看页面。**接口查不到沙箱/ECS/Star/Issue/DevSpace/码道那批任务**（它们靠 URL 直达完成，积分照样进池），所以接口 12 条 ≠ 全部任务就 12 个。**旧文档写的「17 个」「微认证 +100」已过时——实为 12 个、微认证 +200。**

## 每日任务（DAILY，每天可重做）

| 任务 | 积分 | 入口 | 备注 |
|------|------|------|------|
| 每日签到 | +10 | `GET/POST .../growth/sign` | cron `d17d6b1a807b` 已自动化，微信侧 |
| 码道智能问答 | +30 | 码道 CLI/网页对话 | **🚫 用户决定不做（2026-10-23）**：入账存疑 + CLI 吃内存触发 OOM，勿执行勿挂 cron |
| 每日使用 AI Shell | +30 | 华为云 AI Shell | 未验证是否仍有效，需实际做一次看余额 |
| 给 AI 办公代码仓提 Issue | +60 | `gitcode.com/agent-best-practices/Prompt_to_Premiere/issues/new` | 2026-11-12 GitCode WAF 拦截（页面标题 The access is blocked.，带 cookie 也拦），自动化不可行，需用户手动提才入账 |
| 在开发者作品展览馆中发布作品 | +200 | `gallery.developer.huaweicloud.com/gallery/submit-guide` | 发前需用户确认（公开署名）|
| 每日发布文章 | +60 | `bbs.huaweicloud.com/blogs` | 已知平台 bug，可能不入账 |
| 每日回答问题且被采纳 | +60 | `bbs.huaweicloud.com/forum` 问答专区 | 依赖被采纳，不确定 |
| 提交建议 | +30 | `bbs.huaweicloud.com/suggestion` | +30 要等预审通过才入账；**2026-11-12 起不再每日自动提交**：最近多条同文建议全部「预审不通过」（mysuggestion 页实锤），复投同文内容必被拒，且新清单已无此 DAILY 项 |
| 每日浏览鸿蒙案例 | +10 | `harmonybp.developer.huaweicloud.com` 案例详情页浏览 ≥30s | 停留 35s 以上更稳；以余额为准 |
| 每日 Star 鸿蒙案例代码仓 | +30 | GitCode 仓库点 Star（案例详情页带链接，如 check-in） | GitCode 常 WAF 418，自动化失败标待做，需人工 Star |

## 每周任务（WEEKLY，按周期刷新）

| 任务 | 积分 | 入口 | 备注 |
|------|------|------|------|
| 每周通过一项微认证 | +200 | `edu.huaweicloud.com/certification/micro/list?grow` | QQ 侧主线（7:40）；连续挂科不无限重试 |
| 每周实践一个实验 | +50 | `edu.huaweicloud.com/lab/?grow` | 沙箱资源池“资源不足”时可暂缓，别连环重试 |
| 每周体验 AI 开发者空间 | +30 | `hands-on-agent.developer.huaweicloud.com` | 必须经“前往 AI DevSpace 实践”签名链接进沙箱，光访问不算 |
| 每周参加开发者活动 | +10 | `developer.huaweicloud.com/events` | 报名成功即刻 +10 到账 |
| 每周参与开发者赛事 | +100 | `developer.huaweicloud.com/competition/list` | |
| 建议被采纳 / 实现 | +60 / +200 | 我的云声 | 需预审通过才入账 |

## 一次性任务（LIMIT，截止日各异）

| 任务 | 积分 | 入口 | 备注 |
|------|------|------|------|
| 完成沙箱部署 | +1000 | `open.huaweicloud.com/openplatform/activity/` | 截止 2026-11-30 15:59，已完成 |
| 完成 ECS 部署 | +2000 | 同上 | 2026-10-21 已完成，已入账 |
| Star AI办公实践中心代码仓 | +50 | gitcode | 绑定 GitCode 后才认贡献 |
| 实名认证 | +50 | `account.huaweicloud.com` | 一次性，兑换券前置 |

## 执行后输出格式

已做：<任务>+<积分>
待做：<任务>（原因：<被采纳等待/资源不足/需用户确认/平台 bug>）
预计入账：<总积分>
核对方式：`GET .../growth/bonus-beans`，比较前后差值

## 关联文件
- 接口路径与 CSRF 取值：`references/growth-center-api.md`
- 展览馆发布全流程：`references/gallery-publish.md`
- 微认证考制与直达链接：`references/cert-runbook.md`