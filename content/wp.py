"""Keeps a full second copy of the articles of this site on his WordPress blog after each publish (see .github/workflows/wordpress.yml).
One direction only: what is written here goes there. content/wp.json remembers what was sent. The key is the repository secret WP_TOKEN."""
import datetime, hashlib, html, json, os, pathlib, re, sys, time, urllib.error, urllib.request
S = "https://rabi-zanist.github.io/"; BLOG = os.environ.get("WP_API", "https://public-api.wordpress.com/rest/v1.1/sites/rabizanist.wordpress.com/"); AUTH = os.environ.get("WP_AUTH") or "Bearer " + os.environ.get("WP_TOKEN", "").strip()
LOCAL = os.environ.get("WP_LOCAL"); STATE = pathlib.Path(os.environ.get("WP_STATE", pathlib.Path(__file__).parent / "wp.json")); MOST = 25
key = lambda u: "p-" + hashlib.sha1(u.encode()).hexdigest()[:14]   # the name of a picture in the WordPress library: the same address always gives the same name
def web(u, data=None, head=None, raw=False, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, data, {"User-Agent": "rabi-zanist-copy/1.0 (https://rabi-zanist.github.io)", **(head or {})}), timeout=60) as r: b = r.read(); return (b, r.headers) if raw else b.decode("utf8")
        except urllib.error.HTTPError as e:
            t = e.read().decode("utf8", "replace")[:300]
            if u.startswith(BLOG) and (e.code in (401, 403) or '"status":401' in t or 'forbidden_status' in t): print("::error::WordPress refused the key (WP_TOKEN):", e.code, u.split("?")[0], t); sys.exit(1)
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
TO = {"index": "/", "own": "/", "magazine": "/category/lvinzanisti/", "books": "/books/", "issues": "/issues/", "lectures": "/lectures/", "interviews": "/interviews/", "about": "/about/", "papers": "/papers/", "photos": "/photos/"}
def inside(u):   # an address on this site -> the same thing on the blog
    u = re.sub(r"^(?:\.\./)+|^" + re.escape(S), "", u); m = re.match(r"(a|c|w|m)/([\w-]+)\.html", u) or re.match(r"()([\w-]+)\.html", u)
    if not m: return S + u
    return {"a": "/?name=" + m[2], "c": f"/category/{m[2]}/", "w": f"/interviews/w-{m[2].lower()}/".replace("--", "-"), "m": f"/issues/{m[2].lower().replace('_', '-')}/"}.get(m[1]) or (TO.get(m[2]) + ("#" + u.split("#")[1] if "#" in u else "") if m[2] in TO else "/?name=" + m[2])
def local(t):   # links inside the text; pictures stay as marks {{address}} until they are in the library
    t = re.sub(r'\bhref="((?!https?:|#|mailto:)[^"]+|' + re.escape(S) + r'[^"]*\.html[^"]*)"', lambda m: f'href="{inside(m[1])}"', t)
    return re.sub(r'\bsrc="([^"]+)"', lambda m: 'src="{{' + (m[1] if m[1].startswith("http") else S + re.sub(r"^(?:\.\./)+", "", m[1])) + '}}"', t)
def article(i, ks, names):
    s = page(f"a/{i}.html"); a = s[s.index("<article>"):s.index("</article>")]; m = re.search(r'<div class="m">(.*?)</div>', a, re.S); by = plain(m[1]); d = re.search(r"(\d\d)/(\d\d)/(\d{4})", by); who = [x for x in by.split(" · ") if ":" in x]
    if not d: return None
    t = plain(re.search(r"<h1>(.*?)</h1>", a, re.S)[1]); voice = re.search(r'<audio[^>]*src="\.\./(v/[^"]+)"', a)
    a = re.sub(r'<div class="b-vid"><iframe[^>]*?/embed/([\w-]{11})[^>]*></iframe></div>', r'<figure data-yt="\1"></figure>', a.split('<div class="rel">')[0]); a = a.replace(m[0], "", 1); a = re.sub(r'<div class="vo".*?</div>|<script.*?</script>|<h1>.*?</h1>|<article>', "", a, flags=re.S); a = local(re.sub(r"<div class=\"t\">|</div>", "", a))
    pic = re.search(r"\{\{(.*?)\}\}", a) or re.search(r'data-yt="([\w-]{11})"', a); pic = pic and (pic if pic[0][0] == "{" else [0, f"https://i.ytimg.com/vi/{pic[1]}/hqdefault.jpg"]); b = [small(" · ".join(who))] if who else []
    if voice: b.append(block("audio", f'<figure class="wp-block-audio"><audio controls src="{S}{voice[1]}" preload="none"></audio><figcaption class="wp-element-caption">دەنگی دەستکرد: Vekol TTS, Revge, CC BY-NC 4.0</figcaption></figure>'))
    return dict(title=t, content="\n\n".join(b + [blocks(a)]), day=f"{d[3]}-{d[2]}-{d[1]}", pic=html.unescape(pic[1]) if pic else "", cats=[names[k] for k in ks if names.get(k)])
