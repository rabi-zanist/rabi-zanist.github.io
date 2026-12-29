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
CAT = dict(zanistiroj="Science of the Day", barudoxiroj="Affairs of the Day", zanayroj="Scientist of the Day", fizya="Physics", gerdunnasi="Cosmology", tendrusti="Health", jinge="Environment", zewinasi="Geology", zindewerzani="Biology", raport="Reports", ayin="Science and Religion", siyaset="Head in the Clouds blog")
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
    D.mkdir(exist_ok=True); q = D / "queue.json"; Q = set(json.loads(rd(q))) if q.exists() else set(); off = {p["id"] for p in live if p.get("noen")}; IX = []; OK = []
    for p in posts:
        i = p["id"]; f = W / f"a/{i}.html"
        if not (i in Q or re.match(r"n\d{8}", i) and p.get("o")) or i in off or not f.exists(): continue
        s = rd(f); src, m = cut(s); wr(W / f"en/src/{i}.json", json.dumps(src, ensure_ascii=False)); IX.append(dict(i=i, h=src["h"], n=len(src["b"]))); g = D / f"{i}.json"
        if g.exists(): OK.append((p, s, m, json.loads(rd(g))))
    IX.sort(key=lambda x: (not x["i"].startswith("n"),)); wr(W / "en/src/index.json", json.dumps(IX)); r = W / "robots.txt"; t = rd(r)
    if "/en/src/" not in t: wr(r, t.replace("Allow: /\n", "Allow: /\nDisallow: /en/src/\n", 1))
    if not OK: print("English: waiting", len(IX)); return
    pic = lambda s: (re.search(r'<article>.*?<img src="([^"]+)"', s.split('<div class="rel">')[0], re.S) or [0, ""])[1]; show_d = lambda d: f"{int(d[8:10])} {'January February March April May June July August September October November December'.split()[int(d[5:7]) - 1]} {d[:4]}" if len(d) == 10 else ""
    tags = lambda p: [CAT[k] for k in p.get("ss", [p["s"]]) if k in CAT]
    def page(base, path, title, desc, img, main, ku, up):   # a Kurdish page with its frame turned to English
        s = re.sub(r"<html[^>]*>", '<html lang="en" dir="ltr">', base, count=1); s = re.sub(r"<title>.*?</title>", lambda _: f"<title>{E(title)}</title>", s, count=1, flags=re.S)
        for k, v in (("description", desc), ("og:title", title), ("og:description", desc), ("og:url", MARK + path), ("og:image:alt", title), ("og:site_name", NAME)): s = re.sub(rf'(<meta (?:name|property)="{k}" content=")[^"]*', lambda m: m[1] + E(v), s, count=1)
        s = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m[1] + MARK + path, s, count=1); s = re.sub(r'<link rel="alternate" hreflang[^>]*>', "", s); s = s.replace("</head>", f'<link rel="alternate" hreflang="ckb" href="{MARK}{ku}"><link rel="alternate" hreflang="en" href="{MARK}{path}"></head>', 1)
        s = re.sub(r'<header class="top">.*?</header>', lambda _: f'<header class="top"><div class="w"><a class="n" href="{up}en/">{NAME}</a><nav><a href="{up}en/">Articles</a><a href="{up}en/#about">About</a></nav><a class="ib lg" href="{up}{ku}" lang="ckb" hreflang="ckb">کوردی</a></div></header>', s, count=1, flags=re.S)
        s = re.sub(r"<main\b.*?</main>", lambda _: main, s, count=1, flags=re.S); fol = (re.search(r'<p class="ffl">.*?</p>', s, re.S) or [""])[0]
        for a, b in (("پەڕەی فەیسبووک", "Facebook page"), ("فەیسبووک", "Facebook"), ("ئینستاگرام", "Instagram"), ("یوتیوب", "YouTube")): fol = fol.replace(f">{a}<", f">{b}<")
        s = re.sub(r"<footer>.*?</footer>.*", lambda _: f'<footer><div class="w"><p>{NAME} / Hossien Hossieni</p><p>The English texts are automatic translations from Kurdish. <a href="{up}">The full website is in Kurdish</a>.</p>{fol}</div></footer><script src="{up}stats.js?1" defer></script>' + (f'<script src="{up}soc.js?3" defer></script>' if "/a/" in path else "") + "</body></html>", s, count=1, flags=re.S)
        return re.sub(r'(<link rel="stylesheet" href=")(?:\.\./)*', lambda m: m[1] + up, s)
    MARK = re.search(r'<link rel="canonical" href="(https?://[^/]+/)', OK[0][1])[1]; L = []; ids = set()
    for p, s, m, e in OK:
        i = p["id"]; ids.add(i); d = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", re.sub(r"<fig.*?</fig\w+>", "", STAR(e["html"]), flags=re.S)))).strip()[:220]
        note = f'<p class="ennote">{"Translated from Kurdish." if e.get("x") else "Automatic translation from Kurdish. It may contain mistakes."} <a href="../../a/{i}.html" lang="ckb">کوردی</a></p>'
        main = f'<main class="w pg"><article><h1>{E(e["t"])}</h1><div class="m">{E(" · ".join(who(m) + [show_d(p["d"])] + tags(p)))}</div>{note}{deep(STAR(e["html"]))}</article></main>'
        wr(W / f"en/a/{i}.html", page(s, f"en/a/{i}.html", f'{e["t"]} | {NAME}', d, "", main, f"a/{i}.html", "../../"))
        g = pic(s); g = g if g.startswith("http") else re.sub(r"^\.\./", "../", g); L.append(f'<li class="k"><a href="a/{i}.html">' + (f'<img src="{E(g)}" alt="" loading="lazy" referrerpolicy="no-referrer">' if g else "") + f'<h3>{E(e["t"])}</h3></a><div class="m">{E(" · ".join([show_d(p["d"])] + tags(p)))}</div></li>')
    main = f'<main class="w pg"><h1>{NAME}</h1><p id="about">{BIO}</p><h2 class="sub">Articles</h2><ul class="l grid">{"".join(L)}</ul></main>'
    wr(W / "en/index.html", page(rd(W / "photos.html"), "en/", f"{NAME}: physics and science", BIO, "", main, "", "../"))
    j = W / "s.css"; wr(j, rd(j) + rd(C / "en.css")); import zlib; v = format(zlib.crc32(j.read_bytes()), "08x")
    for f in W.rglob("*.html"):   # the EN button on Kurdish pages, and the new address of the style
        r = f.relative_to(W).parts; s = n = rd(f)
        if r[0] in ("m", "admin") or "</nav>" not in s: continue
        if r[0] != "en":
            up = "../" * (len(r) - 1); x = f"en/a/{f.stem}.html" if r[0] == "a" and f.stem in ids else "en/"
            en = f'<a class="ib lg" href="{up}{x}" lang="en" hreflang="en" title="English">EN</a>'   # after the search link: t.js turns the first a.ib of the bar into the search box
            n, k = re.subn(r'(</nav>\s*<a class="ib" href="[^"]*search\.html".*?</a>)', lambda m: m[1] + en, n, count=1, flags=re.S); n = n if k else n.replace("</nav>", "</nav>" + en, 1)
            if x != "en/" or r == ("index.html",): n = n.replace("</head>", f'<link rel="alternate" hreflang="ckb" href="{MARK}{"" if x == "en/" else "a/" + f.name}"><link rel="alternate" hreflang="en" href="{MARK}{x}"></head>', 1)
        n = re.sub(r's\.css\?\w+"', f's.css?{v}"', n)
        if n != s: wr(f, n)
    j = W / "sitemap.xml"; s = rd(j); wr(j, s.replace("</urlset>", "".join(f"<url><loc>{MARK}{x}</loc></url>" for x in ["en/"] + [f"en/a/{i}.html" for i in sorted(ids)]) + "</urlset>"))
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
                if "daily" in t: raise SystemExit(f"the free limit of today is used up, {done} done; the rest comes later")
                print("  again:", e.code, t[:120])
            except Exception as e: print("  again:", repr(e)[:120])
            time.sleep(8 * (k + 1))
    for x in get(f"{HOME}en/src/index.json?{int(time.time())}") or []:
        f = D / f'{x["i"]}.json'; old = json.loads(rd(f)) if f.exists() else {}
        if old.get("x") or old.get("h") == x["h"]: continue
        if time.time() > end: break
        src = get(f'{HOME}en/src/{x["i"]}.json?{x["h"]}')
        if not src or src["h"] != x["h"]: continue
        S = []
        for k, b in enumerate(src["b"]):
            r = get(API, dict(id=x["i"], k=k, h=x["h"]))
            if not r or len(r.get("s", [])) != len(b): S = None; break
            S += r["s"]
        if not S: print("left for later:", x["i"]); continue
        t = re.sub(r"<[^>]+>", "", S[0]).strip(); wr(f, json.dumps(dict(h=x["h"], t=t, html=fill(src["t"], S, src["l"])), ensure_ascii=False, indent=1)); done += 1; print(x["i"], t)
    print("translated:", done)
if __name__ == "__main__" and sys.argv[1:] == ["run"]: run()
