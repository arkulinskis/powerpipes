// Song import: small MIDI, MusicXML and .mxl files built here (run by test_engine.mjs).
import zlib from 'node:zlib';
const { PP, win, ok } = globalThis.PPT, T = PP.tune;
for (const k of ['TextDecoder', 'DecompressionStream', 'Blob', 'Response', 'console']) win[k] = win[k] || globalThis[k];
const str = (s) => [...s].map((c) => c.charCodeAt(0));
const u32 = (n) => [n >>> 24, n >>> 16 & 255, n >>> 8 & 255, n & 255], u16 = (n) => [n >> 8, n & 255];
const vlq = (n) => { const o = [n & 127]; while ((n >>= 7)) o.unshift(n & 127 | 128); return o; };
const track = (ev) => { const b = [...ev, 0, 0xff, 0x2f, 0]; return [...str('MTrk'), ...u32(b.length), ...b]; };
const midi = (tracks, div = 480) => new Uint8Array([...str('MThd'), ...u32(6), ...u16(1), ...u16(tracks.length), ...u16(div), ...tracks.flat()]);
const says = async (p, re) => { try { await p; return false; } catch (e) { return e.plain && re.test(e.message); } };

// ---- MIDI: G major, 120 bpm, a chord (top note wins), running status, a drum channel, a gap
{
  const tune = [[67, 480], [71, 480], [74, 960]], ev = [0, 0xff, 3, 4, ...str('Tune'), 0, 0xff, 0x51, 3, 0x07, 0xa1, 0x20, 0, 0xff, 0x59, 2, 1, 0];
  let first = true;
  for (const [m, d] of tune) { ev.push(0, ...(first ? [0x90] : []), m, 90, 0, m - 7, 90, ...vlq(d), m, 0, 0, m - 7, 0); first = false; }
  ev.push(...vlq(480), 67, 90, ...vlq(480), 67, 0);
  const drums = [0, 0x99, 36, 90, ...vlq(480), 36, 0, 0, 38, 90, ...vlq(480), 38, 0];
  const r = JSON.parse(await T.bytes(midi([track(ev), track(drums)]), 'my_song.mid')), p = JSON.parse(T.part(0));
  ok(r.parts.length === 1 && r.title === 'Tune', 'midi parts: ' + JSON.stringify(r));
  ok(p.bpm === 120 && JSON.stringify(p.notes) === '[[0,1,"",null],[4,1,"",null],[7,2,"",null],[null,1,"",null],[0,1,"",null]]', 'midi notes: ' + JSON.stringify(p));
}
ok(await says(Promise.resolve().then(() => T.bytes(midi([[...str('MTrk'), ...u32(900), 0, 0x90, 60]]), 'x')), /ends in the middle|damaged/), 'a cut-off MIDI file says so');
ok(await says(Promise.resolve().then(() => T.midi(midi([track([])], 0xe250))), /film frames/), 'SMPTE time is refused');
{
  let ev = [], first = true; for (let i = 0; i < 400; i++) { ev.push(0, ...(first ? [0x90] : []), 60 + i % 5, 90, ...vlq(480), 60 + i % 5, 0); first = false; }
  await T.bytes(midi([track(ev)]), 'long.mid'); const p = JSON.parse(T.part(0)); ok(p.cut && p.notes.length === 240, 'a long song is cut at 240 notes');
}
// ---- MusicXML
const note = (s, o, d, x = '') => `<note>${x.includes('chord') ? '<chord/>' : ''}<pitch><step>${s[0]}</step>${s[1] ? `<alter>${s[1] === '#' ? 1 : -1}</alter>` : ''}<octave>${o}</octave></pitch><duration>${d}</duration>${x.replace('chord', '')}</note>`;
const xml = (body, head = '') => `<?xml version="1.0"?>${head}<score-partwise version="4.0"><work><work-title>Round &amp; round</work-title></work><part-list><score-part id="P1"><part-name>Voice</part-name></score-part></part-list><part id="P1">${body}</part></score-partwise>`;
const good = xml('<measure number="1"><attributes><divisions>2</divisions><key><fifths>-1</fifths></key></attributes><sound tempo="96"/>' +
  note('F', 4, 2, '<lyric><syllabic>begin</syllabic><text>Mer</text></lyric>') + note('A', 4, 2) + note('C', 5, 2, 'chord') + note('B-', 4, 4, '<tie type="start"/>') + '</measure><measure number="2">' + note('B-', 4, 2, '<tie type="stop"/>') +
  '<note><rest/><duration>2</duration></note>' + note('F', 4, 4) + '</measure>', '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">');
