/* pp-import.js: a teacher's own song, read in the browser (the file itself never leaves it).
   PP.tune.open(file)        a .mid, .musicxml/.xml or .mxl File -> Promise(JSON {title, parts: [{name, count}]} or {error})
   PP.tune.part(i)           JSON {bpm, notes: [[rel | null, beats, lyric, null], ...], cut} of one part: the top note where several
                             sound together, "do" from the key signature, no repeats played out
   PP.NoteEditor(host, {notes, bpm, onChange(json)})  the note editor: tap a note, change it, add notes from the row of names
   Everything here treats a file as untrusted: a size limit before reading, a limit on what a zip may grow to, no XML
   entities, and numbers checked before use. Notes only: no melody is guessed from a sound recording. */
(function (root) {
  'use strict';
  var PP = root.PP = root.PP || {}, T = PP.tune = { parts: [], title: '' };
  var MAX_FILE = 1000000, MAX_XML = 6000000, MAX_NOTES = 240, MAX_BEATS = 380;
  function Bad(text) { var e = new Error(text); e.plain = true; return e; }
  function clean(s, n) { return String(s || '').replace(/[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n); }

  // ------------------------------------------------------------------ MIDI
  T.midi = function (bytes) {
    var p = 0, B = bytes;
    function u8() { if (p >= B.length) throw Bad('This MIDI file ends in the middle.'); return B[p++]; }
    function u16() { return u8() << 8 | u8(); }
    function u32() { return u16() * 65536 + u16(); }
    function tag() { return String.fromCharCode(u8(), u8(), u8(), u8()); }
    function vlq() { var v = 0, n = 0, b; do { b = u8(); v = v * 128 + (b & 127); if (++n > 4) throw Bad('This MIDI file is damaged.'); } while (b & 128); return v; }
    if (tag() !== 'MThd') throw Bad('This is not a MIDI file.');
    var hl = u32(), at = p; u16(); var tracks = Math.min(64, u16()), div = u16(); p = at + hl;
    if (div & 0x8000 || !div) throw Bad('This MIDI file counts in film frames, not beats. Export it again from a music program.');
    var tempo = 0, key = null, out = [], title = '', events = 0;
    for (var tr = 0; tr < tracks && p + 8 <= B.length; tr++) {
      var id = tag(), len = u32(), end = Math.min(B.length, p + len);
      if (id !== 'MTrk') { p = end; tr--; if (len === 0) break; continue; }
      var tick = 0, run = 0, name = '', on = {}, chans = {}, words = {};
      while (p < end) {
        if (++events > 400000) throw Bad('This MIDI file has too many events.');
        tick += vlq(); var st = u8();
        if (st < 0x80) { if (!run) throw Bad('This MIDI file is damaged.'); p--; st = run; } else if (st < 0xf0) run = st;
        var hi = st & 0xf0, ch = st & 15;
        if (st === 0xff) {
          var type = u8(), n = vlq(), s = p; p += n; if (p > end) throw Bad('This MIDI file is damaged.');
          var text = ''; if ((type === 3 || type === 5) && n < 200) for (var q = s; q < s + n; q++) text += String.fromCharCode(B[q]);
          if (type === 3) { name = name || clean(text, 40); if (!title && tr === 0) title = clean(text, 60); }
          else if (type === 5) words[tick] = clean(text, 16);
          else if (type === 0x51 && n === 3 && !tempo) tempo = 60000000 / (B[s] << 16 | B[s + 1] << 8 | B[s + 2] || 500000);
          else if (type === 0x59 && n === 2 && !key) key = { fifths: B[s] > 127 ? B[s] - 256 : B[s] };
          else if (type === 0x2f) break;
        } else if (st === 0xf0 || st === 0xf7) { p += vlq(); }
        else if (hi === 0xc0 || hi === 0xd0) u8();
        else {
          var a = u8(), v = u8(), k = ch + ':' + a;
          if (hi === 0x90 && v > 0) { if (on[k]) on[k].t1 = tick; var note = on[k] = { m: a, t0: tick, t1: 0, w: '' }; (chans[ch] = chans[ch] || []).push(note); }
          else if ((hi === 0x80 || hi === 0x90) && on[k]) { on[k].t1 = tick; delete on[k]; }
        }
      }
      p = end;
      Object.keys(chans).forEach(function (c) {
        if (+c === 9) return;   // drums
        var many = Object.keys(chans).length > 1, list = chans[c].filter(function (x) { return x.t1 > x.t0; });
        list.forEach(function (x) { x.w = words[x.t0] || ''; x.t0 /= div; x.t1 /= div; });
        if (list.length > 1) out.push({ name: (name || 'Track ' + (tr + 1)) + (many ? ', channel ' + (+c + 1) : ''), list: list });
      });
    }
    out.forEach(function (o) { o.bpm = tempo || 100; o.fifths = key ? key.fifths : null; });
    return { title: title, parts: out };
  };

  // ------------------------------------------------------------------ MusicXML: our own small reader (no entities, nothing is ever loaded)
  T.xml = function (text) {
    if (text.length > MAX_XML) throw Bad('This file is too large.');
    if (/<!ENTITY/i.test(text)) throw Bad('This file has XML entities, which PowerPipes does not read. Export it again from your music program.');
    text = text.replace(/<!--[\s\S]*?-->/g, '').replace(/<\?[\s\S]*?\?>/g, '').replace(/<!DOCTYPE[^>\[]*(\[[^\]]*\])?[^>]*>/i, '');
    var re = /<(\/?)([A-Za-z][\w:.-]*)((?:\s+[\w:.-]+\s*=\s*(?:"[^"]*"|'[^']*'))*)\s*(\/?)>|([^<]+)|</g, m, top = { t: '', a: {}, k: [], s: '' }, stack = [top], n = 0;
    while ((m = re.exec(text))) {
      var cur = stack[stack.length - 1];
      if (m[5] != null) { if (m[5].trim()) cur.s += plain(m[5]); continue; }
      if (!m[2]) throw Bad('This file is not valid MusicXML.');
      if (m[1]) { if (cur.t !== m[2]) throw Bad('This file is not valid MusicXML.'); stack.pop(); continue; }
      if (++n > 900000 || stack.length > 60) throw Bad('This file is too large.');
      var e = { t: m[2], a: {}, k: [], s: '' };
      m[3].replace(/([\w:.-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')/g, function (_, key, x, y) { e.a[key] = plain(x == null ? y : x); });
      cur.k.push(e); if (!m[4]) stack.push(e);
    }
    if (stack.length !== 1) throw Bad('This file is not valid MusicXML.');
    return top;
  };
  function plain(s) { return s.replace(/&(amp|lt|gt|quot|apos|#\d{1,6}|#x[\da-fA-F]{1,5});/g, function (_, c) { return { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" }[c] || String.fromCodePoint(Math.min(0x10ffff, c[1] === 'x' ? parseInt(c.slice(2), 16) : +c.slice(1))); }); }
  function kid(e, t) { for (var i = 0; e && i < e.k.length; i++) if (e.k[i].t === t) return e.k[i]; return null; }
  function val(e, t) { var c = kid(e, t); return c ? c.s.trim() : ''; }
  T.musicxml = function (text) {
    var doc = T.xml(text), score = kid(doc, 'score-partwise');
    if (!score) throw Bad(kid(doc, 'score-timewise') ? 'This file is written bar by bar ("timewise"). Export it as a normal MusicXML file.' : 'This is not a MusicXML score.');
    var names = {}, out = [], title = val(kid(score, 'work'), 'work-title') || val(score, 'movement-title');
    (kid(score, 'part-list') || { k: [] }).k.forEach(function (p) { if (p.t === 'score-part') names[p.a.id] = clean(val(p, 'part-name'), 40); });
    var STEP = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 }, bpm = 0;
    score.k.forEach(function (part, pi) {
      if (part.t !== 'part') return;
      var div = 1, at = 0, fifths = null, voices = {}, tied = {};
      part.k.forEach(function (bar) {
        if (bar.t !== 'measure') return;
        var start = at, far = at, last = at;
        bar.k.forEach(function (e) {
          var dur = Math.max(0, Math.min(64, (+val(e, 'duration') || 0) / div));
          if (e.t === 'attributes') { div = +val(e, 'divisions') || div; var f = kid(e, 'key'); if (f && fifths == null) fifths = Math.max(-7, Math.min(7, +val(f, 'fifths') || 0)); }
          else if (e.t === 'direction' || e.t === 'sound') { var s = e.t === 'sound' ? e : kid(e, 'sound'); if (s && +s.a.tempo && !bpm) bpm = +s.a.tempo; }
          else if (e.t === 'backup') at = Math.max(start, at - dur);
          else if (e.t === 'forward') at += dur;
          else if (e.t === 'note' && !kid(e, 'grace')) {
            var chord = !!kid(e, 'chord'), t0 = chord ? last : at, pitch = kid(e, 'pitch'), voice = val(e, 'voice') || '1';
            if (pitch && dur > 0) {
              var m = (+val(pitch, 'octave') + 1) * 12 + (STEP[val(pitch, 'step')] || 0) + Math.round(+val(pitch, 'alter') || 0), k = voice + ':' + m;
              var ties = e.k.filter(function (x) { return x.t === 'tie'; }).map(function (x) { return x.a.type; });
              if (ties.indexOf('stop') >= 0 && tied[k] && Math.abs(tied[k].t1 - t0) < 0.01) tied[k].t1 = t0 + dur;
              else {
                var ly = kid(e, 'lyric'), w = clean(val(ly, 'text'), 15), syl = val(ly, 'syllabic');
                tied[k] = { m: m, t0: t0, t1: t0 + dur, w: w && (syl === 'begin' || syl === 'middle') ? w + '-' : w };
                (voices[voice] = voices[voice] || []).push(tied[k]);
              }
              if (ties.indexOf('start') < 0) delete tied[k];
            }
            if (!chord) { last = at; at += dur; }
          }
          far = Math.max(far, at);
        });
        at = far;
      });
      var vs = Object.keys(voices);
      vs.forEach(function (v) { if (voices[v].length > 1) out.push({ name: (names[part.a.id] || 'Part ' + (pi + 1)) + (vs.length > 1 ? ', voice ' + clean(v, 6) : ''), list: voices[v], fifths: fifths }); });
    });
    out.forEach(function (o) { o.bpm = bpm || 90; });
    return { title: clean(title, 60), parts: out };
  };

  // ------------------------------------------------------------------ .mxl: a zip with one score in it
  T.unzip = function (bytes) {
    var v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength), end = -1, files = {};
    for (var i = bytes.length - 22; i >= 0 && i > bytes.length - 66000; i--) if (v.getUint32(i, true) === 0x06054b50) { end = i; break; }
    if (end < 0) return Promise.reject(Bad('This .mxl file is damaged.'));
    var n = Math.min(200, v.getUint16(end + 10, true)), p = v.getUint32(end + 16, true);
    try {
      for (var f = 0; f < n && v.getUint32(p, true) === 0x02014b50; f++) {
        var nl = v.getUint16(p + 28, true), name = ''; for (var c = 0; c < nl; c++) name += String.fromCharCode(bytes[p + 46 + c]);
        files[name] = { how: v.getUint16(p + 10, true), size: v.getUint32(p + 20, true), at: v.getUint32(p + 42, true) };
        p += 46 + nl + v.getUint16(p + 30, true) + v.getUint16(p + 32, true);
      }
    } catch (e) { return Promise.reject(Bad('This .mxl file is damaged.')); }
    function read(name) {
      var z = files[name]; if (!z) return Promise.reject(Bad('There is no score in this .mxl file.'));
      var from = z.at + 30 + v.getUint16(z.at + 26, true) + v.getUint16(z.at + 28, true), raw = bytes.subarray(from, from + z.size);
      if (z.how === 0) return Promise.resolve(new root.TextDecoder().decode(raw));
      if (z.how !== 8 || !root.DecompressionStream) return Promise.reject(Bad('This browser can\'t open .mxl files. Export the score as .musicxml instead.'));
      var rd = new root.Blob([raw]).stream().pipeThrough(new root.DecompressionStream('deflate-raw')).getReader(), got = [], total = 0;
      return (function more() {
        return rd.read().then(function (r) {
          if (r.done) { var all = new Uint8Array(total), o = 0; got.forEach(function (g) { all.set(g, o); o += g.length; }); return new root.TextDecoder().decode(all); }
          total += r.value.length; if (total > MAX_XML) { rd.cancel(); throw Bad('This file is too large.'); }
          got.push(r.value); return more();
        });
      })();
    }
    var first = Object.keys(files).filter(function (k) { return /\.(xml|musicxml)$/i.test(k) && !/^META-INF/i.test(k); })[0];
    if (!files['META-INF/container.xml']) return read(first);
    return read('META-INF/container.xml').then(function (t) { var m = /full-path\s*=\s*["']([^"']+)["']/.exec(t); return read(m && files[m[1]] ? m[1] : first); });
  };

  // ------------------------------------------------------------------ a part -> one singable line
  T.line = function (part) {
    var q = function (x) { return Math.round(x * 12) / 12; }, on = {}, notes = [];
    part.list.forEach(function (n) { var k = q(n.t0).toFixed(3); if (!on[k] || n.m > on[k].m) on[k] = { m: n.m, t0: q(n.t0), t1: Math.max(q(n.t1), q(n.t0) + 0.25), w: n.w || (on[k] && on[k].w) || '' }; });
    var all = Object.keys(on).map(function (k) { return on[k]; }).sort(function (a, b) { return a.t0 - b.t0; });
    var bass = [];
    all.forEach(function (n) { var last = notes[notes.length - 1]; if (last && n.t0 < last.t1) { if (n.m < last.m && last.t1 - n.t0 > 0.2 && n.t1 <= last.t1 + 0.01) { bass.push(n); return; } last.t1 = Math.max(n.t0, last.t0 + 1 / 12); } notes.push(n); });
    if (notes.length < 2) throw Bad('This part has no melody to sing.');
    // "do": from the key signature, else the major key most notes belong to; then the octave that sits around the tune
    var pc = part.fifths == null ? guess(notes) : (((part.fifths * 7) % 12) + 12) % 12;
    var ms = notes.map(function (n) { return n.m; }), mid = (Math.min.apply(null, ms) + Math.max.apply(null, ms)) / 2 - 4, d = 60 + pc;
    while (d - mid > 6) d -= 12; while (mid - d > 6) d += 12;
    var out = [], t = notes[0].t0, beats = 0, cut = false;
    for (var i = 0; i < notes.length; i++) {
      var n = notes[i], gap = n.t0 - t;
      if (gap > 0.01) { if (gap < 0.2 && out.length) out[out.length - 1][1] = r3(out[out.length - 1][1] + gap); else while (gap > 0.01) { var g = Math.min(8, gap); out.push([null, r3(g), '', null]); gap -= g; } }
      var len = Math.min(16, n.t1 - n.t0); beats = n.t1 - notes[0].t0;
      if (out.length >= MAX_NOTES || beats > MAX_BEATS) { cut = true; break; }
      out.push([n.m - d, r3(len), clean(n.w, 16), null]); t = n.t1;
    }
    out = out.slice(0, MAX_NOTES); while (out.length && out[out.length - 1][0] == null) out.pop();
    return { bpm: Math.round(Math.max(40, Math.min(200, part.bpm || 90))), notes: out, cut: cut };
  };
  function r3(v) { return Math.round(v * 1000) / 1000; }
  function guess(notes) {
    var best = -1, key = 0;
    for (var k = 0; k < 12; k++) { var s = 0; notes.forEach(function (n, i) { var r = ((n.m - k) % 12 + 12) % 12; if ([0, 2, 4, 5, 7, 9, 11].indexOf(r) >= 0) s += n.t1 - n.t0; if (i === notes.length - 1 && r === 0) s += 2; }); if (s > best) { best = s; key = k; } }
    return key;
  }

  T.bytes = function (bytes, name) {
    var z = bytes[0] === 0x50 && bytes[1] === 0x4b, mid = String.fromCharCode(bytes[0], bytes[1], bytes[2], bytes[3]) === 'MThd';
    var go = mid ? Promise.resolve(T.midi(bytes)) : z ? T.unzip(bytes).then(T.musicxml) : Promise.resolve(T.musicxml(decode(bytes)));
    return go.then(function (r) {
      if (!r.parts.length) throw Bad('No singable part was found in this file.');
      T.parts = r.parts.slice(0, 40); T.title = r.title || clean(String(name || '').replace(/\.[a-z]+$/i, '').replace(/[_-]+/g, ' '), 60);
      return JSON.stringify({ title: T.title, parts: T.parts.map(function (p, i) { return { name: p.name || 'Part ' + (i + 1), count: p.list.length }; }) });
    });
  };
  function decode(b) { var utf16 = b[0] === 0xff && b[1] === 0xfe ? 'utf-16le' : b[0] === 0xfe && b[1] === 0xff ? 'utf-16be' : 'utf-8'; return new root.TextDecoder(utf16).decode(b); }
  T.open = function (file) {
    if (!file || file.size > MAX_FILE) return Promise.resolve(JSON.stringify({ error: 'This file is larger than 1 MB. A single song is usually far smaller: export just that song.' }));
    return new root.Response(file).arrayBuffer().then(function (b) { return T.bytes(new Uint8Array(b), file.name); })
      .catch(function (e) { if (!e.plain && root.console) root.console.warn(e); return JSON.stringify({ error: e.plain ? e.message : 'This file can\'t be read. PowerPipes opens MIDI and MusicXML files.' }); });
  };
  T.openInput = function (input) { return input.files && input.files.length ? T.open(input.files[0]) : Promise.resolve(''); };
  T.part = function (i) { try { return JSON.stringify(T.line(T.parts[i])); } catch (e) { return JSON.stringify({ error: e.plain ? e.message : 'This part can\'t be read.' }); } };

  // ------------------------------------------------------------------ the note editor
  var NS = 'http://www.w3.org/2000/svg', NAMES = [[0, 'do'], [2, 're'], [4, 'mi'], [5, 'fa'], [7, 'so'], [9, 'la'], [11, 'ti'], [12, "do'"]], LEN = [0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4, 6, 8];
  function svg(tag, a) { var e = document.createElementNS(NS, tag); for (var k in a) e.setAttribute(k, a[k]); return e; }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function nameOf(rel) { return PP.solfa(rel) + (rel >= 12 ? "'" : rel < 0 ? ',' : ''); }
  function lengthText(b) { return b === 1 ? '1 beat' : b + ' beats'; }
  PP.NoteEditor = function (host, o) {
    var N = (o.notes || []).map(function (n) { return n.slice(); }), sel = N.length - 1, past = [], raf = 0, box = el('div', 'pp-ne');
    var scroll = el('div', 'pp-ne-roll'), info = el('p', 'pp-ne-info'), tools = el('div', 'pp-ne-tools'), pads = el('div', 'pp-ne-pads'), word = el('input', 'pp-ne-word');
    info.setAttribute('role', 'status'); scroll.setAttribute('role', 'group'); scroll.setAttribute('aria-label', 'The notes of the song'); pads.setAttribute('role', 'group'); pads.setAttribute('aria-label', 'Add a note');
    var bpm = o.bpm || 90, head = null, X = 34;
    function save() { past.push(JSON.stringify(N)); if (past.length > 60) past.shift(); }
    function changed(quiet) { draw(); if (!quiet && o.onChange) o.onChange(JSON.stringify(N)); }
    function sound(rel) { if (rel != null && !PP.test.mute) PP.audio.play((o['do'] || 60) + rel, 0.45); }
    function pick(i, focus) { sel = i; draw(); if (N[i]) sound(N[i][0]); if (focus) { var g = scroll.querySelector('[data-i="' + i + '"]'); if (g) g.focus(); } }
    function edit(fn) { if (!N[sel]) return; save(); fn(N[sel]); changed(); }
    function shift(d) { edit(function (n) { if (n[0] != null) { n[0] = Math.max(-24, Math.min(24, n[0] + d)); sound(n[0]); } }); }
    function longer(d) { edit(function (n) { var k = 0; LEN.forEach(function (v, i) { if (Math.abs(v - n[1]) < Math.abs(LEN[k] - n[1])) k = i; }); n[1] = LEN[Math.max(0, Math.min(LEN.length - 1, k + d))]; }); }
    function drop() { if (!N[sel]) return; save(); N.splice(sel, 1); sel = Math.min(sel, N.length - 1); changed(); }
    function add(rel) { if (N.length >= MAX_NOTES) { info.textContent = 'A song holds 240 notes at most.'; return; } save(); var len = N[sel] ? N[sel][1] : 1; N.splice(sel + 1, 0, [rel, len, '', null]); sel++; sound(rel); changed(); scroll.scrollLeft = 1e6 * (sel === N.length - 1 ? 1 : 0) || scroll.scrollLeft; }
    function undo() { if (!past.length) return; N = JSON.parse(past.pop()); sel = Math.min(sel, N.length - 1); changed(); }
    function draw() {
      var rels = N.filter(function (n) { return n[0] != null; }).map(function (n) { return n[0]; }), lo = Math.min.apply(null, rels.concat([0])) - 2, hi = Math.max.apply(null, rels.concat([12])) + 2, H = 210, row = (H - 26) / (hi - lo + 1);
      var total = N.reduce(function (a, n) { return a + n[1]; }, 0), W = Math.max(scroll.clientWidth || 300, total * X + 60), y = function (r) { return 6 + (hi - r) * row; }, t = 0;
      var s = svg('svg', { width: W, height: H, viewBox: '0 0 ' + W + ' ' + H, 'class': 'pp-ne-svg' }), had = scroll.scrollLeft;
      for (var r = lo; r <= hi; r++) if ([0, 2, 4, 5, 7, 9, 11].indexOf(((r % 12) + 12) % 12) >= 0) s.appendChild(svg('rect', { x: 0, y: y(r), width: W, height: row, 'class': ((r % 12) + 12) % 12 === 0 ? 'do' : 'lane' }));
      for (var b = 0; b <= total + 1; b++) s.appendChild(svg('line', { x1: 6 + b * X, x2: 6 + b * X, y1: 0, y2: H - 20, 'class': b % 4 ? 'beat' : 'bar' }));
      N.forEach(function (n, i) {
        var g = svg('g', { 'class': 'note' + (i === sel ? ' on' : '') + (n[0] == null ? ' rest' : ''), tabindex: i === sel || (sel < 0 && !i) ? 0 : -1, role: 'button', 'data-i': i, 'aria-pressed': i === sel ? 'true' : 'false', 'aria-label': (n[0] == null ? 'Rest' : nameOf(n[0])) + ', ' + lengthText(n[1]) + (n[2] ? ', "' + n[2] + '"' : '') });
        var yy = n[0] == null ? y(Math.round((lo + hi) / 2)) : y(n[0]);
        g.appendChild(svg('rect', { x: 6 + t * X + 1, y: yy, width: Math.max(5, n[1] * X - 2), height: Math.max(8, row), rx: 5 }));
        if (n[2] && n[1] * X > 12) { var w = svg('text', { x: 8 + t * X, y: H - 6 }); w.textContent = n[2]; g.appendChild(w); }
        g.addEventListener('click', function () { pick(i, true); }); s.appendChild(g); t += n[1];
      });
      head = svg('line', { x1: -5, x2: -5, y1: 0, y2: H, 'class': 'head' }); s.appendChild(head);
      var keep = scroll.contains(document.activeElement) && document.activeElement !== scroll;
      scroll.textContent = ''; scroll.appendChild(s); scroll.scrollLeft = had;
      if (keep) { var f = scroll.querySelector('[data-i="' + sel + '"]'); if (f) f.focus({ preventScroll: true }); }
      var n = N[sel]; word.value = n ? n[2] || '' : ''; word.disabled = !n || n[0] == null;
      info.textContent = n ? (n[0] == null ? 'Rest' : nameOf(n[0])) + ', ' + lengthText(n[1]) + '. Note ' + (sel + 1) + ' of ' + N.length + '.' : 'Tap a name below to write the first note.';
      Array.prototype.forEach.call(tools.querySelectorAll('[data-need]'), function (x) { x.disabled = !n; });
    }
    function btn(text, fn, need, label) { var b = el('button', 'pp-ne-btn', text); b.type = 'button'; if (need) b.setAttribute('data-need', '1'); if (label) b.setAttribute('aria-label', label); b.addEventListener('click', fn); return b; }
    function play() {
      stop(); var c = PP.audio.ensure(); if (!c || !N.length) return; var base = c.currentTime + 0.1, spb = 60 / bpm, t = 0, total = 0;
      N.forEach(function (n) { if (n[0] != null) PP.audio.note((o['do'] || 60) + n[0], base + t * spb, n[1] * spb - 0.03, 0.28); t += n[1]; }); total = t;
      (function tick() { var b = (c.currentTime - base) / spb; if (b > total || !head) return stop(); var x = 6 + Math.max(0, b) * X; head.setAttribute('x1', x); head.setAttribute('x2', x); if (x > scroll.scrollLeft + scroll.clientWidth * 0.7) scroll.scrollLeft = x - scroll.clientWidth * 0.3; raf = root.requestAnimationFrame(tick); })();
    }
    function stop() { root.cancelAnimationFrame(raf); PP.audio.stopAll(); if (head) { head.setAttribute('x1', -5); head.setAttribute('x2', -5); } }
    NAMES.forEach(function (n) { pads.appendChild(btn(n[1], function () { add(n[0]); }, false, 'Add ' + (n[0] === 12 ? 'high do' : n[1]))); });
    pads.appendChild(btn('rest', function () { add(null); }, false, 'Add a rest'));
    [['Higher', function () { shift(1); }], ['Lower', function () { shift(-1); }], ['Octave up', function () { shift(12); }], ['Octave down', function () { shift(-12); }], ['Longer', function () { longer(1); }], ['Shorter', function () { longer(-1); }], ['Delete', drop]].forEach(function (x) { tools.appendChild(btn(x[0], x[1], true)); });
    tools.appendChild(btn('Undo', undo)); tools.appendChild(btn('Play', play)); tools.appendChild(btn('Stop', stop));
    word.maxLength = 16; word.setAttribute('aria-label', 'The word or syllable on this note'); word.placeholder = 'word';
    word.addEventListener('input', function () { if (N[sel]) { N[sel][2] = clean(word.value, 16); if (o.onChange) o.onChange(JSON.stringify(N)); } });
    word.addEventListener('change', function () { draw(); });
    word.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); if (sel < N.length - 1) { pick(sel + 1); word.focus(); word.select(); } } });
    scroll.addEventListener('keydown', function (e) {
      var k = e.key, go = { ArrowLeft: function () { pick(Math.max(0, sel - 1), true); }, ArrowRight: function () { pick(Math.min(N.length - 1, sel + 1), true); }, ArrowUp: function () { shift(1); }, ArrowDown: function () { shift(-1); }, Delete: drop, Backspace: drop }[k];
      if (go && N.length) { e.preventDefault(); go(); }
    });
    var line = el('div', 'pp-ne-line'); line.appendChild(info); line.appendChild(word);
    [scroll, line, tools, el('p', 'pp-ne-hint', 'Add after the chosen note:'), pads].forEach(function (x) { box.appendChild(x); });
    host.textContent = ''; host.appendChild(box); draw();
    return { set: function (json) { save(); N = JSON.parse(json); sel = N.length ? 0 : -1; draw(); }, setBpm: function (b) { bpm = b || 90; }, notes: function () { return JSON.stringify(N); }, play: play, stop: stop, destroy: function () { stop(); host.textContent = ''; head = null; } };
  };
})(window);
