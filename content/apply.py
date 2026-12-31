"""Puts what was written in /admin/ into the finished site. Runs on GitHub at every publish: python3 content/apply.py site
content/posts/<id>.json  a new post, or a changed copy of an old article with the same id ({"id":..,"trash":true} takes it off the site)
content/pages/<name>.json  {"path":"about.html","main":"..."} the changed inside of a fixed page
content/sections.json  the categories and the order of the front page (sections.py)
content/img/*  uploaded pictures, served from /up/"""
import json, re, sys, pathlib, shutil, html, traceback
C = pathlib.Path(__file__).resolve().parent; W = pathlib.Path(sys.argv[1]); E = lambda t: html.escape(t or "", quote=True)
rd = lambda p: p.read_text(encoding="utf8"); wr = lambda p, t: p.write_text(t, encoding="utf8")
MARK = "https://rabi-site.example/"
def load(d):
    o = []
    for f in sorted((C / d).glob("*.json")):
        try: o.append(json.loads(rd(f)))
        except Exception: print("skipped, not readable:", f.name)
    return o
posts = [p for p in load("posts") if re.fullmatch(r"[\w-]{1,60}", p.get("id", ""))]; pages = load("pages")
# a YouTube address alone on its line becomes the video itself
YT = re.compile(r'<p[^>]*>(?:\s|&nbsp;|<br\s*/?>)*(?:<a\b[^>]*>)?\s*https?://(?:www\.|m\.)?(?:youtu\.be/|youtube\.com/(?:watch\?(?:[^\s<"]*?(?:&amp;|&))?v=|embed/|shorts/|live/))([\w-]{11})(?![\w-])[^\s<]*\s*(?:</a>)?(?:\s|&nbsp;|<br\s*/?>)*</p>')
for p in posts:
    if p.get("html"): p["html"] = YT.sub(r'<div class="b-vid"><iframe src="https://www.youtube-nocookie.com/embed/\1" title="YouTube" loading="lazy" allowfullscreen></iframe></div>', p["html"])
for p in posts:   # a post with a YouTube video and no picture of its own takes the picture of the video
    m = re.search(r"youtube(?:-nocookie)?\.com/embed/([\w-]{11})", p.get("html") or "")
    if m and not p.get("img"): p["img"] = f"https://i.ytimg.com/vi/{m[1]}/hqdefault.jpg"; p["_yt"] = True
for p in posts:   # a video from his Facebook page (fbvideo.py): its picture gets the play sign too
    if "facebook.com/plugins/video.php" in (p.get("html") or "") and p.get("img"): p["_yt"] = True
import sections, top; sections.before(W, C, posts)   # the categories, set in /admin/
if (C / "img").exists():
    (W / "up").mkdir(exist_ok=True)
    for f in (C / "img").iterdir():
        if f.is_file() and f.name[0] != ".": shutil.copy(f, W / "up" / f.name)
        if f.name.startswith("og-"): shutil.copy(f, W / "og" / f.name[3:])   # a share picture of a fixed page, og-about.jpg
LI = re.compile(r"<li\b(?:(?!</li>).)*</li>", re.S); HR = re.compile(r'href="(?:\.\./)?(?:a/)?([\w-]+)\.html"')
SEC = {}; where = {}
for f in sorted((W / "c").glob("*.html")):
    s = rd(f)
    if '<ul class="l grid">' not in s: continue   # an old address that only forwards
    SEC[f.stem] = html.unescape(re.sub("<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", s, re.S)[1]))
    for li in LI.findall(s):
        m = re.search(r'href="\.\./a/([\w-]+)\.html"', li)
        if m: where[m[1]] = f.stem
SEC = {c["k"]: SEC[c["k"]] for c in sections.CATS}
own = set(re.findall(r'href="a/([\w-]+)\.html"', rd(W / "own.html")))
show = lambda d: "/".join(reversed(d.split("-"))) if re.fullmatch(r"\d{4}-\d\d-\d\d", d or "") else (d or "")
def when(li):
    m = re.search(r"(\d\d)/(\d\d)/(\d{4})", li); return m[3] + m[2] + m[1] if m else ""
