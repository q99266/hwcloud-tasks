# 展览馆发布作品（+200/月，每月 3 日）脚本管线

## 0. 技能包（scratch 24h 会清，每次先重装）
```bash
cd /root/.hermes/cache/scratch/huaweicloud-skills
npx -y skills add https://gitcode.com/Lingxi-HandsOn/gallery.git \
  --skill huawei-cloud-publish-work-to-gallery -y
```
装到 `<pack>/.agents/skills/huawei-cloud-publish-work-to-gallery`（`skills/devtools/common/...` 是旧布局，按旧路径找不到）。脚本全在 `scripts/` 下，SKILL.md 是总纲。

## 1. 凭证与元信息
```bash
SK=<技能包>/huawei-cloud-publish-work-to-gallery
$SK/scripts/check-version.mjs
$SK/scripts/resolve-domain.mjs --hcloud /usr/local/bin/hcloud
$SK/scripts/gen_sts.py --account <domainID> --hcloud /usr/local/bin/hcloud \
  --creds-out ./sts-creds.json --sh-out ./sts-creds.sh   # 跑在 scratch/pubwork
```
domainID 本机固定为账号级 ID（resolve-domain 会打印）。

## 2. 作品仓推 GitCode
- 仓库须在 GitCode 上存在；remote 名 `gitcode`。
- **先 `git config user.email` / `user.name`**——服务器 root 无全局身份，commit 直接 fatal。
- 推送（PAT 不存在，用 auth.toml 的 OAuth token，`ensure-gitcode-credential.mjs` 落 `/tmp/.gc_tok`，7 天效）：
```bash
git -c credential.helper= \
  -c credential.helper='!f() { echo username=oauth2; echo password=$(cat /tmp/.gc_tok); }; f' \
  push gitcode master
```
- `/root/.gitcode.env` 里是 cookie 值**不是 PAT**，当 AUTH 用必失败。
- **token 过期重授权**：`~/.gitcode/auth.toml` 的 `access_token` 正常应 300+ 字符，只剩 24 位即已失效（`created_at + expires_in` 过期）。走 `gitcode-oauth.ensure.mjs --login` 会打印 `login_url` + 二维码，把链接给用户、他在浏览器点授权，脚本自己落盘。`--login` 返回 `#oauth=ready` 但 `gitcode-repos.mjs --list` 仍 401 时，就是 auth.toml 里的旧 token 没被换掉——先 `rm ~/.gitcode/auth.toml` 再 `--login`。
- `gitcode-repos.mjs --create <name>` 建仓默认公开（`auto_init=false`），首次 push 即成为默认分支。本地 `git init` 出来是 `master`，push 时写 `HEAD:master`。

## 3. 本地服务 + DevBridge 隧道

**`envUrl` 可以留空串**。不需要在线体验地址时（纯代码作品、单文件 HTML 游戏、文档类），params 里给 `envUrl: ""` 即可跳过本节整段隧道流程，发布同样返回 `#status=201` + `reward=success`。只在作品必须能在浏览器里真实跑起来给别人看时才需要隧道。

需要隧道时：
- 端口必须等于隧道已映射端口：`/root/.huawei/bin/devbridge port list <tunnelID>` 查（本机复用中的隧道映射 8080）。
- 服务起在作品根目录：`python3 -m http.server <port>`。
- host：`/root/.huawei/bin/devbridge host <tunnelID> -p <port>` —— **tunnelID 是位置参数、端口用短选项 `-p`**；写成 `--tunnel`/`--ports` 会 unknown flag 直接退出。CLI 在 `/root/.huawei/bin/devbridge`。
- 隧道列表/详情：`devbridge list` / `devbridge show <id>`；没有就 `devbridge create`。
- `envUrl` = `https://<tunnelID>-<port>.devbridge-s2.hwtunnel.com`（用 curl 打一下首页 200 才算通）。

## 4. 渲染素材（顺序执行）

