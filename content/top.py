"""The two news sections at the top of the front page. apply.py calls before() and after() at every publish.
A post belongs to a section when it is chosen under "category" in /admin/."""
import re, json, html
NEW = {"zanistiroj": ("زانستی ڕۆژ", "هەواڵ و بابەتی زانستیی ڕۆژ"), "barudoxiroj": ("بارودۆخی ڕۆژ", "بابەت لەسەر بارودۆخی ڕۆژ")}
MAX = 6   # newest posts shown as slides
LI = re.compile(r"<li\b(?:(?!</li>).)*</li>", re.S)
rd = lambda p: p.read_text(encoding="utf8"); wr = lambda p, t: p.write_text(t, encoding="utf8"); E = lambda t: html.escape(t, quote=True)

def before(W):   # the two section pages, made from the physics page with an empty list
    s = rd(W / "c/fizya.html"); i = s.index('<ul class="l grid">') + len('<ul class="l grid">'); s = s[:i] + s[s.index("</ul>", i):]
    for k, (t, d) in NEW.items():
        f = W / f"c/{k}.html"
        if f.exists(): continue
        x = s.replace("<title>فیزیا |", f"<title>{t} |").replace("<h1>فیزیا</h1>", f"<h1>{t}</h1>").replace('content="فیزیا"', f'content="{t}"').replace("فیزیا لە ئەرشیفی لڤینی زانستی", d)
        wr(f, x.replace("c/fizya.html", f"c/{k}.html").replace("og/c-fizya.jpg", "og/index.jpg"))
    m = W / "sitemap.xml"; s = rd(m)
    for k in NEW:
        u = f"<url><loc>https://rabi-site.example/c/{k}.html</loc></url>"
        if u not in s: s = s.replace("</urlset>", u + "</urlset>")
    wr(m, s)

def items(W, k):
    o = []
    for li in LI.findall(rd(W / f"c/{k}.html")):
        a = re.search(r'href="\.\./(a/[\w-]+\.html)"', li); t = re.search(r"<h3>(.*?)</h3>", li, re.S); p = re.search(r'<img src="([^"]+)"', li); d = re.search(r"\d\d/\d\d/\d{4}", li)
        if a: o.append([a[1], html.unescape(t[1]) if t else "", re.sub(r"^\.\./", "", html.unescape(p[1])) if p else "", d[0] if d else ""])
    return o

def slide(x, n):
    img = f'<img src="{E(x[2])}" alt="" referrerpolicy="no-referrer" onerror="this.remove()"{" loading=lazy" if n else ""}>' if x[2] else ""
    return f'<li{"" if n else " class=on"}><a href="{x[0]}">{img}<div><h3>{E(x[1])}</h3><small>{E(x[3])}</small></div></a></li>'

def after(W):
    box = ""
    for k, (t, d) in NEW.items():
        L = items(W, k)[:MAX]; more = ""
        if not L and k == "zanistiroj":   # until the first post: his own physics and cosmology articles, another few every day
            own = set(re.findall(r'href="(a/[\w-]+\.html)"', rd(W / "own.html")))
            pool = [[*x[:3], "لە ئەرشیفەوە · " + x[3][-4:]] for s in ("fizya", "gerdunnasi") for x in items(W, s) if x[0] in own and x[2]]
            L = pool[:4]; more = '<script type="application/json">' + json.dumps(pool, ensure_ascii=False).replace("</", "<\\/") + "</script>"
        body = f'<ul>{"".join(slide(x, n) for n, x in enumerate(L))}</ul>' if L else '<p class="emp">یەکەم بابەت بەم زووانە لێرە دادەنرێت.</p>'
        box += f'<section class="nw" aria-label="{t}"><div class="nh"><h2><a href="c/{k}.html">{t}</a></h2><div class="nc"></div></div>{body}{more}</section>'
    f = W / "index.html"; s = rd(f)
    if 'class="news"' in s: return
    a = s.index('<section class="tm"'); s = s[:a] + f'<div class="news"><div class="w">{box}</div></div>' + s[a:]
    s = s.replace("</head>", '<link rel="stylesheet" href="top.css?1"></head>', 1).replace("</body>", '<script src="top.js?1" defer></script></body>', 1)
    wr(f, s)
    here = __import__("pathlib").Path(__file__).parent
    for n in ("top.css", "top.js"): wr(W / n, rd(here / n))
    for g in (W / "a").glob("*.html"):   # the first post of a section has nothing to list under it yet
        s = rd(g); n = re.sub(r'(<div class="rel">)<h2>[^<]*</h2><ul class="l grid"></ul>', r"\1", s)
        if n != s: wr(g, n.replace('<div class="rel"></div>', ""))
