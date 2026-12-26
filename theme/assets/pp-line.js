/* pp-line.js: what your voice did, note by note.
   PP.line.analyse(step, {tol, fold})  reads one sung step {notes, sung: [[t, midi]], latency} and gives every note a kind
       clean | scoop (slid up into it) | drop (slid down into it) | low | high (settled beside it) | drift | other | silent | glide
       with the numbers behind it (from = semitones away at the start, land = seconds until it was on the note).
   PP.line.problems(steps, opts)       the notes worth another go, worst first (Results, homework)
   PP.SlideView(host, steps, opts)     the picture: your line over the pipes, tap a note for its reason, hear both
   PP.rest                             minutes sung, misses near the top of the range, pitch jumps -> when to suggest a rest.
       It measures singing, not the throat: it can't see strain or injury, and the app says so. */
(function (root) {
  'use strict';
  var PP = root.PP = root.PP || {};
  var GOLD = '#ffc531', SLIDE = '#7fdcff', OFF = '#ff8fa3', WHITE = '#ffffff', NAVY = '#0c1a4d';
  function med(a) { if (!a.length) return 0; var s = a.slice().sort(function (x, y) { return x - y; }); return s[s.length >> 1]; }
  function r2(v) { return Math.round(v * 100) / 100; }

  var L = PP.line = {};
  L.analyse = function (step, o) {
    o = o || {};
    var lat = step.latency || 0, fold = o.fold !== false && !step.exact, tol = Math.max(0.3, o.tol || 0.6), all = step.sung || [];
    return (step.notes || []).map(function (n) {
      var dur = n.t1 - n.t0, pts = [], prev = null, voiced = 0;
      all.forEach(function (p) {
        var t = p[0] - lat - n.t0;
        if (t < 0 || t >= dur) return;
        if (!p[1]) { prev = null; return; }
        var tg = n.g == null ? n.m : n.m + (n.g - n.m) * t / dur, d = PP.diff(p[1], tg, fold);
        pts.push({ t: t, d: d });
        if (prev != null) voiced += Math.min(0.12, t - prev);
        prev = t;
      });
      var out = { m: n.m, g: n.g == null ? null : n.g, t0: n.t0, t1: n.t1, lyric: n.lyric || '', kind: 'clean', from: 0, land: 0, settle: 0, score: r2(n.score || 0) };
      if (pts.length < 3 || voiced < dur * 0.25) { out.kind = 'silent'; return out; }
      var body = pts.filter(function (p) { return p.t > dur * 0.35; });
      out.settle = r2(med((body.length ? body : pts).map(function (p) { return p.d; })));
      if (n.g != null) { out.kind = Math.abs(out.settle) <= tol ? 'glide' : out.settle < 0 ? 'low' : 'high'; return out; }
      var first = pts[0].t, start = pts.filter(function (p) { return p.t >= first + 0.02 && p.t <= first + 0.1; });
      out.from = r2(med((start.length ? start : pts.slice(0, 3)).map(function (p) { return p.d; })));
      var landAt = -1;
      for (var i = 0; i < pts.length && landAt < 0; i++) {
        if (Math.abs(pts[i].d) > 0.5) continue;
        var k = i; while (k < pts.length && pts[k].t - pts[i].t < 0.09 && Math.abs(pts[k].d) <= 0.6) k++;
        if (k >= pts.length || pts[k].t - pts[i].t >= 0.09) landAt = pts[i].t;
      }
      out.land = landAt < 0 ? -1 : r2(landAt - first);
      var a = pts.filter(function (p) { return p.t > dur * 0.3 && p.t < dur * 0.55; }), b = pts.filter(function (p) { return p.t > dur * 0.8; });
      var fall = a.length && b.length ? med(b.map(function (p) { return p.d; })) - med(a.map(function (p) { return p.d; })) : 0;
      if (Math.abs(out.settle) > 1.5) out.kind = 'other';
      else if (Math.abs(out.from) >= 0.8 && out.land > 0.12) out.kind = out.from < 0 ? 'scoop' : 'drop';
      else if (dur > 0.9 && fall <= -0.45) { out.kind = 'drift'; out.settle = r2(fall); }
      else if (Math.abs(out.settle) > 0.35) out.kind = out.settle < 0 ? 'low' : 'high';
      return out;
    });
  };
  function semis(v) { v = Math.abs(v); return v >= 1.75 ? Math.round(v) + ' semitones' : v >= 0.8 ? 'about a semitone' : Math.round(v * 100) + ' cents'; }
  L.say = function (n, name) {
    var s = { clean: 'Right on it.', glide: 'A smooth glide.', silent: 'Pip heard nothing steady here. Sing it a little longer, or move closer to the microphone.',
      scoop: 'You slid up into it from ' + semis(n.from) + ' below, and arrived after ' + n.land.toFixed(1) + ' s. Hear the note in your head before you start it.',
      drop: 'You came down into it from ' + semis(n.from) + ' above, and arrived after ' + n.land.toFixed(1) + ' s.',
      low: 'You stayed ' + semis(n.settle) + ' low. Keep the breath moving to the end.',
      high: 'You stayed ' + semis(n.settle) + ' high. Sing it a little softer.',
      drift: 'It sank ' + semis(n.settle) + ' by the end. That is often the breath running out.',
      other: 'You sang another note, ' + semis(n.settle) + ' ' + (n.settle < 0 ? 'lower' : 'higher') + '. Listen once more, then answer.' };
    return (name ? name + ': ' : '') + (s[n.kind] || '');
  };
  L.count = function (list) {
    var c = { total: list.length, clean: 0, slid: 0, off: 0, silent: 0 };
    list.forEach(function (n) { if (n.kind === 'clean' || n.kind === 'glide') c.clean++; else if (n.kind === 'scoop' || n.kind === 'drop') c.slid++; else if (n.kind === 'silent') c.silent++; else c.off++; });
    return c;
  };
  // the same note may come many times: one entry a pitch, worst first
  L.problems = function (steps, o) {
    var by = {};
    (steps || []).forEach(function (st) {
      L.analyse(st, o).forEach(function (n) {
        var b = by[Math.round(n.m)] = by[Math.round(n.m)] || { m: Math.round(n.m), n: 0, good: 0, kinds: {} };
        b.n++; if (n.kind === 'clean' || n.kind === 'glide') b.good++; else b.kinds[n.kind] = (b.kinds[n.kind] || 0) + 1;
      });
    });
    return Object.keys(by).map(function (k) {
      var b = by[k], top = Object.keys(b.kinds).sort(function (x, y) { return b.kinds[y] - b.kinds[x]; })[0] || '';
      return { m: b.m, n: b.n, good: b.good, kind: top };
    }).sort(function (x, y) { return (y.n - y.good) - (x.n - x.good) || x.good / x.n - y.good / y.n; });
  };
  L.problemsJson = function (stepsJson, o) { return JSON.stringify(L.problems(JSON.parse(stepsJson), o)); };

  // ------------------------------------------------------------------ the picture
  var NS = 'http://www.w3.org/2000/svg';
  function svg(tag, attrs, text) { var e = document.createElementNS(NS, tag); for (var k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; return e; }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  PP.SlideView = function (host, steps, o) {
    if (typeof steps === 'string') steps = JSON.parse(steps);
    o = o || {};
    steps = (steps || []).filter(function (s) { return (s.notes || []).length; });
    host.textContent = '';
    if (!steps.length) return { destroy: function () {}, empty: true };
    var box = el('div', 'pp-sv'), tabs = el('div', 'pp-sv-tabs'), scroll = el('div', 'pp-sv-scroll'), sum = el('p', 'pp-sv-sum'), say = el('p', 'pp-sv-say'), bar = el('div', 'pp-sv-bar');
    var raf = 0, cur = null, W = 0, X = null;
    scroll.tabIndex = 0; scroll.setAttribute('role', 'group'); scroll.setAttribute('aria-label', 'Your line over the notes');
    say.setAttribute('role', 'status');
    function name(m) { return PP.noteName(m, o['do'], o.names === 'off' ? 'letters' : (o.names || 'solfege')); }
    function show(i) {
      var st = steps[i], list = L.analyse(st, o), t0 = st.notes[0].t0 - 0.4, t1 = st.notes[st.notes.length - 1].t1 + 0.5;
      cur = { st: st, t0: t0, t1: t1 };
      Array.prototype.forEach.call(tabs.children, function (b, k) { b.setAttribute('aria-pressed', k === i ? 'true' : 'false'); });
      var ms = []; list.forEach(function (n) { ms.push(n.m); if (n.g != null) ms.push(n.g); });
      var lo = Math.min.apply(null, ms) - 3, hi = Math.max.apply(null, ms) + 3, H = 260, top = 26, bot = 18;
      W = Math.max(scroll.clientWidth || 300, (t1 - t0) * 105);
      X = function (t) { return (t - t0) / (t1 - t0) * W; };
      var Y = function (m) { return top + (hi - m) / (hi - lo) * (H - top - bot); }, ph = Math.max(10, Math.min(24, (H - top - bot) / (hi - lo) * 0.9));
      var s = svg('svg', { viewBox: '0 0 ' + W + ' ' + H, width: W, height: H, 'class': 'pp-sv-svg' });
      s.appendChild(svg('rect', { x: 0, y: 0, width: W, height: H, fill: NAVY }));
      for (var m = Math.ceil(lo); m <= hi; m++) if (((m - (o['do'] || 60)) % 12 + 12) % 12 === 0) s.appendChild(svg('line', { x1: 0, x2: W, y1: Y(m), y2: Y(m), stroke: 'rgba(255,255,255,.25)', 'stroke-width': 1 }));
      list.forEach(function (n, k) {
        var x0 = X(n.t0) + 1.5, x1 = X(n.t1) - 1.5, y0 = Y(n.m), y1 = n.g == null ? y0 : Y(n.g), good = n.kind === 'clean' || n.kind === 'glide';
        var g = svg('g', { 'class': 'pp-sv-note', tabindex: 0, role: 'button', 'aria-label': (n.lyric ? n.lyric + ', ' : '') + L.say(n, name(n.m)) });
        g.appendChild(svg('path', { d: 'M' + x0 + ' ' + (y0 - ph / 2) + 'L' + x1 + ' ' + (y1 - ph / 2) + 'L' + x1 + ' ' + (y1 + ph / 2) + 'L' + x0 + ' ' + (y0 + ph / 2) + 'Z', fill: good ? 'rgba(255,197,49,.34)' : 'rgba(255,255,255,.2)', stroke: good ? GOLD : '#c9d6ff', 'stroke-width': 1.5, 'stroke-linejoin': 'round' }));
        g.appendChild(svg('text', { x: x0 + 4, y: Math.min(y0, y1) - ph / 2 - 5, fill: WHITE, 'font-size': 13, 'font-weight': 800, 'font-family': 'Nunito, sans-serif' }, n.lyric || name(n.m)));
        if (n.kind === 'scoop' || n.kind === 'drop') {
          var up = n.kind === 'scoop', ay = y0 + (up ? 1 : -1) * (ph / 2 + 22);
          g.appendChild(svg('path', { d: 'M' + (x0 + 4) + ' ' + ay + 'q12 0 14 ' + (up ? -16 : 16) + 'm-5 ' + (up ? 5 : -5) + 'l5 ' + (up ? -6 : 6) + 'l5 ' + (up ? 5 : -5), fill: 'none', stroke: SLIDE, 'stroke-width': 2.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }));
        }
        var tell = function () { say.textContent = L.say(n, (n.lyric ? '"' + n.lyric.replace(/-$/, '') + '", ' : '') + name(n.m)); if (!PP.test.mute) PP.audio.play(n.m, 0.7); };
        g.addEventListener('click', tell);
        g.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); tell(); } });
        s.appendChild(g);
      });
      // your line: gold on the note, blue while sliding into it, pink beside it
      var fold = o.fold !== false && !st.exact, tol = Math.max(0.3, o.tol || 0.6), seg = null, last = null;
      function flush() { if (seg && seg.d.length > 1) s.appendChild(svg('polyline', { points: seg.d.join(' '), fill: 'none', stroke: seg.c, 'stroke-width': seg.c === OFF ? 3 : 4, 'stroke-linejoin': 'round', 'stroke-linecap': 'round', 'pointer-events': 'none' })); }
      (st.sung || []).forEach(function (p) {
        var t = p[0] - (st.latency || 0);
        if (!p[1] || t < t0 || t > t1) { flush(); seg = null; last = null; return; }
        var n = null, k; for (k = 0; k < list.length; k++) if (t >= list[k].t0 && t < list[k].t1) n = list[k];
        var tg = n ? (n.g == null ? n.m : n.m + (n.g - n.m) * (t - n.t0) / (n.t1 - n.t0)) : last;
        if (tg == null) return;
        var d = PP.diff(p[1], tg, fold), v = Math.max(lo, Math.min(hi, tg + d)); last = tg;
        var c = !n ? 'rgba(255,255,255,.45)' : Math.abs(d) <= tol ? GOLD : t - n.t0 < Math.max(0.25, n.land + 0.05) && (n.kind === 'scoop' || n.kind === 'drop') ? SLIDE : OFF;
        var q = X(t).toFixed(1) + ',' + Y(v).toFixed(1);
        if (!seg || seg.c !== c || t - seg.t > 0.15) { var back = seg && t - seg.t <= 0.15 ? seg.d[seg.d.length - 1] : null; flush(); seg = { c: c, d: back ? [back] : [] }; }
        seg.d.push(q); seg.t = t;
      });
      flush();
      var head = svg('line', { x1: -5, x2: -5, y1: 0, y2: H, stroke: WHITE, 'stroke-width': 2, 'pointer-events': 'none' }); s.appendChild(head); cur.head = head;
      scroll.textContent = ''; scroll.appendChild(s); scroll.scrollLeft = 0;
      var c = L.count(list);
      sum.textContent = c.clean + ' of ' + c.total + ' notes right on' + (c.slid ? ', ' + c.slid + ' you slid into' : '') + (c.off ? ', ' + c.off + ' beside the note' : '') + (c.silent ? ', ' + c.silent + ' not heard' : '') + '.';
      var worst = list.filter(function (n) { return n.kind !== 'clean' && n.kind !== 'glide'; }).sort(function (a, b) { return a.score - b.score; })[0];
      say.textContent = worst ? L.say(worst, (worst.lyric ? '"' + worst.lyric.replace(/-$/, '') + '", ' : '') + name(worst.m)) : 'Every note clean. Tap one to hear it.';
    }
    function stop() { root.cancelAnimationFrame(raf); PP.audio.stopAll(); if (cur && cur.head) { cur.head.setAttribute('x1', -5); cur.head.setAttribute('x2', -5); } }
    function run(fn) {
      stop(); var c = PP.audio.ensure(); if (!c) return;
      var base = c.currentTime + 0.1, st = cur; fn(st, base);
      (function tick() {
        var t = c.currentTime - base + st.t0;
        if (t > st.t1 || cur !== st) return stop();
        st.head.setAttribute('x1', X(t)); st.head.setAttribute('x2', X(t));
        var x = X(t) - scroll.clientWidth * 0.4; if (x > 0 && W > scroll.clientWidth) scroll.scrollLeft = x;
        raf = root.requestAnimationFrame(tick);
      })();
    }
    function btn(text, fn, cls) { var b = el('button', 'pp-sv-btn ' + (cls || ''), text); b.type = 'button'; b.addEventListener('click', fn); return b; }
    if (steps.length > 1) steps.forEach(function (s, i) { tabs.appendChild(btn((/key (\d+) of/i.exec(s.title || '') || []).length ? 'Key ' + /key (\d+) of/i.exec(s.title)[1] : s.title || 'Step ' + (i + 1), function () { stop(); show(i); }, 'tab')); });
    bar.appendChild(btn('Hear the notes', function () { run(function (c, base) { c.st.notes.forEach(function (n) { PP.audio.note(n.m, base + n.t0 - c.t0, n.t1 - n.t0 - 0.04, 0.28, n.g); }); }); }));
    bar.appendChild(btn('Hear your line', function () { run(function (c, base) { PP.audio.line(c.st.sung.map(function (p) { return [p[0] - (c.st.latency || 0) - c.t0, p[1]]; }), base); }); }));
    bar.appendChild(btn('Stop', stop));
    var key = el('p', 'pp-sv-key'); [['gold', 'on the note'], ['blue', 'sliding into it'], ['pink', 'beside it']].forEach(function (k) { var s = el('span', k[0], k[1]); key.appendChild(s); });
    [tabs, scroll, key, sum, say, bar].forEach(function (x) { if (x !== tabs || steps.length > 1) box.appendChild(x); });
    host.appendChild(box); show(0);
    return { show: show, stop: stop, destroy: function () { stop(); host.textContent = ''; } };
  };

  // ------------------------------------------------------------------ rest
  var KEY = 'powerpipes.rest', R = PP.rest = { on: true, s: null };
  function wall() { return Date.now(); }
  function load() {
    if (!R.s) { try { R.s = JSON.parse(root.localStorage.getItem(KEY)); } catch (e) {} }
    var s = R.s;
    if (!s || typeof s !== 'object' || !s.at || wall() - s.at > 10 * 60000) s = R.s = { at: wall(), sung: 0, stage: 0, snooze: 0 };  // ten quiet minutes count as a rest
    if (!s.top) { s.top = []; s.jumps = []; }
    return s;
  }
  function keep() { var s = R.s; try { root.localStorage.setItem(KEY, JSON.stringify({ at: s.at, sung: Math.round(s.sung), stage: Math.round(s.stage), snooze: s.snooze })); } catch (e) {} }
  // every sung frame: seconds, was there a voice, and the pitch (to notice a sudden jump and back while a note is held)
  R.frame = function (dt, m, steady) {
    var s = load(); s.stage += dt; if (!m) { s.pm = 0; return; }
    s.sung += dt; s.at = wall();
    if (steady && s.pm && Math.abs(m - s.pm) > 3.5 && Math.abs(Math.abs(m - s.pm) - 12) > 0.8) { s.jumps.push(s.sung); }   // a clean octave is usually the detector, not the voice
    s.pm = m;
  };
  R.note = function (target, score, high) { var s = load(); if (high && target >= high - 3) { s.top.push(score < 0.35 ? 1 : 0); if (s.top.length > 6) s.top.shift(); } };
  R.check = function () {
    if (!R.on) return '';
    var s = load(); keep();
    var miss = s.top.reduce(function (a, b) { return a + b; }, 0), jumps = s.jumps.filter(function (t) { return s.sung - t < 60; }).length;
    if (s.sung < s.snooze) return '';
    if (miss >= 4) return 'top';
    if (jumps >= 5) return 'jumps';
    if (s.sung >= 480 || s.stage >= 1200) return 'time';
    return '';
  };
  R.minutes = function () { return Math.round(load().sung / 60); };
  R.later = function () { var s = load(); s.snooze = s.sung + 240; s.top = []; s.jumps = []; s.stage = Math.min(s.stage, 900); keep(); };
  R.done = function () { R.s = { at: wall(), sung: 0, stage: 0, snooze: 0, top: [], jumps: [] }; keep(); };
})(window);
