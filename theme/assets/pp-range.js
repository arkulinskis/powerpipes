/* pp-range.js: PP.RangeCheck(host, {outfit, onStage(name, text), onRange(low, high), onDone(json)}) the guided two-minute check.
   hum  sing any easy note            -> where you start
   down the organ leads two semitones lower each time, you answer; two misses in a row end it (or "That's low enough")
   up   the same upwards
   Any steady note counts for what it is, on the target or not, so people who can't match a pitch yet still get their range.
   api: start() -> true | reason, enough() ends this direction, again() plays the note again, state(), destroy(). */
(function (root) {
  'use strict';
  var PP = root.PP = root.PP || {};
  var NAVY = '#0c1a4d', GOLD = '#ffc531', WHITE = '#fff', RED = '#e0303f', BLUE = '#3d6cf0';
  PP.RangeCheck = function (host, o) {
    var c = document.createElement('canvas'), g = c.getContext('2d'), raf = 0, W = 0, H = 0, dpr = 1;
    c.className = 'pp-canvas'; c.setAttribute('aria-hidden', 'true'); host.appendChild(c);
    var S = { stage: 'hum', from: 0, low: 0, high: 0, target: 0, step: 2, miss: 0, t: 0, held: [], best: 0, begun: 0, over: false, y: null, playing: false };
    function now() { return root.performance.now() / 1000 * (PP.test.speed || 1); }
    function fit() { var r = host.getBoundingClientRect(); dpr = Math.min(2, root.devicePixelRatio || 1); W = Math.max(240, r.width); H = Math.max(240, r.height); c.width = W * dpr; c.height = H * dpr; c.style.width = W + 'px'; c.style.height = H + 'px'; g.setTransform(dpr, 0, 0, dpr, 0, 0); }
    fit(); var ro = root.ResizeObserver ? new root.ResizeObserver(fit) : null; if (ro) ro.observe(host);
    function tell(text) { if (o.onStage) o.onStage(S.stage, text); }
    function report() { if (o.onRange) o.onRange(S.low, S.high); }
    function ask(m) { S.target = m; S.held = []; S.t = now(); S.playing = true; if (!PP.test.mute) PP.audio.note(m, PP.audio.now() + 0.05, 0.9 / (PP.test.speed || 1), 0.3); }
    function turn(dir) {
      S.stage = dir; S.step = 2; S.miss = 0;
      tell(dir === 'down' ? 'Now lower. Listen, then sing the note.' : 'Now higher. Listen, then sing it lightly.');
      ask(dir === 'down' ? S.from - 2 : S.from + 2);
    }
    function end() {
      if (S.over) return; S.over = true; S.stage = 'done'; PP.audio.stopAll();
      if (o.onDone) o.onDone(JSON.stringify({ low: S.low, high: S.high, seconds: Math.round(now() - S.begun) }));
    }
    function next() { if (S.stage === 'down') turn('up'); else end(); }
    // one answer is in (or missing): move on, take a smaller step, or stop this direction
    function judge(got) {
      var down = S.stage === 'down', sign = down ? -1 : 1;
      if (got) { S.miss = 0; }
      else { S.miss++; if (S.miss >= 2) return next(); S.step = 1; tell('Not quite. Once more, half a step nearer. No straining: "enough" is a fine answer.'); return ask((down ? S.low - 1 : S.high + 1)); }
      var edge = down ? S.low : S.high;
      if ((down && edge <= 34) || (!down && edge >= 93)) return next();
      ask(edge + sign * S.step);
      tell(down ? 'Good. A little lower.' : 'Good. A little higher.');
    }
    function frame() {
      raf = root.requestAnimationFrame(frame);
      var t = now(), m = 0;
      var auto = PP.test.range;   // tests: {low, high} = a pretend singer who reaches these notes
      if (PP.mic.cal) PP.mic.read(t);
      else if (!S.over) m = auto ? (S.stage === 'hum' ? (auto.low + auto.high) / 2 - 2 : S.target >= auto.low && S.target <= auto.high ? S.target + Math.sin(t * 30) * 0.15 : 0) : PP.mic.read(t).midi;
      if (S.playing && t - S.t < 1.35) m = 0; else if (S.playing) { S.playing = false; S.t = t; }   // never listen to our own organ
      if (!S.over) {
        if (m) S.held.push([t, m]); while (S.held.length && t - S.held[0][0] > 0.55) S.held.shift();
        var steady = 0;
        if (S.held.length > 8 && t - S.held[0][0] > 0.42) { var v = S.held.map(function (h) { return h[1]; }).sort(function (a, b) { return a - b; }); if (v[v.length - 2] - v[1] < 0.9) steady = v[v.length >> 1]; }
        if (S.stage === 'hum') {
          if (steady) { S.from = Math.round(steady); S.low = S.high = S.from; report(); PP.audio.jingle('pop'); turn('down'); }
        } else if (!S.playing) {
          var on = steady && Math.abs(steady - S.target) < 0.8, r = Math.round(steady);
          if (steady && r >= 28 && r <= 96) { if (r < S.low) { S.low = r; report(); } if (r > S.high) { S.high = r; report(); } }
          if (on || (steady && (S.stage === 'down' ? r < S.target : r > S.target))) { PP.audio.jingle('pop'); judge(true); }
          else if (t - S.t > 4.2) judge(false);
          if (t - S.begun > 150) end();
        }
      }
      draw(t, m);
    }
    function draw(t, m) {
      var lo = Math.min(S.low || 55, S.target || 60) - 6, hi = Math.max(S.high || 65, S.target || 60) + 6, Y = function (v) { return 24 + (hi - v) / (hi - lo) * (H - 48); };
      S.lo = S.lo == null ? lo : S.lo + (lo - S.lo) * 0.08; S.hi = S.hi == null ? hi : S.hi + (hi - S.hi) * 0.08; lo = S.lo; hi = S.hi;
      g.fillStyle = NAVY; g.fillRect(0, 0, W, H);
      var cx = W * 0.5, pw = Math.min(150, W * 0.34);
      g.fillStyle = 'rgba(255,255,255,.1)'; g.fillRect(cx - pw / 2, 0, pw, H);   // the pipe
      if (S.low) { g.fillStyle = 'rgba(255,197,49,.85)'; g.fillRect(cx - pw / 2, Y(S.high + 0.5), pw, Math.max(6, Y(S.low - 0.5) - Y(S.high + 0.5))); }
      g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 4; g.beginPath(); g.moveTo(cx - pw / 2, 0); g.lineTo(cx - pw / 2, H); g.moveTo(cx + pw / 2, 0); g.lineTo(cx + pw / 2, H); g.stroke();
      g.font = '700 13px Nunito, sans-serif'; g.textBaseline = 'middle';
      for (var k = Math.ceil(lo); k <= hi; k++) { if ([1, 3, 6, 8, 10].indexOf(((k % 12) + 12) % 12) >= 0) continue; g.fillStyle = 'rgba(255,255,255,.7)'; g.fillText(PP.letter(k), cx + pw / 2 + 12, Y(k)); g.fillStyle = 'rgba(255,255,255,.18)'; g.fillRect(cx - pw / 2, Y(k), pw, 1); }
      if (S.target && !S.over) {
        var y = Y(S.target); g.fillStyle = S.playing ? RED : BLUE; g.beginPath(); g.moveTo(cx - pw / 2 - 26, y - 13); g.lineTo(cx - pw / 2 - 4, y); g.lineTo(cx - pw / 2 - 26, y + 13); g.closePath(); g.fill();
        g.fillStyle = WHITE; g.textAlign = 'right'; g.font = '800 15px Nunito, sans-serif'; g.fillText(S.playing ? 'listen' : 'sing', cx - pw / 2 - 34, y); g.textAlign = 'left';
      }
      var want = m ? Y(m) : S.y == null ? Y(60) : S.y + 0.4; want = Math.max(28, Math.min(H - 28, want)); S.y = S.y == null ? want : S.y + (want - S.y) * 0.3;
      var im = PP.art.pipImage(o.outfit, m ? 'sing' : ''), z = Math.min(76, pw * 0.7); if (im.complete && im.naturalWidth) g.drawImage(im, cx - z / 2, S.y - z / 2, z, z);
      if (S.begun && !S.over) { var left = Math.max(0, 1 - (t - S.begun) / 120); g.fillStyle = 'rgba(255,255,255,.2)'; g.fillRect(0, H - 5, W, 5); g.fillStyle = GOLD; g.fillRect(0, H - 5, W * (1 - left), 5); }
    }
    return {
      start: function () {
        var go = function () { S.begun = now(); tell('Sing any easy note, "ooh" or "ah", and hold it.'); raf = root.requestAnimationFrame(frame); return true; };
        PP.mic.quiet = !!o.quiet;
        if (PP.test.range) return Promise.resolve(go());
        return PP.mic.start().then(function (r) { if (r !== true) return r; if (o.quiet) PP.mic.calibrate(1.2); return go(); });
      },
      enough: function () { if (S.stage === 'down' || S.stage === 'up') next(); },
      again: function () { if (S.target && !S.over) ask(S.target); },
      state: function () { return JSON.stringify({ stage: S.stage, low: S.low, high: S.high, target: S.target }); },
      destroy: function () { root.cancelAnimationFrame(raf); if (ro) ro.disconnect(); PP.audio.stopAll(); c.remove(); S.over = true; }
    };
  };
})(window);
