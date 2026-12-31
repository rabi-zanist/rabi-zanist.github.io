// the question box: finds the matching passages here, the answer comes from the helper on Cloudflare (bot/worker.js)
(function () {
  if (window.top !== window) return;   // not inside the admin's editor
  var READ = document.currentScript.dataset.read, API = '__API__', root = (document.currentScript.getAttribute('src').match(/^(\.\.\/)*/) || [''])[0];
  var svg = function (d, s) { return '<svg viewBox="0 0 24 24" width="' + s + '" height="' + s + '" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + d + '"/></svg>'; };
  var el = function (t, c, x) { var e = document.createElement(t); if (c) e.className = c; if (x) e.textContent = x; return e; };
  var btn = el('button', 'rc-btn'); btn.type = 'button'; btn.setAttribute('aria-expanded', 'false'); btn.setAttribute('aria-controls', 'rc');
  btn.innerHTML = svg('M4 5h16v11H9l-5 4zM9 10.500h.01M12 10.500h.01M15 10.500h.01', 22) + '<span>ژیری دەستکرد</span>';
  var box = el('section', 'rc'); box.id = 'rc'; box.hidden = true; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'پرسیاری زانستی');
  box.innerHTML = '<header><b>پرسیاری زانستی</b><button type="button" aria-label="داخستن">' + svg('M6 6l12 12M18 6 6 18', 22) + '</button></header>' +
    '<div class="rc-log" aria-live="polite"></div><form><input name="q" maxlength="400" autocomplete="off" placeholder="پرسیارێکی زانستی بنووسە..." aria-label="پرسیارەکەت"><button aria-label="ناردن">' + svg('M20 12H5M11 5l-7 7 7 7', 22) + '</button></form>' +
    '<p class="rc-note">وەڵامەکان ژیریی دەستکرد دەیاننووسێت، و لەوانەیە هەڵەیان تێدا بێت. زانیاریی کەسی مەنووسە.</p>';
  document.body.appendChild(btn); document.body.appendChild(box);
  var log = box.querySelector('.rc-log'), form = box.querySelector('form'), inp = form.q, prev = '', busy = false, idx = null;

  var say = function (cls, text) { var d = el('div', 'rc-m ' + cls); if (text) d.appendChild(el('p', '', text)); log.appendChild(d); log.scrollTop = log.scrollHeight; return d; };
  var hello = function () {
    if (log.firstChild) return;
    say('bot', 'ئەم کاتەت باش! پرسیارێک زانستی بکە.');
  };
  var open = function (o) { box.hidden = !o; btn.hidden = o; btn.setAttribute('aria-expanded', String(o)); if (o) { hello(); inp.focus(); load(); } else btn.focus(); };
  btn.onclick = function () { open(true); };
  box.querySelector('header button').onclick = function () { open(false); };
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !box.hidden) open(false); });

  // ---- find the passages that match the question, in the visitor's browser
  var norm = function (s) {
    return s.toLowerCase().replace(/[هھ]\u200c/g, 'ە').replace(/[\u200b-\u200f\u064b-\u0652ـ]/g, '').replace(/ك/g, 'ک').replace(/[يى]/g, 'ی').replace(/ھ/g, 'ه').replace(/ڕ/g, 'ر').replace(/ڵ/g, 'ل')
      .replace(/ێ/g, 'ی').replace(/ۆ/g, 'و').replace(/وو/g, 'و').replace(/(^|[^\w\u0600-\u06ff])([\u0600-\u06ff]+)ه(?=$|[^\w\u0600-\u06ff])/g, '$1$2ە');
  };
  var STOP = {}; norm('چییە چیە چی چۆن بۆچی بۆ لە بە کە و یان ئەم ئەو ئەمە ئەوە هەیە نییە لەسەر سەبارەت دەربارەی باسی بکە پێم بڵێ ڕوون بکەوە ئایا کێ کەی کوێ هەر وەک لەگەڵ بەڵام من تۆ ئێمە دەبێت دەکات دەتوانیت بە شێوەیەکی سادە سادەیی what is the a an of how why who when does do are in on and to explain tell me about دروست دەبن دەبێ دەبێتەوە بوو بووە بوون کار کاردەکات دەکەن ڕوویدا ڕوودەدات چییەوە دەربارە لەبارەی')
    .split(/\s+/).forEach(function (w) { STOP[w] = 1; });
  var SAME = [['ریژەیی', 'نسبی', 'نسبییەت', 'relativity'], ['کوانتەم', 'کوانتەمی', 'کوانتم', 'quantum'], ['کیشکردن', 'gravity', 'راکیشان'],
    ['روناکی', 'light'], ['ئەستیرە', 'star', 'stars'], ['گەردون', 'universe', 'cosmos'], ['ئەتوم', 'گەردیلە', 'atom'], ['وزە', 'energy'], ['زەمەن', 'کات', 'time'], ['ئاینشتاین', 'ئانیشتاین', 'ئەنشتاین', 'einstein'],
    ['نیوتن', 'newton'], ['هوکین', 'هوکینگ', 'هاوکینگ', 'hawking'], ['فاینمان', 'فینمان', 'feynman'], ['گالیلو', 'galileo'], ['تەنولکە', 'particle', 'particles'], ['ماتماتیک', 'بیرکاری', 'mathematics', 'math'], ['خور', 'sun'], ['هەسارە', 'planet', 'planets'], ['هیگز', 'higgs']].map(function (g) { return g.map(function (w) { return norm(w); }); });
  // names of two words that are written in several ways: they are looked up whole
  var NAMES = [[/(کون|چال)\S*\s*رەش\S*|black holes?/g, 'کونە رەش|کونی رەش|کونەرەش|چالە رەش|چالی رەش|چالەرەش|کون رەش'], [/کەش\s*و?\s*هەوا\S*|گەرمبونی?\S*( زەوی)?|climate( change)?|global warming/g, 'کەشوهەوا|کەش و هەوا|گەرمبون|گەرم بون'],
    [/تەقینەوە\S* (گەورە|مەزن)\S*|بیگ\s*بانگ\S*|big bang/g, 'تەقینەوە گەورە|تەقینەوەی گەورە|تەقینەوە مەزن|بیگ بانگ|بیگبانگ']].map(function (x) { return [x[0], x[1].split('|')]; });
  var words = function (s) { return (norm(s).match(/[a-z0-9\u0600-\u06ff]{2,}/g) || []); };
  var load = function () {
    if (!idx) idx = fetch(root + 'ask.json').then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (a) {
      var P = [];
      a.forEach(function (x) { x[2].forEach(function (p, k) { var w = words(p); P.push({ id: x[0], t: x[1], k: k, w: ' ' + w.join(' ') + ' ', n: w.length, h: ' ' + words(x[1]).join(' ') + ' ' }); }); });
      return P;
    }).catch(function () { idx = null; return []; });
    return idx;
  };
  var count = function (s, w) { var n = 0, i = -1; w = ' ' + w; while ((i = s.indexOf(w, i + 1)) > -1 && n < 9) n++; return n; };
  var find = function (P, q) {
    var nq = norm(q).replace(/[^\w\u0600-\u06ff]+/g, ' '), big = []; NAMES.forEach(function (n) { var z = nq.replace(n[0], ' '); if (z !== nq) { big.push(n[1]); nq = z; } });
    var ws = words(nq).filter(function (w) { return !STOP[w]; }).filter(function (w, i, a) { return a.indexOf(w) === i; }).slice(0, 10), S = P.map(function () { return 0; }), hit = 0;
    big.concat(ws).forEach(function (w) {
      var alt = typeof w !== 'string' ? w : [w.length > 6 ? w.slice(0, w.length - 2) : w.length > 4 ? w.slice(0, w.length - 1) : w];
      if (typeof w === 'string') SAME.forEach(function (g) { if (g.some(function (x) { return x === w || (x.length > 3 && w.indexOf(x) === 0); })) alt = alt.concat(g); });
      var tf = P.map(function (p) { var a = 0, b = 0; alt.forEach(function (x) { a = Math.max(a, count(p.w, x)); b = Math.max(b, count(p.h, x)); }); return [a, b]; });
      var df = tf.filter(function (x) { return x[0] || x[1]; }).length; if (!df) return; hit++;
      var idf = Math.log(1 + P.length / df);
      tf.forEach(function (x, i) { S[i] += idf * (x[0] * 2.2 / (x[0] + .5 + .7 * P[i].n / 130) + (x[1] ? 2.2 : 0)); });
    });
    var used = {}, out = [];
    P.map(function (p, i) { return [S[i], p]; }).sort(function (a, b) { return b[0] - a[0]; }).some(function (x, i, a) {
      if (!hit || x[0] < a[0][0] * .45 || out.length === 5) return true;
      used[x[1].id] = (used[x[1].id] || 0) + 1; if (used[x[1].id] <= 2) out.push(x[1]);
    });
    return out;
  };

  // ---- show the answer
  var inline = function (p, s, refs, seen) {
    s.split(/(\*\*[^*]+\*\*|\[\d+(?:\s*[,،]\s*\d+)*\])/).forEach(function (x) {
      var b = x.match(/^\*\*(.+)\*\*$/), r = x.match(/^\[([\d\s,،]+)\]$/);
      if (b) p.appendChild(el('b', '', b[1]));
      else if (r) r[1].split(/[,،]/).forEach(function (n) { var f = refs[+n - 1]; if (!f) return; seen[f.id] = f; var a = el('a', 'rc-ref', String(+n)); a.href = root + 'a/' + f.id + '.html'; a.title = f.t; p.appendChild(a); });
      else if (x) p.appendChild(document.createTextNode(x));
    });
  };
  var draw = function (d, text, refs, end) {
    var seen = {}, stick = log.scrollHeight - log.scrollTop - log.clientHeight < 60; d.textContent = '';
    text.split(/\n+/).forEach(function (l) { l = l.replace(/^#+\s*/, '').replace(/^\s*[*-]\s+/, '• ').trim(); if (l) { var p = el('p'); inline(p, l, refs, seen); d.appendChild(p); } });
    var ids = Object.keys(seen);
    if (end && ids.length) { var s = el('div', 'rc-src'); s.appendChild(el('span', '', 'بابەتەکان:')); ids.forEach(function (i) { var a = el('a', '', seen[i].t); a.href = root + 'a/' + i + '.html'; s.appendChild(a); }); d.appendChild(s); }
    if (stick) log.scrollTop = log.scrollHeight;
  };
  var MSG = { busy: 'پرسیارەکان زۆر بوون. تکایە خولەکێک چاوەڕێ بکە.', daily: 'بەشی ئەمڕۆی وەڵامە خۆڕاییەکان تەواو بوو. تکایە سبەی هەوڵ بدەوە.' };
  var fallback = function (d, code, refs) {
    d.textContent = ''; d.appendChild(el('p', '', MSG[code] || 'ببورە، ئێستا وەڵامدانەوە کار ناکات. تکایە دواتر هەوڵ بدەوە.'));
    var seen = {}; refs.forEach(function (f) { seen[f.id] = f; });
    if (refs.length) { var s = el('div', 'rc-src'); s.appendChild(el('span', '', 'ئەم بابەتانە یارمەتیت دەدەن:')); Object.keys(seen).forEach(function (i) { var a = el('a', '', seen[i].t); a.href = root + 'a/' + i + '.html'; s.appendChild(a); }); d.appendChild(s); }
  };
  // questions about the site itself get links to its pages
  var PAGES = [[/کت[ێی]ب|\bbooks?\b/i, 'books.html', 'کتێبەکان'], [/گ[ۆو][ڤف]ار|magazine/i, 'issues.html', 'گۆڤارەکان'], [/وانە|lecture/i, 'lectures.html', 'وانەکان'], [/چاوپ[ێی]کەوتن|interview/i, 'interviews.html', 'چاوپێکەوتنەکان'], [/ڕابی|رابی|حوس[ێی]ن|حس[ێی]ن|\brabi\b|hoss?[ie]*n/i, 'about.html', 'دەربارە']];
  var pages = function (d, q) {
    var l = PAGES.filter(function (x) { return x[0].test(q); }); if (!l.length || d.querySelector('.rc-src')) return;
    var s = el('div', 'rc-src'); s.appendChild(el('span', '', 'لاپەڕەکان:')); l.forEach(function (x) { var a = el('a', '', x[2]); a.href = root + x[1]; s.appendChild(a); }); d.appendChild(s); log.scrollTop = log.scrollHeight;
  };
  var send = async function (q) {
    q = q.trim(); if (busy || q.length < 2) return; busy = true; inp.value = '';
    say('me', q); var d = say('bot'); d.classList.add('wait'); d.appendChild(el('p', '', 'دەگەڕێم...')); var refs = [];
    try {
      refs = find(await load(), q);
      var ctl = new AbortController(), tm = setTimeout(function () { ctl.abort(); }, 70000);
      var r = await fetch(API, { method: 'POST', headers: { 'content-type': 'application/json' }, signal: ctl.signal, body: JSON.stringify({ q: q, prev: prev, refs: refs.map(function (f) { return [f.id, f.k]; }) }) });
      if (!r.ok) { var e = await r.json().catch(function () { return {}; }); clearTimeout(tm); fallback(d, e.error, refs); }
      else {
        var rd = r.body.getReader(), dec = new TextDecoder(), buf = '', text = '';
        for (;;) {
          var c = await rd.read(); if (c.done) break; buf += dec.decode(c.value, { stream: true });
          var L = buf.split('\n'); buf = L.pop();
          L.forEach(function (l) { if (l.indexOf('data:') || /\[DONE\]/.test(l)) return; try { var j = JSON.parse(l.slice(5)), o = j.choices && j.choices[0]; text += (o ? (o.delta && o.delta.content) || '' : j.response) || ''; } catch (x) {} });
          if (!/[\u0400-\u052f\u3040-\u9fff\uac00-\ud7af]/.test(q)) text = text.replace(/[\u0400-\u052f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+/g, '');   // the model sometimes slips into another script
          if (text) { d.classList.remove('wait'); draw(d, text, refs); }
        }
        clearTimeout(tm); if (text.trim()) { draw(d, text, refs, true); pages(d, q); prev = q; } else fallback(d, 'ai', refs);
      }
    } catch (x) { fallback(d, 'net', refs); }
    d.classList.remove('wait'); busy = false;
  };
  form.onsubmit = function (e) { e.preventDefault(); send(inp.value); };
  // the button beside the search boxes: the words typed there go to the question box
  ['sbox', 'sf'].forEach(function (id) {
    var f = document.getElementById(id), i = f && f.querySelector('input'); if (!i) return;
    var b = el('button', 'askb', 'ژیریی دەستکرد'); b.type = 'button'; b.title = 'پرسیارەکەت بنووسە و لێرە بدە: لە بابەتەکانی ماڵپەڕەکەوە وەڵامت دەداتەوە';
    b.onclick = function () { var t = i.value; if (id === 'sbox') f.hidden = true; open(true); if (t.trim().length > 1) { send(t); i.value = ''; } }; f.appendChild(b);
  });
  // ---- a short summary of the article, on request
  var art = location.pathname.match(/\/a\/([\w-]+)\.html$/), ent = document.querySelector('article > .t'), by = document.querySelector('article > .m');
  if (READ && art && ent && by && ent.textContent.trim().length > 700) {
    var sb = el('div', 'sumb'), go = el('button', '', 'کورتەی بابەتەکە'), out = el('div', 'sumb-t'), got = false;
    go.type = 'button'; go.setAttribute('aria-expanded', 'false'); out.hidden = true; out.setAttribute('aria-live', 'polite'); sb.appendChild(go); sb.appendChild(out);
    var after = document.querySelector('article > .vo') || by; after.parentNode.insertBefore(sb, after.nextSibling);
    go.onclick = async function () {
      if (go.disabled) return;
      if (got) { out.hidden = !out.hidden; go.setAttribute('aria-expanded', String(!out.hidden)); go.textContent = out.hidden ? 'کورتەی بابەتەکە' : 'شاردنەوەی کورتە'; return; }
      go.disabled = true; go.textContent = 'کورتە ئامادە دەکرێت...'; out.textContent = '';
      var err = 'ببورە، ئێستا کورتەکە ئامادە نەکرا. تکایە دواتر هەوڵ بدەوە.', lines = [];
      try {
        var r = await fetch(API + 'sum', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ id: art[1] }) }), j = await r.json();
        if (j.s) lines = j.s.split(/\n+/).map(function (l) { return l.replace(/^\s*(?:[-*•]|\d+[.)])\s*/, '').replace(/\*\*/g, '').trim(); }).filter(Boolean); else err = MSG[j.error] || err;
      } catch (e) {}
      go.disabled = false; out.hidden = false;
      if (!lines.length) { out.appendChild(el('p', '', err)); go.textContent = 'کورتەی بابەتەکە'; return; }
      got = true; var ul = el('ul'); lines.forEach(function (l) { ul.appendChild(el('li', '', l)); }); out.appendChild(ul); out.appendChild(el('small', '', 'ئەم کورتەیە بە ژیریی دەستکرد نووسراوە و لەوانەیە هەڵەی تێدا بێت.'));
      go.textContent = 'شاردنەوەی کورتە'; go.setAttribute('aria-expanded', 'true');
    };
  }
  if (location.hash === '#ai') open(true);   // the WordPress blog sends people here to ask
  window.rzfind = async function (q) { return find(await load(), q).map(function (f) { return f.id + '/' + f.k + ' ' + f.t; }); };
})();
