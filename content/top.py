"""The newspaper part at the top of the front page: the first category that has "slides" on in /admin/ is the big story, the others go in the side column. apply.py fills NEW and calls after() at every publish."""
import re, html
NEW = {}   # address: (name, description)
OLD = 3   # earlier posts listed with the newest one
LI = re.compile(r"<li\b(?:(?!</li>).)*</li>", re.S)
rd = lambda p: p.read_text(encoding="utf8"); wr = lambda p, t: p.write_text(t, encoding="utf8"); E = lambda t: html.escape(t, quote=True)

def items(W, k):
    o = []
    for li in LI.findall(rd(W / f"c/{k}.html")):
        a = re.search(r'href="\.\./(a/[\w-]+\.html)"', li); t = re.search(r"<h3>(.*?)</h3>", li, re.S); p = re.search(r'<img src="([^"]+)"', li); d = re.search(r"\d\d/\d\d/\d{4}", li)
        if a: o.append([a[1], html.unescape(t[1]) if t else "", re.sub(r"^\.\./", "", html.unescape(p[1])) if p else "", d[0] if d else ""])
    return o

def pic(x, lazy=True): return f'<img src="{E(x[2])}" alt="" referrerpolicy="no-referrer" onerror="this.remove()"{" loading=lazy" if lazy else ""}>' if x[2] else ""

def part(W, k, name, lead):
    A = items(W, k); L = A[1:1 + OLD]; h = f'<h2><a href="c/{k}.html">{E(name)}</a></h2>'
    if not A: return f'<section class="{"nl" if lead else "nq"}" aria-label="{E(name)}">{h}<p class="emp">یەکەم بابەت بەم زووانە لێرە دادەنرێت.</p></section>'
    x = A[0]; p = f'<a class="np" href="{x[0]}" tabindex="-1" aria-hidden="true">{pic(x, False)}</a>' if x[2] else ""
    t = f'<h3><a href="{x[0]}">{E(x[1])}</a></h3><small>{E(x[3])}</small>'
    old = f'<ul class="o{len(L)}">' + "".join(f'<li><a href="{y[0]}">{pic(y) if lead else ""}<div><h4>{E(y[1])}</h4><small>{E(y[3])}</small></div></a></li>' for y in L) + "</ul>" if L else ""
    more = f'<a class="na" href="c/{k}.html">هەموویان</a>' if len(A) > 1 + OLD else ""
    return f'<section class="{"nl" if lead else "nq"}" aria-label="{E(name)}">{p + h if lead else h + p}{t}{old}{more}</section>'

def after(W):
    P = [part(W, k, t, n == 0) for n, (k, (t, d)) in enumerate(NEW.items())]
    box = "".join(P[:1]) + (f'<div class="nc">{"".join(P[1:])}</div>' if P[1:] else "")
    f = W / "index.html"; s = rd(f)
    if 'class="news"' in s: return
    if NEW: a = s.index('<section class="tm"'); s = s[:a] + f'<div class="news"><div class="w{"" if P[1:] else " one"}">{box}</div></div>' + s[a:]
    s = s.replace("</head>", '<link rel="stylesheet" href="top.css?4"></head>', 1)
    wr(f, s)
    here = __import__("pathlib").Path(__file__).parent
    wr(W / "top.css", rd(here / "top.css"))
    for g in (W / "a").glob("*.html"):   # the first post of a section has nothing to list under it yet
        s = rd(g); n = re.sub(r'(<div class="rel">)<h2>[^<]*</h2><ul class="l grid"></ul>', r"\1", s)
        if n != s: wr(g, n.replace('<div class="rel"></div>', ""))
