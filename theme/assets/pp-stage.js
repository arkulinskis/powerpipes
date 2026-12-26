/* pp-stage.js: the singing stage and the practice mirror.
   PP.Stage(host, level, opts)  runs one level: every step listens first (the pipe organ plays the phrase while a ghost
     Pip flies it), then the singer's turn (count-in clicks, the pipes scroll in, Pip follows the voice, pipes "power up"
     while the pitch is right). Step kinds: hold, scale, echo (blind = pipes hidden until hit), slide, song (guide plays
     along), breath (hold one note as long as you can), free (make Pip fly), lesson (Python shows the card).
     level = {key, title, scene, do (MIDI of "do"), steps: [{kind, title, text, bpm, notes: [[rel, beats, lyric, glideTo]], ...}]}
     opts  = {names: solfege|letters|off, tol (cents), fold (any octave counts), guide (0..1), latency (s), outfit,
              demo (loops, no scoring callbacks), voiceFn (t -> midi), onStep, onPhase, onLesson, onDone, onMic}
     calm = a timed step without the microphone (stretch, breathe), harmony = you sing the second voice (step.notes) while the
     organ holds the tune (step.tune); the tune can never score, because no note of the two parts is the same (or an octave).
     More opts: record (keep the takes: api.takes(), api.recording()), backing {buffer, gain, shift} (a friend's part instead of
     the organ), quiet (Quiet house mode), high (the singer's top note), rest (suggest breaks -> onRest(reason)), marks.
     Every sung step leaves its line (PP.line reads it): api.lines().
   PP.Mirror(host, opts)  live pitch on a scrolling staff: modes tuner (with a target note), range (lowest/highest
     steady notes) and breath (how long one note is held). Callbacks onRange(low, high), onBreath(seconds).
   Times come from performance.now() scaled by PP.test.speed, and the organ is scheduled on the AudioContext clock. */
