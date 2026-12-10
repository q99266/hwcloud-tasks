> 完整版在 /root/hw-activity/cert-runbook.md（以那个为准）。本文件是精简同步版。

## 5 证与链接
1. Prompt 工程 https://edu.huaweicloud.com/certification/d23ae46507094492ad003e1773709770
2. CodeArts 实战速成 https://edu.huaweicloud.com/certification/1eda08826e5349109b00b009f9f1112a
3. AgentArts 金融信贷 AI 智能体 https://edu.huaweicloud.com/certification/eb3737b5ac154325975a6af512633a55
4. DeepSeek+Dify 智能拍照解题 https://edu.huaweicloud.com/certification/68b37bc9a8594c42b2ab8665a3e7a1b7
5. ModelArts 模型训练部署 https://edu.huaweicloud.com/certification/0445aecfe9584d64984ef3343244895d
兑换页 https://edu.huaweicloud.com/my/certification；活动页 https://edu.huaweicloud.com/signup/00ce9d4a32584039a9741d8488d16711?channelCode=edu

## 官方考试规则（2026-10-22 实测）
- **理论必考，实验“部分包含”** → 不含实验的认证**不用等沙箱**，立刻可考。
- 可多次免费激活，**无次数限制**；激活有效期 1 年。
- 理论当场出成绩；实验当场出成绩（我的学堂-我的实验）。
- **实验练习每账号每日每实验仅 1 次免费机会**（每日还限量）→ 含实验的认证要按天排。
- **证书通过后第 1 个自然日下发**，有效期 2 年；成长中心“每周通过一项微认证 +100”也要等证书。
- 个人账号可免费激活+考试（企业账号不行）→ 本账号已实名。
- 明确口径：**ModelArts 需理论 ≥70 + 实验 ≥60**。
- 考试入口：我的学堂-我的认证 → 直接点按钮开考。
- 认证页各步骤按钮（「开始学习」「开始实验」「进入考试」）是**静态文案**，不反映完成状态——别用它判断进度；理论考试如 Prompt 工程专项：24 题 / 70 分及格 / 45 分钟 / 不可切屏 / 摄像头+人脸核身 / 仅 1 次机会。

## 排序（截止 10-31）
先考纯理论的 Prompt 工程拿首证；再从最重的往回排（ModelArts/Dify 最早开工，容错多）；含实验的每天做 1 个实验，失败隔天再试。**考试最迟 10-30 全过完**，留 10-31 发证+兑换。考前暂停所有动浏览器的 cron（见 SKILL.md 浏览器互斥一节）。

## 课程 Learning 页会话极短（每次进入只有约 1 分钟窗口）
- 现象：`connect.huaweicloud.com/courses/learn/Learning?courseNo=...` 进入后 20-60 秒被踢回 edu 首页；常驻与认证两个 Chrome 都一样——**服务端行为，不是登录问题**，重登无用。
- **「课程已下架!」弹窗 = 误报**：connect session 失效时点「查看课程」就报这个，重新走正规链路进入即恢复，别当真去换课程。
- userapi 返回 401 `83700009 "SessionId is not exit"` = session 已死；**页面头部渲染出账号名 ≠ session 活着**（userapi session 由 Learning 入口兑换下发，SSO cookie 有效也救不了）。
- **唯一稳定进入链路**：认证页点「开始学习」→ about 页 → 点「查看课程」→ Learning（无 ticket 直接 goto Learning/about URL 会被踢）。
- **抢窗口**：进 Learning 后必须在**同一个脚本**里完成本步动作（等渲染 ≤20s + 答题/点击，总耗时 <60s）；拆成多次 attach 往返必然来不及，中途页面已被踢。
- SPA 跳转会销毁 in-flight 的 `Runtime.evaluate`（awaitPromise 挂死到 120s TimeoutError）——长流程改后台异步模式（见 skill persistent-browser「CDP 编程的坑」）。

## MaaS 开通 + API Key（Prompt 工程实验已验证；其他要 MaaS 的证同样适用）
- 入口：`console.huaweicloud.com/modelarts/?region=cn-southwest-2#/model-studio/deployment`。**`maas.console.huaweicloud.com` 是 NXDOMAIN**，别试。
- 模型列表分 4 页翻找；「开通服务」弹窗里有「全选」——**只勾目标模型**（如 DeepSeek-V4-Flash），全选会一键开通 31 个按时长计费的服务。开通前确认弹窗/二次「MaaS 服务声明」都只勾目标项。
- `ti-checkbox` 等受控组件**不吃 JS `.click()`**：用真实鼠标坐标事件点（`cdp.py clickxy`：脚本返回 `{x,y}` → `Input.dispatchMouseEvent`）。
- API Key 在 `#/model-studio/authmanage` 创建；**Key 只弹窗显示一次**，值在 `copy-key-modal` 的 readonly input `.value`（innerText/outerHTML 都读不到）；拿到立即落盘 `chmod 600`。
- 端点 `https://api.modelarts-maas.com/v2/chat/completions`，模型名 `deepseek-v4-flash`。

## KooLabs 实验（lab.huaweicloud.com）
- 实验详情 `lab.huaweicloud.com/experiment-detail_<id>`；2 小时窗口；每账号每日每实验 1 次免费名额。
- **实操不必用沙箱 PyCharm**：手册步骤（API 调用/调参/Prompt 技巧）可全部在本机 python 直调 MaaS 端点完成，效率高一个量级；实验完成判定在服务端，结束后详情页按钮回到「开始实验」= 会话已结束。
- 「实验报告」tab 常被 `el-message-box` 遮罩挡住且**不是完成判定的关键路径**，别死磕；点「结束实验」（主 CTA，确认后 `window.close()` 关标签）即正常收尾。

## 课程自测题（5 分计分）
- 5 道（判断+单选+多选），提交后**无确认弹窗、无即时分数反馈**——落库以后台接口为准，别反复提交。
- 答题脚本模式：等题面文本渲染（≤20s）→ 按文本匹配选项 label 内的 `input.click()` → 点「提交」；全部塞进一次 evaluate 完成。

## 抓不到详情时
edu 页面是 SPA，web_extract 常返回空/422；JS 入口 index-DaOuTXK6.js 仅 4KB（懒加载壳），API 基址线索 `https://data.edu.huaweicloud.com/svc/edu/userapi`。需用浏览器读。connect 学习域 userapi 基址 `https://svc.connect.huaweicloud.com/svc/innovation/userapi/edulearning/user/`（getChapterList/getStudyProgress 均 POST `{courseNo}`）。