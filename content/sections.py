"""Categories and the order of the front page, as set in /admin/ (written to content/sections.json). apply.py calls before() and after() at every publish.
{"cats": [{"k": address, "name", "desc", "img", "grid": tile on the front page, "menu": in the top menu, "slides": slideshow at the top of the front page}],   the order counts
 "gone": {"old address": "where its posts went"}, "move": {"post id": {"s": category, "at": time in ms}}, "home": [{"id", "name", "off"}]}
In "home" an id "cat-<address>" is a row of the newest posts of that category, and "txt-<number>" is a block with its own "html" ("bg", "pad" and "bgi" are its background, height and background picture).
"nav": [{"h": address, "name", "off"}] the top menu; "look": {"t","f","z","d"} the look a new visitor sees"""
import json, re, html
rd = lambda p: p.read_text(encoding="utf8"); wr = lambda p, t: p.write_text(t, encoding="utf8"); E = lambda t: html.escape(t or "", quote=True)
LI = re.compile(r"<li\b(?:(?!</li>).)*</li>", re.S); KEY = re.compile(r"[a-z0-9][a-z0-9-]{0,40}"); UL = '<ul class="l grid">'; SITE = "https://rabi-site.example/"
NOAI = {"siyaset", "barudoxiroj"}   # political: the question box does not read them unless this is changed in /admin/
LOCK = ["fizya", "siyaset"]   # new posts fall back to the first; the second has its own text search
NEWS = {"zanistiroj": ("زانستی ڕۆژ", "هەواڵ و بابەتی زانستیی ڕۆژ"), "barudoxiroj": ("بارودۆخی ڕۆژ", "بابەت لەسەر بارودۆخی ڕۆژ"),
        "zanayroj": ("زانای ڕۆژ", "ژیان و کاری زانایان")}   # the last one is the small corner on the big picture (top.py)
CATS = []; HOME = []; NAV = []; PAGES = []; CFG = {}
aid = lambda li: (m := re.search(r'href="(?:\.\./)?a/([\w-]+)\.html"', li)) and m[1]
def when(li): m = re.search(r"(\d\d)/(\d\d)/(\d{4})", li); return m[3] + m[2] + m[1] if m else ""
dump = lambda j, x, pre="": wr(j, pre + json.dumps(x, ensure_ascii=False, separators=(",", ":")))
def read(C):
    try: c = json.loads(rd(C / "sections.json"))
    except FileNotFoundError: c = {}
    except Exception: print("sections.json is not readable, left out"); c = {}
    c["cats"] = [x for x in c.get("cats", []) if KEY.fullmatch(x.get("k", "")) and (x.get("name") or "").strip()]
    for k in ("gone", "move"): c[k] = c.get(k) or {}
    c["home"] = c.get("home") or []; c["nav"] = [n for n in c.get("nav") or [] if n.get("h")]
    c["look"] = {k: v for k, v in (c.get("look") or {}).items() if k in ("t", "f", "z", "d") and re.fullmatch(r"[a-z0-9]?", str(v))}; return c
def last(k):   # a removed category can point to one that was removed later
    for _ in range(50):
        if k not in CFG["gone"]: break
        k = CFG["gone"][k]
    return k if any(c["k"] == k for c in CATS) else "fizya"
def make(W, k):   # a new category page, made from the physics page with an empty list
    s = rd(W / "c/fizya.html"); i = s.index(UL) + len(UL); s = s[:i] + s[s.index("</ul>", i):]
    wr(W / f"c/{k}.html", s.replace("c/fizya.html", f"c/{k}.html"))
def name(W, k, n, d):
    f = W / f"c/{k}.html"; s = rd(f); n, d = E(n), E(d or n)
    for r, v in ((r"(<title>)[^|<]*?(?= \||</title>)", n), (r"(<h1>)[^<]*", n), (r'(<meta property="og:title" content=")[^"]*', n), (r'(<meta property="og:image:alt" content=")[^"]*', n), (r'(<meta name="description" content=")[^"]*', d), (r'(<meta property="og:description" content=")[^"]*', d)): s = re.sub(r, lambda m: m[1] + v, s, count=1)
    wr(f, re.sub(r"og/c-[\w-]+\.jpg", "og/index.jpg", s))   # the ready share picture has the old name drawn on it
