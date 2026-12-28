"""Every YouTube interview on interviews.html gets its own page, w/<YouTube id>.html, where the video plays, so nobody has to leave the site. apply.py calls build() at every publish.
A new interview added to that page in /admin/ gets its page by itself. Videos that YouTube does not allow on other sites are in OUT and stay links."""
import re, html, json
OUT = set()
rd = lambda p: p.read_text(encoding="utf8"); wr = lambda p, t: p.write_text(t, encoding="utf8"); E = lambda t: html.escape(t, quote=True)
LI = re.compile(r"<li\b(?:(?!</li>).)*</li>", re.S)
HR = re.compile(r'href="(?:https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?(?:[^"]*?(?:&amp;|&))?v=|live/|shorts/|embed/)|youtu\.be/)|(?:\.\./)?w/)([\w-]{11})(?![\w-])[^"]*"(?: target="[^"]*")?(?: rel="[^"]*")?')
tx = lambda t: " ".join(html.unescape(re.sub("<[^>]+>", " ", t)).split())
def build(W, TPL, SITE):
    f = W / "interviews.html"; s = rd(f); V = []
    def one(m):
        li = m[0]; h = HR.search(li); t = re.search(r"<h3[^>]*>(.*?)</h3>", li, re.S)
        if not h or not t or h[1] in OUT: return li
        li = li[:h.start()] + f'href="w/{h[1]}.html"' + li[h.end():]; d = re.search(r'<div class="m">(.*?)</div>', li, re.S)
        if not any(v[0] == h[1] for v in V): V.append((h[1], tx(t[1]), tx(d[1]) if d else "", li))
        return li
    s = LI.sub(one, s).replace("هەر وێنەیەک دەتباتە سەرچاوەکەی خۆی.", "کلیک لە هەر وێنەیەک بکە و ڤیدیۆکە لێرە لە ماڵپەڕەکەدا ببینە."); wr(f, s)
    if not V: return
    (W / "w").mkdir(exist_ok=True); up = lambda li: li.replace('href="w/', 'href="../w/').replace('src="i/', 'src="../i/').replace('src="up/', 'src="../up/')
    for n, (i, t, m, _) in enumerate(V):
        more = "".join(up(V[(n + k) % len(V)][3]) for k in range(1, min(9, len(V)))); pic = f"https://i.ytimg.com/vi/{i}/hqdefault.jpg"; p = TPL
        art = f'<article><h1>{E(t)}</h1><div class="m">{E(m)}</div><div class="b-vid"><iframe src="https://www.youtube-nocookie.com/embed/{i}?autoplay=1&amp;rel=0&amp;playsinline=1" title="{E(t)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div><p class="wbk"><a href="../interviews.html">هەموو چاوپێکەوتنەکان</a></p>'
        a, b = p.index("<article>"), p.index('<div class="rel">'); p = p[:a] + art + p[b:]; a = p.index('<div class="rel">'); u = p.index("</ul>", a)
        p = p[:a] + '<div class="rel"><h2>چاوپێکەوتنی تر</h2><ul class="l grid ints">' + more + p[u:]
        p = re.sub(r"<title>.*?</title>", lambda _: f"<title>{E(t)} | حوسێن ڕابی</title>", p, count=1, flags=re.S); de = E(f"چاوپێکەوتن لەگەڵ حوسێن ڕابی. {m}")
        for k, v in (("description", de), ("og:title", E(t)), ("og:description", de), ("og:url", f"{SITE}w/{i}.html"), ("og:image", pic), ("og:image:alt", E(t)), ("twitter:image", pic), ("og:image:width", "480"), ("og:image:height", "360")):
            p = re.sub(rf'(<meta (?:name|property)="{k}" content=")[^"]*', lambda m: m[1] + v, p, count=1)
        p = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m[1] + f"{SITE}w/{i}.html", p, count=1)
        wr(W / f"w/{i}.html", p)
    j = W / "search.json"; F = json.loads(rd(j)); have = {x["i"] for x in F}
    wr(j, json.dumps(F + [dict(i=i, t=t, h=f"w/{i}.html", m=" · ".join(x for x in (m, "چاوپێکەوتن") if x)) for i, t, m, _ in V if i not in have], ensure_ascii=False, separators=(",", ":")))
    j = W / "sitemap.xml"; s = rd(j); wr(j, s.replace("</urlset>", "".join(f"<url><loc>{SITE}w/{v[0]}.html</loc></url>" for v in V) + "</urlset>"))
    print("interview pages:", len(V))
