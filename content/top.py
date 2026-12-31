"""The moving pictures at the top of the front page, for the categories that have "slides" on in /admin/: one big one on the right with the titles under it, and a small one on the left for each category in SIDE. apply.py fills NEW and calls after() at every publish."""
import re, html
NEW = {}   # address: (name, description)
MAX = 4   # posts on the big picture
SIDE = ["zanayroj", "ayin", "barudoxiroj", "video"]; SMALL = 3   # posts in a small one
LI = re.compile(r"<li\b(?:(?!</li>).)*</li>", re.S)
rd = lambda p: p.read_text(encoding="utf8"); wr = lambda p, t: p.write_text(t, encoding="utf8"); E = lambda t: html.escape(t, quote=True)

def items(W, k):
    o = []
    for li in LI.findall(rd(W / f"c/{k}.html")):
        a = re.search(r'href="\.\./([aw]/[\w-]+\.html)"', li); t = re.search(r"<h3>(.*?)</h3>", li, re.S); p = re.search(r'<img src="([^"]+)"', li); d = re.search(r"\d\d/\d\d/\d{4}", li)
        if a: o.append([a[1], html.unescape(t[1]) if t else "", re.sub(r"^\.\./", "", html.unescape(p[1])) if p else "", d[0] if d else ""])
    return o

def pic(x, more=""): return f'<img src="{E(x[2])}" alt="" referrerpolicy="no-referrer" onerror="this.remove()"{more}>' if x[2] else ""
day = lambda x: "".join(reversed(x[3].split("/")))

def choose(W):   # the newest post of every category, then the newest of the rest
    L = [(k, n, x) for k in NEW if k not in SIDE for n, x in enumerate(items(W, k)[:MAX])]
    L = sorted(L, key=lambda q: (q[1] > 0, -int(day(q[2]) or 0))); seen = set()
    L = [q for q in L if not (q[2][0] in seen or seen.add(q[2][0]))][:MAX]   # a post in two categories is shown once
    return sorted(L, key=lambda q: -int(day(q[2]) or 0))

ATOM = '<svg class="atom" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width=".9" aria-hidden="true"><circle cx="12" cy="12" r="1.5"/><ellipse cx="12" cy="12" rx="10" ry="4"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(60 12 12)"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(120 12 12)"/></svg>'
STOP = '<button class="ps" type="button" aria-label="ڕایبگرە"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path class="pa" d="M6 5h4v14H6zM14 5h4v14h-4z"/><path class="pb" d="M7 5v14l12-7z"/></svg></button>'

def show(L, cls, label, h):   # one moving picture: L is a list of (category, number, post)
    nm = lambda k: E(NEW[k][0]); on = lambda n: " on" if n == 0 else ""
    S = "".join(f'<div class="sd{on(n)}">{pic(x)}<div class="cap"><a class="ct" href="c/{k}.html">{nm(k)}</a><{h}><a href="{x[0]}">{E(x[1])}</a></{h}></div></div>' for n, (k, _, x) in enumerate(L))
    T = "".join(f'<a class="hl{on(n)}" href="{x[0]}"><i></i><em>{nm(k)}</em><b>{E(x[1])}</b><small>{E(x[3])}</small></a>' for n, (k, _, x) in enumerate(L))
    return f'<section class="rot {cls}" style="--n:{len(L)}" aria-label="{label}">{S}' + (f'<div class="hls">{T}</div>{STOP}' if len(L) > 1 else "") + "</section>"

def after(W):
    L = choose(W)
    box = show(L, "big", "نوێترین بابەتەکان", "h2") if L else '<section class="rot big none"><p>یەکەم بابەت بەم زووانە لێرە دادەنرێت.</p></section>'
    side = ""
    for k in SIDE:
        if k not in NEW: continue
        A = [(k, n, x) for n, x in enumerate(items(W, k)[:SMALL])]
        side += show(A, "mini vids" if k == "video" else "mini", E(NEW[k][0]), "h3") if A else f'<section class="rot mini wait">{ATOM if k == "zanayroj" else ""}<div class="cap"><a class="ct" href="c/{k}.html">{E(NEW[k][0])}</a><p>یەکەم بابەت بەم زووانە لێرە دادەنرێت.</p></div></section>'
    f = W / "index.html"; s = rd(f)
    if 'class="news"' in s: return
    if NEW: a = s.index('<section class="tm"'); s = s[:a] + f'<div class="news{"" if side else " one"}">{box}{f'<div class="side">{side}</div>' if side else ""}</div>' + s[a:]
    s = s.replace("</head>", '<link rel="stylesheet" href="top.css?9"></head>', 1).replace("</body>", '<script src="top.js?4" defer></script></body>', 1)
    wr(f, s)
    here = __import__("pathlib").Path(__file__).parent
    for n in ("top.css", "top.js"): wr(W / n, rd(here / n))
    for g in (W / "a").glob("*.html"):   # the first post of a section has nothing to list under it yet
        s = rd(g); n = re.sub(r'(<div class="rel">)<h2>[^<]*</h2><ul class="l grid"></ul>', r"\1", s)
        if n != s: wr(g, n.replace('<div class="rel"></div>', ""))
