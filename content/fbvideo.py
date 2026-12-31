"""Brings the videos that Hossien uploads to his own Facebook page (facebook.com/hhossieni2) to the site, by itself. Runs on GitHub every hour (.github/workflows/facebook.yml).
Needs the repository secret FB_TOKEN: a key of the page, made by somebody who runs the page. Without it nothing happens.
Taken: public videos and reels uploaded on the page after START. Not taken: videos he only shares, and videos whose text is about politics, family or arrests (WAIT); those he can add himself.
#site in the text of a video always takes it, #nosite never takes it. A video deleted in /admin/ stays deleted."""
import json, os, re, html, sys, pathlib, datetime, urllib.request, urllib.parse, urllib.error
C = pathlib.Path(__file__).resolve().parent; P = C / "posts"; I = C / "img"
KEY = os.environ.get("FB_TOKEN", "").strip(); PAGE = "hhossieni2"; START = "2026-12-31T11:00:00"; MOST = 5
API = "https://graph.facebook.com/v23.0/"; E = lambda t: html.escape(t, quote=True)
WAIT = re.compile("سیاس|پەرلەمان|هەڵبژاردن|حکومەت|حکوومەت|حیزب|حزب|پارتی|یەکێتیی? نیشتمانی|یەکێتی نیشتیمانی|دەسەڵات|سەرۆک|بارزانی|تاڵەبانی|تاڵەبانیی|خامنەیی|ترەمپ|ترامپ|ئیسرائیل|جەنگ|شەڕ|چەکدا|سەربازی|پێشمەرگە|ڕیفراندۆم|ئۆپۆزسیۆن|خۆپیشاندان|مووچە|\bگیرا(?:م|نم|نی)|دەستگیر|ئاسایش|زیندان|بەندیخانە|خێزان|هاوسەر|کچەکەم|کوڕەکەم"
    "|politic|parliament|election|government|\\bwar\\b|\\bPUK\\b|\\bKDP\\b|\\bMEPS\\b|president|arrest|prison|security forces|trump|israel|khamenei|\\bfamily\\b", re.I)
def norm(t): return re.sub("[ـ\u200b-\u200f\ufeff]", "", re.sub("ه\u200c", "ە", t or "").replace("ي", "ی").replace("ى", "ی").replace("ك", "ک"))
def api(path, **q):
    r = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(q), headers={"Authorization": "Bearer " + KEY})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e:
        try: x = json.load(e)["error"]; m = f'{x.get("type")} {x.get("code")}/{x.get("error_subcode", "")}'   # never the text itself: this log is public
        except Exception: m = str(e.code)
        raise RuntimeError(m) from None
def page():
    """the number of the page; the key must belong to his page and to no other"""
    global KEY
    try:   # the key of a person: take the key of the page from it
        for a in api("me/accounts", fields="id,username,link,access_token", limit=100).get("data", []):
            if PAGE in (a.get("username"), (a.get("link") or "").rstrip("/").split("/")[-1]): KEY = a["access_token"]; return a["id"]
    except RuntimeError: pass
    a = api("me", fields="id,username,link")
    if PAGE not in (a.get("username"), (a.get("link") or "").rstrip("/").split("/")[-1]): raise SystemExit("::error::FB_TOKEN is not a key of the page " + PAGE)
    return a["id"]
def when(v): return datetime.datetime.strptime(v["created_time"][:19], "%Y-%m-%dT%H:%M:%S")
def videos(i):
    F = "id,title,description,created_time,permalink_url,picture,embeddable,published,live_status,privacy,format,thumbnails{uri,width,height,is_preferred}"; V = {}
    for edge in ("videos", "video_reels"):
        try: L = api(f"{i}/{edge}", fields=F, limit=25, **({"type": "uploaded"} if edge == "videos" else {})).get("data", [])
        except RuntimeError as e:
            if edge == "videos": raise
            print("reels:", e); L = []
        for v in L: V.setdefault(v["id"], v)
    return sorted(V.values(), key=when)
