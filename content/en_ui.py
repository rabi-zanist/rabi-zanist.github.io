"""The English side gets the same pages, menu and structure as the Kurdish one. Every Kurdish text on a finished page is looked up here: first in UI (written by hand; # is any number), then in content/en/ui.json (titles, translated by Gemma, see en.py). en.py calls make()."""
import re, html, json, pathlib, posixpath as P
rd = lambda p: p.read_text(encoding="utf8"); wr = lambda p, t: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(t, encoding="utf8")); E = lambda t: html.escape(t, quote=True)
C = pathlib.Path(__file__).parent; TABLE = C / "en" / "ui.json"; KU = re.compile("[\u0620-\u064a\u066e-\u06d5]"); NAME = "Hossien Rabi"
PAGES = ["index", "own", "issues", "books", "magazine", "lectures", "interviews", "about"]; NOT = {"siyaset"}   # the political blog stays in Kurdish
UI = {k.strip(): v.strip() for k, v in (l.split("=", 1) for l in """
حوسێن ڕابی = Hossien Rabi
نووسینەکانی = Writings
گۆڤارەکان = Magazines
کتێبەکان = Books
لڤینی زانستی = Lvin Science
وانەکان = Lectures
چاوپێکەوتنەکان = Interviews
ڤیدیۆکان = Videos
ڤیدیۆکانی حوسێن ڕابی = Videos of Hossien Rabi
بلۆگی سەرلەهەوران = Head in the Clouds
دەربارە = About
زانستی ڕۆژ = Science of the Day
زانای ڕۆژ = Scientist of the Day
زانست و ئایین = Science and Religion
بارودۆخی ڕۆژ = Affairs of the Day
فیزیا = Physics
تەندروستی = Health
گەردوونناسی = Cosmology
ژینگە = Environment
زەویناسی = Geology
زیندەوەرزانی = Biology
ڕاپۆرت = Reports
بەشەکان = Sections
گەڕان لە وتارەکان = Browse the articles
# وتار = # articles
# بابەت = # items
گەشتێک بەناو کاتدا = A journey through time
نووسین و کتێبەکانی حوسێن ڕابی، # تا # = Writings and books of Hossien Rabi, # to #
هێشتا دەنووسێت. = He is still writing.
هەموو کتێبەکان = All books
مامۆستای فیزیا لە زانکۆی سلێمانی، وەرگێڕی کتێبی زانستی و سەرنووسەری گۆڤاری لڤینی زانستی. = Lecturer of physics at the University of Sulaimani, translator of science books and editor-in-chief of the magazine Lvin Science.
هەموویان = All of them
زانستی دابڕان، ژمارە # = Zansti Dabran, no. #
زانستی نوێ، ژمارە # = Zansti Nwe, no. #
لڤینی زانستی، ژمارە # = Lvin Science, no. #
زانستی دابڕان # = Zansti Dabran #
زانستی نوێ # = Zansti Nwe #
لڤینی زانستی # = Lvin Science #
هەمەڕەنگ = A mix
بابەتی تر = Show others
سیپارەی فیزیا = Sipara Physics Dictionary
فەرهەنگی فیزیای ئینگلیزی و کوردی، وەرگێڕانی حوسێن ڕابی = An English and Kurdish dictionary of physics, translated by Hossien Rabi
حوسێن ڕابی (حسێن حسێنی)، Hossien Rabi / Hossien Hossieni = Hossien Rabi / Hossien Hossieni
مافی هەر وتارێک بۆ نووسەر و وەرگێڕەکەیەتی. = The rights to each article belong to its author and translator.
سەرچاوەی وێنەکان = Picture credits
ئاماری ماڵپەڕ = Statistics
فەیسبووک = Facebook
پەڕەی فەیسبووک = Facebook page
ئینستاگرام = Instagram
یوتیوب = YouTube
گەڕان لە هەموو ماڵپەڕەکە = Search the whole website
گەڕان = Search
ڕووکار، فۆنت، قەبارە و ڕووناکی = Look, font, size and brightness
ڕووکار، فۆنت و ڕووناکی = Look, font and brightness
نوێترین بابەتەکان = Newest articles
ڕایبگرە = Pause
یەکەم بابەت بەم زووانە لێرە دادەنرێت. = The first article will appear here soon.
گەشت بەناو ساڵەکاندا = A journey through the years
ساڵی دواتر = Next year
ساڵ = Year
ساڵی پێشتر = Previous year
نووسین و وەرگێڕانەکانی = Writings and translations
هەموو بەشەکان = All sections
تێکەڵیان بکە = Shuffle
گەڕان لە ناونیشانەکان = Search the titles
گەڕان لە ناونیشان و دەقەکان = Search titles and texts
بەش = Section
گۆڤارێک هەڵبژێرە، پاشان ژمارەکەی. حوسێن ڕابی سەرنووسەری هەرسێکیان بووە. = Choose a magazine, then an issue. Hossien Rabi was editor-in-chief of all three.
# ژمارە = # issues
ژمارە # = No. #
ژمارە #، هێشتا نەدۆزراوەتەوە = No. #, not found yet
هێشتا نەدۆزراوەتەوە = Not found yet
زانستی نوێ = Zansti Nwe (New Science)
زانستی دابڕان = Zansti Dabran
# تا # = # to #
# لاپەڕە = # pages
دواتر دادەنرێت = Coming later
گۆڤارێکی زانستیی گشتی بوو. لە ژمارە # بەدواوە ناوەکەی بوو بە زانستی نوێ. ژمارەیەک هەڵبژێرە بۆ خوێندنەوە. ئەو ژمارانەی بە هێڵی پچڕاون هێشتا نەدۆزراونەتەوە و دواتر دادەنرێن. = A general science magazine. From issue # on it was called Zansti Nwe. Choose an issue to read. The issues with a dashed line have not been found yet and will be added later.
درێژەی لڤینی زانستییە و ژمارەکانی لەوێوە بەردەوام بوون. ژمارەیەک هەڵبژێرە بۆ خوێندنەوە. = The continuation of Lvin Science, with the issue numbers carried on. Choose an issue to read.
گۆڤاری زانستیی پلاتفۆرمی دابڕان. ژمارەیەک هەڵبژێرە بۆ خوێندنەوە. ئەو ژمارانەی بە هێڵی پچڕاون هێشتا نەدۆزراونەتەوە و دواتر دادەنرێن. = The science magazine of the Dabran platform. Choose an issue to read. The issues with a dashed line have not been found yet and will be added later.
وتاری حوسێن ڕابی: بۆچی هۆڵەندییەکان باڵابەرزترین خەڵکی جیهانن؟ = Article by Hossien Rabi: Why are the Dutch the tallest people in the world?
وتاری حوسێن ڕابی: بۆمبی ئەتۆمی چییە؟ = Article by Hossien Rabi: What is an atomic bomb?
تیۆری ڕێژەیی گشتیی ئاینشتاین = Einstein's general theory of relativity
وتاری حوسێن ڕابی: هۆوکینگ و خودا = Article by Hossien Rabi: Hawking and God
وتاری حوسێن ڕابی: لافاوە گەورەکان لە نێوان زانست و ئەفسانەدا = Article by Hossien Rabi: Great floods between science and myth
وتاری حوسێن ڕابی: تەکفیری زانایانی موسڵمان لە جیهانی ئیسلامدا = Article by Hossien Rabi: The excommunication of Muslim scholars in the Islamic world
# کتێبی خۆی و # کتێبی وەرگێڕدراو. = # books of his own and # translated books.
نووسینی خۆی = Written by him
وەرگێڕانەکانی = Translated by him
لەگەڵ دیا یاسین = With Diya Yasin
لەگەڵ بریار ئیبراهیم = With Bryar Ibrahim
لەگەڵ هێمن حوسێن = With Hemin Hussein
لەگەڵ کانی ڕەئوف = With Kani Rauf
لەگەڵ هاوڕێ عومەر = With Hawre Omer
لەگەڵ کامیار سابیر = With Kamyar Sabir
ئەرشیفی لڤینی زانستی = The Lvin Science archive
لڤینی زانستی گۆڤارێکی زانستی کوردی بوو و حوسێن ڕابی سەرنووسەری بوو. دواتر بە ناوی زانستی نوێ بەردەوام بوو. لێرەدا # وتار کۆکراونەتەوە، زۆربەیان لە ماڵپەڕی گۆڤارەکەوە لە نێوان # و #. نووسەری هەندێکیان کەسانی ترن و ناوەکەیان لەسەر وتارەکە نووسراوە، ئەگەر لە سەرچاوەکەدا هەبووبێت. = Lvin Science was a Kurdish science magazine with Hossien Rabi as its editor-in-chief. It later continued as Zansti Nwe. # articles are collected here, most of them from the magazine's website between # and #. Some are by other authors, whose names stand on the article where the source gave them.
وانەکانی زانکۆ = University lectures
ئەو ماڵپەڕانەی حوسێن ڕابی بۆ وانەکانی خۆی لە زانکۆی سلێمانی دروستی کردوون. بە زمانی ئینگلیزین. = The websites Hossien Rabi made for his courses at the University of Sulaimani. They are in English.
فیزیای کوانتەم، کارەبا و موگناتیس، کارۆموگناتیسی = Quantum physics, electricity and magnetism, electromagnetism
ڤیدیۆی وانەکان لە یوتیوب = Lecture videos on YouTube
تاقیگەی پڕۆگرامسازی = Programming lab
کۆرسبووکی میکانیکی ئاماری # = Statistical mechanics course book #
کۆرسبووکی میکانیکی ئاماری = Statistical mechanics course book
فیزیای شەپۆل = Wave physics
میکانیکی کوانتەم = Quantum mechanics
میکانیکی ئاماری = Statistical mechanics
شیکاری ژمارەیی = Numerical analysis
پێڕستی # وانەی فیزیای بیرکاری = Index of # lectures in mathematical physics
فیزیای بیرکاری، # وانە = Mathematical physics, # lectures
دیمەنی وزە، # بابەت = Energy landscapes, # posts
فیزیای بیرکاری = Mathematical physics
دیمەنی وزە = Energy landscapes
# چاوپێکەوتن و گفتوگۆی حوسێن ڕابی لە تەلەڤزیۆن و ڕادیۆ و ماڵپەڕەکان، لە #ەوە تا #. کلیک لە هەر وێنەیەک بکە و ڤیدیۆکە لێرە لە ماڵپەڕەکەدا ببینە. = # interviews and talks with Hossien Rabi on television, radio and websites, from # to #. They are in Kurdish. Click a picture to watch the video here on the website.
کۆڕ و سیمینارەکان = Talks and seminars
لە خوارەوەن. = are further down.
هەموو چاوپێکەوتنەکان = All interviews
چاوپێکەوتنی تر = More interviews
کوردسات = Kurdsat
کوردسات نیوز = Kurdsat News
کەناڵی خۆی لە یوتیوب = His own YouTube channel
گەلی کوردستان = Gali Kurdistan
کەناڵی # = Channel #
ڕووداو = Rudaw
ڕادیۆی ڕووداو = Rudaw Radio
تەلەڤزیۆنی پەروەردەیی = Education Television
جەماوەر تی ڤی = Jamawar TV
کوردستان # = Kurdistan #
دەنگی ئەمەریکا = Voice of America
سیدۆ د. مۆرگان = Sido D. Morgan
هۆژان = Hozhan
خاک تی ڤی = Khak TV
تەلەڤزیۆنی زانکۆ = University Television
کۆلێژی ئەندازیاری، زانکۆی سلێمانی = College of Engineering, University of Sulaimani
ئەنستیتۆتی مەستورە = Mastura Institute
ڕێکخراوی ئازادبوون = Azadbun Organization
زانکۆی سلێمانی = University of Sulaimani
پلاتفۆرمی دابڕان = Dabran platform
سمپۆزیۆمی فەلسەفەی زانست، زانکۆی سلێمانی = Philosophy of Science Symposium, University of Sulaimani
پێنجەمین کۆنفرانسی پلاتفۆرمی دابڕان = Fifth conference of the Dabran platform
ناوەندی سارا، سلێمانی = Sara Center, Sulaimani
دەربارەی حوسێن ڕابی = About Hossien Rabi
حوسێن ڕابی، کە بە ناوی حسێن حسێنی و Hossien Hossieni ـیش دەنووسێت، دکتۆرای لە فیزیای تیۆری هەیە و مامۆستایە لە کۆلێجی زانست لە زانکۆی سلێمانی. وانەی میکانیکی کوانتەم، فیزیای ئاماری، فیزیای بیرکاری و چەند بابەتێکی تر دەڵێتەوە. = Hossien Rabi, who also writes as Hossien Hossieni, has a PhD in theoretical physics and is a lecturer at the College of Science of the University of Sulaimani. He teaches quantum mechanics, statistical physics, mathematical physics and several other subjects.
بایەخ بە بایۆلۆژیای کوانتەم، مێژوو و فەلسەفەی فیزیا، و پەیوەندیی زانست و ئایین دەدات. سەرنووسەری لڤینی زانستی و دواتر زانستی نوێ و زانستی دابڕان بووە. = His interests are quantum biology, the history and philosophy of physics, and the relation between science and religion. He was editor-in-chief of Lvin Science and later of Zansti Nwe and Zansti Dabran.
هێڵی کات = Timeline
یەکەم بلۆگی زانستی، دەربارەی دیمەنی وزە (energy landscapes). = His first science blog, on energy landscapes.
ماڵپەڕی وانەکانی فیزیای بیرکاری و میکانیکی ئاماری بۆ خوێندکارانی زانکۆی سلێمانی. = Course websites on mathematical physics and statistical mechanics for students of the University of Sulaimani.
وەرگێڕانی «دیزاینی مەزن»ی ستیڤن هاوکینگ، بەش بە بەش لە ئینتەرنێت بڵاو کرایەوە. = His translation of Stephen Hawking's The Grand Design, published online part by part.
دەرچوونی لڤینی زانستی. ژمارە # لە مانگی شوباتدا کەوتە بازاڕ. = Lvin Science starts. Issue # went on sale in February.
یەکەم کتێبی خۆی. = His first book.
ماڵپەڕی لڤینی زانستی سەدان وتاری زانستی بڵاو کردەوە. = The Lvin Science website published hundreds of science articles.
کتێبی دووەمی خۆی و وەرگێڕانی «ئەودیوی فیزیا»ی هایزنبێرگ. = His second book, and the translation of Heisenberg's Physics and Beyond.
سەرنووسەری گۆڤاری زانستی دابڕان. = Editor-in-chief of the magazine Zansti Dabran.
وتووێژ لەگەڵ هۆژان بە بۆنەی کۆچی دوایی ستیڤن هاوکینگ. = A conversation with Hozhan on the death of Stephen Hawking.
وەرگێڕانی «بیرکاری»ی تیمۆسی گاوەرز. = Translation of Timothy Gowers's Mathematics.
وەرگێڕانی «شۆڕشی زانستی». = Translation of The Scientific Revolution.
دوو کتێبی نوێ: «سەرژمێرکاری» و «فەلسەفەی زیندەناسی». توێژینەوەیەکیش دەربارەی بازدان لە DNA لە گۆڤاری Chemical Physics. = Two new books, Statistics and Philosophy of Biology, and a paper on mutation in DNA in the journal Chemical Physics.
پەرەسەندنی فیزیا، کتێبەکەی ئاینشتاین و ئینفلد، بە کوردی. = The Evolution of Physics by Einstein and Infeld, in Kurdish.
دوایین ساڵی ماڵپەڕی لڤینی زانستی. = The last year of the Lvin Science website.
ژمارە #، دوایین ژمارەی زانستی دابڕان. = Issue #, the last issue of Zansti Dabran.
ئەو سی ساڵەی فیزیای هەژاند، بە کوردی. = Thirty Years That Shook Physics, in Kurdish.
جینی خۆپەرست: وتارێک لەسەر مانای ژیان. = The Selfish Gene: an article on the meaning of life.
لە تەلەڤزیۆن باسی وێنەکانی جەیمس وێب دەکات. = He talks about the James Webb pictures on television.
توێژینەوەکان = Research papers
توێژینەوەکانی لە بواری بایۆلۆژیای کوانتەم، مێژووی فیزیا، و زانست و ئایین. = His papers on quantum biology, the history of physics, and science and religion.
سەرەوە = Top
""".strip().splitlines())}
MONTH = {"کانوونی دووەمی": "January", "شوباتی": "February", "ئازاری": "March", "نیسانی": "April", "ئایاری": "May", "حوزەیرانی": "June", "تەمموزی": "July", "ئابی": "August", "ئەیلوولی": "September", "تشرینی یەکەمی": "October", "تشرینی دووەمی": "November", "کانوونی یەکەمی": "December", "زستانی": "Winter", "بەهاری": "Spring", "هاوینی": "Summer", "پایزی": "Autumn"}
WHO = {"نووسینی:": "By", "ئامادەکردنی:": "Prepared by", "وەرگێڕانی:": "Translated by", "بەشداری:": "With"}
sq = lambda t: re.sub(r"\s+", " ", t).strip()
def HAND(): f = C / "en" / "titles.json"; return json.loads(rd(f)) if f.exists() else {}   # titles translated by hand: they win over Gemma's
class Words:
    def __init__(s, titles, books): s.G = {**(json.loads(rd(TABLE)) if TABLE.exists() else {}), **HAND()}; s.T = titles; s.B = books; s.miss = {}
    def one(s, t):
        t = sq(t)
        if not KU.search(t): return t
        for d in (s.T, s.B, UI, s.G):
            if t in d: return d[t]
        n = re.findall(r"\d+", t); u = UI.get(re.sub(r"\d+", "#", t))
        if u and u.count("#") <= len(n): return re.sub("#", lambda _: n.pop(0), u)
        m = re.fullmatch(r"(\D+?) (\d{4})", t)
        if m and m[1] in MONTH: return f"{MONTH[m[1]]} {m[2]}"
        for a, b in ((r"بەرگی (.+)", "Cover of {}"), (r"بابەتی تر لە (.+)", "More from {}"), (r"(.+) \| حوسێن ڕابی", "{} | " + NAME)):
            m = re.fullmatch(a, t)
            if m:
                x = s.one(m[1]); return b.format(x) if x else None
        if "، " in t:
            L = [UI.get(x) for x in t.split("، ")]
            if all(L): return ", ".join(L)
        return None
    def __call__(s, t, note=True):
        L = []
        for x in sq(t).split(" · "):
            y = s.one(x)
            if y is None:
                if note: s.miss[sq(x)] = 1
                y = x
            L.append(y)
        return " · ".join(L)
