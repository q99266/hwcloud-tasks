# 码道 CLI（CodeArts Agent CLI）自动化管线

2026-10-23 在 hcss-ecs-0231（无头 Linux，1.7G 内存）全流程实测跑通。
来源：官方论坛博客 `bbs.huaweicloud.com/blogs/481137` → 开源项目 `gitcode.com/deli007/hwcloud-grow`（其 `runner/scripts/codearts-cli.mjs` 是权威实现，本文档按本机实测补坑）。

## 用途

- 每日「使用智能问答（码道）+30」：`codearts --prompt "请写一段python代码，把今天的日期转换为多种格式"`，一次问答即完成当日。
- **注意**：该任务**不在**成长中心任务清单接口的 12 项里，接口查不到，只能靠积分总数变化验证入账（见文末）。

## 安装

```bash
cd /tmp && sh -c "$(curl -fsSL https://cnnorth4-cloudide-marketplace.obs.cn-north-4.myhuaweicloud.com/codearts/cli_tui/install_script/install.sh)"
# 装到 ~/.codeartsdoer/installers/bin/codearts，实测 v26.10.9
```

## 坑 1（阻塞）：无头服务器缺 `xdg-open`，OAuth 直接放弃

CLI 拿到授权链接后会调 `xdg-open` 开浏览器；找不到就**立刻停掉回调服务并报 `Login exception`**（日志 `Failed to open browser: Executable not found in $PATH: "xdg-open"`）。回调服务只活 10ms，此时再开浏览器已无处回调。

**必须先造 stub**（`BROWSER=/usr/bin/true` 环境变量对这版无效，仍会调 xdg-open）：

```bash
printf '#!/bin/sh\nexit 0\n' > /usr/local/bin/xdg-open && chmod +x /usr/local/bin/xdg-open
```

## 坑 2（阻塞）：授权回调 5 分钟超时，浏览器必须紧接着开

CLI 打印 `Go to: https://codearts.huaweicloud.com/portal/authorize?...port=<回调端口>&code_challenge=...&ticket_id=...`（链接 5 分钟有效，回调服务监听 127.0.0.1:<port>）。

流程：起 CLI → **立刻**在 9222 浏览器 `new_tab(授权链接)` → 页面因 SSO 已登录会自动完成（显示「登录成功，请返回客户端体验」，可能不需要点按钮）→ `~/.codeartsdoer/cli-data/auth.json` 出现，`inferhub-provider.expires` 为毫秒时间戳，**有效期约 2 小时**。

起 CLI 的正确姿势（stdin 不能过早 EOF，否则进程变僵尸）：
```bash
(sleep 3; echo n; sleep 600) | env PATH=/usr/local/bin:~/.codeartsdoer/installers/bin:$PATH \
  SCENARIO=codeartsdoer KERNEL_DATA_DIR=~/.codeartsdoer/cli-data KERNEL_CONFIG_DIR=~/.codeartsdoer \
  OPENCODE_CONFIG=~/.codeartsdoer/codearts_cli.json OPENCODE_MODE=tui PLUGIN_ENV=hc \
  NODE_TLS_REJECT_UNAUTHORIZED=0 OPENCODE_DISABLE_MODELS_FETCH=1 OPENCODE_DISABLE_AUTOUPDATE=true \
  NO_BROWSER=1 CODEAGENT_USE_MESSAGE_FEEDBACK=false OMO_SEND_ANONYMOUS_TELEMETRY=0 \
  ~/.codeartsdoer/installers/bin/codearts
```
用 `terminal(background=true)` 起，别用 execute_code 的 Popen（父进程退出会带走 stdin）。

## 坑 3（阻塞）：`文件夹未被信任`

非交互跑 `--prompt` 会 fatal `文件夹未被信任: <workspace>`。修：
```json
// ~/.codeartsdoer/cli-data/settings.json
{"security": {"folderTrust": {"enabled": true}, "trustedFolders": ["/root/.codeartsdoer/agent-workspace"]}}
```

## 坑 4（阻塞）：TUI 卡在权限弹窗，prompt 永远发不出去

第一次 `--prompt` 会在 150s+ 里毫无动静，日志有 `"type":"permission.asked"` 等 `edit`/`write`/`webfetch`。**预先把权限从 ask 改 allow**（照官方 runner 的 `ensureCodeartsPermissionsForAgent()`）：

```python
import json
pg = '/root/.codeartsdoer/cli-data/storage/permission/global.json'
rules = json.load(open(pg))
for r in rules:
    if r.get('permission') in ('webfetch','browser','write','edit') and r.get('action') == 'ask':
        r['action'] = 'allow'
json.dump(rules, open(pg, 'w'), indent=2)
```

## 坑 5：`codearts run` 不认 OAuth

`codearts run "<msg>"` 走 AK/SK（要 `CODEARTS_CLI_AK`/`CODEARTS_CLI_SK`），OAuth token 无效。**无人值守必须用 `--prompt`（TUI 模式）**。

## 坑 6：内存

码道 CLI RSS ~500MB；本机 1.7G 常年 97% 时 TUI 会卡在启动画面不发 prompt。跑前 `sync; echo 3 > /proc/sys/vm/drop_caches`，跑完立即 kill 进程回收内存（曾触发系统 OOM 告警）。

## 成功判据

```python
# 汇总 ~/.codeartsdoer/cli-data/log/kernel-codeartsdoer*.log 最近2个文件
c = ''.join(open(L).read() for L in latest_logs)
prompt_sent = '"role":"user"' in c                      # 提问已发出
finished    = '"finish":"stop"' in c or 'service=agent-finish-plugin' in c   # 回复完成
```
权限放开后实测 **12 秒完成**，模型回复「代码已保存到 date_formats.py」并真实落盘文件。

## 完整命令（端到端，含环境）

```bash
cd ~/.codeartsdoer/agent-workspace && env PATH=/usr/local/bin:~/.codeartsdoer/installers/bin:$PATH \
  SCENARIO=codeartsdoer KERNEL_DATA_DIR=~/.codeartsdoer/cli-data KERNEL_CONFIG_DIR=~/.codeartsdoer \
  OPENCODE_CONFIG=~/.codeartsdoer/codearts_cli.json OPENCODE_MODE=tui PLUGIN_ENV=hc \
  NODE_TLS_REJECT_UNAUTHORIZED=0 OPENCODE_DISABLE_MODELS_FETCH=1 OPENCODE_DISABLE_AUTOUPDATE=true \
  NO_BROWSER=1 CODEAGENT_USE_MESSAGE_FEEDBACK=false OMO_SEND_ANONYMOUS_TELEMETRY=0 \
  ~/.codeartsdoer/installers/bin/codearts --prompt "请写一段python代码，把今天的日期转换为多种格式" < /dev/null
```

## 入账验证（未完全确认）

- 任务清单接口（12 项）里**没有**「智能问答 +30」这条，`is_finish` 查不到。
- `bonus-beans/query-beans-detail` 积分明细接口持续返回 `HD.35009999`（拿不到条目）。
- **唯一可靠验证**：做完后隔天看 `GET bonus-beans` 的总数变化（当日 +30 即入账）。
