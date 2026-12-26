/* pp-audio.js: PowerPipes' sound and ears.
   PP.audio  the reference voice (a warm pipe-organ tone), count-in clicks, little jingles. Starts on the first tap.
   PP.mic    the microphone + a live pitch tracker (YIN on a 16 kHz copy, ~60 readings a second):
             PP.mic.start() -> Promise(true | error text); PP.mic.read() -> {midi (float, 0 = silence), level, clarity}
             PP.mic.quiet = true (Quiet house mode): a hum far softer than normal singing counts. PP.mic.calibrate(seconds)
             listens to the empty room first, so a fan or a fridge isn't taken for singing.
   PP.detect(samples, sampleRate, {gate, clarity})  one reading from raw samples, no state (used by PP.mic and the tests)
   PP.rec    records the open microphone as plain samples with the exact clock time: start(), stop() -> {data, sr, t0}.
             Nothing calls it unless the singer asked for a recording.
   PP.test   switches for tests and the landing demo: PP.test.voice = function (t) -> midi | 0 replaces the microphone.
   Python reaches all of it through client_code/pp.py. */
(function (root) {
  'use strict';
  var PP = root.PP = root.PP || {};
  PP.test = PP.test || { voice: null, speed: 1, mute: false };

  // ------------------------------------------------------------------ helpers
  PP.hz = function (midi) { return 440 * Math.pow(2, (midi - 69) / 12); };
  PP.midiOf = function (hz) { return hz > 0 ? 69 + 12 * Math.log2(hz / 440) : 0; };
  var LETTERS = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B'];
  var SOLFA = { 0: 'do', 1: 'di', 2: 're', 3: 'me', 4: 'mi', 5: 'fa', 6: 'fi', 7: 'so', 8: 'si', 9: 'la', 10: 'te', 11: 'ti' };
  PP.letter = function (midi) { var m = Math.round(midi); return LETTERS[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1); };
  PP.solfa = function (rel) { return SOLFA[((Math.round(rel) % 12) + 12) % 12]; };
  PP.dayBefore = function (day, n) {
    var p = String(day).split('-'), d = new Date(+p[0], +p[1] - 1, +p[2] - (n || 0));
    var z = function (v) { return (v < 10 ? '0' : '') + v; };
    return d.getFullYear() + '-' + z(d.getMonth() + 1) + '-' + z(d.getDate());
  };
  PP.noteName = function (midi, doMidi, mode) {
    if (mode === 'off') return '';
    if (mode === 'letters' || doMidi == null) return PP.letter(midi);
    return PP.solfa(midi - doMidi);
  };

  // ------------------------------------------------------------------ the reference voice
  var A = PP.audio = { ctx: null, master: null, volume: 0.8 };
  A.ensure = function () {
    if (!A.ctx) {
      var C = root.AudioContext || root.webkitAudioContext;
      if (!C) return null;
      try { if (root.navigator.audioSession) root.navigator.audioSession.type = 'play-and-record'; } catch (e) {}
      A.ctx = new C();
      A.master = A.ctx.createGain();
      A.master.gain.value = A.volume;
      var comp = A.ctx.createDynamicsCompressor();
      comp.threshold.value = -14; comp.ratio.value = 3;
      A.master.connect(comp); comp.connect(A.ctx.destination);
    }
    if (A.ctx.state === 'suspended') { try { A.ctx.resume(); } catch (e) {} }
    return A.ctx;
  };
  A.now = function () { var c = A.ensure(); return c ? c.currentTime : 0; };
  A.setVolume = function (v) { A.volume = v; if (A.master) A.master.gain.value = v; };
  var live = [];
  // One "pipe" note: sine + soft 2nd/3rd harmonics, gentle vibrato after the attack, through a low-pass.
  A.note = function (midi, when, dur, gain, glideTo) {
    var c = A.ensure(); if (!c || PP.test.mute) return;
    when = Math.max(when || c.currentTime, c.currentTime); gain = gain == null ? 0.32 : gain;
    var out = c.createGain(), lp = c.createBiquadFilter();
    lp.type = 'lowpass'; lp.frequency.value = 2600; lp.Q.value = 0.4;
    out.connect(lp); lp.connect(A.master);
    var f = PP.hz(midi), end = when + dur;
    out.gain.setValueAtTime(0, when);
    out.gain.linearRampToValueAtTime(gain, when + 0.04);
    out.gain.setTargetAtTime(gain * 0.72, when + 0.08, 0.25);
    out.gain.setTargetAtTime(0, end - 0.03, 0.05);
    var vib = c.createOscillator(), vibG = c.createGain();
    vib.frequency.value = 5.2; vibG.gain.setValueAtTime(0, when); vibG.gain.linearRampToValueAtTime(f * 0.004, when + 0.5);
    vib.connect(vibG);
    [[1, 1], [2, 0.32], [3, 0.12], [4, 0.05]].forEach(function (h) {
      var o = c.createOscillator(), g = c.createGain();
      o.type = 'sine';
      o.frequency.setValueAtTime(f * h[0], when);
      if (glideTo != null) o.frequency.linearRampToValueAtTime(PP.hz(glideTo) * h[0], end - 0.02);
      vibG.connect(o.frequency);
      g.gain.value = h[1]; o.connect(g); g.connect(out);
      o.start(when); o.stop(end + 0.3);
      live.push(o);
    });
    vib.start(when); vib.stop(end + 0.3); live.push(vib);
  };
  A.click = function (when, accent) {
    var c = A.ensure(); if (!c || PP.test.mute) return;
    when = Math.max(when || c.currentTime, c.currentTime);
    var o = c.createOscillator(), g = c.createGain();
    o.type = 'triangle'; o.frequency.value = accent ? 1560 : 1040;
    g.gain.setValueAtTime(0.0001, when); g.gain.exponentialRampToValueAtTime(0.28, when + 0.004);
    g.gain.exponentialRampToValueAtTime(0.0001, when + 0.09);
    o.connect(g); g.connect(A.master); o.start(when); o.stop(when + 0.12); live.push(o);
  };
  // little fanfares: win (three stars), ok (passed), pop (a pipe powered up), nope
  A.jingle = function (kind) {
    var c = A.ensure(); if (!c || PP.test.mute) return;
    var t = c.currentTime + 0.02;
    var seqs = { win: [[72, 0.12], [76, 0.12], [79, 0.12], [84, 0.4]], ok: [[72, 0.14], [79, 0.3]],
      pop: [[84, 0.07]], nope: [[64, 0.16], [60, 0.3]], star: [[88, 0.09], [91, 0.14]] };
    (seqs[kind] || seqs.ok).forEach(function (n) { A.note(n[0], t, n[1] + 0.05, kind === 'pop' ? 0.12 : 0.22); t += n[1]; });
  };
  A.stopAll = function () {
    live.forEach(function (o) { try { o.stop(); } catch (e) {} });
    live = [];
  };
  // a sung line played back as a soft whistle: points = [[seconds, midi | 0], ...] (made from the pitches, not from a recording)
  A.line = function (points, base) {
    var c = A.ensure(); if (!c || PP.test.mute || !points.length) return;
    var o = c.createOscillator(), g = c.createGain(), on = false, last = 0;
    o.type = 'triangle'; g.gain.value = 0; o.connect(g); g.connect(A.master);
    points.forEach(function (p) {
      var t = base + p[0]; if (t <= c.currentTime + 0.01) return;
      if (p[1]) { o.frequency.setValueAtTime(PP.hz(p[1]), t); if (!on) { g.gain.setTargetAtTime(0.22, t, 0.015); on = true; } }
      else if (on) { g.gain.setTargetAtTime(0, t, 0.03); on = false; }
      last = t;
    });
    g.gain.setTargetAtTime(0, last + 0.05, 0.03); o.start(base); o.stop(last + 0.4); live.push(o);
  };
  // any sound (a friend's part) on the same clock; returns the source so it can be stopped with the rest
  A.sample = function (buffer, when, gain, offset) {
    var c = A.ensure(); if (!c || PP.test.mute) return null;
    var s = c.createBufferSource(), g = c.createGain(), at = when + (offset || 0), skip = 0;
    if (at < c.currentTime) { skip = c.currentTime - at; at = c.currentTime; }
    s.buffer = buffer; g.gain.value = gain == null ? 1 : gain; s.connect(g); g.connect(A.master);
    if (skip < buffer.duration) s.start(at, skip);
    live.push(s); return s;
  };
  A.keep = function (s) { live.push(s); };
  A.play = function (midi, dur) { A.note(midi, A.now() + 0.02, dur || 1.2); };

  // ------------------------------------------------------------------ the microphone + pitch tracker
  var M = PP.mic = { stream: null, src: null, analyser: null, buf: null, on: false, error: '', quiet: false, floor: 0.004, hum: 0, humLevel: 0, cal: null, last: { midi: 0, level: 0, clarity: 0 }, hist: [] };
  M.supported = function () { return !!(root.navigator.mediaDevices && root.navigator.mediaDevices.getUserMedia); };
  M.start = function () {
    if (M.on) return Promise.resolve(true);
    var c = A.ensure();
    if (!c || !M.supported()) { M.error = 'This browser cannot use a microphone.'; return Promise.resolve(M.error); }
    return root.navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: false, autoGainControl: false, channelCount: 1 } })
      .then(function (stream) {
        M.stream = stream;
        var src = M.src = c.createMediaStreamSource(stream);
        M.analyser = c.createAnalyser(); M.analyser.fftSize = 2048; M.analyser.smoothingTimeConstant = 0;
        src.connect(M.analyser);
        M.buf = new Float32Array(M.analyser.fftSize);
        M.on = true; M.error = '';
        return true;
      })
      .catch(function (e) {
        M.error = (e && e.name === 'NotAllowedError') ? 'The microphone is blocked. Allow it in the address bar, then try again.'
          : (e && e.name === 'NotFoundError') ? 'No microphone found. Plug one in or use a phone.' : 'The microphone did not start (' + ((e && e.name) || e) + ').';
        return M.error;
      });
  };
  M.stop = function () {
    if (M.stream) M.stream.getTracks().forEach(function (t) { t.stop(); });
    if (PP.rec) PP.rec.drop();
    if (M.src) { try { M.src.disconnect(); } catch (e) {} }
    M.stream = null; M.src = null; M.analyser = null; M.on = false; M.cal = null; M.hist = [];
  };

  // YIN on a 3x-downsampled copy of the last ~43 ms
  var ds = new Float32Array(1024), dd = new Float32Array(400);
  function yin(x, n, sr, need) {
    var W = Math.round(sr * 0.024), tmin = Math.floor(sr / 1100), tmax = Math.min(Math.ceil(sr / 70), n - W - 2), tau, j, run = 0;
    if (tmax <= tmin + 2) return { f: 0, c: 0 };
    dd[0] = 1;
    for (tau = 1; tau <= tmax; tau++) {
      var sum = 0;
      for (j = 0; j < W; j++) { var df = x[j] - x[j + tau]; sum += df * df; }
      run += sum; dd[tau] = run > 0 ? sum * tau / run : 1;
    }
    var best = -1;
    for (tau = tmin; tau <= tmax; tau++) {
      if (dd[tau] < 0.14) { while (tau + 1 <= tmax && dd[tau + 1] < dd[tau]) tau++; best = tau; break; }
    }
    if (best < 0) { var mv = 9; for (tau = tmin; tau <= tmax; tau++) if (dd[tau] < mv) { mv = dd[tau]; best = tau; } }
    var a = dd[best - 1] || dd[best], b = dd[best], cc = dd[best + 1] || dd[best];
    var den = a - 2 * b + cc, shift = den !== 0 ? 0.5 * (a - cc) / den : 0;
    var clarity = Math.max(0, 1 - b);
    return { f: clarity > (need || 0.62) ? sr / (best + Math.max(-1, Math.min(1, shift))) : 0, c: clarity };
  }
  PP.detect = function (buf, sampleRate, o) {
    o = o || {};
    var D = Math.max(1, Math.round(sampleRate / 16000)), n = Math.min(ds.length, Math.floor(buf.length / D)), e = 0, mean = 0, i, k;
    for (i = 0; i < n; i++) { var s = 0; for (k = 0; k < D; k++) s += buf[i * D + k]; ds[i] = s / D; mean += ds[i]; }
    mean /= n;   // some microphones add a constant offset that would open the gate
    for (i = 0; i < n; i++) { ds[i] -= mean; e += ds[i] * ds[i]; }
    var rms = Math.sqrt(e / n), out = { midi: 0, level: Math.min(1, rms * 6), clarity: 0, rms: rms };
    if (rms > (o.gate == null ? 0.008 : o.gate)) {
      var r = yin(ds, n, sampleRate / D, o.clarity);
      out.clarity = r.c;
      if (r.f > 0) out.midi = PP.midiOf(r.f);
    }
    return out;
  };
  // quiet mode: the gate sits a little above the room's own noise, never below what a phone microphone adds itself
  M.gate = function () { return M.quiet ? Math.min(0.008, Math.max(0.0012, M.floor * 2.2)) : 0.008; };
  M.calibrate = function (seconds) { M.cal = { until: root.performance.now() + (seconds || 1.2) * 1000, rms: [], midi: [] }; };
  M.settle = function () {   // the end of a calibration: the room's level, and its hum if it has one (a fan, a fridge)
    var c = M.cal; M.cal = null;
    if (!c || c.rms.length < 8) return;
    var r = c.rms.slice().sort(function (a, b) { return a - b; });
    M.floor = r[Math.floor(r.length * 0.7)]; M.hum = 0; M.humLevel = 0;
    var m = c.midi.filter(function (v) { return v > 0; }).sort(function (a, b) { return a - b; });
    if (m.length > c.rms.length * 0.6 && m[Math.floor(m.length * 0.85)] - m[Math.floor(m.length * 0.15)] < 0.6) { M.hum = m[m.length >> 1]; M.humLevel = M.floor; }
  };
  M.feed = function (buf, sampleRate) {   // one reading with the state around it (tests feed their own samples)
    if (M.cal) {
      var c = PP.detect(buf, sampleRate, { gate: 0.0006, clarity: 0.8 });
      M.cal.rms.push(c.rms); M.cal.midi.push(c.midi);
      if (root.performance.now() > M.cal.until) M.settle();
      M.last = { midi: 0, level: c.level, clarity: 0 };
      return M.last;
    }
    var out = PP.detect(buf, sampleRate, { gate: M.gate(), clarity: M.quiet ? 0.8 : 0.62 });
    if (M.quiet && out.midi && M.hum && Math.abs(out.midi - M.hum) < 0.5 && out.rms < M.humLevel * 1.8) out.midi = 0;
    // median of 3 against single-frame octave slips
    M.hist.push(out.midi); if (M.hist.length > 3) M.hist.shift();
    var voiced = M.hist.filter(function (m) { return m > 0; }), srt = voiced.slice().sort(function (p, q) { return p - q; });
    if (out.midi > 0 && voiced.length === 3) out.midi = srt[1];
    // near the noise, noise can look like a note for one frame: quiet mode wants three that agree
    if (M.quiet && out.midi > 0 && (voiced.length < 3 || srt[2] - srt[0] > 1.5)) out.midi = 0;
    M.last = out;
    return out;
  };
  M.read = function (t) {
    if (PP.test.voice) {  // tests + the landing demo: a function of time gives the "sung" note
      var v = PP.test.voice(t || 0) || 0;
      M.last = { midi: v, level: v ? 0.3 : 0, clarity: v ? 0.95 : 0 };
      return M.last;
    }
    if (!M.on || !M.analyser) { M.last = { midi: 0, level: 0, clarity: 0 }; return M.last; }
    M.analyser.getFloatTimeDomainData(M.buf);
    return M.feed(M.buf, A.ctx.sampleRate);
  };

  // ------------------------------------------------------------------ recording (only after the singer asked for it)
  // Plain samples stamped with the audio clock, so a take can be laid exactly over the organ. No file, no upload here.
  var X = PP.rec = { on: false, node: null, parts: [], t0: 0, sr: 0, ready: null, max: 90 };
  var WORK = 'class R extends AudioWorkletProcessor{constructor(){super();this.b=new Float32Array(2048);this.n=0;this.t=0}' +
    'process(i){const c=i[0]&&i[0][0];if(c){if(!this.n)this.t=currentTime;this.b.set(c,this.n);this.n+=c.length;' +
    'if(this.n>=2048){this.port.postMessage({t:this.t,d:this.b.slice(0)});this.n=0}}return true}}registerProcessor("pp-rec",R)';
  function got(t, d) {
    if (!X.on) return;
    if (!X.parts.length) X.t0 = t;
    if (X.parts.length * 2048 / X.sr < X.max + 10) X.parts.push(d);
  }
  X.start = function () {
    X.drop();
    var c = A.ensure();
    if (!M.on || !M.src || !c) return Promise.resolve(false);
    X.sr = c.sampleRate; X.parts = []; X.t0 = 0;
    var mute = c.createGain(); mute.gain.value = 0; mute.connect(c.destination);
    function old() {
      var sp = c.createScriptProcessor(2048, 1, 1);
      sp.onaudioprocess = function (e) { got(c.currentTime - 2048 / X.sr, new Float32Array(e.inputBuffer.getChannelData(0))); };
      return sp;
    }
    function use(n) { X.node = n; M.src.connect(n); n.connect(mute); X.on = true; return true; }
    if (!c.audioWorklet || !root.AudioWorkletNode) return Promise.resolve(use(old()));
    X.ready = X.ready || c.audioWorklet.addModule(root.URL.createObjectURL(new root.Blob([WORK], { type: 'text/javascript' })));
    return X.ready.then(function () {
      var n = new root.AudioWorkletNode(c, 'pp-rec', { numberOfInputs: 1, numberOfOutputs: 1 });
      n.port.onmessage = function (e) { got(e.data.t, e.data.d); };
      return M.on ? use(n) : false;
    }, function () { X.ready = null; return M.on ? use(old()) : false; });
  };
  X.drop = function () {
    if (X.node) { try { M.src && M.src.disconnect(X.node); X.node.disconnect(); } catch (e) {} }
    X.on = false; X.node = null;
  };
  X.stop = function () {
    var on = X.on; X.drop();
    if (!on || !X.parts.length) return null;
    var out = new Float32Array(X.parts.length * 2048);
    X.parts.forEach(function (p, i) { out.set(p, i * 2048); });
    X.parts = [];
    return { data: out, sr: X.sr, t0: X.t0 };
  };

  // a fake singer for the landing demo and tests: follows a target function with a human-ish lag and wobble
  PP.fakeSinger = function (target, opts) {
    opts = opts || {};
    var lag = opts.lag == null ? 0.09 : opts.lag, wob = opts.wobble == null ? 0.18 : opts.wobble, off = opts.offset || 0, cur = 0, lastT = 0;
    return function (t) {
      var tgt = target(t - lag);
      if (!tgt) { cur = 0; lastT = t; return 0; }
      var dt = Math.max(0.001, Math.min(0.1, t - lastT)); lastT = t;
      cur = cur ? cur + (tgt + off - cur) * Math.min(1, dt * 14) : tgt + off - 0.6;
      return cur + Math.sin(t * 33) * wob * 0.5 + Math.sin(t * 5.5) * wob;
    };
  };
})(window);