def pic(p, r): i = p.get("img") or ""; return i if re.match("https?:", i) else r + i if i else ""
def row(p, r):
    i = pic(p, r); y = (p.get("date") or "")[:4]
    c = f'<img src="{E(i)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">' if i else f'<div class="yr">{y}</div>'
    if p.get("_yt"): c = f'<span class="vd">{c}</span>'   # with the play sign
    return f'<li class="k" data-s="{E(" ".join(p["secs"]))}"><a href="{r}a/{p["id"]}.html">{c}<h3>{E(p["title"])}</h3></a><div class="m">{" · ".join(E(x) for x in (show(p.get("date")), names(p)) if x)}</div></li>'
names = lambda p: "، ".join(SEC[k] for k in p["secs"])   # a post can be in several categories, the first is the main one
def grid(s, ul, items):   # put the items into the page's list, newest first
    i = s.index(ul) + len(ul); j = s.index("</ul>", i); L = LI.findall(s[i:j])
    for p, r in items:
        k = (p.get("date") or "").replace("-", ""); n = next((n for n, x in enumerate(L) if when(x) and when(x) <= k), len(L)); L.insert(n, row(p, r))
    return s[:i] + "".join(L) + s[j:]
words = lambda h: html.unescape(re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h or ""))).strip()
def card(p, old):   # the picture people see when the link is shared: 1000x525, light, on this site
    o = W / f'og/a-{p["id"]}.jpg'; i = p.get("img") or ""
    if old and o.exists() and ("/" + i).split("?")[0] in OLDPIC.get(p["id"], ""): return f"og/{o.name}", 1000, 525
    if i:
        try:
            import io, urllib.request
            from PIL import Image, ImageFilter, ImageOps
            b = urllib.request.urlopen(urllib.request.Request(i, headers={"User-Agent": "rabi-zanist site build"}), timeout=25).read() if re.match("https?:", i) else (W / i).read_bytes()
            m = Image.open(io.BytesIO(b)); m = ImageOps.exif_transpose(m).convert("RGBA"); z = Image.new("RGB", m.size, "white"); z.paste(m, mask=m.split()[3]); w, h = 1000, 525
            if 1.3 < z.width / z.height < 2.7 and z.width >= 500: c = ImageOps.fit(z, (w, h))
            else: c = ImageOps.fit(z, (w, h)).filter(ImageFilter.GaussianBlur(26)); k = ImageOps.contain(z, (w, h)); c.paste(k, ((w - k.width) // 2, (h - k.height) // 2))
            o.parent.mkdir(exist_ok=True); c.save(o, quality=78); return f"og/{o.name}", w, h
        except Exception as e: print("no share card for", p["id"], repr(e)[:150])
    return "og/index.jpg", 1200, 630
OLDPIC = {}; REVOICE = []; live = []; gone = set(); TPL = rd(W / "a/l509.html") if (W / "a/l509.html").exists() else rd(sorted((W / "a").glob("*.html"))[0])
for p in posts:
    if p.get("trash"): gone.add(p["id"]); continue
    try:
        if p.get("sec") not in SEC: p["sec"] = where.get(p["id"], "fizya")
        p["secs"] = list(dict.fromkeys([p["sec"]] + [k for k in p.get("secs") or [] if k in SEC]))
        f = W / f'a/{p["id"]}.html'; old = f.exists(); s = rd(f) if old else TPL; pid = p["id"]; ti = E(p["title"]); tx = words(p.get("html")); de = E(tx[:155]); i = pic(p, "../")
        if old: OLDPIC[pid] = " ".join("/" + x.split("?")[0] for x in re.findall(r'<img src="(?:\.\./)?([^"]+)', s.split('<div class="t">')[0]))
        cd, cw, ch = card(p, old); abs_ = MARK + cd
        vo = re.search(r'<div class="vo".*?</div>(?:<script src="\.\./vo\.js" defer></script>)?', s, re.S) if old else None
        if vo and words(s.split('<div class="t">')[1].split('<div class="rel">')[0]) != words((p.get("html") or "") + " " + (p.get("extra") or "")): REVOICE.append(pid)   # the text was changed: it is read again
        fig = f'<figure><img src="{E(i)}" alt="{E(p.get("cap") or p["title"])}" referrerpolicy="no-referrer" onerror="this.parentNode.remove()">' + (f'<figcaption>{E(p["cap"])}</figcaption>' if p.get("cap") else "") + "</figure>" if i and not p.get("_yt") else ""
        meta = " · ".join(E(x) for x in (p.get("by"), show(p.get("date")), "سەرچاوە: " + p["src"].strip().replace(" · ", "، ") if (p.get("src") or "").strip() else "") if x)
        art = f'<article><h1>{ti}</h1><div class="m">{meta}</div>{vo[0] if vo else ""}{fig}<div class="t">{p.get("html") or ""}</div>{p.get("extra") or ""}'
        a, b = s.index("<article>"), s.index('<div class="rel">'); s = s[:a] + art + s[b:]
        if not old:   # a new page is made from an old one: its related list and address change
            L = [x for x in LI.findall(rd(W / f'c/{p["sec"]}.html'))][:4]; a = s.index('<div class="rel">'); u = s.index("</ul>", a)
            s = s[:a] + f'<div class="rel"><h2>بابەتی تر لە {E(SEC[p["sec"]])}</h2><ul class="l grid">' + "".join(L) + s[u:]
        s = re.sub(r"<title>.*?</title>", lambda m: f"<title>{ti} | حوسێن ڕابی</title>", s, count=1, flags=re.S)
        for k, v in (("description", de), ("og:title", ti), ("og:description", de), ("og:url", MARK + f"a/{pid}.html"), ("og:image", E(abs_)), ("og:image:alt", ti), ("twitter:image", E(abs_)), ("og:image:width", str(cw)), ("og:image:height", str(ch))):
            if v: s = re.sub(rf'(<meta (?:name|property)="{k}" content=")[^"]*', lambda m: m[1] + v, s, count=1)
        s = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m[1] + MARK + f"a/{pid}.html", s, count=1)
        wr(f, s); p["_new"] = not old; p["_text"] = tx; live.append(p)
    except Exception: print("post left out:", p.get("id")); traceback.print_exc()
for i in gone:
    f = W / f"a/{i}.html"
    if f.exists(): f.unlink()
by = {p["id"]: p for p in live}; touched = gone | set(by)
if touched:
    lists = {"own.html"} | {f"c/{k}.html" for k in SEC}
    for f in W.rglob("*.html"):
        n = f.relative_to(W).as_posix(); s = rd(f); r = "../" if "/" in n else ""
        def fix(m):
            h = re.search(r'href="(?:\.\./)?a/([\w-]+)\.html"', m[0]); i = h and h[1]
            if i not in touched: return m[0]
            if i in gone or n in lists: return ""
            if 'class="k"' in m[0]: return row(by[i], r)
            return re.sub(r"<h3>.*?</h3>", lambda _: f'<h3>{E(by[i]["title"])}</h3>', m[0], flags=re.S)
        t = LI.sub(fix, s)
        if n == "own.html": t = grid(t, '<ul class="l grid">', [(p, "") for p in live if p.get("own", p["id"] in own)])
        elif n in lists: t = grid(t, '<ul class="l grid">', [(p, "../") for p in live if f.stem in p["secs"]])
        if t != s: wr(f, t)
    ix = W / "index.html"; s = rd(ix)   # numbers on the front page
    for k in SEC:
        c = len([x for x in LI.findall(rd(W / f"c/{k}.html")) if "/a/" in x]); s = re.sub(rf'(href="c/{k}\.html">(?:(?!</a>).)*?<span>)\d+', lambda m: m[1] + str(c), s, flags=re.S)
    wr(ix, s)
    j = W / "search.json"; F = [x for x in json.loads(rd(j)) if x["i"] not in touched]
    F = [dict(i=p["id"], t=p["title"], h=f'a/{p["id"]}.html', m=" · ".join(x for x in (show(p.get("date")), names(p), p.get("by")) if x)) for p in live] + F; wr(j, json.dumps(F, ensure_ascii=False, separators=(",", ":")))
    for n, keep in (("search-text.json", lambda p: True), ("c/siyaset.json", lambda p: "siyaset" in p["secs"])):
        j = W / n; X = {k: v for k, v in json.loads(rd(j)).items() if k not in touched}; X.update({p["id"]: p["_text"] for p in live if keep(p)}); wr(j, json.dumps(X, ensure_ascii=False, separators=(",", ":")))
    j = W / "data.js"; D = json.loads(rd(j)[len("window.D="):]); D["o"] = [x for x in D.get("o", []) if x[0] not in touched]; D["a"] = [x for x in D["a"] if x[0] not in touched] + [[p["id"], p["title"], int(p["date"][:4]), SEC[p["sec"]], pic(p, "")] for p in live if p.get("img") and p.get("date") and "siyaset" not in p["secs"]]; wr(j, "window.D=" + json.dumps(D, ensure_ascii=False, separators=(",", ":")))
    j = W / "sitemap.xml"; s = rd(j)
    for i in touched: s = re.sub(rf"<url><loc>[^<]*/a/{i}\.html</loc></url>", "", s)
    wr(j, s.replace("</urlset>", "".join(f'<url><loc>{MARK}a/{p["id"]}.html</loc></url>' for p in live) + "</urlset>"))
ED = {"about.html": 1, "books.html": 1, "lectures.html": 1, "interviews.html": 1, "issues.html": 1, "photos.html": 1}
for g in pages:
    if g.get("path") in ED and g.get("main") and not g.get("trash"):
        f = W / g["path"]; s = rd(f); m = re.search(r"(<main\b[^>]*>)(.*?)(</main>)", s, re.S); wr(f, s[:m.start(2)] + g["main"] + s[m.end(2):])
    elif not g.get("trash"):
        try: sections.page(W, TPL, g)
        except Exception: print("page left out:", g.get("path")); traceback.print_exc()
try: import watch; watch.build(W, TPL, MARK)
except Exception: print("interview pages left out"); traceback.print_exc()
# the videos category also lists every older video (interviews and talks), newest first; a video that is a post there is not listed twice
f = W / "c/video.html"
if f.exists() and '<ul class="l grid">' in rd(f):
    s = rd(f); i = s.index('<ul class="l grid">') + len('<ul class="l grid">'); j = s.index("</ul>", i); L = LI.findall(s[i:j]); have = set(re.findall(r"/vi/([\w-]{11})/", s[i:j]))
    for li in LI.findall(rd(W / "interviews.html")):
        m = re.search(r'href="w/([\w-]{11})\.html"', li)
        if m and m[1] not in have: have.add(m[1]); L.append(re.sub(r'\b(href|src)="(w|i|up)/', r'\1="../\2/', li).replace('class="k"', 'class="k" data-s="video"', 1))
    L.sort(key=when, reverse=True); wr(f, s[:i] + "".join(L) + s[j:])
top.NEW = {c["k"]: (c["name"], c["desc"]) for c in sections.CATS if c["slides"]}; top.after(W)
for f in W.rglob("*.html"):   # the category filter over a list knows posts that are in several
    s = rd(f)
    if "e.dataset.s==s.value" in s: wr(f, s.replace("e.dataset.s==s.value", 'e.dataset.s.split(" ").includes(s.value)'))
sections.after(W)
for n, x in (("t.js", rd(C / "vid.js")), ("s.css", ".vd{overflow:hidden}.vpv{position:absolute;inset:0;width:100%;height:100%;border:0;pointer-events:none;z-index:0;transform:scale(1.3)}.vd:has(.vpv)::before,.vd:has(.vpv)::after,.sd:has(.vpv)::before{opacity:0!important}@media (min-width:1000px){[lang=en] .top .w{max-width:1290px}[lang=en] .top nav{column-gap:13px}[lang=en] .top nav a{font-size:15px}.top .w{column-gap:12px}.top nav{column-gap:14px}[lang=en] .top nav{column-gap:11px}:is(.t-k,.t-h,.t-g) .top nav a{padding-inline:5px}:is(.t-k,.t-h,.t-g) .top nav{column-gap:4px}}@media (min-width:1000px) and (max-width:1300px){:is(.t-k,.t-h,.t-g) .top nav a::before{display:none}}")):   # videos play under the mouse
    if x[:40] not in rd(W / n): wr(W / n, rd(W / n) + "\n" + x)
# where a text comes from stands at its end, a web address as a short link
def source(t):
    t = html.unescape(t).strip(); return re.sub(r"https?://[^\s<>«»]+", lambda m: f'<a href="{E(m[0])}" dir="ltr" rel="noopener">{E(re.sub(r"^https?://(www[.])?", "", m[0]).split("/")[0])}</a>', E(t).replace("&amp;", "&") if "://" in t else E(t))
def sources(t):   # one source to a line in /admin/
    L = [x.strip() for x in t.splitlines() if x.strip()]
    return f'<p class="srcn">سەرچاوە: {source(L[0])}</p>' if len(L) == 1 else '<p class="srcn">سەرچاوەکان:' + "".join(f"<span>{n}. {source(x)}</span>" for n, x in enumerate(L, 1)) + "</p>"
for f in (W / "a").glob("*.html"):
    s = rd(f); m = re.search(r'(<article><h1>.*?</h1><div class="m">)([^<]*)(</div>)', s, re.S)
    if not m: continue
    L = m[2].split(" · "); src = next((x for x in L if x.startswith("سەرچاوە:")), None)
    if src and '<div class="rel">' in s or src and "</article>" in s:
        j = s.index('<div class="rel">') if '<div class="rel">' in s else s.index("</article>"); s = s[:j] + sources(src[len("سەرچاوە:"):]) + s[j:]
        wr(f, s[:m.start(2)] + " · ".join(x for x in L if x is not src) + s[m.end(2):])
# voices made on GitHub (content/voice.py): their player goes under the title
VX = C.parent / "voice/index.json"
for i, x in (json.loads(rd(VX)) if VX.exists() else {}).items():
    f = W / f"a/{i}.html"
    if f.exists() and (W / f"v/{i}.mp3").exists():
        s = rd(f); b = f'<div class="vo" data-s="{x["s"]}"><audio controls preload="none" src="../v/{i}.mp3?{x["h"]}"></audio><small>دەنگی دەستکرد: <span dir="ltr">Vekol TTS, Revge, CC BY-NC 4.0</span></small></div><script src="../vo.js" defer></script>'
        n = re.sub(r'<div class="vo".*?</div>(?:<script src="\.\./vo\.js" defer></script>)?', lambda _: b, s, count=1, flags=re.S) if '<div class="vo"' in s else re.sub(r'(<article><h1>.*?</h1><div class="m">.*?</div>)', lambda m: m[1] + b, s, count=1, flags=re.S)
        if n != s: wr(f, n)
# the list the admin page shows
own = set(re.findall(r'href="a/([\w-]+)\.html"', rd(W / "own.html"))); O = []
for k in SEC:
    for li in LI.findall(rd(W / f"c/{k}.html")):
        m = re.search(r'href="\.\./a/([\w-]+)\.html"', li); t = re.search(r"<h3>(.*?)</h3>", li, re.S)
        if m and m[1] in by and by[m[1]]["sec"] != k: continue   # listed once, under its main category
        if m: w = when(li); O.append(dict(id=m[1], t=html.unescape(t[1]) if t else "", d=f"{w[:4]}-{w[4:6]}-{w[6:]}" if w else "", s=k, o=int(m[1] in own), **({"ss": by[m[1]]["secs"]} if m[1] in by and len(by[m[1]]["secs"]) > 1 else {})))
O.sort(key=lambda x: x["d"], reverse=True); import ask; ask.build(W, O, sections.CATS); (W / "admin").mkdir(exist_ok=True)
wr(W / "admin/revoice.json", json.dumps(REVOICE)); wr(W / "admin/index.json", json.dumps(dict(secs=SEC, cats=sections.CATS, home=sections.HOME, nav=sections.NAV, look=sections.CFG["look"], lock=sections.LOCK, posts=O, pages=[dict(p=p, t=html.unescape(re.sub("<[^>]+>", "", (re.search(r"<h1>(.*?)</h1>", rd(W / p), re.S) or [0, p])[1]))) for p in ED] + sections.PAGES), ensure_ascii=False, separators=(",", ":")))
print("admin: posts", len(live), "off", len(gone), "pages", len(pages), "| list", len(O))
# the English side, content/en.py
try: import en; en.build(W, O, live)
except Exception: print("English left out"); traceback.print_exc()
