"""Keeps a full second copy of the articles of this site on his WordPress blog after each publish (see .github/workflows/wordpress.yml).
One direction only: what is written here goes there. content/wp.json remembers what was sent. The key is the repository secret WP_TOKEN."""
import datetime, hashlib, html, json, math, os, pathlib, re, sys, time, urllib.error, urllib.request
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
    s = page(f"a/{i}.html"); a = s[s.index("<article>"):s.index("</article>")]; fb = re.search(r'<div class="b-vid"[^>]*><iframe src="https://www\.facebook\.com/plugins/video\.php\?href=([^"&]+)[^>]*></iframe></div>', a)
    if fb: a = a.replace(fb[0], f'<p><a href="{html.escape(urllib.parse.unquote(fb[1]))}">ڤیدیۆکە لە فەیسبووک ببینە</a></p>')   # free blogs do not show Facebook's player
    m = re.search(r'<div class="m">(.*?)</div>', a, re.S); by = plain(m[1]); d = re.search(r"(\d\d)/(\d\d)/(\d{4})", by); who = [x for x in by.split(" · ") if ":" in x]
    if not d: return None
    t = plain(re.search(r"<h1>(.*?)</h1>", a, re.S)[1]); voice = re.search(r'<audio[^>]*src="\.\./(v/[^"]+)"', a)
    a = re.sub(r'<div class="b-vid"><iframe[^>]*?/embed/([\w-]{11})[^>]*></iframe></div>', r'<figure data-yt="\1"></figure>', a.split('<div class="rel">')[0]); a = a.replace(m[0], "", 1); a = re.sub(r'<div class="vo".*?</div>|<script.*?</script>|<h1>.*?</h1>|<article>', "", a, flags=re.S); a = local(re.sub(r"<div class=\"t\">|</div>", "", a))
    pic = re.search(r"\{\{(.*?)\}\}", a) or re.search(r'data-yt="([\w-]{11})"', a); pic = pic and (pic if pic[0][0] == "{" else [0, f"https://i.ytimg.com/vi/{pic[1]}/hqdefault.jpg"]); b = [small(" · ".join(who))] if who else []
    if fb and not pic: pic = re.search(r'<meta property="og:image" content="([^"]+)"', s)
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
# --- tags: at least five for each new article, always from this one list. A line: tag = how common it is = beginnings of the words that show it; "!" = only when the article is really about it
TAGS = """ئاینشتاین=28=ئاینشتاین,ئاینیشتاین,ئانیشتاین,ئەینشتاین,ئاینشتێن,ئەنیشتاین
ئیسحاق نیوتن=11=نیوتن
گالیلۆ گالیلی=0=گالیلۆ,گالیلێ,گالیلیۆ
ستیڤن هۆکینگ=10=هۆکینگ,هاوکینگ,هۆوکینگ,هاوکین ,هۆکین 
ڕیچارد فاینمان=0=فاینمان,فینمان,فایمان
ماکس پلانک=12=پلانک
نیلس بۆر=7=نیلس بۆر,بۆر ,نیڵس بۆر
هایزنبێرگ=1=هایزنبێرگ,هایزنبەرگ,هایزنبرگ,هایزنبێرک
شرۆدینگەر=5=شرۆدینگ,شرۆدینج,شرودینگ,شرۆدێنگ
پۆڵ دیراک=4=دیراک
ماری کوری=1=ماری کوری,کوری 
ماکسوێڵ=1=ماکسوێل,ماکسوەل,ماکسویل
فارادەی=0=فارادەی,فاراداى,فارادای
کۆپەرنیکۆس=0=کۆپەرنیک,کۆپێرنیک,کوپەرنیک
یۆهانس کێپلەر=1=کێپلەر,کیپلەر,کێپڵەر,کەپلەر
ئەدوین هەبڵ=5=هەبل ,هابل ,هەبلل
ئەرستۆ=1=ئەرستۆ,ئەرەستۆ
ئەفلاتوون=1=ئەفلاتون
ئەرخەمیدس=0=ئەرخەمید,ئەرکەمید,ئەرشەمید,ئەرخەمیدێس
دیکارت=1=دیکارت
چارڵز داروین=4=داروین
ڕیچارد داوکینز=2=داوکینز,داوکنز,داوکینس
سیگمۆند فرۆید=1=فرۆید
نیکۆلا تێسلا=0=تێسلا,تیسلا
کارل ساگان=0=ساگان,سەیگان
پۆڵ دەیڤیس=1=دەیڤیز,دەیڤیس,دەیڤز
ڕۆجەر پێنڕۆز=1=پێنرۆز,پینرۆز,پەنرۆز
ڕۆبەرت ئۆپنهایمەر=0=ئۆپنهایمەر,ئۆپێنهایمەر
کارل پۆپەر=0=پۆپەر,پۆپێر
سام هاریس=0=هاریس
ئیبن سینا=0=ئیبن سینا,ئبن سینا,سینا
عومەر خەیام=0=خەیام
تیۆری ڕێژەیی=16=رێژەیی گشتی,رێژەیی تایبەت,تیۆری رێژەیی,تیوری رێژەیی,تیوری نسبی,تیۆری نسبی,نسبیەت,گشتی نسبی,تایبەتی نسبی,رێژەگەرایی,رێژەییی,نیسبی
میکانیکی کوانتەم=37=میکانیکی کوانت,کوانتەم,کوانتوم,کوانتم,کوانتەمیکانیک
کونی ڕەش=5=کونی رەش,کونە رەش,چالە رەش,چالە-رەش,چالی رەش,کونەرەش,چالەرەش,کونەکانی رەش
بیگ بانگ=9=بیگ بانگ,بیگبانگ,بیگ-بانگ,تەقینەوە گەورە,تەقینەوەی گەورە,مەزنەتەقین
هێزی کێشکردن=23=کێشکردن,کێشندە,راکێشان,گرافیتی,گراڤیتی
شەپۆلی کێشکردن=1=شەپۆلی کێشکردن,شەپۆلەکانی کێشکردن,شەپۆلەکانی هێزی کێشکردن,شەپۆلە کێش,لایگۆ
گەردوون=51=گەردون,گەردوون
گەلەئەستێرە=18=گالاکس,گەلەئەستێر,گەلە ئەستێر,کاکێشان,کەهکەشان,کاکێش
ئەستێرە=43=ئەستێرە,ئەستێرەکان
خۆر=48=خۆر ,خۆری ,خۆرە,خۆرگیران
سیستەمی خۆر=13=سیستەمی خۆر,کۆمەلەی خۆر,مەنزومەی خۆر,خێزانی خۆر
هەسارە=31=هەسارە
مانگ=7=مانگ دەستکرد,روی مانگ,رووی مانگ,مانگ گیران,مانگگیران,سەر مانگ
!زەوی=76=زەوی 
مەریخ=26=مەریخ,مارس
موشتەری=5=موشتەری,جوپیتەر,ژیۆپیتەر
زوحەل=4=زوحەل,ساتورن,کەیوان
ڤینۆس=1=ڤینۆس,زوهرە
پلۆتۆ=3=پلۆتۆ,پلوتۆ
نەیزەک=7=نەیزەک,ئەستێرۆید,هەسارۆک
کۆمێت=5=کۆمێت,کلکدار
ناسا=14=ناسا 
کەشتیی ئاسمانی=6=کەشتی ئاسمان,کەشتیی ئاسمان,سەفینە,سفینە,کەشتی فەزا
ئاسمانناسی=4=ئەسترۆنۆم,ئاسمانناس,گەردونناس,گەردوونناس,ستێرەناس,فەلەکناس
تەلەسکۆپ=14=تەلەسکۆپ,تەلسکۆپ,تێلیسکۆپ,تەلیسکۆپ,تێلسکۆپ
تەلەسکۆپی جەیمس وێب=0=جەیمس وێب,جەیمس وێپ,جێمس وێب
مادەی تاریک=6=مادەی تاریک,ماددەی تاریک,وزەی تاریک,مادە تاریک,مادەی رەش
مادە و دژەمادە=3=دژەمادە,دژە مادە,دژە-مادە,دژەماددە,پۆزیترۆن
بۆزۆنی هیگز=12=هیگز
سێرن=9=سێرن,سیرن 
تەنۆلکەکان=35=تەنۆلکە,تەنۆچکە,گەردیلە بنەرەت
ئەتۆم=39=ئەتۆم
ئەلیکترۆن=19=ئەلیکترۆن,ئەلکترۆن,ئیلیکترۆن
نیوترینۆ=0=نیوترینۆ,نیوترینو
پڕۆتۆن=7=پرۆتۆن
وزەی ناوکی=17=وزەی ناوک,وزەی ئەتۆم,بۆمبی ئەتۆم,ریاکتۆر,ناوکییەکان,چەکی ناوک,وێستگەی ناوک,ناوکیی ئەتۆم
فیزیای ناوکی=5=فیزیای ناوک,ناوکی ئەتۆم,هێزی ناوک
تیشکدانی ڕادیۆئاکتیڤ=3=رادیۆئاکتیڤ,رادیۆ ئاکتیڤ,تیشکدەر
تیۆری ژێ=0=تیۆری ژێ,تیوری ژێ,سترینگ,تیۆری تال,تیۆری پەت,ژێکان
مۆدێلی ستاندارد=0=مۆدێلی ستاندارد,مۆدیلی ستاندارد,مۆدێلی پێوانەیی
کات=0=زەمەن,کات-شوێن,شوێن-کات,گەشتی کات,ئاراستەی کات
فەزا=58=فەزا,شوێنکات
ڕووناکی=59=روناکی,رووناکی,تیشکی خۆر,خێرایی روناک
بینایی=14=بینایی,هاوێنە,شکانەوە,پەرچدانەوە
!لەیزەر=6=لەیزەر,لێزەر
کارەبا=32=کارەبا
کارۆموگناتیس=3=کارۆموگناتیس,کارۆمۆگناتیس,ئەلکترۆماگنێتی,ئەلەکترۆ
موگناتیس=13=موگناتیس,مۆگناتیس
وزە=61=وزە
گەرمی و تێرمۆداینامیک=1=تێرمۆداینامی,داینامیکای گەرم,ئینترۆپی,ئەنترۆپی,گەرمۆداینامیک
میکانیکی کلاسیک=7=میکانیکی کلاسیک,یاسای جول,یاساکانی جولە,یاساکانی نیوتن,تاودان,جوڵەی هێز
شەپۆل=36=شەپۆل
دەنگ=10=دەنگ ,شەپۆلی دەنگ,دەنگەکان
بیرکاری=26=بیرکاری,ماتماتیک,ماتەماتیک
هاوکێشە=12=هاوکێشە
ژمارەکان=0=ژمارە خۆبەش,ژمارەی خۆبەش,ژمارەی پای,ژمارە پای,فیبۆناچی,سیفر,ژمارە سەرەتایی
ئەندازە=3=ئەندازەیی,جیۆمەتری,ئەندازەی ئیقلید,فراکتال
ئامار و ئەگەر=9=تیۆری ئەگەر,ئەگەرەکان,ئیحتیمال,ئامارناس,ئاماری
کۆمپیوتەر=30=کۆمپیوتەر,کۆمپیوتر,کۆمپیتەر
پرۆگرامسازی=1=پرۆگرامساز,پرۆگرامنوس,زمانی بەرنامە,پرۆگرام نوس,زمانی پرۆگرام
ژیریی دەستکرد=0=زیرەکی دەستکرد,ژیری دەستکرد,ژیریی دەستکرد,زیرەکیی دەستکرد,هۆشی دەستکرد,هۆشمەندی دەستکرد,چات جی پی,چاتجی,چاتبۆت
ڕۆبۆت=5=رۆبۆت,رۆبات
!ئینتەرنێت=17=ئینتەرنێت,ئینتەرنێت,ئنتەرنێت
فەیسبووک=5=فەیسبوک
گووگڵ=10=گوگل,گۆگل
!مۆبایل=16=مۆبایل,موبایل,ئایفۆن,ئەندرۆید
!تەکنەلۆژیا=45=تەکنەلۆژ,تەکنەلۆج,تەکنۆلۆژ,تەکنۆلۆج
نانۆ=7=نانۆ
وزەی نوێبووەوە=4=وزەی خۆر,وزەی با ,وزەی پاک,نوێبو,پانێلی خۆر,سۆلار
نەوت و غاز=8=نەوت,غازی سروشت
!ئۆتۆمبێل=27=ئۆتۆمبیل,ئۆتۆمۆبیل,ئۆتۆمبێل,سەیارە
!فڕۆکە=18=فرۆکە,فڕۆکەوان
پەرەسەندن=14=پەرەسەندن,ئیڤۆلوشن,ئەڤەلوش
بۆماوەزانی=32=دی ئێن ئەی,دیئێنئەی,ژینۆم,جینۆم,بۆماوە,جینەکان,جینی ,کرۆمۆسۆم,dna
خانە=11=خانەکانی لەش,خانەکانی مێشک,خانەی زیندو,خانە بنچ,خانە زیندو,خانەی بنچ,خانەی شێرپەنجە,خانە شێرپەنجە,خانەکانی مرۆڤ,خانەکانی خوێن,خانەی خوێن
!زیندەزانی=9=زیندەزان,بایۆلۆج,بایۆلۆژ,بیۆلۆژ
سەرەتای ژیان=1=سەرهەلدانی ژیان,سەرەتای ژیان,دروستبونی ژیان,ئەسلی ژیان,سەرچاوەی ژیان
ژیان لە هەسارەکانی تر=2=ئەیلین,بونەوەری ئاسمان,ژیان لەدەرەوەی زەوی,بونەوەرە ئاسمان,بوونەوەری فەزا,یوفۆ,دەرەوەی زەوی,زیندەوەری ئاسمان
داینەسۆر=4=داینەسۆر,داینۆسۆر,دایناسۆر
مرۆڤی کۆن=2=نیاندەرتال,نیاندەرتاڵ,مرۆڤی سەرەتا,هۆمۆ,مرۆڤی کۆن,باپیرانی مرۆڤ
شوێنەوار و مێژووی کۆن=2=شوێنەوار,فیرعەون,ئەهرام,میسری کۆن,بەرد نوسراو
!ئاژەڵ=57=ئاژەل,گیاندار,گیانلەبەر,حەیوان
!باڵندە=10=بالندە
!ماسی و دەریا=20=ماسی,نەهەنگ,قرش,ئۆقیانوس,دۆلفین
!مێروو=7=مێرو ,مێروەکان,مێرووەکان,مێشی ,مێشولە,هەنگ ,مێرولە,جاڵجاڵۆکە,پەپولە
!ڕووەک=24=روەک,رووەک,درەخت,گیا 
مێشک=59=مێشک,دەماخ,دەمارناس,دەمارەخانە,نیورۆ
ئاگایی=4=ئاگای ,ئاگایی,هوشیاری,وشیاری,خودئاگا
دەروونناسی=13=دەرونناس,دەروونناس,سایکۆلۆژ,سایکۆلۆج,دەرونی 
!خەو=15=خەوتن,خەوی ,خەونەکان,خەون,بێخەوی
یادەوەری=12=یادەوەری,بیرەوەری,لەبیرچونەوە,زیهایمەر,ئالزایمەر
خەمۆکی=6=خەمۆک,دلەراوکێ,دڵەڕاوکێ
خۆشەویستی=5=خۆشەویستی,ئەشق,عەشق,دلدار
سێکس و زاوزێ=17=سێکس,زاوزێ,سپێرم,هێلکۆکە,دوگیان
!ئافرەت=34=ئافرەت,ژنان,ژن 
!منداڵ=60=مندال
تەندروستی=39=تەندروست,لەشساغ
!پزیشکی=55=پزیشک,نەخۆشخانە,نەشتەرگەری
نەخۆشی=76=نەخۆشی
شێرپەنجە=28=شێرپەنجە,سەرەتان,سەرتان
نەخۆشییەکانی دڵ=16=جەلتە,جەڵتە,کۆلیسترۆل,پەستانی خوێن,نەخۆشی دل,نەخۆشییەکانی دل
شەکرە=2=شەکرە,ئینسۆلین
ڤایرۆس=15=ڤایرۆس,ڤایروس,ئەنفلۆنزا,ئەنفلوەنزا,ئیبۆلا,ئایدز
کۆرۆنا=0=کۆرۆنا,کۆڤید,کۆرۆناڤایرۆس
بەکتریا=8=بەکتریا,بەکتێریا,میکرۆب
ڤاکسین=0=ڤاکسین,کوتان
دەرمان=17=دەرمان
!خۆراک=59=خۆراک,خواردن,ژەمە
!قاوە و چا=9=قاوە,کافایین,کافین,چای 
قەڵەوی=16=قەلەو,کێش دابەز,چەوری,ریجیم
!وەرزش=8=وەرزش,راهێنان
جگەرەکێشان=9=جگەرە,نیکۆتین
!ئەلکهول=4=ئەلکهول,کهول,مەی ,شەراب,بیرە 
!پێست=20=پێست
چاو=0=چاوی مرۆڤ,نەخۆشی چاو,چاوەکان,کوێری
تەمەن و پیربوون=4=پیربون,تەمەندرێژ,درێژی تەمەن,تەمەن درێژ
!مردن=33=مردن,مەرگ
ژینگە=18=ژینگە,پیسبون
گۆڕانی کەشوهەوا=6=گەرمبونی زەوی,گۆرانی کەش,کەشوهەوا,کەش و هەوا,گەرمبونی جیهان,گۆرانکاری کەش
بوومەلەرزە=7=بومەلەرزە
بورکان=12=بورکان,گرکان,ڤۆلکان
!ئاو=57=ئاو ,ئاوی 
!کیمیا=37=کیمیا,کیمیای
زەویناسی=3=زەویناس,جیۆلۆج,جیۆلۆژ
فەلسەفە=17=فەلسەف,فەیلەسوف,فیلۆسۆف
فەلسەفەی زانست=0=فەلسەفەی زانست,مێتۆدی زانست,میتۆدی زانست,پارادایم
لۆژیک=2=لۆژیک,مەنتیق
ئازادیی ویست=0=ویستی ئازاد,ئازادی ویست,ئیرادەی ئازاد,ئازادیی ویست
ئەخلاق=1=ئەخلاق,رەوشت
زانست و ئایین=54=ئایین ,ئایینی ,ئایینە,ئایینەکان,ئایینناس,خودا,ئیسلام,مەسیح
ئەفسانە و خورافات=8=خورافات,خورافە,ئەفسانە,جادو,ساختەزانست,زانستی درۆ,دەرۆزن,ساختە زانست
زەوی تەخت=0=زەوی تەخت,تەختی زەوی
خەڵاتی نۆبڵ=12=نۆبل
مێژووی زانست=0=مێژوی زانست,مێژووی زانست,شۆرشی زانست,مێژوی فیزی,شۆرشە زانست
زانای ڕۆژ=2=زانای رۆژ
ژیاننامەی زانایان=7=کۆچی دوایی,ژیاننامە
ژنانی زانا=0=ژنە زانا,ژنی زانا,خانمە زانا,زانای ژن,کچە زانا
ئەزموون=43=ئەزمونی زانست,تاقیکردنەوەی زانست,ئەزمون,تاقیگە
پەروەردە=44=پەروەردە,قوتابخانە,خوێندکار,قوتابی
!خوێندن لە زانکۆ=109=زانکۆی,زانکۆکان,زانکۆ 
زانکۆی سلێمانی=2=زانکۆی سلێمانی
توێژینەوەی زانستی=99=توێژینەوەیەکی,توێژەران,لێکۆلینەوەیەکی,لێکۆلەران
!کوردستان=53=کوردستان,هەرێمی کورد
!سلێمانی=14=سلێمانی
!ئێران=23=ئێران
!چین=5=وڵاتی چین,لەچین ,زانایانی چین,چینییەکان,زانای چینی,حکومەتی چین
!هیندستان=0=هیند 
!یابان=11=یابان,ژاپۆن
!ڕووسیا=10=روسیا,سۆڤیەت,سۆڤێت
!ئەمریکا=74=ئەمریکا,ئەمەریکا
کتێبی زانستی=22=کتێبی,کتێبەکە,کتێبێک
!وەرگێڕان=30=وەرگێران
!زمان=7=زمانی کورد,زمانەکان,زمانناس,زاراوە
!هونەر=10=هونەر,وێنەکێش,نیگارکێش,لیۆناردۆ,داڤینشی
مۆسیقا=3=مۆسیقا,موسیقا,مۆزیک,بیتهۆڤن,مۆزارت
!سینەما=10=سینەما,فلیم,فیلم
!یاری=5=یاری ,یاریزان,شەترەنج,تۆپی پێ
!ئابووری=25=ئابوری,ئابووری,بازرگان
جەنگ و چەک=20=جەنگی جیهان,چەکی ,بۆمبی,موشەک,مووشەک
بیرکردنەوەی ڕەخنەیی=0=بیرکردنەوەی رەخنە,رەخنەگرانە,گومانکردن,گومانگەر
عەقڵ و هۆش=13=عەقل,ئەقل,زیرەکی ,هۆشی مرۆڤ
!داهێنان=22=داهێنان,داهێنەر
دۆکیومێنتاری=0=دۆکیومێنتار,دیکۆمێنتار,دۆکۆمێنت
زنجیرەی کۆزمۆس=0=زنجیرەی کۆزمۆس,کۆزمۆس (
ڤیدیۆی زانستی=39=ڤیدیۆ
!پشیلە و سەگ=15=پشیلە,سەگ ,سەگەکان
!مەیموون=7=مەیمون,شەمپانزی,گۆریلا,چیمپانزی
!مار و خشۆک=15=مار ,ماری ,مارێکی,تیمساح,کیسەل,مارمێلک,خشۆک
!گیاندارانی کێوی=19=ورچ,پلنگ,شێری ,گورگ,فیل ,رێوی
!تەلەفزیۆن=5=تەلەفزیۆن,تەلەڤزیۆن,تیڤی
!کامێرا و وێنەگرتن=19=کامێرا,فۆتۆگراف,وێنەگر
!گۆڤار و ڕۆژنامە=25=گۆڤاری,گۆڤارێک,رۆژنامە
وزەی کارەبا=7=وزەی کارەبا,پیلی ,پاتری,باتری
مایکرۆسۆفت و ویندۆز=2=مایکرۆسۆفت,ویندۆز
!میوە و سەوزە=20=میوە,سەوزە,تەماتە,سێو ,پیاز,سیر 
!شیر و گۆشت=26=گۆشت,شیری ,پەنیر,هێلکە
ڤیتامین=8=ڤیتامین,ئۆمیگا
هۆرمۆن=16=هۆرمۆن,هۆرمون,تێستۆستیرۆن,ئۆکسیتۆس
خوێن=37=خوێن ,خوێنی ,خوێنەکە
!پەیوەندی کۆمەڵایەتی=27=کۆمەلایەتی,هاورێیەتی,هاورێکان
هێزەکانی سروشت=0=هێزە بنەرەت,هێزەکەی سروشت,چوار هێز,هێزەکانی سروشت
!پێوانە=4=مایکرۆمەتر,ڤێرنیە,ڤێرنیەر,پێوانە
پارادۆکس=4=پارادۆکس,پارادۆکسی
!پێشبینی و داهاتوو=63=پێشبینی,داهاتوو,داهاتوی مرۆڤ
مرۆڤ=24=مرۆڤایەتی,جەستەی مرۆڤ,لەشی مرۆڤ
پرسیار و وەڵام=1=پرسیار و وەلام
نهێنییەکانی گەردوون=2=گەردونی هاوتەریب,گەردونە هاوتەریب,فرەگەردون,چەند گەردون,کۆتایی گەردون,گەردونی تر"""
KINDS = {"فیزیا": ["فیزیا"], "تەندروستی": ["تەندروستی", "لەش و نەخۆشی"], "گەردوونناسی": ["گەردوونناسی", "گەردوون"], "بلۆگی سەرلەهەوران": ["بلۆگی سەرلەهەوران", "وتار"], "ڕاپۆرت": ["ڕاپۆرتی زانستی"], "ژینگە": ["ژینگە", "سروشت"], "زیندەوەرزانی": ["زیندەزانی", "سروشت"], "زەویناسی": ["زەویناسی", "زەوی"], "زانست و ئایین": ["زانست و ئایین"], "زانستی ڕۆژ": ["زانستی ڕۆژ"], "زانای ڕۆژ": ["زانای ڕۆژ", "ژیاننامەی زانایان"], "بیرکاری": ["بیرکاری"]}
PLACES = "کوردستان,سلێمانی,ئێران,ئەمریکا,چین,ڕووسیا,یابان,ژینگە,پەروەردە,خوێندن لە زانکۆ,زانکۆی سلێمانی,ئابووری,ئینتەرنێت,فەیسبووک,گۆڤار و ڕۆژنامە,وەرزش,هونەر,مۆسیقا,سینەما,وەرگێڕان,زمان,تەکنەلۆژیا".split(",")   # the blog on politics gets neutral tags only
def norm(s):   # one spelling for all the ways a Kurdish word is typed
    s = (" " + s + " ").lower().replace("ه\u200c", "ە"); s = re.sub("[\u200c-\u200f\u0640]", "", s)
    for a, b in (("ك", "ک"), ("ي", "ی"), ("ى", "ی"), ("ې", "ی"), ("ڕ", "ر"), ("ڵ", "ل"), ("وو", "و"), ("یی", "ی"), ("ة", "ە")): s = s.replace(a, b)
    return re.sub(r"\s+", " ", re.sub(r"[^\u0600-\u06ffa-z0-9()-]+|[،؛؟«»]", " ", s))