def short(c):   # the line that Google and shared links show under the title
    for t in re.findall(r"<!-- wp:paragraph -->\s*<p>(.*?)</p>", c, re.S):
        t = re.sub(r"\s+", " ", plain(t))
        if len(t) > 59 and not re.match(r"(?:نووسین|نوسین|نووسه|وەرگێڕان|و:|ن:|ئامادەکرد|سەرچاوە|لە ئینگلیزی)", t): return t if len(t) < 171 else t[:170].rsplit(" ", 1)[0] + "…"
    return ""
def picture(u):
    i = key(u); r = [m for m in api(f"media/?search={i}&number=5&fields=ID,URL,file")["media"] if i in m["URL"]]
    if r: return r[0]["ID"], r[0]["URL"]
    b, h = web(u, raw=True); ty = h.get_content_type(); ext = {"image/png": "png", "image/webp": "webp", "image/gif": "gif"}.get(ty, "jpg")
    q = "----" + i; body = f'--{q}\r\nContent-Disposition: form-data; name="media[]"; filename="{i}.{ext}"\r\nContent-Type: {ty}\r\n\r\n'.encode() + b + f"\r\n--{q}--\r\n".encode()
    r = json.loads(web(BLOG + "media/new", body, {"Authorization": AUTH, "Content-Type": "multipart/form-data; boundary=" + q}))
    if not r.get("media"): raise RuntimeError("not taken: " + str(r.get("errors"))[:200])
    return r["media"][0]["ID"], r["media"][0]["URL"]
SEEN = """<!-- wp:group {"layout":{"type":"constrained","contentSize":"740px"}} -->
<div class="wp-block-group"><!-- wp:group {"style":{"spacing":{"blockGap":"0.35rem","margin":{"bottom":"1rem"}},"color":{"text":"#6b6b6b"},"typography":{"fontSize":"0.95rem"}},"layout":{"type":"flex","flexWrap":"nowrap"}} -->
<div class="wp-block-group has-text-color" style="color:#6b6b6b;margin-bottom:1rem;font-size:0.95rem"><!-- wp:paragraph -->
<p>ئەم بابەتە</p>
<!-- /wp:paragraph -->

<!-- wp:jetpack/blog-stats {"label":"جار بینراوە","statsOption":"post"} /--></div>
<!-- /wp:group --></div>
<!-- /wp:group -->

"""   # above each article: how many times it was read
def straight():   # both edges of the text of every article and page are straight, as on this site (the setting is in the page designs of the blog)
    T = "https://public-api.wordpress.com/wp/v2/sites/" + BLOG.rstrip("/").split("/")[-1] + "/templates"
    call = lambda p, d=None: json.loads(web(T + p, json.dumps(d).encode() if d is not None else None, {"Authorization": AUTH, "Content-Type": "application/json"}))
    try:
        for t in call("?context=edit&per_page=100"):
            s = t["content"]["raw"]; i = s.find("<!-- wp:post-content")
            if i < 0 or t["slug"] in ("index", "home", "archive", "search"): continue
            n = s
            if "text-align:justify" not in s: e = s.index("/-->", i) + 4; n = s[:i] + '<!-- wp:group {"layout":{"type":"default"}} -->\n<div class="wp-block-group" style="text-align:justify">' + s[i:e] + "</div>\n<!-- /wp:group -->" + s[e:]
            if t["slug"] == "single" and "jetpack/blog-stats" not in n: g = n.rfind("<!-- wp:group", 0, n.find("<!-- wp:post-content")); n = n[:g] + SEEN + n[g:]
            if n != s: call("/" + t["id"], {"content": n}); print("page design:", t["id"])
    except Exception as e: print("::warning::the text could not be justified:", str(e)[:300])
