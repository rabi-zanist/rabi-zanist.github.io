"""Copies Hossien's own articles from this site to his WordPress blog after each publish (see .github/workflows/wordpress.yml).
One direction only: what is written here goes there. content/wp.json remembers what was sent. The key is the repository secret WP_TOKEN."""
import datetime, hashlib, html, json, os, pathlib, re, sys, time, urllib.error, urllib.request
S = "https://rabi-zanist.github.io/"; BLOG = os.environ.get("WP_API", "https://public-api.wordpress.com/wp/v2/sites/rabizanist.wordpress.com/"); AUTH = os.environ.get("WP_AUTH") or "Bearer " + os.environ.get("WP_TOKEN", "").strip()
LOCAL = os.environ.get("WP_LOCAL"); STATE = pathlib.Path(os.environ.get("WP_STATE", pathlib.Path(__file__).parent / "wp.json")); MOST = 25
OWN = ("نووسینی: حوسێن ڕابی", "ئامادەکردنی: حوسێن ڕابی")   # his own; translations of other writers and other people's articles are not copied
def web(u, data=None, head=None, raw=False, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, data, {"User-Agent": "rabi-zanist-copy/1.0 (https://rabi-zanist.github.io)", **(head or {})}), timeout=60) as r: b = r.read(); return (b, r.headers) if raw else b.decode("utf8")
        except urllib.error.HTTPError as e:
            t = e.read().decode("utf8", "replace")[:300]
            if u.startswith(BLOG) and (e.code in (401, 403) or '"status":401' in t or 'forbidden_status' in t): print("::error::WordPress refused the key (WP_TOKEN):", t); sys.exit(1)
            if e.code < 500 and e.code != 429 or k == tries - 1: raise RuntimeError(f"{e.code} {u} {t}")
        except OSError:
            if k == tries - 1: raise
        time.sleep(4 * (k + 1))
page = lambda p: pathlib.Path(LOCAL, p).read_text(encoding="utf8") if LOCAL else web(f"{S}{p}?c={int(time.time())}")
api = lambda p, d=None: json.loads(web(BLOG + p, json.dumps(d).encode() if d is not None else None, {"Authorization": AUTH, "Content-Type": "application/json"}))
plain = lambda t: html.unescape(re.sub("<[^>]+>", "", t)).strip()
clean = lambda t: re.sub(r' (?:style|class|onerror|referrerpolicy|loading|id)="[^"]*"', "", t)
def block(n, h, a=""): return f"<!-- wp:{n}{a} -->\n{h}\n<!-- /wp:{n} -->"
def blocks(t):
    out = []
    for p in re.split(r"(<p\b[^>]*>.*?</p>|<ul\b.*?</ul>|<ol\b.*?</ol>|<blockquote\b.*?</blockquote>|<h[2-4]\b.*?</h[2-4]>|<figure\b.*?</figure>)", t, flags=re.S):
        if not p.strip(): continue
        n = (re.match(r"<(\w+)", p) or [0, ""])[1]; q = clean(p); yt = re.search(r"(?:youtube(?:-nocookie)?\.com/(?:embed/|watch\?v=)|youtu\.be/|data-yt=\")([\w-]{11})", p)
        if n != "p" and yt: u = "https://www.youtube.com/watch?v=" + yt[1]; out.append(block("embed", f'<figure class="wp-block-embed is-type-video is-provider-youtube wp-block-embed-youtube"><div class="wp-block-embed__wrapper">\n{u}\n</div></figure>', f' {{"url":"{u}","type":"video","providerNameSlug":"youtube","responsive":true}}'))
        elif n == "figure":
            m = re.search(r'<img[^>]*src="([^"]*)"', q); a = re.search(r'alt="([^"]*)"', q); c = re.search(r"<figcaption>(.*?)</figcaption>", q, re.S)
            if m: out.append(block("image", f'<figure class="wp-block-image size-large"><img src="{m[1]}" alt="{a[1] if a else ""}"/>' + (f'<figcaption class="wp-element-caption">{c[1]}</figcaption>' if c else "") + "</figure>", ' {"sizeSlug":"large"}'))
        elif n == "p":
            q = re.sub(r"</?span>", "", q); b = re.sub(r"\s*\n\s*", "<br>", q[q.index(">") + 1:-4].strip())
            if b: out.append(block("paragraph", f"<p>{b}</p>"))
        elif n in ("h2", "h3", "h4"): out.append(block("heading", f'{q[:3]} class="wp-block-heading"{q[3:]}', f' {{"level":{n[1]}}}'))
        else: out.append(block("html", q.strip()))
    return "\n\n".join(out)