def topics():
    for l in TAGS.split("\n"):
        t, n, w = l.split("=", 2); w = "|".join(re.sub(r"([()\-])", r"\\\1", norm(x).strip()) + ("(?= )" if x[-1] == " " else "") for x in w.split(","))
        yield t.lstrip("!"), t[0] == "!", int(n), re.compile(r"(?:^| |\()(?:لە|بە|و)?(?!پەرەسەندنی (?:فیزی|گەلە))(?:" + w + ")")
def tags(title, content, cats):
    q = re.sub(r"<!--.*?-->|<figure[^>]*class=\"[^\"]*audio.*?</figure>|<[^>]+>|&[a-z#0-9]+;|https?:\S+", " ", content, flags=re.S); a, b = norm(title), norm(q); w = max(80, len(b.split(" "))); good, weak = [], []
    many = lambda r, s: sum(1 for k in range(len(s)) if s[k] in " (" and r.match(s, k)) + (1 if r.match(s, 0) and s[:1] not in " (" else 0)
    for t, strict, n, r in topics():
        h, c = many(r, a), many(r, b); d = c / w * 1000
        if c > 1 and not strict: weak.append((c + d / 2, t))
        if h or c > 1 and d >= 1.2 and not (strict and (c < 4 or d < 4.5)): good.append(((7 if h else 0) + min(6, d ** .5 * .9) + min(3, c / 4) + math.log(724 / (n + 1)) * .55, t))
    good = [t for _, t in sorted(good, key=lambda x: -x[0])]; weak = [t for _, t in sorted(weak, key=lambda x: -x[0])]; more = [t for k in cats for t in KINDS.get(k, [])]
    by = re.sub(r"<!--.*?-->", "", content, flags=re.S); by = re.sub("<[^>]+>", " ", re.sub("<figure.*?</figure>", " ", by, flags=re.S))[:160]
    if re.search(r"(?:نووسینی|ئامادەکردنی|بەشداری)[^\n]{0,60}حوسێن ڕابی", by): more.append("حوسێن ڕابی")
    if "وەرگێڕانی" in by: more.append("وەرگێڕان")
    if "بلۆگی سەرلەهەوران" in cats: out = [t for t in good if t in PLACES][:3]; weak = []; more += ["بلۆگی کوردی", "کۆمەڵگە", "وتاری کوردی"]
    else: out = good[:6]; more += (["گۆڤاری لڤینی زانستی"] if "لڤینی زانستی" in cats else []) + ["زانست بە کوردی", "هەواڵی زانستی", "زانستی گشتی", "زانیاری گشتی"]
    for t in weak + more:
        if len(out) < 5 and t not in out: out.append(t)
    return out
