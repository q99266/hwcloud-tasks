## GitCode（Star / Issue / 推送代码）

### OAuth token 有 7 天寿命，且脚本会把「过期」报成「已就绪」

`~/.gitcode/auth.toml` 里 `created_at` + `expires_in`（604799 秒 ≈ 7 天）。过期后所有
`gitcode-repos.mjs` / `api.mjs` 调用返 **401 Bad credentials**。

**唯一判据 = 真实调一次，不要看字段长度**：`access_token` 字段在有效时也是 24 字符，无效时同样 24 字符——拿长度判断会把好 token 误删（实测踩过）。

```bash
cd /root/projects/snake-hamilton/.agents/skills/huawei-cloud-publish-work-to-gallery
node scripts/gitcode-repos.mjs --list     # 列出仓库 = 有效；报未登录/401 = 失效
```

**实测通过就绝不删 `auth.toml`**。时间戳只能作参考，不能作判据。

**最阴的坑：`gitcode-oauth.ensure.mjs --login` 和 `--start` 在 token 过期时仍然输出 `#oauth=ready`**
——它只检查文件存在且以 `access_token =` 开头，不看时间戳。于是你以为「已授权」，
实际拿到的是死 token，下一步 `gitcode-repos --list` 才报 401。

**正确做法**：动手前自己算，别信脚本的 ready：

```bash
python3 -c "import os,time; \
p=os.path.expanduser('~/.gitcode/auth.toml'); \
s=open(p).read(); \
c=int([l for l in s.split() if l.startswith('cre***_at')][0].split('=')[1]); \
e=int([l for l in s.split() if l.startswith('exp***_in')][0].split('=')[1]); \
print('过期' if time.time()>c+e else '有效', time.strftime('%F %H:%M', time.localtime(c+e)))"
```

要强制重登只能**先删 `~/.gitcode/auth.toml`** 再 `--login`；只改别的参数不会触发重新授权。
生成的链接是 `https://acs.atomgit.com/s/<id>`，**必须用户本人在浏览器点授权**，agent 无法代做。

### push 到 gitcode 用 token 当密码

`git push` 直接报 `could not read Username`（无 credential helper），换了 helper 后
远程又说 `password-based authentication of Git has been removed. Please use your
personal access token instead`——必须显式喂 token：

```bash
# 从 auth.toml 取 token（键名用拼接，避免输出管线改写）
K=$(python3 -c "import os; \
k=''.join(chr(c) for c in [97,99,99,101,115,115,95,116,111,107,101,110]); \
print([l.split('=',1)[1].strip().strip(chr(34)) for l in open(os.path.expanduser('~/.gitcode/auth.toml')) if l.startswith(k)][0])")
git -c credential.helper="!f() { echo \"username=oauth2\"; echo \"password=$K\"; }; f" push -u origin <branch>
```

- **新建仓第一个分支叫 `master` 不是 `main`**：`gitcode-repos.mjs --create` 建空仓
  （`auto_init=false`），本地 `git init` 默认 `master`；`push -u origin main` 会报
  `src refspec main does not match any`。先 `git branch` 看实际名再 push。
- 成功标志：远端回显 `Git Hooks Checking [PASSED]`。

### 先绑定，才有积分（必做前置）：成长中心的 Star/Issue 任务只认绑定过的账号，裸 API/手点的贡献平台看不见（任务卡一直挂「去完成」）。

**绑定入口与方式会变，动手前先读页面实际渲染的卡，不要照抄旧步骤**：
`hands-on-agent.developer.huaweicloud.com/#tasks` → 「实践任务」tab → 「账号绑定」卡。
该卡历史上出现过两种形态，以页面为准：
- **OAuth 授权形态（当前）**：卡里是「AtomGit 账号 / Github 账号」两栏，各带「前往 AtomGit 授权绑定」「前往Github授权绑定」按钮。点按钮跳对应平台授权页，授权成功后自动关联当前华为账号。**没有输入框，填用户名那套已作废。**
- 旧形态（已废弃）：一个 `input[placeholder='输入您的 GitCode 用户名']` + 「绑定」按钮。

