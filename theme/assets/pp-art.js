/* pp-art.js: everything PowerPipes draws as SVG.
   PP.art.pip(outfit, mood)     Pip the songbird (literal colours, so it also works as a canvas image)
   PP.art.pipImage(outfit)      the same as an <img> for the canvas stage (cached)
   PP.art.postcard(region)      a "Greetings from ..." postcard for a finished city
   PP.art.range(data)           a keyboard strip with the singer's range and voice type
   PP.art.medal(kind, on)       a badge medal
   PP.map.mount(el, data, onPick) the road-trip map (inline SVG, themed by app.css classes) */
(function (root) {
  'use strict';
  var PP = root.PP = root.PP || {};
  var ART = PP.art = {};
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }

  // ------------------------------------------------------------------ Pip
  var NAVY = '#14204a', BLUE = '#2f5fe0', BLUE_D = '#1e44b8', RED = '#d7263d', RED_D = '#a8172b', GOLD = '#ffc531', CREAM = '#ffffff';
  var OUTFITS = {
    scarf: function () {
      return '<path d="M38 74c10 7 30 8 44 1l2 8c-15 8-35 7-48-1z" fill="' + RED + '"/>' +
        '<path d="M44 80l-8 18 9-3 3 8 6-20z" fill="' + RED_D + '"/><circle cx="41" cy="88" r="1.6" fill="' + CREAM + '"/>';
    },
    cowboy: function () {
      return '<path d="M30 36c4-3 14-5 30-5s27 2 31 5c-2 4-12 6-31 6s-27-2-30-6z" fill="#b8742a"/>' +
        '<path d="M42 35c0-12 6-19 18-19s18 7 18 19c-6 2-30 2-36 0z" fill="#d18d3c"/>' +
        '<path d="M43 31c8 2 26 2 34 0v4c-8 2-26 2-34 0z" fill="' + RED + '"/><path d="M60 24l2 4h4l-3 3 1 4-4-2-4 2 1-4-3-3h4z" fill="' + GOLD + '"/>';
    },
    beret: function () {
      return '<path d="M38 34c2-10 14-15 28-13 12 2 18 8 17 14-8 4-36 4-45-1z" fill="' + NAVY + '"/><circle cx="64" cy="20" r="3" fill="' + NAVY + '"/>';
    },
    tophat: function () {
      return '<rect x="44" y="8" width="32" height="26" rx="3" fill="' + NAVY + '"/><rect x="44" y="26" width="32" height="5" fill="' + RED + '"/>' +
        '<path d="M36 34c6-3 42-3 48 0-2 3-46 3-48 0z" fill="' + NAVY + '"/><path d="M70 28l1.5 3h3l-2.5 2 1 3-3-2-3 2 1-3-2.5-2h3z" fill="' + GOLD + '"/>';
    },
    shades: function () {
      return '<rect x="47" y="45" width="19" height="11" rx="5" fill="' + NAVY + '"/><rect x="69" y="45" width="19" height="11" rx="5" fill="' + NAVY + '"/>' +
        '<path d="M66 49h3" stroke="' + NAVY + '" stroke-width="2.5"/><path d="M51 48l6 0" stroke="#5b7cff" stroke-width="2" stroke-linecap="round"/>';
    },
    cape: function () {
      return '<path d="M30 70c-8 14-10 28-6 40 10-4 18-12 22-24z" fill="' + RED + '"/><path d="M30 70c-4 10-5 22-2 32" stroke="' + GOLD + '" stroke-width="2" fill="none" stroke-dasharray="1 5" stroke-linecap="round"/>' +
        '<path d="M36 70c10 6 30 6 44 0l1 6c-14 7-32 7-46 0z" fill="' + GOLD + '"/>';
    },
    crown: function () {
      return '<path d="M44 32l2-16 8 9 6-12 6 12 8-9 2 16z" fill="' + GOLD + '" stroke="#c98d00" stroke-width="1.5" stroke-linejoin="round"/>' +
        '<circle cx="60" cy="25" r="2.6" fill="' + RED + '"/><circle cx="50" cy="27" r="1.8" fill="' + BLUE + '"/><circle cx="70" cy="27" r="1.8" fill="' + BLUE + '"/>';
    },
    headphones: function () {
      return '<path d="M38 52c0-22 10-34 24-34s24 12 24 34" stroke="' + NAVY + '" stroke-width="5" fill="none"/>' +
        '<rect x="33" y="48" width="11" height="18" rx="5" fill="' + RED + '"/><rect x="80" y="48" width="11" height="18" rx="5" fill="' + RED + '"/>';
    },
    bowtie: function () {
      return '<path d="M48 78l-10-7v15zM72 78l10-7v15z" fill="' + RED + '"/><circle cx="60" cy="78" r="0" /><path d="M48 78l24 0" stroke="none"/>' +
        '<path d="M50 72l10 6-10 6zM70 72l-10 6 10 6z" fill="' + RED + '"/><rect x="57" y="75" width="6" height="6" rx="2" fill="' + RED_D + '"/>';
    }
  };
  ART.OUTFITS = Object.keys(OUTFITS);
  // mood: "" | "sing" (beak open) | "happy" (closed smiling eyes)
  ART.pip = function (outfit, mood) {
    outfit = OUTFITS[outfit] ? outfit : 'scarf';
    var beak = mood === 'sing'
      ? '<path d="M92 56l17-4-15 7z" fill="#ff9f1a"/><path d="M92 60l15 5-16 0z" fill="#f08400"/><path d="M93 58l12 1" stroke="' + RED_D + '" stroke-width="2"/>'
      : '<path d="M92 55l18 4-18 5z" fill="#ff9f1a"/><path d="M92 59l18 0-18 5z" fill="#f08400"/>';
    var eyes = mood === 'happy'
      ? '<path d="M66 52q6-7 12 0" stroke="' + NAVY + '" stroke-width="3.4" fill="none" stroke-linecap="round"/>'
      : '<ellipse cx="73" cy="51" rx="9" ry="10.5" fill="' + CREAM + '"/><ellipse cx="76" cy="52" rx="5.6" ry="6.8" fill="' + NAVY + '"/>' +
        '<circle cx="78.5" cy="49" r="2.2" fill="' + CREAM + '"/><circle cx="74.5" cy="55.5" r="1" fill="' + CREAM + '"/>';
    var under = outfit === 'cape' ? OUTFITS.cape() : '';
    var over = outfit === 'cape' ? '' : OUTFITS[outfit]();
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="120" height="120">' + under +
      '<path d="M24 66c-10-2-16 4-18 10 8 0 14-2 19-5z" fill="' + RED + '"/><path d="M22 74c-9 2-13 9-13 15 7-2 13-6 16-11z" fill="' + BLUE_D + '"/>' +
      '<ellipse cx="60" cy="66" rx="36" ry="33" fill="' + BLUE + '"/>' +
      '<path d="M44 30c2-9 8-13 14-12-4 3-5 7-4 10 3-6 9-9 15-7-5 2-7 6-7 10z" fill="' + BLUE_D + '"/>' +
      '<ellipse cx="66" cy="78" rx="22" ry="18" fill="' + CREAM + '"/>' +
      '<path d="M58 84l1.6 3.4 3.7.5-2.7 2.6.7 3.7-3.3-1.8-3.3 1.8.7-3.7-2.7-2.6 3.7-.5z" fill="' + RED + '" opacity=".9"/>' +
      '<path d="M36 64c-8 6-10 16-6 24 8-2 15-9 16-18z" fill="' + RED + '"/><path d="M36 66c-4 5-5 11-3 16" stroke="' + RED_D + '" stroke-width="2" fill="none"/>' +
      eyes + '<ellipse cx="84" cy="66" rx="5" ry="3" fill="#ff8fa3" opacity=".75"/>' + beak +
      '<path d="M54 97l-3 9M66 97l2 9" stroke="#f08400" stroke-width="3.4" stroke-linecap="round"/>' + over + '</svg>';
  };
  var imgCache = {};
  ART.pipImage = function (outfit, mood) {
    var k = (outfit || 'scarf') + '|' + (mood || '');
    if (!imgCache[k]) {
      var im = new root.Image();
      im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(ART.pip(outfit, mood));
      imgCache[k] = im;
    }
    return imgCache[k];
  };

  // ------------------------------------------------------------------ the cities
  var REGIONS = {
    ny: { city: 'New York', st: 'NY', sky: '#cfe0ff', sky2: '#a9c4ff' },
    na: { city: 'Nashville', st: 'TN', sky: '#d4f0cf', sky2: '#9fd497' },
    no: { city: 'New Orleans', st: 'LA', sky: '#ffe0c8', sky2: '#ffbf91' },
    ch: { city: 'Chicago', st: 'IL', sky: '#cdeefa', sky2: '#86cbe6' },
    de: { city: 'Detroit', st: 'MI', sky: '#e3e8f2', sky2: '#b9c4da' },
    gc: { city: 'Grand Canyon', st: 'AZ', sky: '#ffd8c2', sky2: '#f0996b' },
    lv: { city: 'Las Vegas', st: 'NV', sky: '#ffecb8', sky2: '#ffd36b' },
    hw: { city: 'Hollywood', st: 'CA', sky: '#ffd9e3', sky2: '#ffa3ba' }
  };
  ART.REGIONS = REGIONS;
  function star(cx, cy, r, fill, extra) {
    var p = [];
    for (var i = 0; i < 10; i++) {
      var a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.45 : r;
      p.push((cx + Math.cos(a) * rr).toFixed(1) + ',' + (cy + Math.sin(a) * rr).toFixed(1));
    }
    return '<polygon points="' + p.join(' ') + '" fill="' + fill + '" ' + (extra || '') + '/>';
  }
  ART.star = star;
  // decor for each city, drawn in a 400 x 200 box (bottom = ground); cls = class prefix for the themed map
  function decor(key, c) {
    var f = function (name, lit) { return c ? 'class="' + c + name + '"' : 'fill="' + lit + '"'; };
    var s = '';
    if (key === 'ny') {
      [[0, 120, 34], [36, 90, 28], [66, 60, 22], [90, 100, 30], [300, 84, 26], [328, 50, 20], [350, 104, 50]].forEach(function (b) {
        s += '<rect x="' + b[0] + '" y="' + b[1] + '" width="' + b[2] + '" height="' + (200 - b[1]) + '" ' + f('bld', '#3b5bb5') + '/>';
      });
      s += '<path d="M66 60l11-26 11 26z" ' + f('bld', '#3b5bb5') + '/><rect x="76" y="20" width="2" height="16" ' + f('bld', '#3b5bb5') + '/>';
      for (var w = 0; w < 18; w++) s += '<rect x="' + (6 + (w % 3) * 9 + (w > 8 ? 300 : 0)) + '" y="' + (132 + Math.floor((w % 9) / 3) * 18) + '" width="4" height="7" ' + f('win', '#ffd76a') + '/>';
      s += '<path d="M250 120l6-30h8l6 30z" ' + f('torch', '#3aa58a') + '/><path d="M260 90c-8-6-6-16 0-22 6 6 8 16 0 22z" ' + f('flame', '#ffb627') + '/>';
    } else if (key === 'na') {
      s += '<path d="M0 150q60-50 120-10t140 0 140-20v80H0z" ' + f('hill', '#5fb35a') + '/>';
      s += '<g transform="translate(300 60) rotate(18)"><ellipse cx="20" cy="70" rx="24" ry="22" ' + f('wood', '#c98a3d') + '/><ellipse cx="20" cy="44" rx="17" ry="16" ' + f('wood', '#c98a3d') + '/>' +
        '<circle cx="20" cy="62" r="7" ' + f('hole', '#5a3510') + '/><rect x="16" y="-10" width="8" height="54" ' + f('neck', '#7a4a18') + '/><rect x="13" y="-18" width="14" height="12" rx="3" ' + f('neck', '#7a4a18') + '/></g>';
    } else if (key === 'no') {
      s += '<rect x="0" y="70" width="140" height="130" ' + f('bld', '#c4567a') + '/><rect x="0" y="92" width="140" height="8" ' + f('iron', '#2a2f4f') + '/>';
      for (var i = 0; i < 7; i++) s += '<path d="M' + (8 + i * 19) + ' 100q8 14 16 0" stroke-width="2.5" fill="none" ' + (c ? 'class="' + c + 'ironline"' : 'stroke="#2a2f4f"') + '/>';
      s += '<rect x="20" y="120" width="22" height="40" rx="11" ' + f('win', '#ffd76a') + '/><rect x="80" y="120" width="22" height="40" rx="11" ' + f('win', '#ffd76a') + '/>';
      s += '<g transform="translate(270 70)"><path d="M0 30h70l26-16v40l-26-16H0z" ' + f('brass', '#f2b632') + '/><rect x="18" y="18" width="6" height="12" ' + f('brass', '#f2b632') + '/><rect x="32" y="18" width="6" height="12" ' + f('brass', '#f2b632') + '/><rect x="46" y="18" width="6" height="12" ' + f('brass', '#f2b632') + '/></g>';
    } else if (key === 'ch') {
      [[10, 90, 30], [44, 40, 24], [72, 110, 26], [290, 70, 30], [326, 30, 26], [356, 96, 40]].forEach(function (b) {
        s += '<rect x="' + b[0] + '" y="' + b[1] + '" width="' + b[2] + '" height="' + (170 - b[1]) + '" ' + f('bld', '#3b5bb5') + '/>';
      });
      s += '<rect x="48" y="22" width="2" height="18" ' + f('bld', '#3b5bb5') + '/><rect x="331" y="12" width="2" height="18" ' + f('bld', '#3b5bb5') + '/>';
      s += '<path d="M0 170q25-10 50 0t50 0 50 0 50 0 50 0 50 0 50 0 50 0v30H0z" ' + f('water', '#4aa7d8') + '/>';
    } else if (key === 'de') {
      s += '<g transform="translate(40 90)">' + gear(0, 0, 34, c ? c + 'gear' : null, '#8a97b8') + gear(48, 40, 22, c ? c + 'gear' : null, '#8a97b8') + '</g>';
      s += '<g transform="translate(260 120)"><path d="M0 40c4-18 16-24 34-24h30c14 0 22 8 30 20l18 4v14H0z" ' + f('car', RED) + '/>' +
        '<path d="M38 22h22l10 14H30z" ' + f('glass', '#bfe2ff') + '/><circle cx="24" cy="56" r="11" ' + f('tyre', NAVY) + '/><circle cx="92" cy="56" r="11" ' + f('tyre', NAVY) + '/></g>';
    } else if (key === 'gc') {
      s += '<path d="M0 200V110h40l10-20h60l14 30h30v80z" ' + f('rock', '#c8552f') + '/><path d="M240 200v-70h30l12-30h50l10 20h58v80z" ' + f('rock', '#c8552f') + '/>';
      s += '<path d="M0 140h160M250 150h150" stroke-width="5" ' + (c ? 'class="' + c + 'strata"' : 'stroke="#e98a5c"') + '/>';
      s += '<path d="M150 200q40-30 100 0z" ' + f('water', '#4aa7d8') + '/>';
    } else if (key === 'lv') {
      s += '<g transform="translate(18 40)"><rect x="0" y="0" width="110" height="64" rx="14" ' + f('sign', RED) + '/>' + star(55, 32, 22, c ? '' : GOLD, c ? 'class="' + c + 'signstar"' : '') +
        '<rect x="50" y="64" width="10" height="96" ' + f('pole', NAVY) + '/></g>';
      for (var b2 = 0; b2 < 12; b2++) s += '<circle cx="' + (18 + 10 * b2) + '" cy="40" r="3" ' + f('bulb', '#fff3b0') + '/>';
      s += '<path d="M290 200v-60c0-10 8-16 16-16s16 6 16 16v60zM270 160c0-8 6-12 12-12v20M342 150c8 0 12 6 12 12v16" ' + f('cactus', '#3d9a56') + '/>';
    } else if (key === 'hw') {
      s += '<path d="M60 200l-150-200h40zM340 200l120-200h-40z" ' + f('beam', '#fff6c8') + ' opacity=".55"/>';
      s += palm(40, 200, c) + palm(350, 200, c);
      s += '<g transform="translate(200 110)"><circle r="30" ' + f('reel', NAVY) + '/>' + [0, 1, 2, 3, 4].map(function (k) {
        var a = k * 2 * Math.PI / 5; return '<circle cx="' + (Math.cos(a) * 17).toFixed(1) + '" cy="' + (Math.sin(a) * 17).toFixed(1) + '" r="6" ' + f('reelhole', '#ffd9e3') + '/>';
      }).join('') + '</g>';
    }
    return s;
  }
  function gear(x, y, r, cls, lit) {
    var p = [], n = 10;
    for (var i = 0; i < n * 2; i++) {
      var a = i * Math.PI / n, rr = i % 2 ? r : r * 0.8;
      p.push((x + Math.cos(a) * rr).toFixed(1) + ',' + (y + Math.sin(a) * rr).toFixed(1));
    }
    return '<polygon points="' + p.join(' ') + '" ' + (cls ? 'class="' + cls + '"' : 'fill="' + lit + '"') + '/><circle cx="' + x + '" cy="' + y + '" r="' + (r * 0.3) + '" fill="rgba(255,255,255,.75)"/>';
  }
  function palm(x, y, c) {
    var trunk = c ? 'class="' + c + 'trunk"' : 'fill="#8a5a2b"', leaf = c ? 'class="' + c + 'leaf"' : 'fill="#3d9a56"';
    return '<path d="M' + (x - 4) + ' ' + y + 'q-6-60 6-120l6 2q-10 58-4 118z" ' + trunk + '/>' +
      [[-40, 10], [40, 12], [-28, -18], [30, -16], [0, -26]].map(function (l) {
        return '<path d="M' + (x + 4) + ' ' + (y - 120) + 'q' + (l[0] / 2) + ' ' + (l[1] - 20) + ' ' + l[0] + ' ' + l[1] + 'q' + (-l[0] / 3) + ' -14 ' + (-l[0]) + ' ' + (-l[1]) + 'z" ' + leaf + '/>';
      }).join('');
  }

  ART.decorSvg = function (key) {
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 200" width="400" height="200">' + decor(key, null) + '</svg>';
  };

  // ------------------------------------------------------------------ postcards
  ART.postcard = function (key, locked) {
    var R = REGIONS[key] || REGIONS.ny;
    var city = R.city.toUpperCase();
    var size = city.length > 10 ? 34 : 44;
    var body = locked
      ? '<rect width="320" height="200" rx="14" fill="#e8ecf6"/><path d="M160 74a18 18 0 0 1 18 18v10h6v36h-48v-36h6v-10a18 18 0 0 1 18-18zm-10 28h20v-10a10 10 0 0 0-20 0z" fill="#9aa5c4"/>' +
        '<text x="160" y="170" text-anchor="middle" font-family="Nunito, sans-serif" font-weight="800" font-size="15" fill="#5a6890">' + esc(R.city) + ', ' + R.st + '</text>'
      : '<rect width="320" height="200" rx="14" fill="' + R.sky + '"/>' +
        '<g transform="translate(0 70) scale(.8)" opacity=".95">' + decor(key, null) + '</g>' +
        '<rect x="0" y="182" width="320" height="18" fill="' + R.sky2 + '"/>' +
        '<text x="22" y="40" font-family="Nunito, sans-serif" font-style="italic" font-weight="800" font-size="17" fill="#14204a">Greetings from</text>' +
        '<text x="20" y="' + (58 + size * 0.55) + '" font-family="Lilita One, Nunito, sans-serif" font-size="' + size + '" fill="' + RED + '" stroke="#ffffff" stroke-width="5" paint-order="stroke" letter-spacing="1">' + esc(city) + '</text>' +
        star(292, 30, 14, GOLD) + '<rect x="6" y="6" width="308" height="188" rx="10" fill="none" stroke="#ffffff" stroke-width="3" stroke-dasharray="10 6"/>';
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200" role="img" aria-label="' + (locked ? 'Locked postcard: ' : 'Postcard: Greetings from ') + esc(R.city) + '">' + body + '</svg>';
  };

  // three stars, n of them gold (results, songbook, level cards)
  ART.stars = function (n, size) {
    size = size || 22; var out = '';
    for (var i = 0; i < 3; i++) out += star(size / 2 + i * size * 1.1, size / 2, size / 2 - 1, i < n ? GOLD : '#c3cadc', i < n ? 'stroke="#c98d00" stroke-width="1"' : '');
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + (size * 3.2) + ' ' + size + '" width="' + (size * 3.2) + '" height="' + size + '" role="img" aria-label="' + n + ' of 3 stars">' + out + '</svg>';
  };

  // ------------------------------------------------------------------ medals (badges)
  var MEDAL = { note: 'M-6 6V-8l12-3v13', fire: 'M0-10c6 6 8 10 4 16 4-1 5-5 4-8 4 4 4 12-8 14-12-2-10-12-4-16 0 4 2 5 4 4-4-4-2-8 0-10z',
    wind: 'M-10-4h14a4 4 0 1 0-4-4M-10 2h18a4 4 0 1 1-4 4M-10 8h8', range: 'M-10 8L-2-8 2 0 6-6 10 8z', heart: 'M0 9l-9-9a5 5 0 0 1 9-6 5 5 0 0 1 9 6z',
    map: 'M-10-7l6-2 8 3 6-2v15l-6 2-8-3-6 2z', crown: 'M-10 6l2-12 5 6 3-8 3 8 5-6 2 12z', mic: 'M-4-10h8v12h-8zM-8 0a8 8 0 0 0 16 0M0 8v4' };
  ART.medal = function (kind, on) {
    var d = MEDAL[kind] || MEDAL.note;
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-32 -32 64 72" aria-hidden="true">' +
      '<path d="M-14 16l-6 22 10-6 6 8 4-22zM14 16l6 22-10-6-6 8-4-22z" fill="' + (on ? RED : '#c3cadc') + '"/>' +
      '<circle r="26" fill="' + (on ? GOLD : '#dfe4ef') + '"/><circle r="20" fill="' + (on ? BLUE : '#c3cadc') + '"/>' +
      '<path d="' + d + '" fill="none" stroke="#ffffff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  };

  // ------------------------------------------------------------------ range keyboard
  // data: {low, high, voice: {low, high, name}} in MIDI numbers; draws C2..C6
  ART.range = function (d) {
    d = d || {}; var lo = 36, hi = 84, white = [], black = [], x = 0, W = 14;
    var isBlack = function (m) { return [1, 3, 6, 8, 10].indexOf(((m % 12) + 12) % 12) >= 0; };
    var pos = {};
    for (var m = lo; m <= hi; m++) { if (!isBlack(m)) { pos[m] = x; x += W; } else pos[m] = x - W / 2 + 2; }
    var inR = function (m) { return d.low && m >= d.low && m <= d.high; };
    for (m = lo; m <= hi; m++) {
      if (isBlack(m)) continue;
      white.push('<rect x="' + pos[m] + '" y="0" width="' + (W - 1) + '" height="56" rx="2" class="pp-k-w' + (inR(m) ? ' on' : '') + '"/>' +
        (m % 12 === 0 ? '<text x="' + (pos[m] + W / 2 - 0.5) + '" y="50" text-anchor="middle" class="pp-k-lbl">C' + (m / 12 - 1) + '</text>' : ''));
    }
    for (m = lo; m <= hi; m++) if (isBlack(m)) black.push('<rect x="' + pos[m] + '" y="0" width="' + (W - 4) + '" height="34" rx="2" class="pp-k-b' + (inR(m) ? ' on' : '') + '"/>');
    var marks = '';
    if (d.voice && d.voice.low) {
      var x1 = pos[d.voice.low] || 0, x2 = (pos[d.voice.high] || 0) + W;
      marks = '<path d="M' + x1 + ' 64h' + (x2 - x1) + '" class="pp-k-voice"/><text x="' + ((x1 + x2) / 2) + '" y="80" text-anchor="middle" class="pp-k-vlbl">typical ' + esc(d.voice.name || '') + ' range</text>';
    }
    return '<svg viewBox="-2 -2 ' + (x + 4) + ' 88" role="img" aria-label="' + (d.low ? 'Your range on a keyboard: ' + esc(PP.letter ? PP.letter(d.low) + ' to ' + PP.letter(d.high) : '') : 'No range measured yet') + '">' + white.join('') + black.join('') + marks + '</svg>';
  };

  // ------------------------------------------------------------------ the road-trip map
  var BAND = 560, MAPW = 400;
  var NODE_X = [118, 282, 112, 286, 200], NODE_Y = [150, 232, 318, 400, 482];
  function mapSvg(d) {
    var regions = d.regions || [], H = regions.length * BAND + 40, pts = [], s = '', signs = '';
    regions.forEach(function (r, ri) {
      var y0 = ri * BAND, R = REGIONS[r.key] || REGIONS.ny;
      s += '<g class="pp-band pp-band-' + r.key + (r.locked ? ' locked' : '') + '">' +
        '<rect x="0" y="' + y0 + '" width="' + MAPW + '" height="' + BAND + '" class="pp-sky"/>' +
        '<g transform="translate(0 ' + (y0 + BAND - 200) + ')" class="pp-decor">' + decor(r.key, 'pp-d-') + '</g></g>';
      signs += '<g class="pp-sign" transform="translate(200 ' + (y0 + 52) + ')">' +
        '<rect x="-128" y="-30" width="256" height="62" rx="16" class="pp-sign-bg"/>' +
        '<text y="-4" text-anchor="middle" class="pp-sign-city">' + esc(R.city) + ', ' + R.st + '</text>' +
        '<text y="20" text-anchor="middle" class="pp-sign-title">' + esc(r.title) + '</text></g>';
      (r.levels || []).forEach(function (lv, li) { pts.push({ x: NODE_X[li % 5], y: y0 + NODE_Y[li % 5], lv: lv, r: r }); });
    });
    // the road: a smooth curve through every stop (Catmull-Rom as cubic beziers)
    var path = '';
    if (pts.length) {
      var P = [{ x: 200, y: 96 }].concat(pts).concat([{ x: 200, y: H - 10 }]);
      path = 'M' + P[0].x + ' ' + P[0].y;
      for (var i = 0; i < P.length - 1; i++) {
        var p0 = P[Math.max(0, i - 1)], p1 = P[i], p2 = P[i + 1], p3 = P[Math.min(P.length - 1, i + 2)];
        path += 'C' + (p1.x + (p2.x - p0.x) / 6).toFixed(1) + ' ' + (p1.y + (p2.y - p0.y) / 6).toFixed(1) + ' ' +
          (p2.x - (p3.x - p1.x) / 6).toFixed(1) + ' ' + (p2.y - (p3.y - p1.y) / 6).toFixed(1) + ' ' + p2.x + ' ' + p2.y;
      }
    }
    s += '<path d="' + path + '" class="pp-road"/><path d="' + path + '" class="pp-road-line"/>' + signs;  // signs sit on top of the road
    var pipAt = null;
    pts.forEach(function (p) {
      var lv = p.lv, boss = !!lv.boss, rad = boss ? 30 : 24, st = lv.status;
      var label = 'Stop ' + lv.n + ' in ' + REGIONS[p.r.key].city + ': ' + lv.title + (st === 'locked' ? ', locked' : st === 'done' ? ', ' + lv.stars + ' of 3 stars' : ', open');
      var g = '<g class="pp-node ' + st + (boss ? ' boss' : '') + (lv.key === d.current ? ' current' : '') + '" data-level="' + esc(lv.key) + '" tabindex="0" role="button" aria-label="' + esc(label) + '" transform="translate(' + p.x + ' ' + p.y + ')">';
      g += '<circle r="' + (rad + 9) + '" class="pp-node-hit"/>';
      g += boss ? star(0, 0, rad + 8, '', 'class="pp-node-star"') : '<circle r="' + rad + '" class="pp-node-c"/>';
      g += '<circle r="' + (rad - 6) + '" class="pp-node-in"/>';
      if (st === 'locked') g += '<path d="M0 -10a7 7 0 0 1 7 7v4h3v12h-20v-12h3v-4a7 7 0 0 1 7-7zm-4 11h8v-4a4 4 0 0 0-8 0z" class="pp-node-lock"/>';
      else if (boss) g += star(0, 0, 11, '', 'class="pp-node-boss"');
      else g += '<text y="7" text-anchor="middle" class="pp-node-n">' + lv.n + '</text>';
      if (st === 'done') for (var k = 0; k < 3; k++) g += star(-18 + k * 18, rad + 14, 8, '', 'class="pp-mini-star' + (k < lv.stars ? ' on' : '') + '"');
      g += '<text y="' + (rad + (st === 'done' ? 40 : 24)) + '" text-anchor="middle" class="pp-node-title">' + esc(lv.title) + '</text></g>';
      s += g;
      if (lv.key === d.current) pipAt = p;
    });
    if (pipAt) {
      var side = pipAt.x < 200 ? 1 : -1;
      s += '<g class="pp-map-pip" transform="translate(' + (pipAt.x + side * 52 - 30) + ' ' + (pipAt.y - 62) + ')"><g class="pp-bob">' +
        ART.pip(d.outfit, 'happy').replace('<svg ', '<svg width="60" height="60" ') + '</g></g>';
    }
    return '<svg class="pp-map-svg" viewBox="0 0 ' + MAPW + ' ' + H + '" width="100%" role="group" aria-label="The road trip: ' + pts.length + ' stops across America">' + s + '</svg>';
  }
  // a piano from low to high with every sung note coloured: gold = right on, blue = some of the time, red = needs a look
  ART.keys = function (list) {
    if (typeof list === 'string') list = JSON.parse(list);
    if (!list.length) return '';
    var by = {}, lo = 200, hi = 0; list.forEach(function (n) { by[n.m] = n; lo = Math.min(lo, n.m); hi = Math.max(hi, n.m); });
    lo = Math.floor((lo - 2) / 12) * 12; hi = Math.max(lo + 12, hi + 1); while ([1, 3, 6, 8, 10].indexOf(hi % 12) >= 0) hi++;
    var W = 26, H = 92, x = 0, white = '', black = '', text = '';
    function col(m) { var n = by[m]; if (!n) return ''; var r = n.good / n.n; return r >= 0.75 ? '#ffc531' : r >= 0.5 ? '#7ea2ff' : '#ef4b5d'; }
    for (var m = lo; m <= hi; m++) {
      if ([1, 3, 6, 8, 10].indexOf(m % 12) >= 0) { black += '<rect x="' + (x - 8) + '" y="1" width="16" height="56" rx="3" fill="' + (col(m) || '#14204a') + '" stroke="#14204a" stroke-width="2"/>'; continue; }
      white += '<rect x="' + (x + 1) + '" y="1" width="' + (W - 2) + '" height="' + (H - 2) + '" rx="4" fill="' + (col(m) || '#ffffff') + '" stroke="#8b98c4" stroke-width="1.5"/>';
      if (m % 12 === 0) text += '<text x="' + (x + W / 2) + '" y="' + (H - 8) + '" text-anchor="middle" font-size="10" font-weight="800" font-family="Nunito, sans-serif" fill="#14204a">' + PP.letter(m) + '</text>';
      x += W;
    }
    return '<svg viewBox="0 0 ' + x + ' ' + H + '" style="width:100%;max-width:' + x * 1.3 + 'px;display:block">' + white + black + text + '</svg>';
  };
  PP.map = {
    mount: function (el, data, onPick) {
      var self = { el: el };
      function pick(target) {
        var n = target && target.closest ? target.closest('.pp-node') : null;
        if (n && onPick) onPick(n.getAttribute('data-level'));
      }
      var onClick = function (e) { pick(e.target); };
      var onKey = function (e) { if (e.key === 'Enter' || e.key === ' ') { if (e.target.closest && e.target.closest('.pp-node')) { e.preventDefault(); pick(e.target); } } };
      el.addEventListener('click', onClick); el.addEventListener('keydown', onKey);
      self.update = function (d) { el.innerHTML = mapSvg(typeof d === 'string' ? JSON.parse(d) : d); };
      self.scrollToCurrent = function () {
        var c = el.querySelector('.pp-node.current');
        if (c && c.getBoundingClientRect) {
          var r = c.getBoundingClientRect();
          var y = r.top + root.scrollY - root.innerHeight * 0.45;
          if (y > 200) root.scrollTo({ top: y, behavior: 'auto' });
        }
      };
      self.destroy = function () { el.removeEventListener('click', onClick); el.removeEventListener('keydown', onKey); el.innerHTML = ''; };
      self.update(data);
      return self;
    }
  };
})(window);