def before(W, C, posts):
    global CFG; CFG = read(C); CATS.clear(); ix = rd(W / "index.html"); P = {}
    for f in sorted((W / "c").glob("*.html")):
        s = rd(f)
        if UL not in s: continue
        g = lambda r: html.unescape((re.search(r, s) or [0, ""])[1])
        t = re.search(rf'<li><a href="c/{f.stem}\.html"><img src="([^"]+)"', ix)
        P[f.stem] = dict(k=f.stem, name=g(r"<h1>([^<]*)"), desc=g(r'<meta name="description" content="([^"]*)'), img=html.unescape(t[1]) if t else "", grid=bool(t), menu=f'href="c/{f.stem}.html"' in re.search(r"<nav>.*?</nav>", ix, re.S)[0], slides=f.stem == "ayin")
    old = {k: v["name"] for k, v in P.items()}
    pos = {k: i for i, k in enumerate(re.findall(r'<li><a href="c/([\w-]+)\.html"><img', ix))}
    base = [dict(k=k, name=t, desc=d, img="", grid=False, menu=False, slides=True) for k, (t, d) in NEWS.items() if k not in P] + sorted(P.values(), key=lambda c: pos.get(c["k"], 99))
    for k in LOCK: CFG["gone"].pop(k, None)
    have = {c["k"] for c in CFG["cats"]}; seen = set()
    for c in CFG["cats"] + [b for b in base if b["k"] not in have]:
        if c["k"] in CFG["gone"] or c["k"] in seen: continue
        seen.add(c["k"]); CATS.append({x: c.get(x, "") for x in ("k", "name", "desc", "img")} | {x: bool(c.get(x)) for x in ("grid", "menu", "slides")} | {"ai": bool(c.get("ai", c["k"] not in NOAI))})
    for c in CATS:
        new = c["k"] not in P
        if new: make(W, c["k"])
        if new or c["name"] != P[c["k"]]["name"] or c["desc"] != P[c["k"]]["desc"]: name(W, c["k"], c["name"], c["desc"])
    N = {c["k"]: c["name"] for c in CATS}
    for p in posts:
        more = [last(k) for k in p.get("secs") or [] if k != p.get("sec")]
        m = CFG["move"].get(p["id"])
        if m and m.get("at", 0) > (p.get("at") or 0): p["sec"] = m.get("s")
        if p.get("sec"): p["sec"] = last(p["sec"])
        p["secs"] = more
    # where each article was and where it is now
    row = {}; was = {}; now = {}
    for k in P:
        for li in LI.findall(rd(W / f"c/{k}.html")):
            i = aid(li)
            if i: row[i] = li; was[i] = k; m = CFG["move"].get(i); now[i] = last(m["s"] if m and m.get("s") else k)
    ch = {i for i in was if was[i] != now[i] or old[was[i]] != N[now[i]]}; mv = {i for i in ch if was[i] != now[i]}
    def fix(li, i):
        a, b = E(old[was[i]]), E(N[now[i]])
        li = re.sub(r'data-s="[^"]*"', f'data-s="{now[i]}"', li, count=1)
        return li.replace(f" · {a}</div>", f" · {b}</div>").replace(f"<small>{a} · ", f"<small>{b} · ")
    for k in set(P) | set(N):   # the lists of the categories themselves
        f = W / f"c/{k}.html"; s = rd(f); i = s.index(UL) + len(UL); j = s.index("</ul>", i)
        L = [x for x in LI.findall(s[i:j]) if aid(x) not in mv]
        for x in sorted((q for q in mv if now[q] == k), key=lambda q: when(row[q])):
            d = when(row[x]); n = next((n for n, y in enumerate(L) if when(y) <= d), len(L)); L.insert(n, row[x])
        wr(f, s[:i] + "".join(L) + s[j:])
    for k, t in CFG["gone"].items():
        if KEY.fullmatch(k): t = last(k); wr(W / f"c/{k}.html", f'<!DOCTYPE html><html lang="ckb" dir="rtl"><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url={t}.html"><title>{E(N[t])}</title><a href="{t}.html">{E(N[t])}</a></html>')
    if ch:
        for f in W.rglob("*.html"):
            s = rd(f); t = LI.sub(lambda m: fix(m[0], i) if (i := aid(m[0])) in ch else m[0], s)
            if f.parent.name == "a" and f.stem in ch and '<div class="rel">' in t:
                a = t.index('<div class="rel">'); b = t.index("</ul>", a); k = now[f.stem]; h = f'<div class="rel"><h2>بابەتی تر لە {E(N[k])}</h2>{UL}'
                if f.stem in mv: t = t[:a] + h + "".join([fix(x, aid(x)) if aid(x) in ch else x for x in LI.findall(rd(W / f"c/{k}.html")) if aid(x) not in (None, f.stem)][:4]) + t[b:]
                else: t = t[:a] + re.sub(r'<div class="rel"><h2>[^<]*</h2><ul class="l grid">', lambda _: h, t[a:b]) + t[b:]
            if t != s: wr(f, t)
        j = W / "search.json"; X = json.loads(rd(j))
        for x in X:
            if x["i"] in ch: x["m"] = " · ".join(N[now[x["i"]]] if y == old[was[x["i"]]] else y for y in x["m"].split(" · "))
        dump(j, X)
        j = W / "data.js"; D = json.loads(rd(j)[len("window.D="):]); A = D["a"] + D.get("o", [])
        for x in A:
            if x[0] in ch: x[3] = N[now[x[0]]]
        pol = {i for i in now if now[i] == "siyaset"}; D["a"] = [x for x in A if x[0] not in pol]; D["o"] = [x for x in A if x[0] in pol]; dump(j, D, "window.D=")
        if any("siyaset" in (was[i], now[i]) for i in mv):
            j = W / "c/siyaset.json"; T = json.loads(rd(W / "search-text.json")); O = json.loads(rd(j)); dump(j, {i: O.get(i) or T.get(i, "") for i in pol})
    m = W / "sitemap.xml"; s = rd(m)
    for k in CFG["gone"]: s = s.replace(f"<url><loc>{SITE}c/{k}.html</loc></url>", "")
    for k in N:
        u = f"<url><loc>{SITE}c/{k}.html</loc></url>"
        if u not in s: s = s.replace("</urlset>", u + "</urlset>")
    wr(m, s); print("sections:", len(CATS), "| removed", len(CFG["gone"]), "| articles moved", len(mv), "renamed", len(ch) - len(mv))
