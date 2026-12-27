"""What the question box reads: the science articles cut into passages. ask.json is searched in the reader's browser, ask/<id>.json is read by the helper on Cloudflare.
Categories with "ai" off in /admin/ are left out. Without the helper's address (API in this file) nothing is added to the site."""
import json, re, html, pathlib
API = "https://rabi-chat.hossien-hossieni.workers.dev/"; SHOW = False   # False: everything is there but visitors don't see the button yet
rd = lambda p: p.read_text(encoding="utf8"); wr = lambda p, t: p.write_text(t, encoding="utf8"); C = pathlib.Path(__file__).resolve().parent
def text(s):
    i = s.find('<div class="t">'); e = min([x for x in (s.find('<p class="srcn">', i), s.find('<div class="rel">', i), s.find("</article>", i)) if x > 0] or [len(s)])
    s = re.sub(r"<(script|style|iframe|figure|table)\b.*?</\1>", " ", s[i:e], flags=re.S) if i >= 0 else ""
    return html.unescape(re.sub("<[^>]+>", " ", s)).split()
def parts(w):   # 130 to 230 words each, cut at the end of a sentence where there is one
    P = []; c = []
    for x in w:
        c.append(x)
        if len(c) >= 230 or len(c) >= 130 and x[-1] in ".؟!:": P.append(" ".join(c)); c = []
    if len(c) > 40 or not P: P.append(" ".join(c))
    elif c: P[-1] += " " + " ".join(c)
    return [x for x in P if len(x) > 60]
def build(W, posts, cats):
    if not API: return
    ok = {c["k"] for c in cats if c.get("ai", True)}; A = []; (W / "ask").mkdir(exist_ok=True)
    for p in posts:
        if p["s"] not in ok: continue
        P = parts(text(rd(W / f'a/{p["id"]}.html')))
        if P: A.append([p["id"], p["t"], P]); wr(W / f'ask/{p["id"]}.json', json.dumps(dict(t=p["t"], p=P), ensure_ascii=False))
    wr(W / "ask.json", json.dumps(A, ensure_ascii=False, separators=(",", ":"))); wr(W / "chat.js", rd(C / "chat.js").replace("__API__", API)); j = W / "s.css"; s = rd(j)
    r = W / "robots.txt"; t = rd(r)
    if "/ask/" not in t: wr(r, t.replace("Allow: /\n", "Allow: /\nDisallow: /ask/\n", 1))
    if ".rc-btn" not in s: wr(j, s + rd(C / "chat.css"))
    for f in W.rglob("*.html") if SHOW else []:
        d = f.relative_to(W).parts
        if d[0] in ("m", "admin"): continue
        s = rd(f)
        if "</nav>" in s and "chat.js" not in s: wr(f, s.replace("</body>", f'<script src="{"../" * (len(d) - 1)}chat.js?1" defer></script></body>', 1))
    print("question box:", len(A), "articles,", sum(len(a[2]) for a in A), "passages")