def text(v):
    """title and paragraphs, from what he wrote with the video"""
    t = re.sub(r"https?://\S+", "", v.get("description") or ""); L = [" ".join(re.sub(r"#(?:no)?site\b", "", l, flags=re.I).split()) for l in t.splitlines()]
    L = [l for l in L if re.sub(r"#\S+|\W", "", l)]; h = " ".join((v.get("title") or "").split())
    if not h and L:
        h = L[0]
        if len(h) <= 110: L = L[1:]
        else:
            m = re.match(r"(.{25,110}?)[.؟!?؛:](?:\s|$)", h); h = m[1] + (h[m.end(1)] if h[m.end(1)] in "؟!?" else "") if m else h[:100].rsplit(" ", 1)[0] + "…"
    h = re.sub(r"\s*#(\S+)", lambda m: " " + m[1].replace("_", " "), h).strip()
    return h, L
def shape(v):
    for f in reversed(v.get("format") or []):
        if f.get("width") and f.get("height"): return f["width"], f["height"]
    for t in (v.get("thumbnails") or {}).get("data", []):
        if t.get("width") and t.get("height"): return t["width"], t["height"]
    return 16, 9
def picture(v):
    T = (v.get("thumbnails") or {}).get("data", []); u = next((t["uri"] for t in T if t.get("is_preferred")), T[0]["uri"] if T else v.get("picture"))
    if not u: return ""
    try: b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
    except Exception: print("no picture:", v["id"]); return ""
    x = "jpg" if b[:2] == b"\xff\xd8" else "png" if b[:4] == b"\x89PNG" else "webp" if b[8:12] == b"WEBP" else ""
    if not x or len(b) > 6_000_000: return ""
    I.mkdir(exist_ok=True); (I / f'fb-{v["id"]}.{x}').write_bytes(b); return f'up/fb-{v["id"]}.{x}'
def post(v):
    h, L = text(v); at = when(v) + datetime.timedelta(hours=3); day = at.strftime("%Y-%m-%d"); w, k = shape(v)   # Kurdistan time
    u = urllib.parse.urljoin("https://www.facebook.com/", v.get("permalink_url") or f'watch/?v={v["id"]}')
    s = ' style="aspect-ratio:%d/%d;max-width:%dpx;margin-inline:auto"' % (w, k, max(260, round(620 * w / k))) if k > w else ""
    return dict(id="n" + at.strftime("%Y%m%d%H%M%S"), title=h or "ڤیدیۆ " + "/".join(reversed(day.split("-"))), sec="video", secs=["video"], date=day, by="", src="", own=False, img=picture(v), cap="",
        html=f'<div class="b-vid"{s}><iframe src="https://www.facebook.com/plugins/video.php?href={urllib.parse.quote(u, safe="")}&amp;show_text=false" title="Facebook" loading="lazy" scrolling="no" allow="autoplay; encrypted-media; picture-in-picture; web-share; fullscreen" allowfullscreen></iframe></div>' + "".join(f"<p>{E(l)}</p>" for l in L),
        at=int(when(v).replace(tzinfo=datetime.timezone.utc).timestamp() * 1000), fb=v["id"])
def main():
    if not KEY: print("no key yet (repository secret FB_TOKEN): nothing done"); return
    old = "".join(f.read_text(encoding="utf8") for f in P.glob("*.json")); n = 0
    for v in videos(page()):
        i = v["id"]; t = norm((v.get("title") or "") + " " + (v.get("description") or "")); f = P / ("n" + (when(v) + datetime.timedelta(hours=3)).strftime("%Y%m%d%H%M%S") + ".json")
        if v["created_time"][:19] < START or f.exists() or re.search(rf"(?<!\d){i}(?!\d)", old): continue
        if v.get("live_status") not in (None, "VOD") or v.get("published") is False or v.get("embeddable") is False or (v.get("privacy") or {}).get("value", "EVERYONE") not in ("EVERYONE", ""): print("not public or not ready:", i); continue
        if re.search(r"#nosite\b", t, re.I): print("he said no:", i); continue
        if WAIT.search(t) and not re.search(r"#site\b", t, re.I): print("::notice::left for him to decide:", i); continue
        if n >= MOST: print("the rest next time"); break
        f.write_text(json.dumps(post(v), ensure_ascii=False), encoding="utf8"); n += 1; print("new video:", i)
    print("videos added:", n)
if __name__ == "__main__":
    try: main()
    except RuntimeError as e: sys.exit(f"::error::Facebook did not answer as expected ({e}). If this stays, make a new FB_TOKEN")
