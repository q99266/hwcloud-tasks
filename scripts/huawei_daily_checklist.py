#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
华为云成长中心 — 每日积分任务 Checklist（参考蓝图）
由 cron agent 在 09:30 通过 browser_exec 在已登录 Chrome（127.0.0.1:9222）中执行。

设计说明：
- 签到 / 查积分 / 查全量任务 → 必须在已登录页面上下文内用 fetch 调用 devdata 接口（curl 带 cookie 会返回 not login）。
- 码道智能问答 / AI Shell / 提 Issue / 展览馆发布 → 需浏览器交互或独立技能包管线，脚本标记状态、可尝试自动化。
- 输出标准 checklist：已做 / 待做 / 预计入账。
"""

GROWTH_BASE = "https://devdata.huaweicloud.com/rest/developer/fwdu/rest/developer/user/hdcommunitysoservice/v1/growth/"

COMMON_HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json",
}

# JS 片段：获取 csrf（从 get-ainfo 响应头）
JS_GET_CSRF = """
(async () => {
  const r = await fetch('https://devdata.huaweicloud.com/api/get-ainfo', {credentials:'include'});
  return r.headers.get('csrf') || '';
})()
"""

# JS 片段：查签到状态
JS_SIGN_STATUS = """
(async () => {
  const csrf = window.__csrf || await (async () => {
    const r = await fetch('https://devdata.huaweicloud.com/api/get-ainfo', {credentials:'include'});
    return r.headers.get('csrf') || '';
  })();
  const hdrs = { ...%s, 'csrf': csrf };
  const r = await fetch('%ssign', {method:'GET', credentials:'include', headers:hdrs});
  return await r.text();
})()
""" % (json.dumps(COMMON_HEADERS), GROWTH_BASE)

# JS 片段：执行签到（POST，参数名 account_name，下划线）
JS_SIGN_DO = """
(async () => {
  const csrf = window.__csrf || await (async () => {
    const r = await fetch('https://devdata.huaweicloud.com/api/get-ainfo', {credentials:'include'});
    return r.headers.get('csrf') || '';
  })();
  const hdrs = { ...%s, 'csrf': csrf };
  const r = await fetch('%ssign', {
    method:'POST', credentials:'include', headers:hdrs,
    body: JSON.stringify({account_name: window.__accountName || 'hid__-fjge2uv_5bvm7'})
  });
  return await r.text();
})()
""" % (json.dumps(COMMON_HEADERS), GROWTH_BASE)

# JS 片段：查积分
JS_BEANS = """
(async () => {
  const csrf = window.__csrf || await (async () => {
    const r = await fetch('https://devdata.huaweicloud.com/api/get-ainfo', {credentials:'include'});
    return r.headers.get('csrf') || '';
  })();
  const hdrs = { ...%s, 'csrf': csrf };
  const r = await fetch('%sbonus-beans', {method:'GET', credentials:'include', headers:hdrs});
  return await r.text();
})()
""" % (json.dumps(COMMON_HEADERS), GROWTH_BASE)

# JS 片段：查全量任务列表（17 个，顶层 QueryMissionDtoList）
JS_MISSIONS = """
(async () => {
  const csrf = window.__csrf || await (async () => {
    const r = await fetch('https://devdata.huaweicloud.com/api/get-ainfo', {credentials:'include'});
    return r.headers.get('csrf') || '';
  })();
  const hdrs = { ...%s, 'csrf': csrf };
  const r = await fetch('%smission/query-mission-list-by-condition?status=all&page_no=1&page_size=50', {
    method:'POST', credentials:'include', headers:hdrs,
    body: JSON.stringify({status:'all',page_no:1,page_size:50})
  });
  return await r.text();
})()
""" % (json.dumps(COMMON_HEADERS), GROWTH_BASE)

# DAILY 任务清单（任务名, 积分, 入口, 备注）
DAILY_TASKS = [
    ("每日签到", 10, "growth/sign", "接口自动化"),
    ("码道智能问答", 30, "developer.huaweicloud.com/codeartsco.html?source=...", "浏览器对话，零门槛"),
    ("每日使用 AI Shell", 30, "华为云 AI Shell 对话框", "浏览器对话，未验证是否仍有效"),
    ("给 AI 办公代码仓提 Issue", 60, "gitcode.com/agent-best-practices/Prompt_to_Premiere/issues/new", "每天可提一次"),
    ("展览馆发布作品", 200, "gallery.developer.huaweicloud.com/gallery/submit-guide", "需技能包管线，不可一口气跑完"),
    ("每日发布文章", 60, "bbs.huaweicloud.com/blogs", "已知平台 bug，可能不入账"),
    ("每日回答问题且被采纳", 60, "bbs.huaweicloud.com/forum", "依赖被采纳，不确定"),
    ("提交建议", 30, "bbs.huaweicloud.com/suggestion", "需预审通过才入账"),
]

WEEKLY_TASKS = [
    ("每周通过一项微认证", 100, "edu.huaweicloud.com/certification/micro/list?grow", "QQ 侧主线 7:40"),
    ("每周实践一个实验", 50, "edu.huaweicloud.com/lab/?grow", "沙箱常资源不足"),
    ("每周体验 AI 开发者空间", 30, "hands-on-agent.developer.huaweicloud.com", "需签名链接进沙箱"),
    ("每周参加开发者活动", 10, "developer.huaweicloud.com/events", "报名即刻到账"),
    ("每周参与开发者赛事", 100, "developer.huaweicloud.com/competition/list", ""),
]

if __name__ == "__main__":
    print("华为云每日积分任务 Checklist（参考版，由 cron agent 通过 browser_exec 执行）")
    print("=" * 60)
    print("DAILY 任务：")
    for name, pts, entry, note in DAILY_TASKS:
        print(f"  ⬜ {name} +{pts} | {entry} | {note}")
    print()
    print("WEEKLY 任务：")
    for name, pts, entry, note in WEEKLY_TASKS:
        print(f"  ⬜ {name} +{pts} | {entry} | {note}")
    print()
    print("输出格式：")
    print("  已做：<任务>+<积分>")
    print("  待做：<任务>（原因：<被采纳等待/资源不足/需用户确认/平台 bug/管线未就绪>）")
    print("  预计入账：<总积分>")
    print("  核对方式：GET growth/bonus-beans 比较前后差值")