/* The pitch tracker, the note reader and the song reader, fed with GENERATED sound and files (no real voice).
   node tools/testing/test_engine.mjs   -> ends with ENGINE ALL OK
   Low, high and child ranges; vibrato, slides, noise; a quiet hum over a noisy room; a fan that hums; the organ leaking. */
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const A = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../theme/assets');
let clock = 0;
const win = { performance: { now: () => clock }, navigator: {}, localStorage: { getItem: () => null, setItem() {} }, console, Math, Date, setTimeout, clearTimeout };
win.window = win; win.self = win;
const ctx = vm.createContext(win);
for (const f of ['pp-audio.js', 'pp-line.js', 'pp-import.js']) if (fs.existsSync(path.join(A, f))) vm.runInContext(fs.readFileSync(path.join(A, f), 'utf8'), ctx, { filename: f });
const PP = win.PP, SR = 48000;
PP.diff = PP.diff || ((s, t, fold) => { let d = s - t; if (fold) d = ((d % 12) + 18) % 12 - 6; return d; });
let bad = 0;
const ok = (c, m) => { if (!c) { bad++; console.log('FAIL ' + m); } };
let seed = 5; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647 * 2 - 1; };
// a voice-like tone: 6 harmonics, vibrato, optional breath noise. midi = function of time
function sing(midi, secs, { amp = 0.15, noise = 0, vib = 0.25, harm = [1, .6, .5, .3, .2, .1] } = {}) {
  const n = Math.round(secs * SR), out = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) {
    const t = i / SR, m = midi(t); let s = 0;
    if (m) { ph += PP.hz(m + Math.sin(t * 2 * Math.PI * 5.5) * vib) / SR; harm.forEach((h, k) => { s += h * Math.sin(2 * Math.PI * ph * (k + 1) + k); }); }
    out[i] = s * amp / 1.5 + rnd() * noise;
  }
  return out;
}
function read(sound, fresh = true) {
  if (fresh) PP.mic.hist = [];
  const r = []; for (let i = 0; i + 2048 <= sound.length; i += 800) { clock += 1000 / 60; r.push(PP.mic.feed(sound.subarray(i, i + 2048), SR).midi); }
  return r;
}
const share = (r, f) => r.filter(f).length / r.length;

