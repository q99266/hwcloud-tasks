# Huawei Cloud Developer Center — Tasks & Skills

本仓库收录了本机 Hermes Agent 运行的**华为云开发者中心**相关全部任务脚本、技能包（skill）与参考文档，供另一个 agent 接手后续任务时直接使用。

## 目录结构

```
hwcloud-tasks/
├── scripts/                    # 可执行脚本（cron / 手动运行）
│   ├── wzw_checkin.py          # wzw.de5.net 公益站每日签到（读 Metapi accessToken 里的 session cookie）
│   ├── huawei_daily_checklist.py  # 华为云成长中心每日积分任务 Checklist（JS 片段，通过 browser_exec 在已登录 Chrome 中执行）
│   ├── coupon_watch.py         # 华为云代金券到期监控（BSS API 只读，<=7 天提醒一次，仅 100/200/500 面额）
│   ├── coupon_watch.sh         # coupon_watch.py 的 shell 包装（必须用系统 python3.12，SDK 装在系统解释器）
│   └── cdp.py                  # 独立 CDP 客户端（cookie 导出/导入、页面注入、点击、请求拦截、网络抓包等）
├── skills/
│   └── huawei-cloud-devcenter/ # Hermes 技能包：华为云开发者中心签到/周任务/积分兑换
│       ├── SKILL.md            # 技能总纲：登录策略、铁则、成长中心任务体系、防御记录
│       └── references/         # 参考文档（拆分自 SKILL.md，各负责一个专题）
│           ├── growth-center-api.md      # devdata 通用接口、CSRF 取法、提交建议流程
│           ├── growth-tasks.md           # 成长中心全量任务清单（17 个任务、隐藏任务、失效入口迁移）
│           ├── gallery-publish.md        # 展览馆发布作品管线
│           ├── bss-ecs.md                # ECS/BSS SDK 使用（Basic/Global 凭据、X-Client-Token UUID）
│           ├── bss-voucher-query.md      # 代金券查询逻辑
│           ├── browser-voucher-extraction.md # 浏览器账号中心券页提取到期日
│           ├── codearts-cli-qa.md        # 码道 CLI 问答自动化
│           ├── gitcode.md                # GitCode 账号/token 相关
│           ├── harmony-daily.md          # 鸿蒙每日任务
│           ├── daily-integral-checklist.md # 每日积分清单
│           ├── cert-runbook.md           # 认证考试排期与复习计划
│           └── browser-quirks.md         # 浏览器登录态、多标签页错位、WAF 418 等已知坑
└── state/                      # 运行时状态文件（示例，含敏感信息已脱敏）
    ├── huawei_grow_sign.json   # 成长中心签到状态（last_sign 日期）
    └── coupon_watch_state.json # 代金券提醒去重状态（已提醒 key 列表）
```

## 快速开始

### 1. 环境要求
- Python 3.12（系统解释器，`/usr/bin/python3.12`，已装 `huaweicloudsdk*`）
- 常驻 Chrome（端口 9222，profile 持久登录态）
- `gh` CLI 已登录（`gh auth login`）
- 华为云 AK/SK 已写入环境变量 `HW_ACCESS_KEY` / `HW_SECRET_KEY`

### 2. 核心任务脚本

| 脚本 | 用途 | 运行方式 |
|------|------|----------|
| `scripts/wzw_checkin.py` | wzw.de5.net 每日签到 | `python3 scripts/wzw_checkin.py` |
| `scripts/huawei_daily_checklist.py` | 华为云每日积分任务清单 | `python3 scripts/huawei_daily_checklist.py` |
| `scripts/coupon_watch.py` | 代金券到期监控（<=7 天提醒） | `bash scripts/coupon_watch.sh` |
| `scripts/cdp.py` | CDP 浏览器操作（cookie/点击/抓包等） | `python3 scripts/cdp.py <mode> ...` |

### 3. 技能包
技能包位于 `skills/huawei-cloud-devcenter/`，`SKILL.md` 是总纲，`references/` 下各文档为拆分专题。Hermes Agent 加载该技能包后即可执行华为云开发者中心的签到、周任务、积分兑换等任务。

## 关键铁则（摘自 SKILL.md）

1. **只读 BSS，不动配置**：发现安全漏洞只写报告+给建议，绝不自行升级/重启/改配置。
2. **代金券只换 100 / 200 / 500 面额，不要推荐 50 元档**。
3. **华为云登录**：账号框必须手机号，填完设 `readOnly=true` 锁住；`browser_vault fill` 只填密码；1 秒内立刻点登录。
4. **登录前先查已有登录态**：未登录自登，不要先问用户。
5. **每日情报 cron**：`origin` → `freemodels_diff.py` 为准 → `aitop.news` 补 AI 要闻 → `overfeed/freetokens` 交叉验证 → `web_search` 查证 → `≤950 字`。
6. **每日情报 cron 禁止元叙述**：最终回复 = 内容本体，禁止「已在上方输出」。

## 状态文件说明

- `state/huawei_grow_sign.json`：记录成长中心签到日期，避免当日晚间 cron 重复报「未签到」。
- `state/coupon_watch_state.json`：记录已提醒的代金券到期 key（`expire:<到期日>`），每张券只提醒一次。

> ⚠️ 状态文件中的敏感内容已脱敏，实际使用前请补充真实值。

## 许可
仅限本机 Hermes Agent 任务使用，禁止外传敏感凭据。
