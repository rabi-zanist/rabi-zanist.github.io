"""What the question box reads: the science articles cut into passages. ask.json is searched in the reader's browser, ask/<id>.json is read by the helper on Cloudflare.
Categories with "ai" off in /admin/ are left out. Without the helper's address (API in this file) nothing is added to the site."""
import zlib, json, re, html, pathlib
API = "https://rabi-chat.hossien-hossieni.workers.dev/"; SHOW = True   # False: everything is there but visitors don't see the button yet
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
    wr(W / "stats.js", rd(C / "stats.js").replace("__API__", API)); q = rd(W / "photos.html"); t = "ئاماری ماڵپەڕ"; de = "ژمارەی سەردانیکەران، نەخشەی وڵاتەکان و بابەتە زۆر خوێنراوەکان"
    q = re.sub(r"<main\b.*?</main>", lambda _: f'<main class="w pg">{rd(C / "stats.html")}</main>', q, count=1, flags=re.S); q = re.sub(r"<title>.*?</title>", f"<title>{t} | حوسێن ڕابی</title>", q, count=1).replace("photos.html", "stats.html")
    for k, v in (("description", de), ("og:title", t), ("og:description", de), ("og:image:alt", t)): q = re.sub(rf'(<meta (?:name|property)="{k}" content=")[^"]*', lambda m: m[1] + v, q, count=1)
    wr(W / "stats.html", q); red = {a[0] for a in A}
    for f in W.rglob("*.html") if SHOW else []:
        d = f.relative_to(W).parts
        if d[0] in ("m", "admin"): continue
        s = rd(f)
        if "</nav>" not in s or "chat.js" in s: continue
        r = "../" * (len(d) - 1); s = re.sub(r'(<footer>.*?)<a href="[^"]*">سەرچاوەی وێنەکان</a>', lambda m: m[1] + f'<a href="{r}photos.html">سەرچاوەی وێنەکان</a> · <a href="{r}stats.html">{t}</a>', s, count=1, flags=re.S)
        wr(f, s.replace("</body>", f'<script src="{r}chat.js?5" defer{" data-read=1" if d[0] == "a" and f.stem in red else ""}></script><script src="{r}stats.js?1" defer></script></body>', 1))
    v = format(zlib.crc32((W / "s.css").read_bytes()), "08x")   # a new address when the look changes, so nobody keeps an old copy
    for f in W.rglob("*.html"):
        s = rd(f); n = re.sub(r's\.css\?\w+"', f's.css?{v}"', s)
        if n != s: wr(f, n)
    print("question box:", len(A), "articles,", sum(len(a[2]) for a in A), "passages")
