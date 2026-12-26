"""Reads articles aloud with the free Vekol voice (Revge, CC BY-NC 4.0: keep the credit line, no ads on the site).
python3 content/voice.py site MINUTES      makes voice/<id>.mp3 for articles without a voice or with a changed text, newest first
python3 content/voice.py site list         only says how many are waiting
The voice itself is in the folder named by TTS (a copy of github.com/Revge/vekol-tts-ckb-edge with model.onnx)."""
import sys, re, json, os, time, html, hashlib, subprocess, pathlib
from html.parser import HTMLParser
from multiprocessing import Pool
ROOT = pathlib.Path(__file__).resolve().parent.parent; W = pathlib.Path(sys.argv[1]); OUT = ROOT / "voice"; IX = OUT / "index.json"; V = None
KU = "\u0600-\u06ff"; DIG = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
SK = re.compile(r"^\s*(سەرچاوە|ئا\s*:|و\s*:|ن\s*:|نووسینی|نوسینی|ئامادەکردنی|وەرگێڕانی|لینک|بۆ زانیاری زیاتر)")
def big(m):
    d = m[0]; w = []
    while len(d) > 12: w.append("ملیار"); d = d[:-9]
    n = int(d); return " ".join([f"{n // 1000} هەزار" if n >= 10000 and n % 1000 == 0 else str(n)] + w)
def clean(t):
    t = re.sub("[هھ]\u200c", "ە", t).replace("ٶ", "ۆ").replace("ؤ", "ۆ")
    t = t.replace("ي", "ی").replace("ى", "ی").replace("ك", "ک").replace("\u200c", "").replace("\u200f", "").replace("\u200e", "").replace("\xa0", " ").translate(DIG)
    t = re.sub(r"https?://\S+|www\.\S+|\S+@\S+", "", t)
    t = re.sub(r"\([^()]*[A-Za-z][^()]*\)", "", t)   # (English name) after a Kurdish one
    t = re.sub(r"(?<=\d)[,٬](?=\d{3})", "", t)
    t = re.sub(r"\d{16,}", big, t)   # the voice cannot say such long numbers: 114 and 21 zeros -> 114 هەزار ملیار ملیار
    t = re.sub(r"(\d+)\s*[-–]\s*(\d+)", r"\1 تا \2", t)
    t = re.sub(r"(\d+)[.٫](\d+)", lambda m: f"{m[1]} پۆینت {' '.join('سفر' for _ in range(len(m[2]) - len(m[2].lstrip('0'))))} {int(m[2]) if int(m[2]) else ''}", t)
    t = re.sub(r"[%٪]\s*(\d[^\s]*( پۆینت +\d+)?)", r"لە سەدا \1", t); t = re.sub(r"(\d+( پۆینت +\d+)?)\s*[%٪]", r"لە سەدا \1", t)
    t = re.sub(r"[A-Za-z\u0370-\u03ff][\w'’.\-]*", " ", t)
    t = t.replace("؟", "؟ ").replace('"', "").replace("«", "").replace("»", "").replace("'", "")
    t = re.sub(r"\s-\s|[–—]", "، ", t).replace("-", " ")
    t = re.sub(rf"[^{KU}0-9\s.!:,؛]", " ", t)
    t = re.sub(r"([.!؟:،؛,])(\s*[.!؟:،؛,])+", r"\1", t)
    return re.sub(r"\s+", " ", t).strip(" ،,:؛")
class Text(HTMLParser):   # the title and the text of an article page, one line per paragraph
    SKIP = {"iframe", "video", "table", "figure", "script", "style"}; LINE = {"br", "p", "div", "li", "h2", "h3", "h4", "tr", "blockquote", "ul", "ol"}; VOID = {"img", "br", "input", "hr", "source", "meta", "link", "wbr", "col", "embed"}
    def __init__(s): super().__init__(); s.h1 = ""; s.o = []; s.inh = False; s.dep = 0; s.sk = 0; s.done = False
    def handle_starttag(s, t, a):
        if t == "h1": s.inh = True
        if s.done: return
        if s.dep:
            if t in s.LINE: s.o.append("\n")
            if t == "div": s.dep += 1
            if t in s.SKIP: s.sk += 1
        elif t == "div" and dict(a).get("class") == "t": s.dep = 1
    def handle_endtag(s, t):
        if t == "h1": s.inh = False
        if s.done or not s.dep: return
        if t in s.SKIP and s.sk: s.sk -= 1
        if t in s.LINE: s.o.append("\n")
        if t == "div":
            s.dep -= 1
            if not s.dep: s.done = True
    def handle_data(s, d):
        if s.inh: s.h1 += d
        elif s.dep and not s.sk and not s.done: s.o.append(re.sub(r"\s+", " ", d))
