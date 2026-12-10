#!/usr/bin/env python3
"""独立 CDP 客户端：让 QQ 侧拥有自己的浏览器标签，不与其它 agent 抢"当前标签页"。

用法：
  python3 cdp.py cookies <port> <out.json> [domain_filter]
  python3 cdp.py import <port> <in.json>
  python3 cdp.py run <port> <url> <script.js>      # 打开 url(后台标签) 并在页内执行 script
  python3 cdp.py eval <port> <url> <expr>
"""
import asyncio, json, os, sys, urllib.request, urllib.parse
import websockets


class CDP:
    def __init__(self, port):
        self.port = port
        self.mid = 0
        self.events = []
        self.sid = None
        self.tid = None

    async def __aenter__(self):
        ver = json.load(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/version"))
        self.ws = await websockets.connect(ver["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def rpc(self, method, params=None, sid=None):
        self.mid += 1
        mid = self.mid
        msg = {"id": mid, "method": method, "params": params or {}}
        if sid or self.sid:
            msg["sessionId"] = sid or self.sid
        await self.ws.send(json.dumps(msg))
        while True:
            raw = await asyncio.wait_for(self.ws.recv(), timeout=120)
            raw = json.loads(raw)
            if raw.get("method"):
                self.events.append(raw)
                if len(self.events) > 400: self.events = self.events[-200:]
            if raw.get("id") == mid:
                if "error" in raw:
                    raise RuntimeError(f"{method}: {raw['error']}")
                return raw.get("result", {})

    async def open(self, url, background=True, reuse=True):
        if reuse:
            try:
                lst = json.load(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/list"))
                pages = [t for t in lst if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
                host = urllib.parse.urlparse(url).netloc
                cand = [t for t in pages if host in (t.get("url") or "")] or pages
                for t in reversed(cand):
                    try:
                        r = await self.rpc("Target.attachToTarget", {"targetId": t["id"], "flatten": True})
                        s = r["sessionId"]
                        await self.rpc("Runtime.enable", None, s)
                        await self.rpc("Page.enable", None, s)
                        await self.rpc("Network.enable", None, s)
                        self.sid = s; self.tid = t["id"]
                        await self.rpc("Page.navigate", {"url": url}, s)
                        return self.tid
                    except Exception as e:
                        print("attach fail:", str(e)[:80])
                        continue
            except Exception as e:
                print("reuse failed:", str(e)[:120])
        r = await self.rpc("Target.createTarget", {"url": url, "background": background})
        self.tid = r["targetId"]
        r = await self.rpc("Target.attachToTarget", {"targetId": self.tid, "flatten": True})
        self.sid = r["sessionId"]
        await self.rpc("Runtime.enable", None, self.sid)
        await self.rpc("Page.enable", None, self.sid)
        await self.rpc("Network.enable", None, self.sid)
        return self.tid

    async def evaluate(self, expr, awaitp=False, retries=2):
        import asyncio as _a
        last = None
        for attempt in range(retries + 1):
            try:
                r = await self.rpc("Runtime.evaluate", {
                    "expression": expr, "returnByValue": True, "awaitPromise": awaitp,
                    "userGesture": True}, self.sid)
                res = r.get("result", {})
                if r.get("exceptionDetails"):
                    return {"__error": r["exceptionDetails"].get("text"), "detail": str(r["exceptionDetails"])[:400]}
                return res.get("value")
            except RuntimeError as e:
                last = e
                await _a.sleep(1.5)
                try:  # 页面可能刚跳转/换了 target → 重新 attach
                    lst = json.load(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/list"))
                    pages = [t for t in lst if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
                    if pages:
                        t = pages[-1]
                        rr = await self.rpc("Target.attachToTarget", {"targetId": t["id"], "flatten": True})
                        self.sid = rr["sessionId"]; self.tid = t["id"]
                        await self.rpc("Runtime.enable", None, self.sid)
                except Exception:
                    pass
        return {"__error": str(last)[:200]}

    async def close(self):
        if self.tid:
            try:
                await self.rpc("Target.closeTarget", {"targetId": self.tid})
            except Exception:
                pass


def cookie_payload(c):
    p = {"name": c["name"], "value": c["value"], "domain": c["domain"], "path": c.get("path", "/")}
    for k, dk in (("expires", "expires"), ("httpOnly", "httpOnly"), ("secure", "secure"), ("sameSite", "sameSite")):
        if c.get(dk) not in (None, ""):
            p[k] = c[dk]
    if c.get("session") and "expires" not in p:
        p.pop("expires", None)
    return p


async def do_cookies(port, out, domfilter):
    async with CDP(port) as c:
        await c.open("https://developer.huaweicloud.com/grow")
        r = await c.rpc("Network.getCookies", {"urls": ["https://developer.huaweicloud.com/",
                                                        "https://auth.huaweicloud.com/",
                                                        "https://edu.huaweicloud.com/",
                                                        "https://connect.huaweicloud.com/",
                                                        "https://data.edu.huaweicloud.com/",
                                                        "https://devdata.huaweicloud.com/"]}, c.sid)
        cks = r.get("cookies", [])
        if domfilter:
            cks = [x for x in cks if domfilter in x["domain"]]
        json.dump(cks, open(out, "w"), ensure_ascii=False)
        print(f"导出 {len(cks)} 个 cookie → {out}")
        print("域:", sorted({x['domain'] for x in cks}))


async def do_import(port, infile):
    cks = json.load(open(infile))
    async with CDP(port) as c:
        await c.open("https://developer.huaweicloud.com/")
        ok = 0
        for ck in cks:
            try:
                await c.rpc("Network.setCookie", cookie_payload(ck), c.sid)
                ok += 1
            except Exception as e:
                print("set fail", ck["name"], e)
        print(f"导入 {ok}/{len(cks)} cookie")
        got = await c.evaluate("document.cookie")
        print("页面可见 cookie:", str(got)[:300])


async def do_run(port, url, script, mode="reuse"):
    src = open(script).read() if os.path.exists(script) else script
    async with CDP(port) as c:
        await c.open(url, reuse=(mode != "new"))
        await asyncio.sleep(1.5)
        out = await c.evaluate(src, awaitp=True)
        print(json.dumps(out, ensure_ascii=False, indent=1)[:12000])


async def do_eval(port, url, expr):
    async with CDP(port) as c:
        await c.open(url)
        await asyncio.sleep(2.0)
        out = await c.evaluate(expr, awaitp=True)
        print(json.dumps(out, ensure_ascii=False, indent=1)[:12000])


async def do_tabs(port, keep):
    """关闭多余标签，只保留 keep 个（keep<=0 全关）"""
    async with CDP(port) as c:
        lst = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list"))
        pages = [t for t in lst if t.get("type") == "page"]
        closed = 0
        for t in pages[max(0, keep):] if keep > 0 else pages:
            try:
                await c.rpc("Target.closeTarget", {"targetId": t["id"]})
                closed += 1
            except Exception as e:
                print("close fail", t.get("url", "")[:50], str(e)[:60])
        print(f"共 {len(pages)} 个标签，关闭 {closed} 个")
        left = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list"))
        for t in [x for x in left if x.get("type") == "page"]:
            print("  保留:", t.get("title", "")[:36], "|", t.get("url", "")[:80])



async def do_click(port, url, text, wait=6.0, selector=None):
    """真实鼠标事件点击文本匹配元素，并收集网络事件"""
    js = """(async () => {
      const sleep = ms => new Promise(r => setTimeout(r, ms));
      for (let i = 0; i < 15; i++) { await sleep(1000); if ((document.body.innerText||'').length > 200) break; }
      const t = %s;
      const sel = %s;
      let best = null;
      const nodes = sel ? [...document.querySelectorAll(sel)] : [...document.querySelectorAll('button, a, div, span, p')];
      nodes.forEach(e => {
        const tx = (e.innerText || '').trim();
        if (!sel && tx !== t) return;
        if (e.children.length > 2) return;
        const r = e.getBoundingClientRect();
        if (r.width < 2 || r.height < 2) return;
        const area = r.width * r.height;
        if (!best || area < best.area) best = { el: e, area, x: r.x + r.width/2, y: r.y + r.height/2, cls: (e.className||'').toString() };
      });
      if (!best) return { found: false };
      best.el.scrollIntoView({ block: 'center' });
      await sleep(400);
      const r2 = best.el.getBoundingClientRect();
      return { found: true, x: Math.round(r2.x + r2.width/2), y: Math.round(r2.y + r2.height/2), cls: best.cls.slice(0,60), tag: best.el.tagName };
    })()""" % (json.dumps(text), json.dumps(selector))
    async with CDP(port) as c:
        await c.open(url)
        await asyncio.sleep(1.0)
        pos = await c.evaluate(js, awaitp=True)
        if not pos or not pos.get("found"):
            print("未找到可点击元素:", text, pos)
            return
        print("点击:", pos)
        for mtype in ("mouseMoved", "mousePressed", "mouseReleased"):
            params = {"type": mtype, "x": pos["x"], "y": pos["y"], "button": "left", "clickCount": 1}
            await c.rpc("Input.dispatchMouseEvent", params, c.sid)
            await asyncio.sleep(0.12)
        await asyncio.sleep(wait)
        urls = []
        for e in c.events:
            if e.get("method") == "Network.requestWillBeSent":
                u = e["params"]["request"]["url"]
                if u not in [x["u"] for x in urls]:
                    urls.append({"u": u[:170], "m": e["params"]["request"]["method"], "pd": str(e["params"]["request"].get("postData"))[:200]})
        print("网络请求:")
        for u in urls: print("  ", u["m"], u["u"], (" | " + u["pd"]) if u["pd"] != "None" else "")
        for e in c.events:
            if e.get("method") == "Target.targetCreated":
                print("  新标签:", str(e["params"]["targetInfo"].get("url"))[:140])
        body = await c.evaluate("document.body.innerText.replace(/\\n+/g,' | ').slice(0,600)")
        print("页面:", body)


async def do_read(port, substr, script):
    """附着到 URL 含 substr 的标签页，只执行脚本不导航"""
    src = open(script).read() if os.path.exists(script) else script
    async with CDP(port) as c:
        lst = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list"))
        pages = [t for t in lst if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
        tgt = None
        for t in pages:
            if substr in (t.get("url") or ""):
                tgt = t; break
        if not tgt:
            print("没有匹配标签:", substr); return
        r = await c.rpc("Target.attachToTarget", {"targetId": tgt["id"], "flatten": True})
        c.sid = r["sessionId"]; c.tid = tgt["id"]
        await c.rpc("Runtime.enable", None, c.sid)
        await c.rpc("Page.enable", None, c.sid)
        out = await c.evaluate(src, awaitp=True)
        print(json.dumps(out, ensure_ascii=False, indent=1)[:14000])


async def do_clickxy(port, substr, script, wait=5.0):
    """script 返回 {x,y} 或数组 [x,y] → 用真实鼠标事件点击该坐标"""
    src = open(script).read() if os.path.exists(script) else script
    async with CDP(port) as c:
        lst = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list"))
        pages = [t for t in lst if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
        tgt = next((t for t in pages if substr in (t.get("url") or "")), None)
        if not tgt:
            print("无匹配标签:", substr); return
        r = await c.rpc("Target.attachToTarget", {"targetId": tgt["id"], "flatten": True})
        c.sid = r["sessionId"]; c.tid = tgt["id"]
        await c.rpc("Runtime.enable", None, c.sid)
        await c.rpc("Page.enable", None, c.sid)
        pos = await c.evaluate(src, awaitp=True)
        if isinstance(pos, list) and len(pos) == 2:
            pos = {"x": pos[0], "y": pos[1]}
        if not isinstance(pos, dict) or "x" not in pos:
            print("坐标无效:", json.dumps(pos, ensure_ascii=False)[:400]); return
        print("点击:", pos)
        for mtype in ("mouseMoved", "mousePressed", "mouseReleased"):
            await c.rpc("Input.dispatchMouseEvent", {"type": mtype, "x": int(pos["x"]), "y": int(pos["y"]), "button": "left", "clickCount": 1}, c.sid)
            await asyncio.sleep(0.12)
        await asyncio.sleep(wait)
        out = await c.evaluate("(() => { const t=(document.body.innerText||'').replace(/\\n{2,}/g,'\\n'); return {tail:t.slice(-400)}; })()", awaitp=True)
        print(json.dumps(out, ensure_ascii=False, indent=1)[:4000])


async def do_clicktab(port, substr, text, wait=6.0, selector=None):
    """在 URL 含 substr 的标签页内点击文本/选择器匹配的���素"""
    js = """(async () => {
      const sleep = ms => new Promise(r => setTimeout(r, ms));
      const t = %s, sel = %s;
      let best = null;
      const nodes = sel ? [...document.querySelectorAll(sel)] : [...document.querySelectorAll('button, a, div, span, p, li')];
      nodes.forEach(e => {
        const tx = (e.innerText || '').trim();
        if (!sel && tx !== t) return;
        if (e.children.length > 3) return;
        const r = e.getBoundingClientRect();
        if (r.width < 3 || r.height < 3) return;
        const area = r.width * r.height;
        if (!best || area < best.area) best = { e, area, cls: (e.className||'').toString().slice(0,50), tag: e.tagName };
      });
      if (!best) return { found: false };
      best.e.scrollIntoView({ block: 'center' });
      await sleep(500);
      const r = best.e.getBoundingClientRect();
      return { found: true, x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2), cls: best.cls, tag: best.tag, text: (best.e.innerText||'').trim().slice(0,30) };
    })()""" % (json.dumps(text), json.dumps(selector))
    async with CDP(port) as c:
        lst = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list"))
        pages = [t for t in lst if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
        tgt = next((t for t in pages if substr in (t.get("url") or "")), None)
        if not tgt:
            print("无匹配标签:", substr); return
        r = await c.rpc("Target.attachToTarget", {"targetId": tgt["id"], "flatten": True})
        c.sid = r["sessionId"]; c.tid = tgt["id"]
        await c.rpc("Runtime.enable", None, c.sid)
        await c.rpc("Page.enable", None, c.sid)
        await c.rpc("Network.enable", None, c.sid)
        pos = await c.evaluate(js, awaitp=True)
        if not pos or not pos.get("found"):
            print("未找到元素:", text, pos); return
        print("点击:", pos)
        for mtype in ("mouseMoved", "mousePressed", "mouseReleased"):
            await c.rpc("Input.dispatchMouseEvent", {"type": mtype, "x": pos["x"], "y": pos["y"], "button": "left", "clickCount": 1}, c.sid)
            await asyncio.sleep(0.12)
        await asyncio.sleep(wait)
        seen = []
        for e in c.events:
            if e.get("method") == "Network.requestWillBeSent":
                rq = e["params"]["request"]; u = rq["url"]
                if any(x in u for x in ("data:", "blob:")): continue
                if u in [x["u"] for x in seen]: continue
                seen.append({"u": u[:150], "m": rq["method"], "pd": str(rq.get("postData"))[:200]})
        print("请求:")
        for x in seen[-14:]: print("  ", x["m"], x["u"], (" | " + x["pd"]) if x["pd"] != "None" else "")
        body = await c.evaluate("document.body.innerText.replace(/\\n+/g,' | ').slice(0,700)")
        print("页面:", body)


async def do_netdump(port, substr, reload=False, wait=8.0):
    """抓某标签页的请求（含 headers），可选重载"""
    async with CDP(port) as c:
        lst = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list"))
        pages = [t for t in lst if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
        tgt = next((t for t in pages if substr in (t.get("url") or "")), None)
        if not tgt:
            print("无匹配标签:", substr); return
        r = await c.rpc("Target.attachToTarget", {"targetId": tgt["id"], "flatten": True})
        c.sid = r["sessionId"]; c.tid = tgt["id"]
        await c.rpc("Runtime.enable", None, c.sid)
        await c.rpc("Network.enable", None, c.sid)
        c.events = []
        if reload == "new":
            r2 = await c.rpc("Target.createTarget", {"url": "https://edu.huaweicloud.com/exam/theory/101743556782290202/prepare", "background": False})
            tid2 = r2["targetId"]
            r3 = await c.rpc("Target.attachToTarget", {"targetId": tid2, "flatten": True})
            c.sid = r3["sessionId"]; c.tid = tid2
            await c.rpc("Runtime.enable", None, c.sid)
            await c.rpc("Network.enable", None, c.sid)
        if reload == "1":
            await c.rpc("Page.reload", {"ignoreCache": False}, c.sid)
        elif reload == "nav":
            await c.rpc("Page.navigate", {"url": tgt.get("url")}, c.sid)
        await asyncio.sleep(wait)
        seen = {}
        for e in c.events:
            if e.get("method") == "Network.requestWillBeSent":
                rq = e["params"]["request"]; u = rq["url"]
                if "data.edu.huaweicloud.com" not in u: continue
                if u in seen: continue
                seen[u] = {"m": rq["method"], "h": rq.get("headers", {}), "pd": str(rq.get("postData"))[:200]}
        print("总事件:", len(c.events), "data.edu 请求:", len(seen))
        allu = []
        for e in c.events:
            if e.get("method") == "Network.requestWillBeSent":
                u = e["params"]["request"]["url"]
                if u not in allu: allu.append(u)
        print("全部请求 URL:")
        for u in allu[:25]: print("   ", u[:120])
        for u, v in seen.items():
            keep = {k: (str(val)[:80]) for k, val in v["h"].items() if k.lower() not in ("accept-encoding", "sec-ch-ua", "user-agent", "accept-language")}
            print(v["m"], u[:130])
            print("   headers:", json.dumps(keep, ensure_ascii=False)[:500])
            if v["pd"] != "None": print("   body:", v["pd"][:200])


async def do_hdr(port, substr, wait=15.0):
    """用 Fetch 域拦截 data.edu 请求，读取真实请求头并放行"""
    async with CDP(port) as c:
        lst = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list"))
        pages = [t for t in lst if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
        tgt = next((t for t in pages if substr in (t.get("url") or "")), None)
        if not tgt:
            print("无匹配标签"); return
        r = await c.rpc("Target.attachToTarget", {"targetId": tgt["id"], "flatten": True})
        c.sid = r["sessionId"]; c.tid = tgt["id"]
        await c.rpc("Runtime.enable", None, c.sid)
        await c.rpc("Fetch.enable", {"patterns": [{"urlPattern": "*data.edu.huaweicloud.com*", "requestStage": "Request"}]}, c.sid)
        c.events = []
        await c.rpc("Page.reload", {"ignoreCache": False}, c.sid)
        n = 0
        t0 = asyncio.get_event_loop().time()
        while n < 6 and (asyncio.get_event_loop().time() - t0) < wait:
            await asyncio.sleep(0.6)
            for e in c.events:
                if e.get("method") == "Fetch.requestPaused":
                    req = e["params"]["request"]
                    keep = {k: str(v)[:70] for k, v in req.get("headers", {}).items() if k.lower() not in ("accept-encoding", "sec-ch-ua", "user-agent", "accept-language", "sec-fetch-site", "sec-fetch-mode", "sec-fetch-dest", "origin", "referer")}
                    print("拦截:", req.get("method"), req.get("url", "")[:120])
                    print("   头:", json.dumps(keep, ensure_ascii=False)[:400])
                    if req.get("postData"): print("   体:", str(req["postData"])[:200])
                    n += 1
                    try:
                        await c.rpc("Fetch.continueRequest", {"requestId": e["params"]["requestId"]}, c.sid)
                    except Exception as ex:
                        print("   放行失败:", str(ex)[:80])
            c.events = [x for x in c.events if not (x.get("method") == "Fetch.requestPaused" and x["params"]["request"].get("url", "").find("data.edu") >= 0)]

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "cookies":
        asyncio.run(do_cookies(int(sys.argv[2]), sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else ""))
    elif mode == "import":
        asyncio.run(do_import(int(sys.argv[2]), sys.argv[3]))
    elif mode == "run":
        asyncio.run(do_run(int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else "reuse"))
    elif mode == "eval":
        asyncio.run(do_eval(int(sys.argv[2]), sys.argv[3], sys.argv[4]))
    elif mode == "click":
        asyncio.run(do_click(int(sys.argv[2]), sys.argv[3], sys.argv[4], 6.0, sys.argv[6] if len(sys.argv) > 6 else None))
    elif mode == "read":
        asyncio.run(do_read(int(sys.argv[2]), sys.argv[3], sys.argv[4]))
    elif mode == "clickxy":
        asyncio.run(do_clickxy(int(sys.argv[2]), sys.argv[3], sys.argv[4], float(sys.argv[5]) if len(sys.argv) > 5 else 5.0))
    elif mode == "clicktab":
        asyncio.run(do_clicktab(int(sys.argv[2]), sys.argv[3], sys.argv[4], 6.0, sys.argv[6] if len(sys.argv) > 6 else None))
    elif mode == "netdump":
        asyncio.run(do_netdump(int(sys.argv[2]), sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "0", 8.0))
    elif mode == "hdr":
        asyncio.run(do_hdr(int(sys.argv[2]), sys.argv[3]))
    elif mode == "tabs":
        asyncio.run(do_tabs(int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 1))
