"""The English side of the site. build() is called by apply.py at every publish; `python3 content/en.py run` is called by .github/workflows/english.yml.
1. build() cuts every article that should be in English into short pieces and puts them in en/src/ on the site.
2. run asks the helper on Cloudflare (worker route /en, Google's Gemma) for the English of each new or changed article and keeps it in content/en/<id>.json.
3. The next build() makes en/a/<id>.html and en/index.html from those files.
In English: everything Hossien posts in /admin/ (id n...), unless "English translation" is switched off there, and the older articles whose ids are in content/en/queue.json.
A text corrected by hand in /admin/ has "x": 1 and is never translated again."""
import re, html, json, hashlib, pathlib, sys, time
from html.parser import HTMLParser
C = pathlib.Path(__file__).resolve().parent; D = C / "en"; API = "https://rabi-chat.hossien-hossieni.workers.dev/en"; HOME = "https://rabi-zanist.github.io/"
rd = lambda p: p.read_text(encoding="utf8"); wr = lambda p, t: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(t, encoding="utf8")); E = lambda t: html.escape(t, quote=True)
NAME = "Hossien Rabi"; BIO = "Lecturer of physics at the University of Sulaimani, translator and science writer, and former editor-in-chief of two Kurdish science magazines, Zansti Nwe (New Science) and Zansti Dabran."
INL = {"b": "b", "strong": "b", "i": "i", "em": "i", "u": "u", "sub": "sub", "sup": "sup"}; RAWT = {"iframe", "video", "audio", "table", "svg"}; VOID = {"img", "hr", "source", "input"}
KU = re.compile("[\u0620-\u064a\u066e-\u06d5]")
class Cut(HTMLParser):   # self.T: the page as raw html (str) and numbers of pieces of text (int); self.S: the pieces; self.L: links
    def __init__(s): super().__init__(convert_charrefs=True); s.T = []; s.S = []; s.L = []; s.b = ""; s.raw = 0; s.op = []
    def flush(s):
        t = re.sub(r"\s+", " ", s.b).strip(); t = re.sub(r"^(<br>\s*)+|(\s*<br>)+$", "", t).strip(); s.b = ""
        if not re.sub(r"<[^>]+>", "", t).strip(): return
        if KU.search(t): s.T.append(len(s.S)); s.S.append(t)
        else: s.T.append(show(t, s.L))
    def handle_starttag(s, t, a):
        g = s.get_starttag_text()
        if s.raw: s.T.append(g); s.raw += t in RAWT; return
        if t in RAWT: s.flush(); s.T.append(g); s.raw = 1; return
        if t == "br": s.b += "<br>"; return
        if t in INL: s.b += f"<{INL[t]}>"; return
        if t == "a": s.L.append(dict(a).get("href") or ""); s.op.append(len(s.L)); s.b += f"<a{len(s.L)}>"; return
        if t in ("span", "font"): return
        s.flush(); s.T.append(re.sub(r'\s(?:dir|align|alt|title)="[^"]*"|(?:text-align|direction)\s*:[^;"]*;?', "", g))
    def handle_endtag(s, t):
        if s.raw: s.T.append(f"</{t}>"); s.raw -= t in RAWT; return
        if t in INL: s.b += f"</{INL[t]}>"; return
        if t == "a": s.b += f"</a{s.op.pop()}>" if s.op else ""; return
        if t in ("span", "font", "br") or t in VOID: return
        s.flush(); s.T.append(f"</{t}>")
    def handle_data(s, d):
        if s.raw: s.T.append(E(d))
        else: s.b += d.replace("<", "‹").replace(">", "›").replace("\xa0", " ")
STAR = lambda t: re.sub(r"(?<![\w*])\*(?=\S)([^*<>\"]{2,120}?)(?<=\S)\*(?![\w*])", r"<i>\1</i>", t)   # *title* written by the model
def show(t, L):   # a translated piece back to html; only the marks that were sent may come back
    t = html.escape(t, quote=False); t = re.sub(r"(?<![\w*])\*{1,2}(?=\S)([^*<>]{2,120}?)(?<=\S)\*{1,2}(?![\w*])", r"&lt;i&gt;\1&lt;/i&gt;", t); t = re.sub(r"&lt;(/?(?:b|i|u|sub|sup)|br)\s*/?&gt;", r"<\1>", t)
    for k in ("b", "i", "u", "sub", "sup"):
        if t.count(f"<{k}>") != t.count(f"</{k}>"): t = t.replace(f"<{k}>", "").replace(f"</{k}>", "")
    for n, h in enumerate(L, 1):
        a, b = f"&lt;a{n}&gt;", f"&lt;/a{n}&gt;"
        if t.count(a) == 1 == t.count(b) and re.match(r"https?:|mailto:|\.\./|#", h): t = t.replace(a, f'<a href="{E(h)}">').replace(b, "</a>")
    return re.sub(r"&lt;/?a\d*&gt;", "", t).replace("‹", "&lt;").replace("›", "&gt;")
