"""The slideshows at the top of the front page: one for each category that has "slides" on in /admin/. apply.py fills NEW and calls after() at every publish."""
import re, html
NEW = {}   # address: (name, description)
MAX = 6   # newest posts shown as slides
LI = re.compile(r"<li\b(?:(?!</li>).)*</li>", re.S)
rd = lambda p: p.read_text(encoding="utf8"); wr = lambda p, t: p.write_text(t, encoding="utf8"); E = lambda t: html.escape(t, quote=True)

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
        L = items(W, k)[:MAX]
        body = f'<ul>{"".join(slide(x, n) for n, x in enumerate(L))}</ul>' if L else '<p class="emp">یەکەم بابەت بەم زووانە لێرە دادەنرێت.</p>'
        box += f'<section class="nw" aria-label="{E(t)}"><div class="nh"><h2><a href="c/{k}.html">{E(t)}</a></h2><div class="nc"></div></div>{body}</section>'
    f = W / "index.html"; s = rd(f)
    if 'class="news"' in s: return
    if NEW: a = s.index('<section class="tm"'); s = s[:a] + f'<div class="news"><div class="w">{box}</div></div>' + s[a:]
    s = s.replace("</head>", '<link rel="stylesheet" href="top.css?3"></head>', 1).replace("</body>", '<script src="top.js?2" defer></script></body>', 1)
    wr(f, s)
    here = __import__("pathlib").Path(__file__).parent
    for n in ("top.css", "top.js"): wr(W / n, rd(here / n))
    for g in (W / "a").glob("*.html"):   # the first post of a section has nothing to list under it yet
        s = rd(g); n = re.sub(r'(<div class="rel">)<h2>[^<]*</h2><ul class="l grid"></ul>', r"\1", s)
        if n != s: wr(g, n.replace('<div class="rel"></div>', ""))
