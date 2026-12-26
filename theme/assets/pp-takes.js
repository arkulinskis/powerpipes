/* pp-takes.js: recordings, made only when the singer asked for one.
   PP.takes   "Then and now": kept in THIS browser (IndexedDB "powerpipes-takes"), never sent anywhere.
              list() / add(meta, take) / get(id) / remove(id) / clear(), all Promises. A cleared browser loses them.
   PP.wav     samples <-> a small WAV file (16-bit mono; every browser plays it), so timing survives to the sample.
   PP.duet    two parts on one clock: load a part, guess the microphone delay from the singing, play both with a nudge,
              write the mix to one WAV file. */
(function (root) {
  'use strict';
  var PP = root.PP = root.PP || {};

  // ------------------------------------------------------------------ WAV
  var W = PP.wav = {};
  // take = {data, sr, skip}: skip seconds are cut from the front; down = keep every n-th sample (averaged); max seconds
  W.cut = function (take, down, max) {
    down = down || Math.max(1, Math.round(take.sr / 16000));
    var from = Math.round((take.skip || 0) * take.sr), n = Math.max(0, Math.floor((take.data.length - Math.max(0, from)) / down));
    n = Math.min(n, Math.floor((max || 75) * take.sr / down));
    var pad = from < 0 ? Math.round(-from / down) : 0, out = new Float32Array(n + pad), top = 0, i, k;
    for (i = 0; i < n; i++) { var s = 0, at = Math.max(0, from) + i * down; for (k = 0; k < down; k++) s += take.data[at + k]; out[i + pad] = s / down; top = Math.max(top, Math.abs(out[i + pad])); }
    var g = top > 0.001 ? Math.min(12, 0.85 / top) : 1;   // a quiet hum is brought up to a normal level
    for (i = 0; i < out.length; i++) out[i] *= g;
    return { data: out, sr: take.sr / down };
  };
  W.bytes = function (data, sr) {
    var b = new ArrayBuffer(44 + data.length * 2), v = new DataView(b), i;
    function s(o, t) { for (var k = 0; k < t.length; k++) v.setUint8(o + k, t.charCodeAt(k)); }
    s(0, 'RIFF'); v.setUint32(4, 36 + data.length * 2, true); s(8, 'WAVEfmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
    v.setUint32(24, Math.round(sr), true); v.setUint32(28, Math.round(sr) * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); s(36, 'data'); v.setUint32(40, data.length * 2, true);
    for (i = 0; i < data.length; i++) { var x = Math.max(-1, Math.min(1, data[i])); v.setInt16(44 + i * 2, x < 0 ? x * 32768 : x * 32767, true); }
    return b;
  };
  W.blob = function (cut) { return new root.Blob([W.bytes(cut.data, cut.sr)], { type: 'audio/wav' }); };
  // several takes behind each other, 0.35 s of silence between them, max seconds in all
  W.join = function (takes, max) {
    var cuts = [], n = 0, sr = 16000, at = 0;
    takes.forEach(function (t) { var c = W.cut(t, 0, max); sr = c.sr; if ((n + c.data.length) / sr <= max || !cuts.length) { cuts.push(c.data); n += c.data.length + Math.round(sr * 0.35); } });
    var out = new Float32Array(Math.min(n, Math.round(max * sr))); cuts.forEach(function (d) { out.set(d.subarray(0, out.length - at), at); at += d.length + Math.round(sr * 0.35); });
    return { data: out, sr: sr };
  };
  W.save = function (blob, name) {
    var u = root.URL.createObjectURL(blob), a = document.createElement('a');
    a.href = u; a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { root.URL.revokeObjectURL(u); }, 4000);
  };
  W.player = function (blob) { return new root.Audio(root.URL.createObjectURL(blob)); };
  W.load = function (url) { return root.fetch(url).then(function (r) { return r.blob(); }); };
  W.buffer = function (blob) {
    var c = PP.audio.ensure();
    return blob.arrayBuffer().then(function (b) { return new Promise(function (ok, no) { c.decodeAudioData(b, ok, no); }); });
  };

  // ------------------------------------------------------------------ this browser's takes
  var T = PP.takes = {}, db = null;
  function open() {
    if (db) return Promise.resolve(db);
    return new Promise(function (ok, no) {
      if (!root.indexedDB) return no(new Error('This browser has nowhere to keep recordings.'));
      var r = root.indexedDB.open('powerpipes-takes', 1);
      r.onupgradeneeded = function () { r.result.createObjectStore('takes', { keyPath: 'id' }); };
      r.onsuccess = function () { db = r.result; db.onclose = function () { db = null; }; ok(db); };
      r.onerror = function () { no(r.error || new Error('This browser blocks its storage.')); };
    });
  }
  function run(mode, fn) {
    return open().then(function (d) {
      return new Promise(function (ok, no) {
        var x = d.transaction('takes', mode), q = fn(x.objectStore('takes'));
        x.oncomplete = function () { ok(q && q.result); };
        x.onabort = x.onerror = function () { no(x.error || new Error('The browser did not keep it.')); };
      });
    });
  }
  // meta = {song, title, day, score}; take from the stage. The first take of a song is never replaced by a later one.
  T.add = function (meta, take) {
    var cut = W.cut(take, Math.max(1, Math.round(take.sr / 24000)), 90), row = JSON.parse(typeof meta === 'string' ? meta : JSON.stringify(meta));
    row.id = Date.now() + '-' + Math.random().toString(36).slice(2, 7); row.at = Date.now(); row.seconds = Math.round(cut.data.length / cut.sr); row.blob = W.blob(cut); row.size = row.blob.size;
    return run('readwrite', function (s) { s.put(row); }).then(function () { return row.id; });
  };
  T.list = function () {
    return run('readonly', function (s) { return s.getAll(); }).then(function (rows) {
      return JSON.stringify((rows || []).sort(function (a, b) { return a.at - b.at; }).map(function (r) { return { id: r.id, song: r.song, title: r.title, day: r.day, score: r.score, seconds: r.seconds, size: r.size }; }));
    });
  };
  T.get = function (id) { return run('readonly', function (s) { return s.get(id); }); };
  T.remove = function (id) { return run('readwrite', function (s) { s.delete(id); }).then(function () { return true; }); };
  T.clear = function () { return run('readwrite', function (s) { s.clear(); }).then(function () { return true; }); };
  var player = null;
  T.stop = function () { if (player) { player.pause(); root.URL.revokeObjectURL(player.src); player = null; } };
  // plays the takes in a row (then, now); onAt(index) as each one starts, onAt(-1) at the end
  T.play = function (ids, onAt) {
    T.stop(); ids = JSON.parse(ids); var i = -1;
    return new Promise(function (ok) {
      (function next() {
        i++;
        if (i >= ids.length) { T.stop(); if (onAt) onAt(-1); return ok(true); }
        T.get(ids[i]).then(function (r) {
          if (!r) return next();
          T.stop(); player = new root.Audio(root.URL.createObjectURL(r.blob));
          player.onended = next; player.onpause = function () { if (player && !player.ended && this === player) ok(false); };
          if (onAt) onAt(i);
          player.play().catch(function () { if (onAt) onAt(-1); ok(false); });
        });
      })();
    });
  };
  T.save = function (id) { return T.get(id).then(function (r) { if (r) W.save(r.blob, 'powerpipes ' + r.title + ' ' + r.day + '.wav'); return !!r; }); };
  // the browser may clear storage when the disk is full; asking for "persistent" makes that less likely (no prompt in most)
  T.persist = function () { try { return root.navigator.storage.persist().catch(function () { return false; }); } catch (e) { return Promise.resolve(false); } };

  // ------------------------------------------------------------------ duets
  var D = PP.duet = {};
  // how late the voice sits in the recording: the shift that puts most of the sung line on its notes (0 to 0.35 s),
  // and what the browser says about its own delay when the singing gives no answer
  D.guess = function (line) {
    if (typeof line === 'string') line = JSON.parse(line);
    var best = -1, at = 0, c = PP.audio.ctx || {}, own = Math.min(0.3, (c.outputLatency || 0.03) + (c.baseLatency || 0.01) + 0.03);
    for (var L = 0; L <= 0.35001; L += 0.01) {
      var hit = 0;
      line.notes.forEach(function (n) { line.sung.forEach(function (p) { var t = p[0] - L; if (p[1] && t >= n.t0 && t < n.t1 && Math.abs(PP.diff(p[1], n.m, true)) < 0.8) hit++; }); });
      if (hit > best + 1) { best = hit; at = L; }
    }
    var total = line.sung.filter(function (p) { return p[1]; }).length;
    return Math.round((total > 40 && best > total * 0.4 ? at : own) * 1000);
  };
  // parts = [{buffer, late (ms the voice is behind), gain}], tune = [{m, t0, t1}] played softly under them (or null)
  D.play = function (parts, tune, seconds, onEnd) {
    var c = PP.audio.ensure(); PP.audio.stopAll(); if (!c) return null;
    var base = c.currentTime + 0.15, dead = false;
    parts.forEach(function (p) { if (p) lay(c, PP.audio.master, p, base); });
    (tune || []).forEach(function (n) { PP.audio.note(n.m, base + n.t0, n.t1 - n.t0 - 0.04, 0.1); });
    var id = setTimeout(function () { if (!dead && onEnd) onEnd(); }, (seconds + 0.3) * 1000);
    return { stop: function () { dead = true; clearTimeout(id); PP.audio.stopAll(); }, at: function () { return c.currentTime - base; } };
  };
  function lay(c, out, p, base) {
    var s = c.createBufferSource(), g = c.createGain(), late = (p.late || 0) / 1000;
    s.buffer = p.buffer; g.gain.value = p.gain == null ? 1 : p.gain; s.connect(g); g.connect(out);
    if (late >= 0) s.start(base, late); else s.start(base - late);
    if (out === PP.audio.master) PP.audio.keep(s);
  }
  D.mix = function (parts, seconds) {
    var O = root.OfflineAudioContext || root.webkitOfflineAudioContext, c = new O(2, Math.ceil(seconds * 44100), 44100);
    parts.forEach(function (p, i) {
      if (!p) return; var pan = c.createStereoPanner ? c.createStereoPanner() : c.createGain(); if (pan.pan) pan.pan.value = i ? 0.25 : -0.25;
      pan.connect(c.destination); lay(c, pan, { buffer: p.buffer, late: p.late, gain: (p.gain == null ? 1 : p.gain) * 0.7 }, 0);
    });
    return c.startRendering().then(function (b) { var l = b.getChannelData(0), r = b.numberOfChannels > 1 ? b.getChannelData(1) : l, m = new Float32Array(l.length); for (var i = 0; i < m.length; i++) m[i] = (l[i] + r[i]) / 2; return W.blob({ data: m, sr: 44100 }); });
  };
})(window);