JS = {"ڕایبگرە": "Pause", "بجووڵێنە": "Play", " بابەت": " items", "گەڕان لە هەموو ماڵپەڕەکە": "Search the whole website", "گەڕان": "Search", "ڕووکار و خوێندنەوە": "Look and reading", "ڕووکار": "Look", "گەردوون": "Cosmos", "تەختەڕەش": "Blackboard", "زێڕین": "Golden", "کلاسیک": "Classic", "ڕۆژنامە": "Newspaper", "سادە": "Plain", "ڕووناکی": "Brightness", "ڕووناک": "Light", "تاریک": "Dark", "قەبارەی نووسین": "Text size", "بچووک": "Small", "ئاسایی": "Normal", "زۆر گەورە": "Very large", "گەورە": "Large", "فۆنت": "Font", "بنەڕەتی": "Standard", "نەسخ": "Naskh", "کووفی": "Kufi"}
def js(t):
    for k in sorted(JS, key=len, reverse=True): t = re.sub(rf'(["\'>]){re.escape(k)}(?=["\'<])', lambda m: m[1] + JS[k], t)
    return t
def make(W, titles, urls, news, frame, note):
    """titles: Kurdish title -> English one, of the translated articles; urls: their ids; news(): the moving pictures; frame(): head and bar of an English page. Returns the Kurdish texts that have no English yet."""
    d = json.loads(re.sub(r"^window\.D=|;\s*$", "", rd(W / "data.js"))); w = Words(titles, {b[4]: b[1] for b in d["b"] if b[4]})
    pages = [f"{p}.html" for p in PAGES] + [f"c/{f.name}" for f in sorted((W / "c").glob("*.html")) if f.stem not in NOT and "<body" in rd(f)] + [f"w/{f.name}" for f in sorted((W / "w").glob("*.html"))]
    HAVE = set(pages) | {f"a/{i}.html" for i in urls}
    def move(t, src, out):   # addresses: the same page in English where there is one, otherwise the Kurdish one
        a = P.dirname(src); b = P.dirname(out)
        def f(m):
            u = html.unescape(m[2])
            if re.match(r"[a-z]+:|//|#|$", u): return m[0]
            h = re.match(r"([^?#]*)(.*)", u, re.S); q = P.normpath(P.join(a, h[1])); q = "index.html" if q == "." else q
            q = "en/" + q if m[1] == "href" and q in HAVE else q; r = P.relpath(q, b or "."); r = r[:-10] or "./" if r == "index.html" or r.endswith("/index.html") else r
            return f'{m[1]}="{E(r + h[2])}"'
        return re.sub(r'\b(href|src|poster)="([^"]*)"', f, t)
    def words(t):
        t = re.sub(r">([^<]*[\u0620-\u06d5][^<]*)<", lambda m: ">" + re.match(r"\s*", m[1])[0] + E(w(html.unescape(m[1]))).replace("&#x27;", "'").replace("&quot;", '"') + re.search(r"\s*$", m[1])[0] + "<", t)
        return re.sub(r'\b(alt|title|aria-label|placeholder)="([^"]*[\u0620-\u06d5][^"]*)"', lambda m: f'{m[1]}="{E(w(html.unescape(m[2])))}"', t)
    def body(src, out, t):
        L = re.split(r"(<script\b.*?</script>)", t, flags=re.S)
        return "".join(js(x) if i % 2 else move(words(x), src, out) for i, x in enumerate(L))
    def bar(src, out, s):   # the menu of the Kurdish page, with the way back to it where the search was
        h = re.search(r'<header class="top">.*?</header>', s, re.S)[0]; ku = P.relpath(src, P.dirname(out)); ku = ku[:-10] or "./" if ku.endswith("index.html") else ku
        return re.sub(r'(<nav>.*?</nav>)\s*<a class="ib" href="[^"]*search\.html".*?</a>', lambda m: m[1] + "\0", h, count=1, flags=re.S), f'<a class="ib lg" href="{ku}" lang="ckb" hreflang="ckb">کوردی</a>'
    def whole(src, out, main, title, desc, extra="", s=None):
        s = s or rd(W / src); up = "../" * out.count("/"); h, ku = bar(src, out, s); f = re.search(r"<footer>.*?</footer>", s, re.S)[0]
        s = frame(s, out, src, title, desc, up); a = s.index("<body"); b = s.index(">", a) + 1
        wr(W / out, s[:b] + body(src, out, h).replace("\0", ku) + main + body(src, out, f).replace("</p>", f"</p><p>{note}</p>", 1) + f'{extra}<script src="{up}en/t.js?1" defer></script><script src="{up}stats.js?1" defer></script></body></html>')
    for src in pages:
        s = rd(W / src); m = re.search(r"<main\b.*?</main>", s, re.S)[0]; out = "en/" + src; up = "../" * out.count("/"); x = ""
        if src == "index.html": m = news(m); x = f'<script src="data.js?1" defer></script><script src="home.js?1" defer></script><script src="{up}top.js?4" defer></script>'
        if src == "issues.html": x = f'<script src="{up}issues.js" defer></script>'
        if src == "about.html" and (P.exists(b := P.join(P.dirname(__file__), "about.en.html"))) and 'class="t bio"' in m: m = re.sub(r'<div class="t bio">.*?</div>', lambda _: open(b, encoding="utf8").read(), m, count=1, flags=re.S)   # his biography has its own English text
        n = body(src, out, m)
        if src == "books.html": n = re.sub(r'<h3>([^<]*)</h3><div class="m en">([^<]*)</div>', lambda q: f'<h3>{q[1]}</h3><div class="m en">{q[2][len(q[1]):].lstrip(" ·") if q[2].startswith(q[1]) else q[2]}</div>'.replace('<div class="m en"></div>', ""), n)
        k = re.search(r"</main>\s*(<script>.*?</script>)", s, re.S); x = (js(k[1]) if k else "") + x
        if src.startswith("c/") or src in ("own.html", "magazine.html"):   # political articles without a checked English text are left out of the lists
            n = re.sub(r'<li class="k" data-s="[^"]*\bsiyaset\b[^"]*">(?:(?!</li>).)*</li>', lambda q: q[0] if re.search(r'href="(?:\.\./)?a/([\w-]+)\.html"', q[0]) and re.search(r'a/([\w-]+)\.html"', q[0])[1] in urls else "", n, flags=re.S); n = re.sub(r'<option value="siyaset">[^<]*</option>', "", n)
        h = re.search(r"<h1[^>]*>(.*?)</h1>", n, re.S); t = NAME + ": physics and science" if src == "index.html" else (re.sub("<[^>]+>", "", h[1]) if h else NAME) + " | " + NAME
        whole(src, out, n, html.unescape(t), None, x, s)
    # the journey through the years and the mix
    U = lambda t: w.one(t); A = [[a[0], U(a[1]), a[2], U(a[3]), a[4]] for a in d["a"]]
    for a in d["a"]: w(a[1])
    D = dict(d, a=[a for a in A if a[1] and not KU.search(a[1])], o=[], l=[l[:3] + [w(l[3])] for l in d["l"]], b=[b[:4] + [b[1] if b[4] else "", b[5]] for b in d["b"]], m=[x[:2] + [w(x[2])] for x in d["m"]], e={k: w(v) for k, v in d["e"].items()}, t={i: 1 for i in urls})
    wr(W / "en/data.js", "window.D=" + json.dumps(D, ensure_ascii=False, separators=(",", ":")) + ";")
    h = js(rd(W / "home.js")).replace('href="a/${x[0]}.html"', 'href="${D.t[x[0]]?"":"../"}a/${x[0]}.html"').replace('href="m/', 'href="../m/').replace('src="m/', 'src="../m/').replace('src="b/', 'src="../b/').replace('const pic=u=>/^https/.test(u)?u+\'" referrerpolicy="no-referrer\':u;', 'const pic=u=>/^https/.test(u)?u+\'" referrerpolicy="no-referrer\':"../"+u;'); wr(W / "en/home.js", h)
    t = js(rd(W / "t.js")).replace('".top a.ib"', '".top a.ib:not(.lg)"').replace("const a=D.a;", "const a=D.a.filter(x=>D.t[x[0]]);").replace('r+"data.js"', 'r+"en/data.js"').replace('r+"a/"', 'r+"en/a/"'); wr(W / "en/t.js", t)
    return w, whole, body
