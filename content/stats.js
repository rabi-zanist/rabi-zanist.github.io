// visitor numbers: only counts per day, country and page, never who
(function () {
  if (window.top !== window) return;
  var API = '__API__', root = (document.currentScript.getAttribute('src').match(/^(\.\.\/)*/) || [''])[0];
  var $ = function (id) { return document.getElementById(id); };
  var num = function (n) { return String(n).replace(/\B(?=(\d{3})+$)/g, ','); };
  var show = function (d) { return d.split('-').reverse().join('/'); };
  var el = function (t, c, x) { var e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
  // count this page once; the browser only remembers that it has been here before
  var count = function () {
    if (navigator.webdriver || location.hostname !== 'rabi-zanist.github.io') return Promise.resolve();
    var day = new Date().toISOString().slice(0, 10), first = 0, today = 0, m = location.pathname.match(/\/a\/([\w-]+)\.html/);
    try { var k = localStorage.rzbeen; first = k ? 0 : 1; today = k === day ? 0 : 1; } catch (e) {}
    return fetch(API + 'hit', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ p: m ? m[1] : '', first: first, today: today }), keepalive: true }).then(function (r) { if (r.ok) try { localStorage.rzbeen = day; } catch (e) {} }).catch(function () {});
  };
  var page = $('rs-stats');
  count().then(function () { if (!page) throw 0; return fetch(API + 'stats', page ? { cache: 'no-store' } : {}); }).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (s) {
    var t = s.days[s.days.length - 1], now = t && t.d === s.now ? t : { views: 0, people: 0 };
    var put = { people: s.people, views: s.views, tpeople: now.people, tviews: now.views, countries: s.countries.filter(function (c) { return c.c !== 'XX'; }).length };
    [].forEach.call(document.querySelectorAll('[data-stat]'), function (e) { e.textContent = num(put[e.dataset.stat]); });
    if (page) draw(s);
  }).catch(function () { if (page) { $('rs-err').hidden = false; $('rs-live').hidden = true; } });

  function draw(s) {
    if (s.since) $('rs-since').textContent = show(s.since);
    var names = JSON.parse($('rs-names').textContent), by = {}, tip = $('rs-tip'), map = $('rs-map');
    s.countries.forEach(function (c) { by[c.c] = c; });
    [].forEach.call(map.querySelectorAll('path[data-c]'), function (p) {
      var c = by[p.dataset.c]; if (c) p.setAttribute('class', c.views >= 1000 ? 'q4' : c.views >= 100 ? 'q3' : c.views >= 10 ? 'q2' : 'q1');
    });
    var over = function (e) {
      var p = e.target.closest('path[data-c]'); if (!p) { tip.hidden = true; return; }
      var c = by[p.dataset.c], b = map.parentNode.getBoundingClientRect();
      tip.textContent = (names[p.dataset.c] || p.dataset.c) + ': ' + (c ? num(c.views) + ' پەڕە، ' + num(c.people) + ' سەردانیکەر' : 'هێشتا سەردانیکەری نییە');
      tip.hidden = false;
      tip.style.left = Math.max(0, Math.min(e.clientX - b.left - tip.offsetWidth / 2, b.width - tip.offsetWidth)) + 'px';
      tip.style.top = Math.max(0, e.clientY - b.top - tip.offsetHeight - 12) + 'px';
    };
    map.addEventListener('pointermove', over); map.addEventListener('pointerdown', over); map.addEventListener('pointerleave', function () { tip.hidden = true; });

    var tb = $('rs-countries');
    s.countries.forEach(function (c) {
      var r = el('tr'); r.appendChild(el('td', '', c.c === 'XX' ? 'نەزانراو' : names[c.c] || c.c)); r.appendChild(el('td', '', num(c.people))); r.appendChild(el('td', '', num(c.views))); tb.appendChild(r);
    });
    var has = {}, list = []; s.days.forEach(function (d) { has[d.d] = d; });
    for (var i = 29; i >= 0; i--) { var d = new Date(Date.parse(s.now) - i * 864e5).toISOString().slice(0, 10); list.push(has[d] || { d: d, views: 0, people: 0 }); }
    var top = Math.max.apply(0, list.map(function (d) { return d.views; }).concat(1)), box = $('rs-days');
    list.forEach(function (d) {
      var b = el('div', 'rs-day'), f = el('i'), say = show(d.d) + ': ' + num(d.views) + ' پەڕە، ' + num(d.people) + ' سەردانیکەر';
      b.title = say; b.tabIndex = 0; b.setAttribute('role', 'img'); b.setAttribute('aria-label', say);
      if (d.views === top || d === list[list.length - 1]) b.appendChild(el('b', '', num(d.views)));
      f.style.height = Math.max(d.views ? 2 : 0, d.views / top * 130) + 'px'; b.appendChild(f); box.appendChild(b);
    });
    $('rs-from').textContent = show(list[0].d); $('rs-to').textContent = show(s.now);
    fetch(root + 'search.json').then(function (r) { return r.json(); }).then(function (a) {
      var t = {}; a.forEach(function (x) { t[x.i] = x.t; });
      var ol = $('rs-top');
      s.pages.filter(function (p) { return t[p.p]; }).slice(0, 10).forEach(function (p) {
        var li = el('li'), a = el('a', '', t[p.p]); a.href = root + 'a/' + p.p + '.html'; li.appendChild(a); li.appendChild(el('span', '', num(p.views) + ' جار')); ol.appendChild(li);
      });
      if (!ol.children.length) ol.parentNode.hidden = true;
    });
  }
})();