def run():
    if AUTH == "Bearer ": print("no key yet (repository secret WP_TOKEN): nothing copied"); return
    if not LOCAL: straight()
    o = page("own.html"); names = {k: html.unescape(v).strip() for k, v in re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', o)}
    q = page("magazine.html"); names.update({k: html.unescape(v).strip() for k, v in re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', q)}); names["lvinz"] = "لڤینی زانستی"
    ls = lambda t: {i: k.split() for k, i in re.findall(r'<li class="k" data-s="([^"]*)"><a href="a/([\w-]+)\.html"', t)}; L = ls(o)
    for i, k in ls(q).items(): L[i] = L.get(i, k) + ["lvinz"]
    for i, k in ls(page("c/siyaset.html").replace("../a/", "a/")).items(): L.setdefault(i, k)
    try: [L.setdefault(i, k) for i, k in ls(page("c/video.html").replace("../a/", "a/")).items()]; names["video"] = "ڤیدیۆکان"
    except (OSError, RuntimeError): pass
    names.setdefault("siyaset", "بلۆگی سەرلەهەوران")
    old = json.loads(STATE.read_text(encoding="utf8")) if STATE.exists() else {}
    if len(L) < 100: raise SystemExit("the list of articles looks broken: nothing copied")
    there = {}; n = 1
    while True:
        r = api(f"posts/?number=100&page={n}&status=publish,draft,private,future&fields=ID,slug")["posts"]; there.update({p["slug"]: p["ID"] for p in r}); n += 1
        if len(r) < 100: break
    C = {html.unescape(c["name"]): c["ID"] for c in api("categories/?number=100&fields=ID,name")["categories"]}; done = 0
    for i, ks in L.items():
        if done >= MOST: print("the rest next time"); break
        try:
            a = article(i, ks, names)
            if not a: continue
            if "ڤیدیۆکان" in a["cats"]: a["v"] = 2
            h = hashlib.sha1(json.dumps(a, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]; w = old.get(i, {})
            if w.get("h") == h: continue
            if i in there and not w: old[i] = dict(h=h); continue   # came with the first import: leave as it is
            for c in a["cats"]:
                if c not in C: C[c] = api("categories/new", dict(name=c))["ID"]
            d = dict(title=a["title"], content=a["content"], categories=[c for c in a["cats"]], status="publish", excerpt=short(a["content"]))
            for u in dict.fromkeys(re.findall(r"\{\{(.*?)\}\}", a["content"])):   # every picture goes into the library of the blog
                try: n, v = picture(html.unescape(u))
                except Exception as e: print("picture:", i, e); n, v = 0, html.unescape(u); h = ""   # tried again next time
                d["content"] = d["content"].replace("{{" + u + "}}", html.escape(v))
                if n and html.unescape(u) == a["pic"]: d["featured_image"] = str(n)
            if a["pic"] and "featured_image" not in d:   # a video: its picture is only the cover
                try: d["featured_image"] = str(picture(a["pic"])[0])
                except Exception as e: print("picture:", i, e); h = ""
            if i in there: api(f"posts/{there[i]}", d); print("changed:", i, a["title"])
            else:
                t = a["day"] + "T" + (f"{i[9:11]}:{i[11:13]}:00" if re.fullmatch(r"n\d{14}", i) else "10:00:00"); now = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).isoformat()[:19]
                api("posts/new", dict(d, slug=i, **({"date": t} if t < now else {}))); print("copied:", i, a["title"])
            old[i] = dict(h=h); done += 1
        except Exception as e: print("::warning::", i, e)
    gone = [i for i in old if i not in L and i in there]
    if len(gone) <= 3:   # deleted here: hidden there (a draft), never erased
        for i in gone: api(f"posts/{there[i]}", dict(status="draft")); old.pop(i); print("hidden:", i)
    STATE.write_text(json.dumps(old, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf8"); print("WordPress:", done, "sent,", len(old), "known")
if __name__ == "__main__": run()