def fill(T, S, L): return "".join(x if isinstance(x, str) else show(S[x], L) for x in T)
def cut(s):   # a finished Kurdish article page -> its pieces
    h1 = html.unescape(re.sub("<[^>]+>", "", re.search(r"<article><h1>(.*?)</h1>", s, re.S)[1])).strip(); a = s.index("<article>"); a = s.index("</h1>", a) + 5
    z = min(x for x in (s.find('<div class="rel">', a), s.find("</article>", a)) if x > 0); m = re.search(r'<div class="m">(.*?)</div>', s[a:z], re.S); b = s[a:z].replace(m[0], "", 1) if m else s[a:z]
    b = re.sub(r'<div class="vo".*?</div>(?:<script[^>]*></script>)?|<script.*?</script>', "", b, flags=re.S); c = Cut(); c.feed(b); c.close(); c.flush()
    S = [h1] + c.S; T = [x if isinstance(x, str) else x + 1 for x in c.T]; B = [[]]; n = 0
    for x in S:
        if n and n + len(x) > 1500: B.append([]); n = 0
        B[-1].append(x); n += len(x)
    return dict(h=hashlib.sha1(json.dumps([S, T, c.L], ensure_ascii=False).encode()).hexdigest()[:16], t=T, l=c.L, b=B), html.unescape(re.sub("<[^>]+>", "", m[1])) if m else ""
def who(m):
    R = []
    for x in m.split(" · "):
        for k, v in (("نووسینی:", "By"), ("ئامادەکردنی:", "Prepared by"), ("وەرگێڕانی:", "Translated into Kurdish by")):
            if x.startswith(k) and "ڕابی" in x: R.append(f"{v} {NAME}")
    return R