(function (root) {
  'use strict';
  var PP = root.PP = root.PP || {};
  var NAVY = '#0c1a4d', NAVY2 = '#1a2f7a', RED = '#e0303f', GOLD = '#ffc531', WHITE = '#ffffff', BLUE = '#3d6cf0';
  var MAJOR = [0, 2, 4, 5, 7, 9, 11];
  function now() { return root.performance.now(); }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function reduced() { try { return root.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } }
  function rr(ctx, x, y, w, h, r) {
    r = Math.min(r, h / 2, w / 2);
    ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }
  function starPath(ctx, cx, cy, r) {
    ctx.beginPath();
    for (var i = 0; i < 10; i++) {
      var a = -Math.PI / 2 + i * Math.PI / 5, q = i % 2 ? r * 0.45 : r;
      ctx[i ? 'lineTo' : 'moveTo'](cx + Math.cos(a) * q, cy + Math.sin(a) * q);
    }
    ctx.closePath();
  }
  // the distance in semitones from sung to target; with fold, the nearest octave of the sung note counts
  function diff(sung, target, fold) {
    var d = sung - target;
    if (fold) { d = ((d % 12) + 18) % 12 - 6; }
    return d;
  }
  PP.diff = diff;
  PP.starsFor = function (score) { return score >= 0.85 ? 3 : score >= 0.7 ? 2 : score >= 0.5 ? 1 : 0; };

  // ------------------------------------------------------------------ a canvas that follows its host's size
  function Canvas(host) {
    var c = document.createElement('canvas');
    c.className = 'pp-canvas'; c.setAttribute('aria-hidden', 'true');
    host.appendChild(c);
    var self = { el: c, ctx: c.getContext('2d'), w: 0, h: 0, dpr: 1, onSize: null };
    function fit() {
      var r = host.getBoundingClientRect(), dpr = Math.min(2, root.devicePixelRatio || 1);
      var w = Math.max(200, Math.round(r.width)), h = Math.max(160, Math.round(r.height));
      if (w === self.w && h === self.h && dpr === self.dpr) return;
      self.w = w; self.h = h; self.dpr = dpr;
      c.width = w * dpr; c.height = h * dpr; c.style.width = w + 'px'; c.style.height = h + 'px';
      self.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      if (self.onSize) self.onSize();
    }
    fit();
    var ro = root.ResizeObserver ? new root.ResizeObserver(fit) : null;
    if (ro) ro.observe(host); else root.addEventListener('resize', fit);
    self.fit = fit;
    self.destroy = function () { if (ro) ro.disconnect(); else root.removeEventListener('resize', fit); if (c.parentNode) c.parentNode.removeChild(c); };
    return self;
  }

  // ------------------------------------------------------------------ the scenery (drawn once per size)
  function scenery(cv, sceneKey) {
    var off = document.createElement('canvas'), w = cv.w, h = cv.h, dpr = cv.dpr;
    off.width = w * dpr; off.height = h * dpr;
    var g = off.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0);
    var grd = g.createLinearGradient(0, 0, 0, h);
    grd.addColorStop(0, NAVY); grd.addColorStop(1, NAVY2);
    g.fillStyle = grd; g.fillRect(0, 0, w, h);
    var seed = 7; function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
    for (var i = 0; i < Math.round(w * h / 9000); i++) {
      g.globalAlpha = 0.25 + rnd() * 0.5; g.fillStyle = WHITE;
      var x = rnd() * w, y = rnd() * h * 0.8, r = rnd() < 0.08 ? 3 : 1.2;
      if (r > 2) { starPath(g, x, y, r + 1.5); g.fill(); } else { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
    }
    g.globalAlpha = 1;
    // bunting along the top: red, white, blue flags on a swag
    var n = Math.max(6, Math.round(w / 70)), sw = w / n;
    for (i = 0; i < n; i++) {
      var x0 = i * sw, sag = 16;
      g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 2;
      g.beginPath(); g.moveTo(x0, 4); g.quadraticCurveTo(x0 + sw / 2, 4 + sag * 2, x0 + sw, 4); g.stroke();
      for (var k = 0; k < 3; k++) {
        var t = (k + 1) / 4, fx = x0 + sw * t, fy = 4 + sag * 2 * t * (1 - t) * 2;
        g.fillStyle = [RED, WHITE, BLUE][(i + k) % 3];
        g.beginPath(); g.moveTo(fx - 8, fy); g.lineTo(fx + 8, fy); g.lineTo(fx, fy + 16); g.closePath(); g.fill();
      }
    }
    return { canvas: off, decor: sceneKey ? decorImage(sceneKey) : null };
  }
  var decorCache = {};
  function decorImage(key) {
    if (decorCache[key]) return decorCache[key];
    var svg = PP.art && PP.art.postcard ? PP.art.decorSvg(key) : null;
    if (!svg) return null;
    var im = new root.Image(); im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
    decorCache[key] = im; return im;
  }

  // ------------------------------------------------------------------ the stage
  PP.Stage = function (host, level, opts) {
    if (typeof level === 'string') level = JSON.parse(level);
    opts = opts || {};
    var cv = Canvas(host), ctx = cv.ctx, bg = null;
    cv.onSize = function () { bg = scenery(cv, level.scene); };
    bg = scenery(cv, level.scene);
    var S = {
      i: -1, phase: 'ready', t0: now(), notes: [], step: null, lo: 60, hi: 72, paused: false, raf: 0, over: false,
      scores: [], trail: [], parts: [], pipY: null, pipVy: 0, banner: '', bannerT: 0, startedAt: now(), voiced: 0,
      breathHeld: 0, breathBest: 0, freeSpan: [99, 0], last: 0, combo: 0, hitT: 0, sung: [], lines: [], takes: [], hold: false, leakN: 0, leakHit: 0, leak: false
    };
    var doMidi = level['do'] || 60, names = opts.names || 'solfege', tol = (opts.tol || 60) / 100, fold = opts.fold !== false;
    var latency = opts.latency == null ? 0.12 : opts.latency, guide = opts.guide == null ? 0.5 : opts.guide;
    var pip = PP.art.pipImage(opts.outfit), pipSing = PP.art.pipImage(opts.outfit, 'sing');
    var speed = function () { return PP.test.speed || 1; };
    var clock = function () { return (now() - S.t0) / 1000 * speed(); };
    function cb(name) { var f = opts[name]; if (f) { try { f.apply(null, Array.prototype.slice.call(arguments, 1)); } catch (e) { if (root.console) console.error(e); } } }

    // ---- building a step's timeline
    function build(step) {
      var st0 = step;
      var spb = 60 / (step.bpm || 80), t = 0, list = [];
      var lead = step.kind === 'breath' || step.kind === 'free' ? 0.6 : Math.max(1.6, spb * 4);
      (step.notes || []).forEach(function (n) {
        var dur = (n[1] || 1) * spb;
        if (n[0] != null) list.push({ m: doMidi + n[0], g: n[3] == null ? null : doMidi + n[3], rel: n[0], lyric: n[2] || '', t0: lead + t, t1: lead + t + dur, hit: 0, tot: 0, score: 0, seen: false, pop: false });
        t += dur;
      });
      var ms = [];
      list.forEach(function (n) { ms.push(n.m); if (n.g != null) ms.push(n.g); });
      var lo = ms.length ? Math.min.apply(null, ms) : doMidi, hi = ms.length ? Math.max.apply(null, ms) : doMidi + 7;
      var pad = Math.max(2, (12 - (hi - lo)) / 2);
      S.lo = Math.floor(lo - pad); S.hi = Math.ceil(hi + pad);
      S.lead = lead; S.spb = spb; S.end = lead + t + 0.7;
      S.tune = [];
      if (st0.tune) { t = 0; st0.tune.forEach(function (n) { var dur = (n[1] || 1) * spb; if (n[0] != null) S.tune.push({ m: doMidi + n[0], g: null, t0: lead + t, t1: lead + t + dur }); t += dur; }); }
      return list;
    }
    function tuneAt(t) { for (var k = 0; k < S.tune.length; k++) if (t >= S.tune[k].t0 && t < S.tune[k].t1) return S.tune[k].m; return 0; }
    // seconds a step takes, listening included (the warm-up shows the minutes left)
    function lengthOf(st) {
      if (st.kind === 'lesson') return 0;
      if (st.kind === 'calm') return 1.1 + (st.seconds || 15);
      if (st.kind === 'breath') return 5.9 + (st.goal || 8);
      if (st.kind === 'free') return 6;
      var spb = 60 / (st.bpm || 80), t = 0; (st.notes || []).forEach(function (n) { t += (n[1] || 1) * spb; });
      var one = Math.max(1.6, spb * 4) + t + 0.7;
      return 3.3 + one * (st.kind === 'song' || st.listen === false ? 1 : 2);
    }
    function targetAt(t) {
      for (var k = 0; k < S.notes.length; k++) {
        var n = S.notes[k];
        if (t >= n.t0 && t < n.t1) return n.g == null ? n.m : n.m + (n.g - n.m) * (t - n.t0) / (n.t1 - n.t0);
      }
      return 0;
    }
    function noteAt(t) { for (var k = 0; k < S.notes.length; k++) { var n = S.notes[k]; if (t >= n.t0 && t < n.t1) return n; } return null; }

    // ---- phases
    function setPhase(p, text) {
      S.phase = p; S.t0 = now(); S.trail = []; S.voiced = 0;
      if (text) { S.banner = text; S.bannerT = now(); }
      if (!opts.demo) cb('onPhase', p, text || '');
    }
    function startStep(i) {
      PP.audio.stopAll();
      S.i = i;
      if (i >= level.steps.length) return finish();
      var st = S.step = level.steps[i];
      S.notes = build(st);
      var left = 0; for (var k = i; k < level.steps.length; k++) left += lengthOf(level.steps[k]);
      if (!opts.demo) cb('onStep', i, level.steps.length, st.kind, st.title || '', st.text || '', Math.round(left));
      if (st.kind === 'lesson') { setPhase('lesson'); cb('onLesson', st.title || '', st.text || '', st.art || ''); return; }
      setPhase('intro', st.title || '');
    }
    function scheduleNotes(list, gain) {
      if (opts.silent) return;
      var base = PP.audio.now() + 0.05, sp = speed();
      list.forEach(function (n) { PP.audio.note(n.g == null ? n.m : n.m, base + n.t0 / sp, Math.max(0.12, (n.t1 - n.t0) / sp - 0.04), gain, n.g); });
    }
    function beginListen() {
      var st = S.step;
      if (st.kind === 'breath') {
        setPhase('listen', 'Listen');
        if (!opts.silent) PP.audio.note(doMidi + (st.notes[0] ? st.notes[0][0] : 0), PP.audio.now() + 0.05, 1.6 / speed(), 0.3);
        S.listenEnd = 2.2; return;
      }
      setPhase('listen', st.kind === 'echo' ? 'Listen to the call' : 'Listen');
      S.notes.forEach(function (n) { n.hit = 0; n.tot = 0; n.score = 0; });
      scheduleNotes(S.notes, 0.3);
      S.listenEnd = S.end;
      if (S.tune.length) scheduleNotes(S.tune, 0.12);
    }
    function beginSing() {
      var st = S.step;
      S.notes.forEach(function (n) { n.hit = 0; n.tot = 0; n.score = 0; n.pop = false; n.seen = false; });
      S.breathHeld = 0; S.breathRun = 0; S.freeSpan = [99, 0]; S.combo = 0; S.sung = []; S.rec = null;
      setPhase('sing', st.kind === 'echo' ? 'Your answer!' : 'Your turn!');
      if (st.kind === 'breath' || st.kind === 'free' || opts.silent) return;
      var base = PP.audio.now() + 0.05, sp = speed();
      var beats = Math.max(2, Math.round(S.lead / S.spb));
      for (var b = 0; b < beats; b++) {
        var bt = S.lead - (beats - b) * S.spb;
        if (bt >= 0) PP.audio.click(base + bt / sp, b === 0);
      }
      S.audioBase = base;
      if (opts.backing) PP.audio.sample(opts.backing.buffer, base, opts.backing.gain == null ? 0.9 : opts.backing.gain, (S.lead - (opts.backing.lead || 0)) + (opts.backing.shift || 0));
      else if (st.kind === 'song' && guide > 0 && !S.leak) scheduleNotes(S.notes, 0.3 * guide);
      if (S.tune.length && !opts.backing) scheduleNotes(S.tune, 0.3 * Math.max(0.5, guide));
      if (opts.record) PP.rec.start().then(function (ok) { S.rec = ok ? { base: base } : null; if (!ok) cb('onRec', false); });
    }
    function stepScore() {
      var st = S.step;
      if (st.kind === 'breath') return clamp(S.breathHeld / (st.goal || 8), 0, 1);
      if (st.kind === 'free') return S.voiced >= 2.5 && (S.freeSpan[1] - S.freeSpan[0]) >= 2 ? 1 : clamp(S.voiced / 5, 0, 0.9);
      var tot = 0, got = 0;
      S.notes.forEach(function (n) { var w = n.t1 - n.t0; tot += w; got += w * n.score; });
      return tot ? got / tot : 0;
    }
    function thin(list) { var out = [], last = -1; list.forEach(function (p) { if (p[0] - last >= 0.03) { out.push([Math.round(p[0] * 1000) / 1000, Math.round(p[1] * 100) / 100]); last = p[0]; } }); return out; }
    function endSing() {
      var sc = stepScore(), st = S.step;
      if (S.rec) { var take = PP.rec.stop(); if (take) S.takes.push({ i: S.i, title: st.title || '', data: take.data, sr: take.sr, skip: S.rec.base - take.t0, lead: S.lead, seconds: S.end }); S.rec = null; }
      S.line = null;
      if (!opts.demo && st.kind !== 'breath' && st.kind !== 'free' && S.notes.length) {
        S.line = { i: S.i, kind: st.kind, title: st.title || '', exact: !!st.exact, latency: latency, sung: thin(S.sung),
          notes: S.notes.map(function (n) { return { m: n.m, g: n.g, t0: Math.round(n.t0 * 1000) / 1000, t1: Math.round(n.t1 * 1000) / 1000, lyric: n.lyric, score: Math.round(n.score * 100) / 100 }; }) };
        S.lines.push(S.line);
        S.notes.forEach(function (n) { PP.rest.note(n.m, n.score, opts.high); });
      }
      S.scores.push({ kind: st.kind, score: Math.round(sc * 1000) / 1000, held: st.kind === 'breath' ? Math.round(S.breathHeld * 10) / 10 : undefined });
      var stars = PP.starsFor(sc);
      setPhase('result', st.kind === 'breath' ? S.breathHeld.toFixed(1) + ' seconds' : Math.round(sc * 100) + '%');
      S.resultStars = st.kind === 'free' ? (sc >= 1 ? 3 : 1) : stars;
      if (!opts.silent) PP.audio.jingle(S.resultStars >= 3 ? 'win' : S.resultStars >= 1 ? 'ok' : 'nope');
      if (!opts.demo) cb('onScore', S.i, sc);
    }
    function finish() {
      S.over = true; setPhase('done');
      var parts = S.scores.filter(function (s) { return s.kind !== 'free'; });
      var score = parts.length ? parts.reduce(function (a, s) { return a + s.score; }, 0) / parts.length : (S.scores.length ? 1 : 0);
      var res = { key: level.key, score: Math.round(score * 1000) / 1000, stars: PP.starsFor(score), steps: S.scores, lines: S.lines, sung: Math.round(S.sungFor || 0),
        seconds: Math.round((now() - S.startedAt) / 1000), breath: Math.max.apply(null, [0].concat(S.scores.map(function (s) { return s.held || 0; }))) };
      if (opts.demo) { S.scores = []; S.startedAt = now(); startStep(0); return; }
      cb('onDone', JSON.stringify(res));
    }

    // ---- listening to the singer
    var demoVoice = opts.demo && !opts.voiceFn ? PP.fakeSinger(function (t) { return S.phase === 'sing' || S.phase === 'listen' ? targetAt(t) : 0; }, { wobble: 0.16 }) : null;
    var autoVoice = null;
    function voiceAt(t) {
      if (PP.test.voice) return PP.test.voice(t) || 0;
      if (PP.test.auto) { autoVoice = autoVoice || PP.fakeSinger(function (tt) { return S.phase === 'sing' ? (targetAt(tt) || (S.step && (S.step.kind === 'breath' || S.step.kind === 'free') ? doMidi + (S.step.kind === 'free' ? Math.sin(tt * 2) * 3 : 0) : 0)) : 0; }, { lag: 0.05, wobble: 0.05 }); return autoVoice(t); }
      if (opts.voiceFn) return opts.voiceFn(t) || 0;
      if (demoVoice) return demoVoice(t);
      return PP.mic.read(t).midi || 0;
    }

    // ---- the frame
    function frame() {
      S.raf = root.requestAnimationFrame(frame);
      if (S.paused) return draw(S.lastT || 0, 0);
      var t = clock(), dt = Math.min(0.1, Math.max(0, t - (S.lastT || 0))); S.lastT = t;
      var st = S.step;
      if (S.hold) return draw(t, 0);
      if (S.phase === 'ready') { if (S.i < 0) { if (PP.mic.cal && !PP.test.auto && !PP.test.voice) { PP.mic.read(t); drawQuiet(); return; } startStep(0); } }
      else if (S.phase === 'calm') { if (t > (st.seconds || 15)) startStep(S.i + 1); }
      else if (S.phase === 'intro' && t > 1.1) { if (st.kind === 'calm') { setPhase('calm', ''); return; } if (st.kind === 'free' || st.listen === false || st.kind === 'song') beginSing(); else beginListen(); return; }
      else if (S.phase === 'listen' && t > S.listenEnd) { beginSing(); return; }   // the clock starts again: this frame's t belongs to the phase before
      else if (S.phase === 'result' && t > (S.line && !opts.demo ? 2.6 : 1.7)) {
        var why = opts.rest && !opts.demo ? PP.rest.check() : '';
        if (why) { S.hold = true; PP.audio.stopAll(); cb('onRest', why, PP.rest.minutes()); return; }
        startStep(S.i + 1); return;
      }
      if (S.phase === 'listen' && !opts.demo && !opts.voiceFn && !PP.test.auto && PP.mic.on) hearOrgan(t);
      var sung = (S.phase === 'sing' || S.phase === 'listen' || opts.demo) ? voiceAt(t) : 0;
      if (S.phase === 'listen' && !opts.demo) sung = 0;
      if (S.phase === 'sing') {
        if (!opts.demo) { S.sung.push([t, sung]); if (sung) S.sungFor = (S.sungFor || 0) + dt; var hn = noteAt(t - latency); PP.rest.frame(dt / speed(), sung, hn && hn.g == null && t - latency - hn.t0 > 0.35); }
        score(t, dt, sung);
      }
      draw(t, sung);
    }
    // while only the organ plays, the microphone should hear nothing. If it follows the organ, the sound comes from
    // speakers: the quiet guide is switched off then, so the app can't sing the song for you.
    function hearOrgan(t) {
      var tg = targetAt(t - 0.12) || targetAt(t); if (!tg || t < S.lead) return;
      var m = PP.mic.read(t).midi; S.leakN++;
      if (m && Math.abs(diff(m, tg, false)) < 0.6) S.leakHit++;
      if (!S.leak && S.leakN > 60 && S.leakHit > S.leakN * 0.45) { S.leak = true; cb('onLeak'); }
    }
    function score(t, dt, sung) {
      var st = S.step;
      if (sung) S.voiced += dt;
      if (st.kind === 'free') {
        if (sung) { S.freeSpan[0] = Math.min(S.freeSpan[0], sung); S.freeSpan[1] = Math.max(S.freeSpan[1], sung); }
        if ((S.voiced >= 2.5 && S.freeSpan[1] - S.freeSpan[0] >= 2 && t > 3) || t > 20) endSing();
        return;
      }
      if (st.kind === 'breath') {
        var tgt = doMidi + (st.notes[0] ? st.notes[0][0] : 0);
        var good = sung && Math.abs(diff(sung, tgt, fold)) <= Math.max(tol, 1.0);
        if (good) { S.breathRun = 0; S.breathHeld += dt; } else if (S.breathHeld > 0) S.breathRun = (S.breathRun || 0) + dt;
        if ((S.breathHeld > 0.5 && S.breathRun > 0.6) || t > (st.goal || 8) * 1.8 + 3 || (S.breathHeld === 0 && t > 12)) endSing();
        return;
      }
      var te = t - latency, n = noteAt(te);
      if (n) {
        var into = te - n.t0;
        if (into > 0.1) {
          n.tot += dt;
          var tg = targetAt(te);
          var ok = sung && Math.abs(diff(sung, tg, fold && !st.exact)) <= tol;
          if (ok) { n.hit += dt; S.hitT = now(); if (Math.random() < dt * 14) spark(); }
          var need = Math.max(0.15, (n.t1 - n.t0 - 0.1) * 0.85);
          n.score = clamp(n.hit / need, 0, 1);
          if (n.score >= 0.98 && !n.pop) { n.pop = true; S.combo += 1; if (!opts.silent) PP.audio.jingle('pop'); burst(n); }
          if (n.hit > 0.12) n.seen = true;
        }
      }
      if (t > S.end + latency) endSing();
    }

    // ---- particles
    function spark() { S.parts.push({ x: S.playX, y: S.pipY || 100, vx: -40 - Math.random() * 80, vy: -30 - Math.random() * 60, life: 1, r: 3 + Math.random() * 4, c: Math.random() < 0.5 ? GOLD : WHITE }); }
    function burst(n) {
      var x = S.playX, y = S.yOf ? S.yOf(n.g == null ? n.m : n.g) : 100;
      for (var k = 0; k < 14; k++) { var a = k / 14 * Math.PI * 2; S.parts.push({ x: x, y: y, vx: Math.cos(a) * 140, vy: Math.sin(a) * 140, life: 1, r: 4 + Math.random() * 3, c: [RED, WHITE, GOLD, BLUE][k % 4] }); }
    }

    // ---- drawing
    function draw(t, sung) {
      var w = cv.w, h = cv.h, st = S.step;
      ctx.drawImage(bg.canvas, 0, 0, w, h);
      if (bg.decor && bg.decor.complete && bg.decor.naturalWidth) {
        var dh = Math.min(h * 0.42, w * 0.5), dw = dh * 2;
        ctx.globalAlpha = 0.22;
        for (var dx = 0; dx < w; dx += dw) ctx.drawImage(bg.decor, dx, h - dh, dw, dh);
        ctx.globalAlpha = 1;
      }
      var top = 46, bottom = 30, left = 44;
      var yOf = S.yOf = function (m) { return top + (S.hi - m) / (S.hi - S.lo) * (h - top - bottom); };
      var playX = S.playX = Math.round(Math.max(110, w * 0.26)), pps = clamp(w / 6.5, 110, 220);
      var laneH = (h - top - bottom) / (S.hi - S.lo);
      if (!st || S.phase === 'lesson' || S.phase === 'ready') return;
      if (st.kind === 'calm') return drawCalm(st, t, w, h);
      if (S.phase === 'result' && S.line) return drawReview(t, w, h);
      // lanes + names
      ctx.font = '700 12px Nunito, sans-serif'; ctx.textBaseline = 'middle';
      for (var m = Math.ceil(S.lo); m <= S.hi; m++) {
        var rel = ((m - doMidi) % 12 + 12) % 12, y = yOf(m);
        if (MAJOR.indexOf(rel) < 0) continue;
        ctx.strokeStyle = rel === 0 ? 'rgba(255,255,255,.22)' : 'rgba(255,255,255,.08)'; ctx.lineWidth = rel === 0 ? 2 : 1;
        ctx.beginPath(); ctx.moveTo(left, y); ctx.lineTo(w, y); ctx.stroke();
        if (names !== 'off') { ctx.fillStyle = rel === 0 ? GOLD : 'rgba(255,255,255,.7)'; ctx.fillText(PP.noteName(m, doMidi, names), 8, y); }
      }
      // playhead
      ctx.strokeStyle = 'rgba(255,255,255,.35)'; ctx.setLineDash([4, 6]); ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(playX, top - 8); ctx.lineTo(playX, h - bottom + 8); ctx.stroke(); ctx.setLineDash([]);
      var showT = S.phase === 'intro' ? -1 : t;
      // pipes
      if (S.tune.length && S.phase !== 'intro') {   // the tune the organ holds: a thin blue ribbon behind your pipes
        ctx.strokeStyle = 'rgba(127,170,255,.85)'; ctx.lineWidth = 5; ctx.lineCap = 'round';
        S.tune.forEach(function (n) { var x0 = playX + (n.t0 - showT) * pps + 3, x1 = playX + (n.t1 - showT) * pps - 3; if (x1 < 0 || x0 > w) return; ctx.beginPath(); ctx.moveTo(x0, yOf(n.m)); ctx.lineTo(x1, yOf(n.m)); ctx.stroke(); });
      }
      var ph = clamp(laneH * 0.9, 12, 30), blind = st.blind && S.phase === 'sing';
      if (st.kind === 'breath' || st.kind === 'free') drawLong(st, t, ph, playX, w);
      else S.notes.forEach(function (n) {
        var x0 = playX + (n.t0 - showT) * pps, x1 = playX + (n.t1 - showT) * pps;
        if (S.phase === 'intro') { x0 = playX + (n.t0 + 1.2) * pps; x1 = playX + (n.t1 + 1.2) * pps; }
        if (x1 < -20 || x0 > w + 20) return;
        drawPipe(n, x0 + 2, x1 - 2, yOf, ph, blind && !n.seen);
      });
      // the singer's trail + Pip
      var live = S.phase === 'sing' || (S.phase === 'listen' && opts.demo);
      var shown = 0;
      if (sung) {
        var tgt = st.kind === 'breath' ? doMidi + (st.notes[0] ? st.notes[0][0] : 0) : targetAt(t - latency) || targetAt(t);
        shown = tgt && fold ? tgt + diff(sung, tgt, true) : sung;
        if (!tgt && fold && S.pipY != null) { var near = S.lo + (h - bottom - S.pipY) / (h - top - bottom) * (S.hi - S.lo); shown = near + diff(sung, near, true); }
        shown = clamp(shown, S.lo - 0.5, S.hi + 0.5);
      }
      var ghost = S.phase === 'listen' && !opts.demo;
      if (ghost) { var gt = targetAt(t); if (gt) shown = gt; }
      var ty = shown ? yOf(shown) : (S.pipY == null ? yOf((S.lo + S.hi) / 2) : S.pipY + 0.6);
      var prev = S.pipY == null ? ty : S.pipY;
      S.pipY = prev + (ty - prev) * 0.35; S.pipVy = S.pipY - prev;
      if (live && sung) {   // the first moment of a note while you're still on the way to it = a slide
        var ln = noteAt(t - latency), hit = now() - S.hitT < 90;
        S.trail.push({ t: t, y: S.pipY, hit: hit, slide: !hit && ln && ln.g == null && t - latency - ln.t0 < 0.45 && ln.hit < 0.1 });
      }
      while (S.trail.length && (t - S.trail[0].t) * pps > playX + 20) S.trail.shift();
      for (var k = 1; k < S.trail.length; k++) {
        var a = S.trail[k - 1], b = S.trail[k];
        if (b.t - a.t > 0.12) continue;
        ctx.strokeStyle = b.hit ? GOLD : b.slide ? '#7fdcff' : 'rgba(255,120,140,.8)'; ctx.lineWidth = b.hit ? 6 : 4; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(playX - (t - a.t) * pps, a.y); ctx.lineTo(playX - (t - b.t) * pps, b.y); ctx.stroke();
      }
      // particles
      var dtp = 1 / 60;
      S.parts = S.parts.filter(function (p) { p.life -= dtp * 1.4; p.x += p.vx * dtp; p.y += p.vy * dtp; p.vy += 120 * dtp; return p.life > 0; });
      S.parts.forEach(function (p) { ctx.globalAlpha = Math.max(0, p.life); ctx.fillStyle = p.c; starPath(ctx, p.x, p.y, p.r); ctx.fill(); });
      ctx.globalAlpha = ghost ? 0.55 : (sung || !live ? 1 : 0.75);
      var img = (sung || ghost) ? pipSing : pip, size = clamp(h * 0.16, 44, 76);
      ctx.save(); ctx.translate(playX, S.pipY); ctx.rotate(clamp(-S.pipVy * 0.03, -0.35, 0.35));
      ctx.translate(0, Math.sin(now() / 260) * (sung ? 1.5 : 3));
      if (img.complete && img.naturalWidth) ctx.drawImage(img, -size * 0.55, -size * 0.55, size, size);
      ctx.restore(); ctx.globalAlpha = 1;
      // banner + count-in
      drawBanner(t, w, h);
    }
    // after the step: the whole phrase on one screen, your line over the pipes (the big version opens after the level)
    function drawReview(t, w, h) {
      var L = S.line, t0 = L.notes[0].t0 - 0.3, t1 = L.notes[L.notes.length - 1].t1 + 0.4, top = h * 0.5, bot = h - 34, lo = S.lo, hi = S.hi;
      var X = function (v) { return 24 + (v - t0) / (t1 - t0) * (w - 48); }, Y = function (m) { return top + (hi - m) / (hi - lo) * (bot - top); }, ph = clamp((bot - top) / (hi - lo), 5, 14);
      L.notes.forEach(function (n) {
        ctx.fillStyle = n.score >= 0.7 ? 'rgba(255,197,49,.38)' : 'rgba(255,255,255,.24)';
        if (n.g == null) { rr(ctx, X(n.t0) + 1, Y(n.m) - ph / 2, Math.max(3, X(n.t1) - X(n.t0) - 2), ph, ph / 2); ctx.fill(); }
        else { ctx.beginPath(); ctx.moveTo(X(n.t0), Y(n.m) - ph / 2); ctx.lineTo(X(n.t1), Y(n.g) - ph / 2); ctx.lineTo(X(n.t1), Y(n.g) + ph / 2); ctx.lineTo(X(n.t0), Y(n.m) + ph / 2); ctx.closePath(); ctx.fill(); }
      });
      var far = t0 + (t1 - t0) * clamp(t / 1.1, 0, 1), px = null, py = 0;
      ctx.lineWidth = 3; ctx.lineCap = 'round'; ctx.strokeStyle = '#7fdcff'; ctx.beginPath();
      L.sung.forEach(function (p) {
        var v = p[0] - latency, tg = p[1] ? targetAt(v) : 0;
        if (!tg || v > far) { px = null; return; }
        var x = X(v), y = Y(clamp(tg + diff(p[1], tg, fold && !L.exact), lo, hi));
        if (px != null && x - px < 30) { ctx.moveTo(px, py); ctx.lineTo(x, y); }
        px = x; py = y;
      });
      ctx.stroke();
      drawBanner(t, w, h * 0.62);
    }
    // a step without the microphone: one instruction, a ring that counts down, Pip breathing with you
    function drawCalm(st, t, w, h) {
      var total = st.seconds || 15, left = S.phase === 'calm' ? Math.max(0, total - t) : total, cx = w / 2, cy = h * 0.4, r = clamp(h * 0.17, 42, 88);
      var slow = (S.phase === 'calm' ? t : 0) % 8, breath = reduced() ? 0.5 : slow < 4 ? 0.5 - Math.cos(slow / 4 * Math.PI) / 2 : 0.5 + Math.cos((slow - 4) / 4 * Math.PI) / 2;
      ctx.lineWidth = 10; ctx.strokeStyle = 'rgba(255,255,255,.18)'; ctx.beginPath(); ctx.arc(cx, cy, r + 18, 0, 7); ctx.stroke();
      ctx.strokeStyle = GOLD; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(cx, cy, r + 18, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * (1 - left / total) + 0.001); ctx.stroke();
      var size = r * (1.35 + breath * 0.35);
      if (pip.complete && pip.naturalWidth) ctx.drawImage(pip, cx - size / 2, cy - size / 2, size, size);
      ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic'; ctx.fillStyle = WHITE; ctx.font = '400 26px "Lilita One", Nunito, sans-serif';
      ctx.fillText(st.title || '', cx, cy + r + 62);
      ctx.font = '700 17px Nunito, sans-serif'; ctx.fillStyle = '#dbe4ff';
      var words = String(st.text || '').split(' '), line = '', y = cy + r + 90, max = Math.min(w - 40, 560);
      words.forEach(function (q) { if (ctx.measureText(line + q).width > max) { ctx.fillText(line.trim(), cx, y); y += 24; line = ''; } line += q + ' '; });
      ctx.fillText(line.trim(), cx, y);
      if (st.breath && S.phase === 'calm') { ctx.fillStyle = GOLD; ctx.font = '400 22px "Lilita One", Nunito, sans-serif'; ctx.fillText(slow < 4 ? 'In' : 'Out', cx, cy - r - 34); }
      ctx.textAlign = 'left';
    }
    function drawQuiet() {
      draw(0, 0); ctx.textAlign = 'center'; ctx.fillStyle = WHITE; ctx.font = '400 28px "Lilita One", Nunito, sans-serif';
      ctx.fillText('Shh. Listening to the room first', cv.w / 2, cv.h / 2); ctx.textAlign = 'left';
    }
    function drawPipe(n, x0, x1, yOf, ph, hidden) {
      var y0 = yOf(n.m), y1 = n.g == null ? y0 : yOf(n.g);
      if (hidden) {
        ctx.strokeStyle = 'rgba(255,255,255,.28)'; ctx.setLineDash([3, 7]); ctx.lineWidth = 2;
        rr(ctx, x0, Math.min(y0, y1) - ph / 2, Math.max(6, x1 - x0), Math.abs(y1 - y0) + ph, ph / 2); ctx.stroke(); ctx.setLineDash([]);
        return;
      }
      ctx.save();
      if (n.g == null) {
        rr(ctx, x0, y0 - ph / 2, Math.max(6, x1 - x0), ph, ph / 2);
      } else {
        ctx.beginPath(); ctx.moveTo(x0, y0 - ph / 2); ctx.lineTo(x1, y1 - ph / 2); ctx.lineTo(x1, y1 + ph / 2); ctx.lineTo(x0, y0 + ph / 2); ctx.closePath();
      }
      ctx.fillStyle = WHITE; ctx.fill();
      ctx.clip();
      // candy stripes (the pipe's "glass")
      ctx.strokeStyle = 'rgba(224,48,63,.16)'; ctx.lineWidth = 6;
      for (var sx = x0 - 40; sx < x1 + 40; sx += 16) { ctx.beginPath(); ctx.moveTo(sx, Math.max(y0, y1) + ph); ctx.lineTo(sx + 26, Math.min(y0, y1) - ph); ctx.stroke(); }
      // powered part
      if (n.score > 0) {
        var fx = x0 + (x1 - x0) * n.score, grd = ctx.createLinearGradient(0, Math.min(y0, y1) - ph / 2, 0, Math.max(y0, y1) + ph / 2);
        grd.addColorStop(0, n.score >= 0.98 ? GOLD : '#ff5866'); grd.addColorStop(1, n.score >= 0.98 ? '#ff9f1a' : RED);
        ctx.fillStyle = grd; ctx.fillRect(x0, Math.min(y0, y1) - ph, fx - x0, Math.abs(y1 - y0) + ph * 2);
      }
      ctx.restore();
      ctx.strokeStyle = n.pop ? GOLD : '#c9d6ff'; ctx.lineWidth = n.pop ? 3.5 : 2.5;
      if (n.g == null) rr(ctx, x0, y0 - ph / 2, Math.max(6, x1 - x0), ph, ph / 2);
      else { ctx.beginPath(); ctx.moveTo(x0, y0 - ph / 2); ctx.lineTo(x1, y1 - ph / 2); ctx.lineTo(x1, y1 + ph / 2); ctx.lineTo(x0, y0 + ph / 2); ctx.closePath(); }
      ctx.stroke();
      var label = n.lyric || (names !== 'off' ? PP.noteName(n.m, doMidi, names) : '');
      if (label && x1 - x0 > 16) {
        ctx.font = '800 ' + (n.lyric ? 14 : 13) + 'px Nunito, sans-serif'; ctx.textBaseline = 'alphabetic';
        var tw = ctx.measureText(label).width, lx = x0 + 6;
        if (tw + 12 <= x1 - x0 && !n.lyric) { ctx.fillStyle = n.score > 0.5 ? WHITE : NAVY; ctx.fillText(label, lx, y0 + 5); }
        else { ctx.fillStyle = WHITE; ctx.fillText(label, lx, Math.min(y0, y1) - ph / 2 - 6); }
      }
    }
    function drawLong(st, t, ph, playX, w) {
      var yOf = S.yOf;
      if (st.kind === 'free') {
        ctx.fillStyle = 'rgba(255,255,255,.85)'; ctx.font = '800 16px Nunito, sans-serif'; ctx.textBaseline = 'middle';
        ctx.fillText(S.phase === 'sing' ? 'Sing any note, then slide higher and lower' : '', playX + 40, yOf(S.hi) + 12);
        return;
      }
      var m = doMidi + (st.notes[0] ? st.notes[0][0] : 0), y = yOf(m), x0 = playX - 30, x1 = w - 20;
      var goal = st.goal || 8, frac = clamp(S.breathHeld / goal, 0, 1.4);
      rr(ctx, x0, y - ph / 2, x1 - x0, ph, ph / 2); ctx.fillStyle = WHITE; ctx.fill();
      ctx.save(); rr(ctx, x0, y - ph / 2, x1 - x0, ph, ph / 2); ctx.clip();
      var grd = ctx.createLinearGradient(x0, 0, x1, 0); grd.addColorStop(0, RED); grd.addColorStop(1, GOLD);
      ctx.fillStyle = grd; ctx.fillRect(x0, y - ph, (x1 - x0) * Math.min(1, frac), ph * 2); ctx.restore();
      ctx.strokeStyle = frac >= 1 ? GOLD : '#c9d6ff'; ctx.lineWidth = 3; rr(ctx, x0, y - ph / 2, x1 - x0, ph, ph / 2); ctx.stroke();
      ctx.fillStyle = WHITE; ctx.font = '800 15px Nunito, sans-serif'; ctx.textBaseline = 'alphabetic';
      ctx.fillText((names !== 'off' ? PP.noteName(m, doMidi, names) + '  ' : '') + 'goal ' + goal + ' s', x0 + 8, y - ph / 2 - 8);
      if (S.phase === 'sing') {
        ctx.font = '400 44px "Lilita One", Nunito, sans-serif'; ctx.textAlign = 'right';
        ctx.fillText(S.breathHeld.toFixed(1) + ' s', x1, y + ph + 46); ctx.textAlign = 'left';
      }
    }
    function drawBanner(t, w, h) {
      var txt = '', big = false;
      if (S.phase === 'sing' && S.step.kind !== 'breath' && S.step.kind !== 'free') {
        var left = S.lead - t, beats = Math.ceil(left / S.spb);
        if (left > 0 && beats <= 3) { txt = String(beats); big = true; }
        else if (left > 0) txt = S.banner;
      } else if (S.phase === 'intro' || (S.phase === 'listen' && t < 1.2) || (S.phase === 'sing' && t < 1.2)) txt = S.banner;
      if (S.phase === 'result') {
        txt = S.banner;
        var cx = w / 2, cy = h / 2 + 34;
        for (var k = 0; k < 3; k++) { ctx.fillStyle = k < S.resultStars ? GOLD : 'rgba(255,255,255,.25)'; starPath(ctx, cx - 44 + k * 44, cy, 18); ctx.fill(); }
      }
      if (!txt) return;
      ctx.font = big ? '400 84px "Lilita One", Nunito, sans-serif' : '400 34px "Lilita One", Nunito, sans-serif';
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.lineWidth = 8; ctx.strokeStyle = NAVY; ctx.strokeText(txt, w / 2, h / 2 - 10);
      ctx.fillStyle = big ? GOLD : WHITE; ctx.fillText(txt, w / 2, h / 2 - 10);
      ctx.textAlign = 'left';
    }

    var api = {
      start: function () {
        PP.mic.quiet = !!opts.quiet;
        PP.rest.on = opts.rest !== false;
        if (!opts.demo && !opts.voiceFn && !PP.test.voice && !PP.test.auto) {
          return PP.mic.start().then(function (r) {
            if (r !== true) { cb('onMic', r); return r; }
            if (opts.quiet) PP.mic.calibrate(1.3);
            S.startedAt = now(); S.raf = root.requestAnimationFrame(frame); return true;
          });
        }
        if (opts.demo && reduced()) {  // a still picture: pipes at rest, Pip on a pipe
          startStep(0); S.phase = 'sing'; S.t0 = now() - (S.lead + 0.6) * 1000;
          S.notes.forEach(function (n, k) { n.score = k < 2 ? 1 : 0; });
          draw(S.lead + 0.6, targetAt(S.lead + 0.6)); return Promise.resolve(true);
        }
        S.raf = root.requestAnimationFrame(frame); return Promise.resolve(true);
      },
      next: function () { if (S.phase === 'lesson') startStep(S.i + 1); },
      pause: function () { if (!S.paused) { S.paused = true; S.pauseAt = now(); PP.audio.stopAll(); } },
      resume: function () { if (S.paused) { S.paused = false; if (S.hold) return; if (S.phase !== 'lesson' && S.phase !== 'done' && S.step) { PP.rec.drop(); S.rec = null; startStep(S.i); } } },
      isPaused: function () { return S.paused; },
      retry: function () { S.paused = false; startStep(Math.max(0, S.i)); },
      skip: function () { if (S.phase === 'lesson') return api.next(); if (S.phase === 'sing') endSing(); else if (S.phase === 'calm') startStep(S.i + 1); else if (S.step) beginSing(); },
      skipStep: function () { if (S.phase === 'lesson') return api.next(); PP.audio.stopAll(); PP.rec.drop(); S.rec = null; startStep(S.i + 1); },   // a skipped step isn't scored
      goOn: function () { if (S.hold) { S.hold = false; startStep(S.i + 1); } },
      lines: function () { return JSON.stringify(S.lines); },
      takes: function () { return S.takes; },
      // everything recorded in this level as one small WAV ({blob, seconds, lead, late}), or null
      recording: function (max) {
        if (!S.takes.length) return null;
        var one = PP.wav.join(S.takes, max || 76), line = S.lines.filter(function (l) { return l.i === S.takes[0].i; })[0];
        return { blob: PP.wav.blob(one), seconds: one.data.length / one.sr, lead: S.takes[0].lead, late: line ? PP.duet.guess(line) : 120, take: S.takes[0] };
      },
      soFar: function () { return JSON.stringify({ seconds: Math.round((now() - S.startedAt) / 1000), steps: S.scores }); },
      state: function () { return JSON.stringify({ i: S.i, phase: S.phase, over: S.over, steps: level.steps.length, scores: S.scores, paused: S.paused }); },
      setVoice: function (fn) { opts.voiceFn = fn; },
      live: function () {
        return PP.mic.start().then(function (r) { if (r === true) opts.voiceFn = function (tt) { return PP.mic.read(tt).midi || 0; }; return r; });
      },
      destroy: function () { root.cancelAnimationFrame(S.raf); PP.rec.drop(); PP.audio.stopAll(); cv.destroy(); S.over = true; }
    };
    return api;
  };

  // ------------------------------------------------------------------ the mirror (practice room)
  PP.Mirror = function (host, opts) {
    opts = opts || {};
    var cv = Canvas(host), ctx = cv.ctx, raf = 0, hist = [], t0 = now(), mode = opts.mode || 'tuner', target = opts.target || 0;
    var stable = [], low = 0, high = 0, held = 0, run = 0, best = 0, lastReport = 0, started = false;
    var center = opts.center || 60;
    function frame() {
      raf = root.requestAnimationFrame(frame);
      var t = (now() - t0) / 1000, r = PP.test.voice ? { midi: PP.test.voice(t) || 0 } : PP.mic.read(t), m = r.midi || 0;
      hist.push({ t: t, m: m }); while (hist.length && t - hist[0].t > 6) hist.shift();
      if (m) center += (m - center) * 0.02;
      if (mode === 'range' && m) {
        stable.push(m); if (stable.length > 22) stable.shift();
        if (stable.length >= 20) {
          var mn = Math.min.apply(null, stable), mx = Math.max.apply(null, stable);
          if (mx - mn < 0.8) {
            var v = Math.round(stable.reduce(function (a, b) { return a + b; }, 0) / stable.length);
            var changed = false;
            if (!low || v < low) { low = v; changed = true; }
            if (!high || v > high) { high = v; changed = true; }
            if (changed && opts.onRange) opts.onRange(low, high);
          }
        }
      } else if (!m) stable = [];
      if (mode === 'breath') {
        if (m) { held += 1 / 60; run = 0; started = true; } else if (started) { run += 1 / 60; }
        if (started && run > 0.35) {
          if (held > 0.6) { best = Math.max(best, held); if (opts.onBreath) opts.onBreath(Math.round(held * 10) / 10); }
          held = 0; run = 0; started = false;
        }
      }
      draw(t, m);
    }
    function draw(t, m) {
      var w = cv.w, h = cv.h, lo = Math.round(center) - 9, hi = lo + 18, top = 16, bottom = 16;
      var y = function (v) { return top + (hi - v) / (hi - lo) * (h - top - bottom); };
      ctx.fillStyle = NAVY; ctx.fillRect(0, 0, w, h);
      ctx.font = '700 12px Nunito, sans-serif'; ctx.textBaseline = 'middle';
      for (var k = lo; k <= hi; k++) {
        var nat = [1, 3, 6, 8, 10].indexOf(((k % 12) + 12) % 12) < 0;
        ctx.strokeStyle = nat ? 'rgba(255,255,255,.12)' : 'rgba(255,255,255,.04)'; ctx.lineWidth = 1;
        ctx.beginPath(); ctx.moveTo(44, y(k)); ctx.lineTo(w, y(k)); ctx.stroke();
        if (nat) { ctx.fillStyle = 'rgba(255,255,255,.6)'; ctx.fillText(PP.letter(k), 8, y(k)); }
      }
      if (target) {
        ctx.fillStyle = 'rgba(255,197,49,.22)'; ctx.fillRect(44, y(target) - 9, w - 44, 18);
        ctx.strokeStyle = GOLD; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(44, y(target)); ctx.lineTo(w, y(target)); ctx.stroke();
      }
      var x = function (tt) { return w - 90 - (t - tt) / 6 * (w - 150); };
      for (var i = 1; i < hist.length; i++) {
        var a = hist[i - 1], b = hist[i];
        if (!a.m || !b.m || Math.abs(a.m - b.m) > 1.5) continue;
        var good = target && Math.abs(b.m - target) <= 0.5;
        ctx.strokeStyle = good ? GOLD : '#8fb0ff'; ctx.lineWidth = 4; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(x(a.t), y(a.m)); ctx.lineTo(x(b.t), y(b.m)); ctx.stroke();
      }
      var img = PP.art.pipImage(opts.outfit, m ? 'sing' : ''), sz = 54, py = m ? y(clamp(m, lo, hi)) : h / 2;
      if (img.complete && img.naturalWidth) ctx.drawImage(img, w - 90 - sz / 2, py - sz / 2, sz, sz);
      // readout
      ctx.textAlign = 'right'; ctx.fillStyle = WHITE;
      ctx.font = '400 30px "Lilita One", Nunito, sans-serif';
      if (mode === 'breath') ctx.fillText((started ? held : 0).toFixed(1) + ' s', w - 12, 30);
      else if (m) ctx.fillText(PP.letter(m), w - 12, 30);
      if (m && mode !== 'breath') {
        var cents = Math.round((m - Math.round(m)) * 100);
        ctx.font = '800 13px Nunito, sans-serif'; ctx.fillStyle = Math.abs(cents) <= 15 ? GOLD : 'rgba(255,255,255,.8)';
        ctx.fillText((cents > 0 ? '+' : '') + cents + ' cents', w - 12, 54);
      }
      ctx.textAlign = 'left';
    }
    return {
      start: function () {
        var go = function () { t0 = now(); raf = root.requestAnimationFrame(frame); return true; };
        if (PP.test.voice || PP.test.auto) return Promise.resolve(go());
        return PP.mic.start().then(function (r) { return r === true ? go() : r; });
      },
      setMode: function (m) { mode = m; stable = []; held = 0; run = 0; started = false; },
      setTarget: function (m) { target = m || 0; if (m) center = m; },
      resetRange: function () { low = 0; high = 0; stable = []; },
      range: function () { return JSON.stringify({ low: low, high: high }); },
      best: function () { return best; },
      destroy: function () { root.cancelAnimationFrame(raf); cv.destroy(); }
    };
  };
})(window);
