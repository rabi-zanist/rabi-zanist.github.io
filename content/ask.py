"""What the question box reads: the science articles cut into passages. ask.json is searched in the reader's browser, ask/<id>.json is read by the helper on Cloudflare.
Categories with "ai" off in /admin/ are left out. Without the helper's address (API in this file) nothing is added to the site."""
import zlib, json, re, html, pathlib
API = "https://rabi-chat.hossien-hossieni.workers.dev/"; SHOW = True   # False: everything is there but visitors don't see the button yet
FOLLOW = " ".join(f'<a href="{u}" rel="me noopener">{t}</a>' for t, u in (("فەیسبووک", "https://www.facebook.com/hhossieni"), ("پەڕەی فەیسبووک", "https://www.facebook.com/hhossieni2"), ("ئینستاگرام", "https://www.instagram.com/rabihossien/"), ("یوتیوب", "https://www.youtube.com/@hossieni2007"), ("ResearchGate", "https://www.researchgate.net/profile/Hossien-Hossieni"), ("Google Scholar", "https://scholar.google.com/citations?user=h0qgkK0AAAAJ")))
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
def site(W, posts, cats):   # what the site itself holds, read from its own pages at every publish, so the helper can answer "how many books are there"
    main = lambda f: re.search(r"<main\b.*?</main>", rd(W / f), re.S)[0]; tx = lambda s: " ".join(html.unescape(re.sub("<[^>]+>", " ", s)).split()); L = []
    def items(s): return [", ".join(x for x in [tx(re.search(r"<h3.*?</h3>", k, re.S)[0])] + [tx(m) for m in re.findall(r'<div class="m[^"]*">(.*?)</div>', k, re.S)] if x) for k in re.findall(r'<li class="k".*?</li>', s, re.S)]
    n = {}
    for x in posts:
        for k in x.get("ss", [x["s"]]): n[k] = n.get(k, 0) + 1
    L.append(f"The site has {len(posts)} articles. By category: " + "; ".join(f'{c["name"]}: {n[c["k"]]}' for c in cats if n.get(c["k"])) + ".")
    h = re.split(r"<h2\b", main("books.html")); g = [(tx("<h2" + x.split("</h2>")[0]), items(x)) for x in h[1:]]; g = [x for x in g if x[1]]
    L.append(f"Books page «کتێبەکان»: {sum(len(x[1]) for x in g)} books in total. " + " ".join(f"{a} ({len(b)}): " + "; ".join(b) + "." for a, b in g))
    s = main("issues.html"); m = [(tx(a), tx(b)) for a, b in re.findall(r"<span><b>(.*?)</b><span class=\"m\">(.*?)</span>", s, re.S)]
    L.append(f"Magazines page «گۆڤارەکان»: {len(m)} magazines, all edited by Hossein Rabi, to read online: " + "; ".join(f"{a} ({b})" for a, b in m) + ".")
    k = items(main("lectures.html")); L.append(f"University lectures page «وانەکان»: {len(k)} lecture sites: " + "; ".join(k) + ".")
    L.append("Interviews page «چاوپێکەوتنەکان»: " + tx(re.search(r"<p>.*?</p>", main("interviews.html"), re.S)[0]))
    L.append("Magazine archive page «لڤینی زانستی»: " + tx(re.search(r"<p>.*?</p>", main("magazine.html"), re.S)[0]))
    L.append("About page «دەربارە»: " + tx(re.sub(r"<h1.*?</h1>", "", main("about.html"), flags=re.S)))
    wr(W / "ask/site.json", json.dumps(dict(p=L), ensure_ascii=False))
def build(W, posts, cats):
    if not API: return
    ok = {c["k"] for c in cats if c.get("ai", True)}; A = []; (W / "ask").mkdir(exist_ok=True)
    for p in posts:
        if not ok.issuperset(p.get("ss", [p["s"]])): continue   # one political category is enough to leave it out
        P = parts(text(rd(W / f'a/{p["id"]}.html')))
        if P: A.append([p["id"], p["t"], P]); wr(W / f'ask/{p["id"]}.json', json.dumps(dict(t=p["t"], p=P), ensure_ascii=False))
    try: site(W, posts, cats)
    except Exception as e: print("site facts left out:", repr(e)); wr(W / "ask/site.json", '{"p":[]}')
    wr(W / "ask.json", json.dumps(A, ensure_ascii=False, separators=(",", ":"))); wr(W / "chat.js", rd(C / "chat.js").replace("__API__", API)); j = W / "s.css"; s = rd(j)
    r = W / "robots.txt"; t = rd(r)
    if "/ask/" not in t: wr(r, t.replace("Allow: /\n", "Allow: /\nDisallow: /ask/\n", 1))
    if ".rc-btn" not in s: wr(j, s + rd(C / "chat.css") + rd(C / "soc.css"))
    wr(W / "soc.js", rd(C / "soc.js").replace("__API__", API))
    wr(W / "stats.js", rd(C / "stats.js").replace("__API__", API)); q = rd(W / "photos.html"); t = "ئاماری ماڵپەڕ"; de = "ژمارەی سەردانیکەران، نەخشەی وڵاتەکان و بابەتە زۆر خوێنراوەکان"
    q = re.sub(r"<main\b.*?</main>", lambda _: f'<main class="w pg">{rd(C / "stats.html")}</main>', q, count=1, flags=re.S); q = re.sub(r"<title>.*?</title>", f"<title>{t} | حوسێن ڕابی</title>", q, count=1).replace("photos.html", "stats.html")
    for k, v in (("description", de), ("og:title", t), ("og:description", de), ("og:image:alt", t)): q = re.sub(rf'(<meta (?:name|property)="{k}" content=")[^"]*', lambda m: m[1] + v, q, count=1)
    wr(W / "stats.html", q); red = {a[0] for a in A}
    for f in W.rglob("*.html") if SHOW else []:
        d = f.relative_to(W).parts
        if d[0] in ("m", "admin"): continue
        s = rd(f)
        if "</nav>" not in s or "chat.js" in s: continue
        r = "../" * (len(d) - 1); s = re.sub(r'(<footer>.*?)<a href="[^"]*">سەرچاوەی وێنەکان</a>', lambda m: m[1] + f'<a href="{r}photos.html">سەرچاوەی وێنەکان</a> · <a href="{r}stats.html">{t}</a>', s, count=1, flags=re.S).replace("</div></footer>", f'<p class="ffl">{FOLLOW}</p></div></footer>', 1)
        wr(f, s.replace("</body>", f'<script src="{r}chat.js?7" defer{" data-read=1" if d[0] == "a" and f.stem in red else ""}></script><script src="{r}stats.js?1" defer></script>{f'<script src="{r}soc.js?2" defer></script>' if d[0] in ("a", "w") else ""}</body>', 1))
    v = format(zlib.crc32((W / "s.css").read_bytes()), "08x")   # a new address when the look changes, so nobody keeps an old copy
    for f in W.rglob("*.html"):
        s = rd(f); n = re.sub(r's\.css\?\w+"', f's.css?{v}"', s)
        if n != s: wr(f, n)
    print("question box:", len(A), "articles,", sum(len(a[2]) for a in A), "passages")