def deep(t): return re.sub(r'((?:src|href)=")\.\./', r"\1../../", t)
def build(W, posts, live):
    import en_ui, top, sections   # not needed for run()
    top_name = lambda k: next((c["name"] for c in sections.CATS if c["k"] == k), k)
    D.mkdir(exist_ok=True); q = D / "queue.json"; Q = set(json.loads(rd(q))) if q.exists() else set(); off = {p["id"] for p in live if p.get("noen")}; IX = []; OK = []; T = en_ui.HAND()
    for p in posts:
        i = p["id"]; f = W / f"a/{i}.html"
        if not (i in Q or re.match(r"n\d{8}", i) and (p.get("o") or p.get("s") == "video")) or i in off or not f.exists(): continue
        s = rd(f); src, m = cut(s); wr(W / f"en/src/{i}.json", json.dumps(src, ensure_ascii=False)); IX.append(dict(i=i, h=src["h"], n=len(src["b"]))); g = D / f"{i}.json"
        if g.exists():
            e = json.loads(rd(g)); k = html.unescape(re.sub("<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", s, re.S)[1])); e["t"] = e["t"] if e.get("x") else T.get(re.sub(r"\s+", " ", k).strip(), e["t"]); OK.append((p, s, m, e))
    IX.sort(key=lambda x: (not x["i"].startswith("n"),)); wr(W / "en/src/index.json", json.dumps(IX)); r = W / "robots.txt"; t = rd(r)
    if "/en/src/" not in t: wr(r, t.replace("Allow: /\n", "Allow: /\nDisallow: /en/src/\n", 1))
    if not OK: print("English: waiting", len(IX)); return
    MARK = re.search(r'<link rel="canonical" href="(https?://[^/]+/)', OK[0][1])[1]; ids = {p["id"] for p, *_ in OK}; EN = {f'a/{p["id"]}.html': e["t"] for p, s, m, e in OK}
    show_d = lambda d: f"{int(d[8:10])} {'January February March April May June July August September October November December'.split()[int(d[5:7]) - 1]} {d[:4]}" if len(d) == 10 else ""
    def frame(s, path, ku, title, desc, up):   # the head of a Kurdish page turned to English
        ku = "" if ku == "index.html" else ku; path = "en/" if path == "en/index.html" else path; desc = desc or BIO
        s = re.sub(r"<html[^>]*>", '<html lang="en" dir="ltr">', s, count=1); s = re.sub(r"<title>.*?</title>", lambda _: f"<title>{E(title)}</title>", s, count=1, flags=re.S)
        for k, v in (("description", desc), ("og:title", title), ("og:description", desc), ("og:url", MARK + path), ("og:image:alt", title), ("og:site_name", NAME)): s = re.sub(rf'(<meta (?:name|property)="{k}" content=")[^"]*', lambda m: m[1] + E(v), s, count=1)
        s = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m[1] + MARK + path, s, count=1); s = re.sub(r'<link rel="alternate" hreflang[^>]*>', "", s); s = s.replace("</head>", f'<link rel="alternate" hreflang="ckb" href="{MARK}{ku}"><link rel="alternate" hreflang="en" href="{MARK}{path}"></head>', 1)
        return re.sub(r'(<link rel="stylesheet" href=")(?:\.\./)*', lambda m: m[1] + up, s)
    def news(m):   # the moving pictures, with the articles that are there in English
        if 'class="news"' not in m or not top.NEW: return m
        old = top.items; top.items = lambda W, k: [[x[0], EN[x[0]], x[2], x[3]] for x in old(W, k) if x[0] in EN]
        try:
            L = top.choose(W); box = top.show(L, "big", "نوێترین بابەتەکان", "h2") if L else ""; side = ""
            for k in top.SIDE:
                A = [(k, n, x) for n, x in enumerate(top.items(W, k)[:top.SMALL])] if k in top.NEW else []
                if A: side += top.show(A, "mini", E(top.NEW[k][0]), "h3")
        finally: top.items = old
        a = m.index('<div class="news'); z = m.index('<section id="hs-secs"' if '<section id="hs-secs"' in m else '<section class="tm"'); return m[:a] + f'<div class="news{"" if side else " one"}">{box}{f'<div class="side">{side}</div>' if side else ""}</div>' + m[z:]
    note = f'Most English texts are automatic translations from Kurdish.'
    h1 = lambda s: html.unescape(re.sub("<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", s, re.S)[1])).strip()
    w, whole, body = en_ui.make(W, {en_ui.sq(h1(s)): e["t"] for p, s, m, e in OK}, ids, news, frame, note)
    for p, s, m, e in OK:
        i = p["id"]; src = f"a/{i}.html"; out = "en/" + src; t = STAR(e["html"]); d = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", re.sub(r"<fig.*?</fig\w+>", "", t, flags=re.S)))).strip()[:220]
        says = f'<p class="ennote">{"Translated from Kurdish." if e.get("x") else "Automatic translation from Kurdish. It may contain mistakes."} <a href="../../a/{i}.html" lang="ckb">کوردی</a></p>'
        tags = [en_ui.UI.get(x) or x for x in (w.one(top_name(k)) or "" for k in p.get("ss", [p["s"]])) if x]; r = re.search(r'<div class="rel">.*?(?=</article>|</main>)', s, re.S)
        if r: r = re.sub(r'<li class="k" data-s="[^"]*\bsiyaset\b[^"]*">(?:(?!</li>).)*</li>', "", r[0], flags=re.S); r = body(src, out, r); r = r if "<li" in r else ""
        whole(src, out, f'<main class="w pg art"><article><h1>{E(e["t"])}</h1><div class="m">{E(" · ".join(who(m) + [show_d(p["d"])] + tags))}</div>{says}{deep(t)}{r or ""}</article></main>', f'{e["t"]} | {NAME}', d, f'<script src="../../soc.js?3" defer></script>', s)
    miss = list(w.miss)   # titles and labels without English: one more thing for run() to translate
    if miss:
        B = [["ناونیشانی وتار و بەشەکانی ماڵپەڕەکە"]]; n = 0
        for x in miss:
            if n + len(x) > 250: B.append([]); n = 0
            B[-1].append(x); n += len(x)
        x = dict(h=hashlib.sha1(json.dumps(B, ensure_ascii=False).encode()).hexdigest()[:16], t=[], l=[], b=B); wr(W / "en/src/ui.json", json.dumps(x, ensure_ascii=False)); IX.insert(0, dict(i="ui", h=x["h"], n=len(B))); wr(W / "en/src/index.json", json.dumps(IX))
    print("English: titles waiting", len(miss), sum(map(len, miss)))
    j = W / "s.css"; wr(j, rd(j) + rd(C / "en.css")); import zlib; v = format(zlib.crc32(j.read_bytes()), "08x"); vj = format(zlib.crc32((W / "t.js").read_bytes() + (W / "en/t.js").read_bytes()), "08x")
    for f in W.rglob("*.html"):   # the EN button on Kurdish pages, and the new address of the style
        r = f.relative_to(W).parts; s = n = rd(f)
        if r[0] in ("m", "admin") or "</nav>" not in s: continue
        if r[0] != "en":
            up = "../" * (len(r) - 1); q = "/".join(r); q = "" if q == "index.html" else q; same = (W / "en" / (q or "index.html")).exists(); x = "en/" + q if same else "en/"
            en = f'<a class="ib lg" href="{up}{x}" lang="en" hreflang="en" title="English">EN</a>'   # after the search link: t.js turns the first a.ib of the bar into the search box
            n, k = re.subn(r'(</nav>\s*<a class="ib" href="[^"]*search\.html".*?</a>)', lambda m: m[1] + en, n, count=1, flags=re.S); n = n if k else n.replace("</nav>", "</nav>" + en, 1)
            if same: n = n.replace("</head>", f'<link rel="alternate" hreflang="ckb" href="{MARK}{q}"><link rel="alternate" hreflang="en" href="{MARK}{x}"></head>', 1)
        n = re.sub(r'\bt\.js\?\w+"', f't.js?{vj}"', re.sub(r's\.css\?\w+"', f's.css?{v}"', n))
        if n != s: wr(f, n)
    j = W / "sitemap.xml"; s = rd(j); wr(j, s.replace("</urlset>", "".join(f"<url><loc>{MARK}{x}</loc></url>" for x in sorted(re.sub(r"index\.html$", "", "/".join(f.relative_to(W).parts)) for f in (W / "en").rglob("*.html"))) + "</urlset>"))
    print("English:", len(OK), "articles, waiting", sum(1 for x in IX if not (D / f'{x["i"]}.json').exists()))