# the order of the front page while none is set in the admin: new posts, ways into the archive, then books and the rest
IDS = [("news", 'class="news"'), ("secs", 'class="secg"'), ("tm", 'id="tm"'), ("bs", 'class="bs"'), ("mgs", 'class="mgs"'), ("mos", 'id="mos"'), ("sip", 'class="sipb"')]
def after(W):
    rows = {c["k"]: [x for x in LI.findall(rd(W / f'c/{c["k"]}.html')) if aid(x) or c["k"] == "video"] for c in CATS}
    f = W / "index.html"; s = rd(f); g = ""
    for c in CATS:
        if not c["grid"]: continue
        i = E(c["img"]) or next((re.sub(r"^\.\./", "", m[1]) for x in rows[c["k"]] if (m := re.search(r'<img src="([^"]+)"', x))), "")
        g += f'<li><a href="c/{c["k"]}.html">' + (f'<img src="{i}" alt="" loading="lazy" referrerpolicy="no-referrer">' if i else "") + f'<div>{E(c["name"])}<span>{len(rows[c["k"]])} وتار</span></div></a></li>'
    s = re.sub(r'(<ul class="secg">).*?(</ul>)', lambda m: m[1] + g + m[2], s, count=1, flags=re.S)
    # the big parts of the front page: order, headings, hidden ones
    a = re.search(r"<main[^>]*>", s).end(); b = s.index("</main>"); B = re.split(r'(?=<section class="s[ "]|<section class="tm"|<div class="news">)', s[a:b]); U = {}; rest = B[0]
    for x in B[1:]:
        k = next((k for k, t in IDS if t in x), None)
        if k: U[k] = x
        else: rest += x
    for h in CFG["home"]:   # blocks added in the admin
        k = h.get("id") or ""; c = next((c for c in CATS if k == "cat-" + c["k"]), None)
        if c and rows[c["k"]]:
            L = "".join(x.replace('href="../', 'href="').replace('src="../', 'src="') for x in rows[c["k"]][:8 if h.get("n") == 8 else 4])
            U[k] = f'<section class="s"><div class="w"><div class="hd"><h2>{E(c["name"])}</h2><a href="c/{c["k"]}.html">هەموویان</a></div>{UL}{L}</ul></div></section>'
        elif re.fullmatch(r"txt-\d+", k) and h.get("html"):
            t = f'<div class="hd"><h2>{E(h.get("name"))}</h2></div>' if h.get("name") else ""
            cls = "s" + (f' b-bg-{h["bg"]}' if h.get("bg") in ("n", "a", "r", "d") and not h.get("bgi") else "") + (f' b-p-{h["pad"]}' if h.get("pad") in ("s", "l") else ""); st = ""
            if h.get("bgi"): cls += " b-bg-i"; st = f' style="background-image:linear-gradient(#0009,#0009),url({E(h["bgi"].replace("../up/", "up/")).replace("(", "%28").replace(")", "%29")})"'
            U[k] = f'<section class="{cls}"{st}><div class="w">{t}<div class="t" style="margin:0">{h["html"].replace("../up/", "up/")}</div></div></section>'
    H = {h.get("id"): h for h in CFG["home"]}; order = [h["id"] for h in CFG["home"] if h.get("id") in U]; order = list(dict.fromkeys(order)); miss = [k for k, _ in IDS if k in U and k not in order]
    for k in miss: order.insert(0 if k == "news" else len(order), k)
    if g == "" and "secs" in U: H.setdefault("secs", {}); H["secs"] = {**H["secs"], "off": True}
    HOME.clear(); out = rest; n = 0
    for k in order:
        x = U[k]; h = H.get(k, {}); r = r"(<h1>)([^<]*)" if k == "tm" else r"(<h2>)([^<]*)"; t = re.search(r, x) if k not in ("news", "sip") else None
        nm = (h.get("name") or "").strip() if t else ""
        if nm: x = re.sub(r, lambda m: m[1] + E(nm), x, count=1)
        if k not in ("news", "tm"):
            own = "b-bg-" in x[:80]
            if not h.get("off") and not own: n += 1
            x = re.sub(r'<section class="s(?: alt)?', f'<section id="hs-{k}" class="s{"" if n % 2 or own else " alt"}', x, count=1)
        if h.get("off"): x = re.sub(r"<(section|div)", r'<\1 style="display:none"', x, count=1)   # its scripts still find it
        HOME.append(dict(id=k, name=nm or (html.unescape(t[2]) if t else ""), off=bool(h.get("off")), edit=bool(t)) | {x: h[x] for x in ("html", "n", "bg", "pad", "bgi") if h.get(x)}); out += x
    wr(f, s[:a] + out + s[b:])
    j = W / "s.css"; c = rd(j)   # the drawn icons follow their part, and a new menu entry has one too
    for n, k in ((2, "secs"), (3, "mos"), (4, "mgs"), (5, "bs")): c = c.replace(f"main>section:nth-of-type({n}) h2", f"#hs-{k} h2")
    d = re.search(r'\.top nav a\[href\*="issues\.html"\]\{(--i:[^}]*)\}', c)
    if d and ".top nav a{--i:" not in c: c = c[:d.start()] + ".top nav a{" + d[1] + "}" + c[d.start():]
    if d: c += "\n:is(.t-k,.t-h,.t-g) [id^=hs-cat-] h2,:is(.t-k,.t-h,.t-g) [id^=hs-txt-] h2{" + d[1] + "}"
    b = __import__("pathlib").Path(__file__).parent / "blocks.css"
    if b.exists() and ".b-btn" not in c: c += rd(b)
    wr(j, c)
    opts = re.compile(r'(<select id="s"[^>]*><option value="">[^<]*</option>).*?(</select>)', re.S)
    # the top menu: the site's own entries, then categories and pages that ask for it, before the last one
    D = []
    for m in re.finditer(r'<a href="([^"]+)"[^>]*>(.*?)</a>', re.search(r"<nav>(.*?)</nav>", s, re.S)[1], re.S):
        if not re.match(r"c/", m[1]): D.append((html.unescape(m[1]), html.unescape(m[2])))
    more = [(f'c/{c["k"]}.html', c["name"]) for c in CATS if c["menu"]] + [(p["p"], p["t"]) for p in PAGES if p["menu"]]
    i = next((i for i, d in enumerate(D) if d[0] == "about.html"), len(D)); D[i:i] = more; N = dict(D); NAV.clear(); done = set()
    for n in CFG["nav"]:
        h = n["h"]
        if h in done or not (h in N or re.match(r"https?://", h) and (n.get("name") or "").strip()): continue
        done.add(h); NAV.append(dict(h=h, name=(n.get("name") or "").strip() or N[h], off=bool(n.get("off"))) | {"def": N.get(h, "")})
    for i, (h, t) in enumerate(D):   # entries that came later stand next to their neighbour
        if h in done: continue
        q = next((j for j, x in enumerate(NAV) if i + 1 < len(D) and x["h"] == D[i + 1][0]), len(NAV)); NAV.insert(q, dict(h=h, name=t, off=False) | {"def": t})
    look = json.dumps(CFG["look"], separators=(",", ":")) if any(CFG["look"].values()) else ""
    for f in W.rglob("*.html"):
        s = rd(f); n = re.search(r"<nav>(.*?)</nav>", s, re.S)
        if not n: continue
        me = f.relative_to(W).as_posix(); r = "" if f.parent == W else "../"
        t = s[:n.start(1)] + "".join(f'<a href="{E(x["h"] if x["h"].startswith("http") else r + x["h"])}"{" class=on" if x["h"] == me else ""}>{E(x["name"])}</a>' for x in NAV if not x["off"]) + s[n.end(1):]
        if (o := opts.search(t)):
            have = set(" ".join(re.findall(r'data-s="([\w -]+)"', t)).split()); t = t[:o.end(1)] + "".join(f'<option value="{c["k"]}">{E(c["name"])}</option>' for c in CATS if c["k"] in have) + t[o.start(2):]
        if look: t = t.replace('localStorage.rs||"{}"', f"localStorage.rs||'{look}'", 1).replace("catch(e){rs({})}", f"catch(e){{rs({look})}}", 1)
        if t != s: wr(f, t)
    if look: j = W / "t.js"; wr(j, rd(j).replace('localStorage.rs||"{}"', f"localStorage.rs||'{look}'"))