const want = '[[0,1,"Mer-",null],[7,1,"",null],[5,3,"",null],[null,1,"",null],[0,2,"",null]]';
{
  const r = JSON.parse(await T.bytes(new TextEncoder().encode(good), 'x.musicxml')), p = JSON.parse(T.part(0));
  ok(r.title === 'Round & round' && r.parts[0].name === 'Voice', 'xml title and part'); ok(p.bpm === 96 && JSON.stringify(p.notes) === want, 'xml notes: ' + JSON.stringify(p));
}
{
  const two = xml('<measure number="1"><attributes><divisions>1</divisions></attributes>' + note('G', 4, 1, '<voice>1</voice>') + note('C', 5, 1, '<voice>1</voice>') + '<backup><duration>2</duration></backup>' + note('E', 4, 1, '<voice>2</voice>') + note('C', 4, 1, '<voice>2</voice>') + '</measure>');
  const r = JSON.parse(await T.bytes(new TextEncoder().encode(two), 'x.xml')); ok(r.parts.map((p) => p.name).join('|') === 'Voice, voice 1|Voice, voice 2', 'two voices are two parts: ' + JSON.stringify(r.parts));
}
ok(await says(Promise.resolve().then(() => T.musicxml(xml('', '<!DOCTYPE x [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]>'))), /entities/), 'entities are refused');
ok(await says(Promise.resolve().then(() => T.musicxml('<score-partwise><part></score-partwise>')), /valid/), 'broken nesting'); ok(await says(Promise.resolve().then(() => T.musicxml('<html></html>')), /not a MusicXML/), 'a web page');
ok(await says(Promise.resolve().then(() => T.musicxml('<a>'.repeat(200))), /too large|valid/), 'very deep nesting');
// ---- .mxl
const zip = (files) => {
  const loc = [], cen = []; let at = 0;
  for (const [n, t] of files) { const d = zlib.deflateRawSync(Buffer.from(t)), N = Buffer.from(n), l = Buffer.alloc(30), c = Buffer.alloc(46);
    l.writeUInt32LE(0x04034b50, 0); l.writeUInt16LE(8, 8); l.writeUInt32LE(d.length, 18); l.writeUInt16LE(N.length, 26);
    c.writeUInt32LE(0x02014b50, 0); c.writeUInt16LE(8, 10); c.writeUInt32LE(d.length, 20); c.writeUInt16LE(N.length, 28); c.writeUInt32LE(at, 42);
    loc.push(l, N, d); cen.push(c, N); at += 30 + N.length + d.length; }
  const C = Buffer.concat(cen), e = Buffer.alloc(22); e.writeUInt32LE(0x06054b50, 0); e.writeUInt16LE(files.length, 10); e.writeUInt32LE(C.length, 12); e.writeUInt32LE(at, 16);
  return new Uint8Array(Buffer.concat([...loc, C, e]));
};
const box = '<container><rootfiles><rootfile full-path="score/a.xml"/></rootfiles></container>';
await T.bytes(zip([['META-INF/container.xml', box], ['score/a.xml', good]]), 'x.mxl'); ok(JSON.stringify(JSON.parse(T.part(0)).notes) === want, 'mxl');
ok(await says(T.bytes(zip([['META-INF/container.xml', box], ['score/a.xml', ' '.repeat(9e6)]]), 'x.mxl'), /too large/), 'a zip bomb stops at the limit');
ok(JSON.parse(await T.open({ size: 2e6 })).error, 'files over 1 MB are not read'); ok(/can't be read|not valid|not a MusicXML/.test(JSON.parse(await T.open(new Blob([new Uint8Array(300).fill(7)]))).error), 'rubbish gets a plain answer');