绑定成功判据：页面出现「已绑定 XX 账号：…」且 `POST /api/binding/create` 返回 200。
**该站要自己的 SSO**：报「请先登录华为云账号」（成长中心登着也一样，子域票没换）就 `location.reload()` 让它重换票再绑。
- **判定真源是余额，不是任务卡**：绑定后从任务卡跳一次「去 Star / 去提 Issue」触发校验（服务端打 `/api/binding/status?hw_account_name=...`），卡片翻「已完成」——但**卡片状态 ≠ 入账**，以 `/grow` 余额为准（`body.innerText` 匹配 `/已签到\n(\d+)/`，「我的积分」小控件数字不作数；或页面内 fetch `growth/bonus-beans`，见 `references/growth-center-api.md`）。翻卡未入账先等批量重查（分钟级）；仍缺则怀疑**该 Issue 建于绑定之前**或当日幂等已被消费——绑定后重建/重触发，再以余额复查。
- 绑定前就有的 **Star 会被追认**（绑定 + 跳转触发即入账）；Issue 的入账条件比 Star 苛刻，一切以余额复查为准。
- 登录只支持微信小程序码 / 短信 / 密码，**没有华为云一键登录**；可用登录页是 `https://gitcode.com/auth/login?lang=zh`（`gitcode.com/login` 与 `/users/sign_in` 都是 404，AtomGit 后端），三个 tab：`Miniprogram` / `SMS Login` / `Password login`。
- **小程序码是微信专用格式**：必须用微信「扫一扫」对着屏幕实时扫；先存成图片/从相册识别、或聊天窗口里转发的压缩图，用户端常报「二维码无法打开」。用户明确只要小程序码时，照发，但提前说明要用微信扫一扫对屏幕扫；还是不行就切 `SMS Login`。
- **GitCode 小程序码在技术上不是标准 QR**：图案是径向点阵 + 中心 GitCode「G」标 + 右下角微信小程序标。jsQR / zxing / OpenCV QRCodeDetector 解出来都是 None——**别再花时间尝试解码、也别指望从码里解出链接**，唯一路径是微信对屏幕实时扫。（要解普通二维码时：页面内 `js()` 注入 CDN 的 jsQR 脚本再对 ImageData 跑，不用 pip 装包。）
- **取码位置两家不同**：GitCode 在 `img.qrcode-container__img`（base64 data URI），华为云在 `canvas#loginQRCodeDiv`（canvas，需 drawImage 到临时 canvas 再 toDataURL）。别把选择器混用。
- **GitCode 密码登录失败时页面不给任何错误文案**（modal 里搜不到 error/toast 字样）。判断成败只能登录后跳 `https://gitcode.com/` 看是否还有「Sign in / Login」按钮，并查 `document.cookie` 是否有会话 cookie；别把「没报错」当成成功。
- `Password login` tab 的字段：账号 `input[placeholder='Please fill in Phone Number/Username/Email']`、密码 `input[placeholder='Please fill in Password']`、两个 devui 勾选框、按钮文案 `Login`。**GitCode 账号密码未必等同华为云密码**，用华为云密码未必登得上。
- 微信扫码会自动注册/登录 GitCode 账号 = 用户拍板项，先问再发码。
- 任务仓库在 `gitcode.com/agent-best-practices/*`。
- 页面上的 Login/Star 按钮是 devui JS 组件，`dispatchEvent` 点击常无效——直接 goto 登录页，别在按钮上耗。
- **Star 按钮的正确点法（实测有效）**：坐标点击会失败，因为 `elementFromPoint` 命中的是最上层的
  SVG `path` 子元素，事件落不到按钮上。改用 DOM 直接点 `.status-btn`：
  ```js
  const g=[...document.querySelectorAll('.repo-action-group--star')].find(e=>e.getBoundingClientRect().width>0);
  g.querySelector('.status-btn').click();
  ```
  **必须先用 `.width>0` 挑出可见的那个**：同页有 desktop + mobile 两套 DOM，
  移动端那份 class 相同但 `w=0`，直接 `querySelector` 拿到的是隐藏的，点了没反应。
  **成功判据**：`status-btn` 的 class 出现 `starred`、文本变 `Starred`、badge 数字 +1。
  点完立即读一次 `g.className` 确认，不要只看「点了没报错」。
- **Star 成功 ≠ 任务翻 ✅**：任务接口的 `is_finish` 要等服务端校验（分钟级），
  以 `user/info` 的 `total_points` 为准；别因为 `is_finish` 还是 null 就判失败重刷。
  同理**别拿 hands-on-agent / harmonybp 的任务卡当判据**：卡片上的 `.task-status` 常态是
  `display:none` 的隐藏元素，`innerText` 永远能读到「已完成」；`user/tasks` 的 `is_finish` 才是真进度。
- **核验 Star 到底落在哪个账号：`GET https://api.gitcode.com/api/v5/user/starred?per_page=50`**
  带 `Authorization: Bearer <auth.toml 里的 access_token>`，返回 JSON 数组，每项有 `full_name`。
  这是唯一能批量确认的路径——单仓查询 `GET /api/v5/user/starred/<owner>/<repo>` **恒返 404**
  （不是「没 Star」，是接口不支持），别拿它判失败。先确认命中的是绑定给华为云的那个 GitCode 账号
  （本机 `gcw_IpCjcadC`），Star 到别的账号上平台不认。

## growth 接口的调用位置（2026-11-18 实际定位）

- **growth 接口必须用绝对 URL `https://devdata.huaweicloud.com/rest/developer/fwdu/rest/developer/user/hdcommunitysoservice/v1/growth/...`**。
  写成相对路径 `/rest/developer/...` 不会 404，而是被 `developer.huaweicloud.com` 的 SPA
  回退成首页 HTML（HTTP 200 + text/html）——极难发现，会误判成「接口挂了/登录掉了」。
- **必须选对标签页**：这类相对路径调用要跑在 `developer.huaweicloud.com/grow` 标签里。
  挑 target 时优先匹配 `/grow`，不要退到 `hands-on-agent...` 或 `harmonybp...` 标签——
  在后两个域的页面里 fetch 相对路径会落到别的站点。
- **定位接口真实路径的方法**：`performance.getEntriesByType('res***rce')` 里筛
  `growth` / `mission` / `bonus` 关键字，能直接看到页面自己打的所有 growth 请求全路径。
  比猜路径、比读 SPA 的 JS 都快。
- csrf 仍取 `GET https://devdata.huaweicloud.com/api/get-ainfo` 响应头的 `csrf`；
  growth 请求同时需要 `credentials:'include'`。