small = lambda t: block("paragraph", f'<p class="has-small-font-size">{t}</p>', ' {"fontSize":"small"}')
def article(i, ks, names):
    s = page(f"a/{i}.html"); a = s[s.index("<article>"):s.index("</article>")]; m = re.search(r'<div class="m">(.*?)</div>', a, re.S); by = plain(m[1]); d = re.search(r"(\d\d)/(\d\d)/(\d{4})", by); who = [x for x in by.split(" · ") if ":" in x]
    if "وەرگێڕانی" in by or not who or any(x not in OWN for x in who) or not d: return None
    t = plain(re.search(r"<h1>(.*?)</h1>", a, re.S)[1]); voice = re.search(r'<audio[^>]*src="\.\./(v/[^"]+)"', a)
    a = re.sub(r'<div class="b-vid"><iframe[^>]*?/embed/([\w-]{11})[^>]*></iframe></div>', r'<figure data-yt="\1"></figure>', a.split('<div class="rel">')[0]); a = a.replace(m[0], "", 1); a = re.sub(r'<div class="vo".*?</div>|<script.*?</script>|<h1>.*?</h1>|<article>', "", a, flags=re.S); a = re.sub(r"<div class=\"t\">|</div>", "", a); a = re.sub(r'\b(href|src)="\.\./', rf'\1="{S}', a)
    pic = re.search(r'<img[^>]*src="([^"]+)"', a); b = [small(who[0])]
    if voice: b.append(block("audio", f'<figure class="wp-block-audio"><audio controls src="{S}{voice[1]}" preload="none"></audio><figcaption class="wp-element-caption">دەنگی دەستکرد: Vekol TTS, Revge, CC BY-NC 4.0</figcaption></figure>'))
    b += [blocks(a), small(f'<a href="{S}a/{i}.html">ئەم بابەتە لە ماڵپەڕی حوسێن ڕابی</a>')]
    return dict(title=t, content="\n\n".join(b), day=f"{d[3]}-{d[2]}-{d[1]}", pic=html.unescape(pic[1]) if pic else "", cats=[names[k] for k in ks if names.get(k)])
def picture(u, i):
    b, h = web(u, raw=True); ty = h.get_content_type(); ext = {"image/png": "png", "image/webp": "webp", "image/gif": "gif"}.get(ty, "jpg")
    return json.loads(web(BLOG + "media", b, {"Authorization": AUTH, "Content-Type": ty, "Content-Disposition": f'attachment; filename="{i}.{ext}"'}))["id"]
def run():
    if AUTH == "Bearer ": print("no key yet (repository secret WP_TOKEN): nothing copied"); return
    o = page("own.html"); names = {k: html.unescape(v).strip() for k, v in re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', o)}
    L = {i: k.split() for k, i in re.findall(r'<li class="k" data-s="([^"]*)"><a href="a/([\w-]+)\.html"', o)}; old = json.loads(STATE.read_text(encoding="utf8")) if STATE.exists() else {}
    if len(L) < 100: raise SystemExit("the list of articles looks broken: nothing copied")
    there = {}; n = 1
    while True:
        r = api(f"posts?per_page=100&page={n}&status=publish,draft,private,future&_fields=id,slug"); there.update({p["slug"]: p["id"] for p in r}); n += 1
        if len(r) < 100: break
    C = {html.unescape(c["name"]): c["id"] for c in api("categories?per_page=100&_fields=id,name")}; done = 0
    for i, ks in L.items():
        if done >= MOST: print("the rest next time"); break
        try:
            a = article(i, ks, names)
            if not a: continue
            h = hashlib.sha1(json.dumps(a, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]; w = old.get(i, {})
            if w.get("h") == h: continue
            if i in there and not w: old[i] = dict(h=h, p=a["pic"]); continue   # came with the first import: leave as it is
            for c in a["cats"]:
                if c not in C: C[c] = api("categories", dict(name=c))["id"]
            d = dict(title=a["title"], content=a["content"], categories=[C[c] for c in a["cats"]], status="publish")
            if a["pic"] and w.get("p") != a["pic"]:
                try: d["featured_media"] = picture(a["pic"], i)
                except Exception as e: print("picture:", i, e); a["pic"] = w.get("p", ""); h = ""   # tried again next time
            if i in there: api(f"posts/{there[i]}", d); print("changed:", i, a["title"])
            else:
                t = a["day"] + "T" + (f"{i[9:11]}:{i[11:13]}:00" if re.fullmatch(r"n\d{14}", i) else "10:00:00"); now = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).isoformat()[:19]
                api("posts", dict(d, slug=i, **({"date": t} if t < now else {}))); print("copied:", i, a["title"])
            old[i] = dict(h=h, p=a["pic"]); done += 1
        except Exception as e: print("::warning::", i, e)
    gone = [i for i in old if i not in L and i in there]
    if len(gone) <= 3:   # deleted here: hidden there (a draft), never erased
        for i in gone: api(f"posts/{there[i]}", dict(status="draft")); old.pop(i); print("hidden:", i)
    STATE.write_text(json.dumps(old, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf8"); print("WordPress:", done, "sent,", len(old), "known")
if __name__ == "__main__": run()