for (const [name, m] of [['bass E2', 40], ['low man A2', 45], ['man C3', 48], ['woman A3', 57], ['A4', 69], ['child C5', 72], ['child A5', 81]]) {
  const r = read(sing(() => m, 1.2, { noise: 0.004 }));
  ok(share(r, (v) => Math.abs(v - m) < 0.5) > 0.95, name + ' heard as itself: ' + share(r, (v) => Math.abs(v - m) < 0.5).toFixed(2));
}
{ // missing low harmonics: a phone microphone hardly hears a low fundamental
  const r = read(sing(() => 43, 1.2, { harm: [0.08, .5, .6, .4, .3, .2], noise: 0.003 }));
  ok(share(r, (v) => Math.abs(v - 43) < 0.5) > 0.9, 'low note with a weak fundamental, no octave slip: ' + share(r, (v) => Math.abs(v - 43) < 0.5).toFixed(2));
}
{ // a slide
  const f = (t) => 57 + 7 * Math.min(1, t / 1.5), r = read(sing(f, 1.5, { noise: 0.003 })); let e = 0;
  r.forEach((v, i) => { if (Math.abs(v - f((i * 800 + 1024) / SR)) < 0.6) e++; });
  ok(e / r.length > 0.9, 'slide followed: ' + (e / r.length).toFixed(2));
}
// ---- quiet house mode
const room = (a, secs) => sing(() => 0, secs, { noise: a });
{
  PP.mic.quiet = false; let r = read(sing(() => 57, 1.2, { amp: 0.004, noise: 0.0008, harm: [1, .25, .1] }));
  ok(share(r, (v) => v > 0) < 0.1, 'normal mode ignores a very soft hum');
  PP.mic.quiet = true; PP.mic.calibrate(1); read(room(0.0008, 1.4)); ok(!PP.mic.cal, 'calibration ends');
  for (const m of [45, 57, 69, 76]) {
    r = read(sing(() => m, 1.2, { amp: 0.006, noise: 0.0008, harm: [1, .25, .1] }));
    ok(share(r, (v) => Math.abs(v - m) < 0.5) > 0.9, 'quiet hum at ' + m + ' counts: ' + share(r, (v) => Math.abs(v - m) < 0.5).toFixed(2));
  }
  for (const a of [0.0004, 0.0008, 0.003, 0.01]) { PP.mic.calibrate(1); read(room(a, 1.4)); r = read(room(a, 3)); ok(share(r, (v) => v > 0) < 0.01, 'room noise ' + a + ' is not singing: ' + share(r, (v) => v > 0).toFixed(3)); r = read(room(a * 3, 2)); ok(share(r, (v) => v > 0) < 0.02, 'three times louder noise is not singing: ' + share(r, (v) => v > 0).toFixed(3)); }
  const fan = () => sing(() => 47.4, 2, { amp: 0.004, noise: 0.0008, vib: 0, harm: [1, .3] });
  PP.mic.calibrate(1); read(fan()); r = read(fan());
  ok(share(r, (v) => v > 0) < 0.02, 'a humming fan is not singing: ' + share(r, (v) => v > 0).toFixed(2));
  r = read(sing(() => 60, 1.2, { amp: 0.02, noise: 0.0008 })); ok(share(r, (v) => Math.abs(v - 60) < 0.5) > 0.9, 'singing over the fan counts');
  PP.mic.quiet = false; PP.mic.hum = 0;
}
// ---- what the voice did, note by note
{
  const notes = [60, 62, 64, 65, 67, 60].map((m, i) => ({ m, g: null, t0: 1.6 + i, t1: 2.6 + i, lyric: '', score: 0.8 }));
  const how = [() => 0, (t) => (t < 0.35 ? -2 * (1 - t / 0.35) : 0), () => -0.55, () => 0.5, (t) => (t < .5 ? 0 : -1.2 * (t - .5) / .5), () => 3];
  const sung = []; for (let t = 1.6; t < 7.6; t += 1 / 60) { const i = Math.floor(t - 1.6); sung.push([t + 0.1, notes[i].m + how[i](t - 1.6 - i) + Math.sin(t * 33) * 0.12]); }
  const k = PP.line.analyse({ notes, sung, latency: 0.1 }, { tol: 0.6, fold: true }).map((n) => n.kind).join(' ');
  ok(k === 'clean scoop low high drift other', 'kinds: ' + k);
  const oct = sung.map((p) => [p[0], p[1] - 12]);
  ok(PP.line.analyse({ notes, sung: oct, latency: 0.1 }, { fold: true }).map((n) => n.kind).join(' ') === k, 'an octave lower reads the same');
  ok(PP.line.analyse({ notes, sung: [], latency: 0.1 }, {})[0].kind === 'silent', 'silence');
  const p = PP.line.problems([{ notes, sung, latency: 0.1 }], {}); ok(p[0].m === 60 || p[0].good === 0, 'problems first'); ok(p.length === 5, 'one row a pitch');
  const s = PP.line.say({ kind: 'scoop', from: -2, land: 0.33 }, 'mi'); ok(/2 semitones below/.test(s) && /0.3 s/.test(s), s);
}
// ---- the rest reminder
{
  const R = PP.rest; R.done(); ok(R.check() === '', 'nothing at the start');
  for (let i = 0; i < 4; i++) R.note(75, 0.1, 76); ok(R.check() === 'top', 'four misses at the top'); R.later(); ok(R.check() === '', 'later is respected');
  R.done(); for (let i = 0; i < 6; i++) R.note(60, 0.1, 76); ok(R.check() === '', 'misses lower down say nothing about the top');
  R.done(); for (let i = 0; i < 481 * 10; i++) R.frame(0.1, 60, true); ok(R.check() === 'time', 'eight minutes of singing');
  R.done(); for (let i = 0; i < 300; i++) R.frame(0.03, i % 20 === 10 ? 66 : 60, true); ok(R.check() === 'jumps', 'jumps in a held note');
  R.done(); for (let i = 0; i < 300; i++) R.frame(0.03, i % 20 === 10 ? 72 : 60, true); ok(R.check() === '', 'octave slips of the detector are not jumps');
  R.on = false; for (let i = 0; i < 4; i++) R.note(75, 0.1, 76); ok(R.check() === '', 'switched off'); R.on = true; R.done();
}
globalThis.PPT = { PP, win, ok };
const more = path.join(path.dirname(fileURLToPath(import.meta.url)), 'test_import.mjs');
if (fs.existsSync(more)) await import('file:///' + more.replace(/\\/g, '/'));
console.log(bad ? bad + ' FAILED' : 'ENGINE ALL OK'); process.exit(bad ? 1 : 0);