def run(minutes=25):
    import urllib.request, urllib.error
    H = {"User-Agent": "Mozilla/5.0 (rabi-zanist english)", "Origin": HOME.rstrip("/"), "Content-Type": "application/json"}; end = time.time() + minutes * 60; done = 0
    def get(u, b=None):
        for k in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, json.dumps(b).encode() if b else None, H), timeout=170) as r: return json.load(r)
            except urllib.error.HTTPError as e:
                t = e.read().decode("utf8", "ignore")
                if "daily" in t: print(f"the free limit of today is used up, {done} done; the rest comes later"); sys.exit(0)
                print("  again:", e.code, t[:120])
            except Exception as e: print("  again:", repr(e)[:120])
            time.sleep(8 * (k + 1))
    for x in get(f"{HOME}en/src/index.json?{int(time.time())}") or []:
        f = D / f'{x["i"]}.json'; old = json.loads(rd(f)) if f.exists() else {}
        if old.get("x") or old.get("h") == x["h"]: continue
        if time.time() > end: break
        src = get(f'{HOME}en/src/{x["i"]}.json?{x["h"]}')
        if not src or src["h"] != x["h"]: continue
        if x["i"] == "ui":
            G = json.loads(rd(f)) if f.exists() else {}
            for k, b in enumerate(src["b"]):
                if time.time() > end: break
                r = get(API, dict(id="ui", k=k, h=x["h"]))
                if r and len(r.get("s", [])) == len(b): G.update({a: re.sub(r"<[^>]+>|\*", "", v).strip() for a, v in list(zip(b, r["s"]))[k == 0:] if v and not KU.search(v)})
            wr(f, json.dumps(G, ensure_ascii=False, indent=0, sort_keys=True)); done += 1; print("titles:", len(G)); continue
        S = []
        for k, b in enumerate(src["b"]):
            r = get(API, dict(id=x["i"], k=k, h=x["h"]))
            if not r or len(r.get("s", [])) != len(b): S = None; break
            S += r["s"]
        if not S: print("left for later:", x["i"]); continue
        t = re.sub(r"<[^>]+>", "", S[0]).strip(); wr(f, json.dumps(dict(h=x["h"], t=t, html=fill(src["t"], S, src["l"])), ensure_ascii=False, indent=1)); done += 1; print(x["i"], t)
    print("translated:", done)
if __name__ == "__main__" and sys.argv[1:] == ["run"]: run()
