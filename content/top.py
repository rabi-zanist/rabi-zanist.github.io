"""The big moving picture at the top of the front page: the newest posts of the categories that have "slides" on in /admin/, with their titles under it. The category SCI is the small corner. apply.py fills NEW and calls after() at every publish."""
import re, html
NEW = {}   # address: (name, description)
MAX = 4   # posts on the big picture
SCI = "zanayroj"
LI = re.compile(r"<li\b(?:(?!</li>).)*</li>", re.S)
rd = lambda p: p.read_text(encoding="utf8"); wr = lambda p, t: p.write_text(t, encoding="utf8"); E = lambda t: html.escape(t, quote=True)

def items(W, k):
    o = []
    for li in LI.findall(rd(W / f"c/{k}.html")):
        a = re.search(r'href="\.\./(a/[\w-]+\.html)"', li); t = re.search(r"<h3>(.*?)</h3>", li, re.S); p = re.search(r'<img src="([^"]+)"', li); d = re.search(r"\d\d/\d\d/\d{4}", li)
        if a: o.append([a[1], html.unescape(t[1]) if t else "", re.sub(r"^\.\./", "", html.unescape(p[1])) if p else "", d[0] if d else ""])
    return o

def pic(x, more=""): return f'<img src="{E(x[2])}" alt="" referrerpolicy="no-referrer" onerror="this.remove()"{more}>' if x[2] else ""
day = lambda x: "".join(reversed(x[3].split("/")))

def choose(W):   # the newest post of every category, then the newest of the rest
    L = [(k, n, x) for k in NEW if k != SCI for n, x in enumerate(items(W, k)[:MAX])]
    L = sorted(L, key=lambda q: (q[1] > 0, -int(day(q[2]) or 0)))[:MAX]
    return sorted(L, key=lambda q: -int(day(q[2]) or 0))

def corner(W):
    if SCI not in NEW: return ""
    t = E(NEW[SCI][0]); x = (items(W, SCI) or [None])[0]
    atom = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true"><circle cx="12" cy="12" r="1.6"/><ellipse cx="12" cy="12" rx="9" ry="3.6"/><ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(60 12 12)"/><ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(120 12 12)"/></svg>'
    if not x: return f'<a class="sci" href="c/{SCI}.html"><span class="ring">{atom}</span><span><b>{t}</b><strong>یەکەم زانا بەم زووانە لێرە دادەنرێت.</strong></span></a>'
    return f'<a class="sci" href="{x[0]}"><span class="ring">{atom}{pic(x)}</span><span><b>{t}</b><strong>{E(x[1])}</strong><small>{E(x[3])}</small></span></a>'

def after(W):
    L = choose(W); nm = lambda k: E(NEW[k][0]); on = lambda n: " on" if n == 0 else ""
    S = "".join(f'<div class="sd{on(n)}">{pic(x)}<div class="cap"><a class="ct" href="c/{k}.html">{nm(k)}</a><h2><a href="{x[0]}">{E(x[1])}</a></h2></div></div>' for n, (k, _, x) in enumerate(L))
    T = "".join(f'<a class="hl{on(n)}" href="{x[0]}"><i></i><em>{nm(k)}</em><b>{E(x[1])}</b><small>{E(x[3])}</small></a>' for n, (k, _, x) in enumerate(L))
    P = '<button class="ps" type="button" aria-label="ڕایبگرە"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path class="pa" d="M6 5h4v14H6zM14 5h4v14h-4z"/><path class="pb" d="M7 5v14l12-7z"/></svg></button>'
    if L: box = f'<section class="rot" style="--n:{len(L)}" aria-label="نوێترین بابەتەکان">{S}' + (f'<div class="hls">{T}</div>{P}' if len(L) > 1 else "") + "</section>"
    else: box = '<section class="rot none"><p>یەکەم بابەت بەم زووانە لێرە دادەنرێت.</p></section>'
    f = W / "index.html"; s = rd(f)
    if 'class="news"' in s: return
    if NEW: a = s.index('<section class="tm"'); s = s[:a] + f'<div class="news">{box}{corner(W)}</div>' + s[a:]
    s = s.replace("</head>", '<link rel="stylesheet" href="top.css?5"></head>', 1).replace("</body>", '<script src="top.js?3" defer></script></body>', 1)
    wr(f, s)
    here = __import__("pathlib").Path(__file__).parent
    for n in ("top.css", "top.js"): wr(W / n, rd(here / n))
    for g in (W / "a").glob("*.html"):   # the first post of a section has nothing to list under it yet
        s = rd(g); n = re.sub(r'(<div class="rel">)<h2>[^<]*</h2><ul class="l grid"></ul>', r"\1", s)
        if n != s: wr(g, n.replace('<div class="rel"></div>', ""))