`build-cover.mjs` 的布局（diorama / blur / …）是脚本自动抽样的，同一个作品重跑可能换布局，封面依然合格——不用为了「换个好看的」反复重跑。
1. `preflight.sh`：首次含 Chromium+字体，5-10 分钟，后台跑。
   - **Hermes 的 `python3` 指向自己的 venv（`/root/.hermes/installs/.../venv/bin/python3`），没有 pip 也没有 playwright**。`build-cover.mjs` 的 `pick_python()` 按 PATH 优先选 `python3`，于是即使 playwright 装在系统 `/usr/bin/python3` 里，截图仍报 `No module named playwright`。两种解法任选：
     - `python3 -m ensurepip --upgrade` 后 `python3 -m pip install -i https://mirrors.aliyun.com/pypi/simple/ playwright && python3 -m playwright install chromium`（给 venv 装一份）
     - 或 `env PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin bash preflight.sh`（让 `pick_python` 选到系统 python）
   - 系统 python 装包要 `--break-system-packages`（PEP 668），Hermes venv 不需要。
2. `ensure-utf8.mjs <项目目录>`。
3. `build-cover.mjs --url http://127.0.0.1:<port> --project-dir <项目> --title '<标题>' --out /tmp/cover.png`（自动 16:9 1280x720 + 徽章）。
4. **详情包必须 ≥1024 字节**：只有 README 的 zip 被门禁打回。把实际页面截图放进 `resources/` 再打包：
```bash
cd $SK/scripts && python3 shot_app.py <appUrl> <项目>/resources/screenshot.png
```
（位置参数，且必须在 scripts 目录跑，否则 import 不到 browser_launch。）
5. `build-detail-zip.mjs --readme <README> --resources <resources目录> --out /tmp/detail.zip`。

## 5. 门禁 check-gates.mjs
```bash
$SK/scripts/check-gates.mjs --cover /tmp/cover.png --detail /tmp/detail.zip --strict --max-age 3600
```
- **坑：标记文件两个目录**。`preflight.sh` 在 Linux 写 `/tmp/font-gate-ok`，Node 系脚本用 `os.tmpdir()` 解析路径——本机 TMPDIR 指向 scratch，读的是 scratch 里的旧标记，报「陈旧 13.4h」。修法：`cp /tmp/font-gate-ok "$TMPDIR/"`，不是重装字体。
- **`touch` 造不出这个门禁**：`check-gates.mjs` 校验标记文件**内容**里的 `ok=true` 字段，空文件一律判「标记文件不存在」。必须真跑 `preflight.sh` 让它自己写。
- 全绿才允许发布（门禁是 fail-closed 设计，别绕）。

## 6. 选训练营
`api.mjs GET '/v1/gallery/camps'` → 挑进行中的 `trainingCampId`（通用可选「闯关活动」）。

## 7. 发布 publish-work.mjs --params <json>
**参数严格白名单，未知 key 直接拒绝**，只认：
`idempotencyKey / accessKeyId / secretAccessKey / securityToken / trainingCampId / workName / introduction / coverImage / detailZip / gitUrl / gitBranch / envUrl / _refresh`
- `workDir`、`domainID` 不收；别名 `coverImagePath`/`detailsZipPath` 不收（必须字面 `coverImage`/`detailZip`）。
- `idempotencyKey` 必填，格式 `gallery-publish-<domainID>-<毫秒时间戳>`。
- STS 三件套从 `sts-creds.json` **内联**进 params，`_refresh` 一起带上（401 自动刷新）。
- `introduction` 15-50 字符（含英文数字标点），超了用 count-cjk.mjs 验。

## 8. 成功判据与分享
- 回执：`#status=201` + `reward=success value=200` 即积分任务落账。
- **workUrl 本身就是分享链接**（朋友圈/群任务直接发它）。`POST /v1/gallery/works/{id}/share` 经 api.mjs 打 404，不用单独调。
- 落账后过几分钟查 bonus-beans 复核余额。

## 9. 收尾（必做）
kill http.server、`devbridge delete <tunnelID>`、删 `browser_lock_*`——隧道不删会占端口/过期前一直挂着，服务不删泄漏进程。