def run():
    if AUTH == "Bearer ": print("no key yet (repository secret WP_TOKEN): nothing copied"); return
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
    there = {}; bare = set(); n = 1
    while True:
        r = api(f"posts/?number=100&page={n}&status=publish,draft,private,future&fields=ID,slug,tags")["posts"]; there.update({p["slug"]: p["ID"] for p in r}); bare.update(p["slug"] for p in r if p.get("tags") == {} or p.get("tags") == []); n += 1
        if len(r) < 100: break
    C = {html.unescape(c["name"]): c["ID"] for c in api("categories/?number=100&fields=ID,name")["categories"]}; done = 0
    for i, ks in L.items():
        if done >= MOST: print("the rest next time"); break
        try:
            a = article(i, ks, names)
            if not a: continue
            if "ڤیدیۆکان" in a["cats"]: a["v"] = 2
            h = hashlib.sha1(json.dumps(a, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]; w = old.get(i, {})
            if i in bare and len(bare) < 30:   # an article without tags gets them
                try: api(f"posts/{there[i]}", dict(tags=tags(a["title"], a["content"], a["cats"]))); print("tags:", i)
                except Exception as e: print("tags:", i, e)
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
                try: d["tags"] = tags(a["title"], a["content"], a["cats"])
                except Exception as e: print("tags:", i, e)
                api("posts/new", dict(d, slug=i, **({"date": t} if t < now else {}))); print("copied:", i, a["title"])
            old[i] = dict(h=h); done += 1
        except Exception as e: print("::warning::", i, e)
    gone = [i for i in old if i not in L and i in there]
    if len(gone) <= 3:   # deleted here: hidden there (a draft), never erased
        for i in gone: api(f"posts/{there[i]}", dict(status="draft")); old.pop(i); print("hidden:", i)
    STATE.write_text(json.dumps(old, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf8"); print("WordPress:", done, "sent,", len(old), "known")
if __name__ == "__main__": run()