def paras(page):
    x = Text(); x.feed(page); P = []
    for l in "".join(x.o).split("\n"):
        if SK.search(re.sub("[هھ]\u200c", "ە", l)) and len(l) < 140: continue
        l = clean(l)
        if len(re.findall(f"[{KU}]", l)) > 2: P.append(l)
    return [clean(x.h1)] + P
def chunks(p):
    for s in re.split(r"(?<=[.!؟:])\s+|(?<=[؟!])", p):
        for c in V._split_long(s.strip(), 90) if s and s.strip() else []:
            while len(c) > 170:   # sentences typed without any commas
                k = c.rfind(" و ", 60, 150); k = k if k > 0 else c.rfind(" ", 60, 140); k = k if k > 0 else 140
                yield c[:k].strip() + "."; c = c[k:].strip()
            if re.search(f"[{KU}0-9]", c): yield c
def start(end):
    global V, END; END = end; sys.path.insert(0, os.environ.get("TTS", "/tmp/tts")); import onnxruntime as ort; one = ort.InferenceSession
    def S(*a, **k): o = ort.SessionOptions(); o.intra_op_num_threads = o.inter_op_num_threads = 1; return one(*a, sess_options=o, **k)
    ort.InferenceSession = S; import vekol_tts; V = vekol_tts
def make(j):
    i, ps, h = j
    if time.time() > END: return None
    try:
        import numpy as np
        P = []; gap = lambda s: np.zeros(int(s * V.SR), np.float32)
        for p in ps:
            for c in chunks(p): P += [V._synth_one(c).astype(np.float32), gap(.38 if c[-1] in ".؟!" else .16)]
            P.append(gap(.45))
        a = np.concatenate(P); a = np.clip(a / (np.percentile(np.abs(a), 99.9) * 1.12), -1, 1); o = OUT / f"{i}.mp3"; t = OUT / f".{i}.mp3"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", str(V.SR), "-ac", "1", "-i", "-", "-codec:a", "libmp3lame", "-b:a", "24k", "-metadata", "artist=Vekol TTS (Revge), CC BY-NC 4.0", str(t)], input=(a * 32767).astype("<i2").tobytes(), check=True); t.rename(o)
        print(i, round(len(a) / V.SR), "s", flush=True); return i, dict(s=round(len(a) / V.SR), h=h)
    except Exception as e: print("not made:", i, repr(e)[:200], flush=True); return None
if __name__ == "__main__":
    X = json.loads(IX.read_text()) if IX.exists() else {}; L = json.loads((W / "admin/index.json").read_text(encoding="utf8"))["posts"]; again = set(json.loads((W / "admin/revoice.json").read_text())) if (W / "admin/revoice.json").exists() else set(); J = []
    for p in L:
        i = p["id"]; ps = paras((W / f"a/{i}.html").read_text(encoding="utf8")); h = hashlib.sha1("\n".join(ps).encode()).hexdigest()[:10]
        if sum(map(len, ps)) < 120 and i not in X: continue
        if i in X: need = X[i]["h"] != h
        else: need = i in again or not (W / f"v/{i}.mp3").exists()
        if need: J.append((i, ps, h))
    print("waiting:", len(J), flush=True)
    if sys.argv[2:] == ["list"]: sys.exit()
    ids = {p["id"] for p in L}; OUT.mkdir(exist_ok=True)
    for i in [k for k in X if k not in ids]: X.pop(i); (OUT / f"{i}.mp3").unlink(missing_ok=True)   # articles taken off the site
    end = time.time() + 60 * float(sys.argv[2])
    if J:
        with Pool(min(os.cpu_count(), len(J)), start, (end,)) as pool:
            for r in pool.imap(make, J):
                if r: X[r[0]] = r[1]
    IX.write_text(json.dumps(X, separators=(",", ":"), sort_keys=True)); print("made in all:", len(X))