def page(W, tpl, g):   # a page of his own, made in the admin: p/<name>.html
    if not re.fullmatch(r"p/[a-z0-9][a-z0-9-]*\.html", g.get("path") or "") or not (g.get("title") or "").strip(): return
    ti = E(g["title"].strip()); u = SITE + g["path"]; s = tpl; tx = html.unescape(re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", g.get("main") or ""))).strip(); de = E(tx[:155]) or ti; (W / "p").mkdir(exist_ok=True)
    s = re.sub(r"<main\b.*?</main>", lambda _: f'<main class="w pg">{g.get("main") or ""}</main>', s, count=1, flags=re.S); s = re.sub(r"<title>.*?</title>", lambda _: f"<title>{ti} | حوسێن ڕابی</title>", s, count=1, flags=re.S)
    for k, v in (("description", de), ("og:title", ti), ("og:description", de), ("og:url", u), ("og:image", SITE + "og/index.jpg"), ("og:image:alt", ti), ("twitter:image", SITE + "og/index.jpg"), ("og:image:width", "1200"), ("og:image:height", "630"), ("og:type", "website")): s = re.sub(rf'(<meta (?:name|property)="{k}" content=")[^"]*', lambda m: m[1] + v, s, count=1)
    s = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m[1] + u, s, count=1); s = re.sub(r'<script src="\.\./vo\.js" defer></script>|<script type="application/ld\+json">.*?</script>', "", s, flags=re.S); wr(W / g["path"], s)
    PAGES.append(dict(p=g["path"], t=g["title"].strip(), menu=bool(g.get("menu")), mine=True)); i = g["path"][:-5].replace("/", "-")
    j = W / "sitemap.xml"; wr(j, rd(j).replace("</urlset>", f"<url><loc>{u}</loc></url></urlset>"))
    j = W / "search.json"; X = json.loads(rd(j)); X.insert(0, dict(i=i, t=g["title"].strip(), h=g["path"], m="پەڕە")); dump(j, X)
    j = W / "search-text.json"; X = json.loads(rd(j)); X[i] = tx; dump(j, X)
