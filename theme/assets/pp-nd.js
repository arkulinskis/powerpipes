/* pp-nd.js: PowerPipes in 3D (needs nd-stage.js; loaded with defer). Nothing here runs while somebody sings a level.
   PPN.hero(el, {outfit, onNote(i, midi, name), onVoice(midi, text)}) -> {note(i, silent), step(d), at(), mic(), stop()}
        the landing scene: eight organ pipes from do to high do beside the road. Drag, tap, arrow keys or your own voice move
        Pip; every note drives the van a little further.
   PPN.drive(el, {onPick(cityKey)}) -> {show(data), stop()}   data = {cities: [{key, city, stops: [stars | -1 locked | 0 open]}],
        at: [city, stop], chosen, outfit}: the real road through the eight cities, the van stands where the singer is.
   PPN.copy(text)  to the clipboard; true when it worked.
   Everything is modelled here from simple shapes and merged into one mesh a city, so a phone draws under 60 calls. */
(function (root) {
  'use strict';
  var PPN = root.PPN = {}, NAMES = ['do', 're', 'mi', 'fa', 'so', 'la', 'ti', "do'"], REL = [0, 2, 4, 5, 7, 9, 11, 12];
  function dark() { var t = document.documentElement.getAttribute('data-theme'); return t === 'dark' || (t !== 'light' && root.matchMedia('(prefers-color-scheme: dark)').matches); }
  PPN.mark = function (el, i) { Array.prototype.forEach.call(el.children, function (b, k) { b.classList.toggle('on', k === i); }); };
  PPN.focus = function (el, i) { if (el.children[i]) el.children[i].focus(); };
  PPN.copy = function (text) {
    if (!root.navigator.clipboard) return Promise.resolve(false);
    return root.navigator.clipboard.writeText(text).then(function () { return true; }, function () { return false; });
  };

  // ------------------------------------------------------------------ many shapes, one mesh
  function Bag(T) {
    var P = [], N = [], K = [], m = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler(), nm = new T.Matrix3(), v = new T.Vector3(), self = {};
    self.add = function (geo, color, p, r, s) {
      var g = geo.index ? geo.toNonIndexed() : geo, a = g.attributes.position, n = g.attributes.normal, c = new T.Color(color);
      s = s == null ? [1, 1, 1] : s.length ? s : [s, s, s]; r = r || [0, 0, 0]; p = p || [0, 0, 0];
      m.compose(new T.Vector3(p[0], p[1], p[2]), q.setFromEuler(e.set(r[0], r[1], r[2])), new T.Vector3(s[0], s[1], s[2])); nm.getNormalMatrix(m);
      for (var i = 0; i < a.count; i++) {
        v.fromBufferAttribute(a, i).applyMatrix4(m); P.push(v.x, v.y, v.z);
        v.fromBufferAttribute(n, i).applyMatrix3(nm).normalize(); N.push(v.x, v.y, v.z); K.push(c.r, c.g, c.b);
      }
      return self;
    };
    self.tri = function (a, b, c, color) { var k = new T.Color(color); [a, b, c].forEach(function (p) { P.push(p[0], p[1], p[2]); N.push(0, 1, 0); K.push(k.r, k.g, k.b); }); };
    self.mesh = function (mat) {
      var g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('color', new T.Float32BufferAttribute(K, 3));
      var o = new T.Mesh(g, mat); o.castShadow = o.receiveShadow = true; return o;
    };
    return self;
  }
  function kit(T) {
    var k = { T: T };
    k.paint = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.72, metalness: 0 });
    k.ball = new T.SphereGeometry(1, 20, 14); k.cyl = new T.CylinderGeometry(1, 1, 1, 22); k.cone = new T.ConeGeometry(1, 1, 20); k.low = new T.CylinderGeometry(1, 1.12, 1, 11);
    k.tor = new T.TorusGeometry(1, 0.12, 8, 26);
    k.box = function (w, h, d, r) {
      r = Math.min(r == null ? 0.06 : r, w / 2.2, h / 2.2, d / 2.2); var s = new T.Shape(), x = w / 2 - r, y = h / 2 - r;
      s.moveTo(-x, -y); s.lineTo(x, -y); s.lineTo(x, y); s.lineTo(-x, y); s.closePath();
      var g = new T.ExtrudeGeometry(s, { depth: d - 2 * r, bevelEnabled: true, bevelSize: r, bevelThickness: r, bevelSegments: 2, steps: 1 }); g.translate(0, 0, -(d - 2 * r) / 2); return g;
    };
    k.star = function (r, d) { var s = new T.Shape(); for (var i = 0; i < 10; i++) { var a = Math.PI / 2 + i * Math.PI / 5, q = i % 2 ? r * 0.45 : r; s[i ? 'lineTo' : 'moveTo'](Math.cos(a) * q, Math.sin(a) * q); } s.closePath(); var g = new T.ExtrudeGeometry(s, { depth: d, bevelEnabled: true, bevelSize: r * 0.08, bevelThickness: r * 0.08, bevelSegments: 2 }); g.translate(0, 0, -d / 2); return g; };
    return k;
  }
  // a strip along a curve lying on the ground
  function strip(T, bag, curve, wide, y, color, from, to, n) {
    var last = null, up = new T.Vector3(0, 1, 0), side = new T.Vector3();
    for (var i = 0; i <= n; i++) {
      var u = from + (to - from) * i / n, p = curve.getPointAt(u), t = curve.getTangentAt(u); side.crossVectors(t, up).normalize().multiplyScalar(wide / 2);
      var a = [p.x - side.x, y, p.z - side.z], b = [p.x + side.x, y, p.z + side.z];
      if (last) { bag.tri(last[0], last[1], a, color); bag.tri(last[1], b, a, color); }
      last = [a, b];
    }
  }
  function light(ctx, night, size) {
    var T = ctx.THREE, s = ctx.scene; s.add(new T.HemisphereLight(night ? '#9db4ff' : '#ffffff', night ? '#1a2450' : '#b9d59a', night ? 1.35 : 1.7));
    var sun = new T.DirectionalLight(night ? '#c9d6ff' : '#fff1d6', night ? 1.5 : 2.5); sun.position.set(-6, 11, 9); s.add(sun); s.add(sun.target);
    var rim = new T.DirectionalLight(night ? '#ff8a9a' : '#cfe0ff', night ? 0.8 : 0.7); rim.position.set(8, 5, -8); s.add(rim);
    if (!ctx.small && !ctx.still) {
      ctx.renderer.shadowMap.enabled = true; ctx.renderer.shadowMap.type = T.PCFSoftShadowMap; sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.bias = -0.0008; sun.shadow.normalBias = 0.03; sun.shadow.radius = 4;
      var c = sun.shadow.camera; c.left = -size; c.right = size; c.top = size; c.bottom = -size; c.near = 1; c.far = 44;
    }
    return sun;
  }

  // ------------------------------------------------------------------ Pip, looking to the right
  function pip(k, outfit) {
    var T = k.T, g = new T.Group(), b = Bag(T), RED = '#d7263d', RD = '#a8172b', BLUE = '#2f5fe0', BD = '#1e44b8', NAVY = '#14204a', GOLD = '#ffc531', W = '#ffffff';
    b.add(k.ball, BLUE, [0, 0, 0], null, [1.08, 1, 0.94]).add(k.ball, W, [0.3, -0.38, 0], null, [0.76, 0.64, 0.76]);
    b.add(k.ball, RED, [-1.18, 0.12, 0.1], [0, 0.3, 0.45], [0.52, 0.2, 0.26]).add(k.ball, BD, [-1.14, -0.16, -0.1], [0, -0.3, 0.12], [0.5, 0.18, 0.24]);
    [[-0.12, 1.02, 0.5], [0.1, 1.08, 0.1], [0.3, 1.0, -0.35]].forEach(function (c) { b.add(k.ball, BD, [c[0], c[1], 0], [0, 0, c[2]], [0.13, 0.33, 0.12]); });
    [1, -1].forEach(function (z) {
      b.add(k.ball, W, [0.66, 0.34, z * 0.5], null, [0.3, 0.34, 0.24]).add(k.ball, NAVY, [0.81, 0.33, z * 0.58], null, [0.17, 0.2, 0.15]).add(k.ball, W, [0.93, 0.42, z * 0.62], null, 0.06);
      b.add(k.ball, '#ff9fb0', [0.72, -0.06, z * 0.63], null, [0.16, 0.09, 0.09]); b.add(k.cyl, '#f08400', [0.05, -1.08, z * 0.26], null, [0.05, 0.34, 0.05]).add(k.ball, '#f08400', [0.15, -1.26, z * 0.26], null, [0.18, 0.05, 0.1]);
    });
    b.add(k.cone, '#ff9f1a', [1.24, 0.17, 0], [0, 0, -Math.PI / 2], [0.17, 0.46, 0.24]);
    var hat = function (geo, c, p, r, s) { b.add(geo, c, p, r, s); };
    if (outfit === 'cowboy') { hat(k.cyl, '#b8742a', [0.02, 0.98, 0], [0, 0, 0.06], [1.05, 0.08, 0.9]); hat(k.ball, '#d18d3c', [0, 1.16, 0], null, [0.56, 0.44, 0.5]); hat(k.cyl, RED, [0, 1.06, 0], null, [0.57, 0.12, 0.51]); }
    else if (outfit === 'beret') { hat(k.ball, NAVY, [-0.12, 1.0, 0], [0, 0, 0.22], [0.78, 0.24, 0.7]); hat(k.ball, NAVY, [-0.16, 1.26, 0], null, 0.07); }
    else if (outfit === 'tophat') { hat(k.cyl, NAVY, [0, 0.98, 0], null, [0.82, 0.07, 0.74]); hat(k.cyl, NAVY, [0, 1.36, 0], null, [0.5, 0.74, 0.46]); hat(k.cyl, RED, [0, 1.1, 0], null, [0.52, 0.16, 0.48]); }
    else if (outfit === 'crown') { hat(k.cyl, GOLD, [0, 1.06, 0], null, [0.54, 0.26, 0.5]); for (var i = 0; i < 7; i++) { var a = i / 7 * Math.PI * 2; hat(k.cone, GOLD, [Math.cos(a) * 0.48, 1.32, Math.sin(a) * 0.44], null, [0.13, 0.32, 0.13]); hat(k.ball, i % 2 ? RED : BLUE, [Math.cos(a) * 0.55, 1.08, Math.sin(a) * 0.51], null, 0.06); } }
    else if (outfit === 'headphones') { hat(k.tor, NAVY, [0.02, 0.18, 0], [0, 0, 0], [1.0, 1.02, 0.7]); [1, -1].forEach(function (z) { hat(k.cyl, RED, [0.02, 0.2, z * 0.92], [Math.PI / 2, 0, 0], [0.32, 0.2, 0.32]); }); }
    else if (outfit === 'shades') { [1, -1].forEach(function (z) { hat(k.ball, NAVY, [0.83, 0.35, z * 0.5], null, [0.2, 0.24, 0.34]); }); hat(k.cyl, NAVY, [0.98, 0.42, 0], [Math.PI / 2, 0, 0], [0.05, 0.5, 0.05]); }
    else if (outfit === 'cape') { hat(k.ball, RED, [-0.66, -0.28, 0], [0, 0, 0.32], [0.5, 1.0, 0.86]); hat(k.tor, GOLD, [0.08, -0.12, 0], [Math.PI / 2, 0.1, 0], [0.98, 0.9, 0.9]); }
    else if (outfit === 'bowtie') { [1, -1].forEach(function (z) { hat(k.cone, RED, [0.9, -0.3, z * 0.2], [z * Math.PI / 2, 0, 0], [0.17, 0.32, 0.12]); }); hat(k.ball, RD, [0.92, -0.3, 0], null, 0.1); }
    if (!outfit || outfit === 'scarf') { hat(k.tor, RED, [0.04, -0.16, 0], [Math.PI / 2, 0.2, 0], [1.0, 0.93, 1.3]); hat(k.ball, RD, [-0.36, -0.52, 0.86], [0, 0, 0.35], [0.15, 0.4, 0.08]); }
    g.add(b.mesh(k.paint));
    var jaw = Bag(T).add(k.cone, '#f08400', [0.2, 0, 0], [0, 0, -Math.PI / 2], [0.11, 0.38, 0.2]).mesh(k.paint); jaw.position.set(1.0, 0.03, 0); g.add(jaw);
    var wings = [1, -1].map(function (z) { var w = Bag(T).add(k.ball, RED, [-0.12, -0.34, 0], [0, 0, 0.25], [0.44, 0.6, 0.1]).add(k.ball, RD, [-0.24, -0.6, z * 0.03], [0, 0, 0.35], [0.26, 0.4, 0.08]).mesh(k.paint); w.position.set(-0.1, 0.22, z * 0.9); g.add(w); return w; });
    g.pose = function (t, sing, fast) { var f = Math.sin(t * (fast ? 15 : 6)); wings.forEach(function (w, i) { w.rotation.x = (i ? 1 : -1) * (0.55 + 0.5 * f); }); jaw.rotation.z = sing ? -0.55 - 0.12 * Math.sin(t * 9) : -0.04; };
    g.pose(0, false, false); return g;
  }
  function van(k) {
    var T = k.T, b = Bag(T), g = new T.Group();
    b.add(k.box(2.5, 0.72, 1.14, 0.12), '#c8102e', [0, 0.72, 0]).add(k.box(2.2, 0.66, 1.06, 0.14), '#fff6ea', [-0.1, 1.32, 0]).add(k.box(2.0, 0.1, 0.94, 0.04), '#2f5fe0', [-0.1, 1.7, 0]);
    [-0.72, -0.06, 0.58].forEach(function (x) { b.add(k.box(0.46, 0.34, 1.09, 0.04), '#9ed2f5', [x, 1.34, 0]); }); b.add(k.box(0.08, 0.36, 0.84, 0.03), '#9ed2f5', [0.99, 1.32, 0]);
    [0.36, -0.36].forEach(function (z) { b.add(k.ball, '#ffe79a', [1.26, 0.78, z], null, [0.06, 0.12, 0.12]); }); b.add(k.box(0.1, 0.12, 1.08, 0.04), '#dfe5f2', [1.27, 0.48, 0]);
    [[-0.78, 0.55], [0.78, 0.55], [-0.78, -0.55], [0.78, -0.55]].forEach(function (w) { b.add(k.cyl, '#1d2238', [w[0], 0.34, w[1]], [Math.PI / 2, 0, 0], [0.33, 0.2, 0.33]).add(k.cyl, '#eef2fb', [w[0], 0.34, w[1] * 1.03], [Math.PI / 2, 0, 0], [0.16, 0.22, 0.16]); });
    g.add(b.mesh(k.paint)); return g;
  }

  // ------------------------------------------------------------------ the eight cities (about four units wide)
  function palm(k, b, x, z, h) { b.add(k.cyl, '#8a5a2b', [x, h / 2, z], [0, 0, 0.06], [0.09, h, 0.09]); for (var i = 0; i < 7; i++) { var a = i / 7 * 6.283; b.add(k.ball, i % 2 ? '#4f9a55' : '#5fb35a', [x + Math.cos(a) * 0.46, h - 0.08, z + Math.sin(a) * 0.46], [0, -a, -0.42], [0.58, 0.06, 0.16]); } }
  function windows(k, b, x, y0, z, w, h, c) { for (var i = 0; i < w; i++) for (var j = 0; j < h; j++) if ((i * 7 + j * 5) % 4) b.add(k.box(0.13, 0.17, 0.05, 0.01), c, [x + (i - (w - 1) / 2) * 0.25, y0 + j * 0.34, z]); }
  var CITY = {
    ny: function (k, b) {
      [[-1.5, 2.3, '#6f8bd8'], [-0.62, 3.5, '#4c6bc6'], [0.3, 2.7, '#8aa2e4'], [1.2, 1.9, '#5d7bd0']].forEach(function (d, i) { b.add(k.box(0.8, d[1], 0.8, 0.05), d[2], [d[0], d[1] / 2, -0.2 * (i % 2)]); windows(k, b, d[0], 0.5, 0.41 - 0.2 * (i % 2), 3, Math.floor((d[1] - 0.6) / 0.34), '#ffd76a'); });
      b.add(k.box(0.5, 0.5, 0.5, 0.04), '#4c6bc6', [-0.62, 3.7, -0.2]).add(k.cone, '#c8102e', [-0.62, 4.4, -0.2], null, [0.09, 1.0, 0.09]);
      b.add(k.cyl, '#8a5a2b', [1.2, 2.25, 0], null, [0.24, 0.42, 0.24]).add(k.cone, '#c8102e', [1.2, 2.58, 0], null, [0.29, 0.26, 0.29]);
    },
    na: function (k, b) {
      b.add(k.box(1.9, 1.2, 1.2, 0.05), '#c8102e', [-0.95, 0.6, -0.4]).add(k.box(1.45, 1.45, 1.1, 0.05), '#e8485b', [-0.95, 1.16, -0.4], [0, 0, Math.PI / 4], [1, 1, 1]).add(k.box(0.6, 0.8, 0.06, 0.02), '#fff', [-0.95, 0.42, 0.24]);
      b.add(k.cyl, '#d8913e', [1.1, 0.95, 0.25], [Math.PI / 2, 0, 0], [0.84, 0.32, 0.84]).add(k.cyl, '#d8913e', [1.02, 1.95, 0.25], [Math.PI / 2, 0, 0], [0.62, 0.32, 0.62]).add(k.cyl, '#5a3510', [1.06, 1.45, 0.42], [Math.PI / 2, 0, 0], [0.27, 0.03, 0.27]);
      b.add(k.box(0.22, 1.7, 0.16, 0.03), '#5a3510', [0.94, 3.0, 0.32], [0, 0, 0.06]).add(k.box(0.36, 0.5, 0.18, 0.05), '#7a4a18', [0.86, 4.0, 0.32], [0, 0, 0.06]).add(k.box(0.44, 0.1, 0.08, 0.02), '#5a3510', [1.13, 0.82, 0.44]);
    },
    no: function (k, b) {
      b.add(k.box(2.3, 2.3, 1.1, 0.05), '#f0a48a', [-0.7, 1.15, -0.3]).add(k.box(2.5, 0.14, 1.5, 0.04), '#7b3f58', [-0.7, 1.24, -0.1]).add(k.box(2.5, 0.2, 1.4, 0.05), '#7b3f58', [-0.7, 2.38, -0.2]);
      for (var i = 0; i < 9; i++) b.add(k.cyl, '#2a2f4f', [-1.86 + i * 0.29, 1.5, 0.6], null, [0.025, 0.42, 0.025]); b.add(k.box(2.45, 0.06, 0.06, 0.02), '#2a2f4f', [-0.7, 1.72, 0.6]);
      [-1.4, -0.7, 0].forEach(function (x) { b.add(k.box(0.36, 0.7, 0.06, 0.02), '#3aa58a', [x, 1.82, 0.27]).add(k.box(0.36, 0.76, 0.06, 0.02), '#2a5fd0', [x, 0.48, 0.27]); });
      b.add(k.cone, '#f2b632', [1.62, 2.55, 0.3], [Math.PI, 0, 0], [0.62, 0.9, 0.62]).add(k.cyl, '#f2b632', [1.62, 1.5, 0.3], null, [0.1, 1.9, 0.1]).add(k.tor, '#f2b632', [1.32, 1.05, 0.3], null, [0.34, 0.6, 0.8]);
      [0, 1, 2].forEach(function (i) { b.add(k.cyl, '#fff3cf', [1.12, 1.0 + i * 0.22, 0.5], [Math.PI / 2, 0, 0], [0.08, 0.24, 0.08]); });
    },
    ch: function (k, b) {
      b.add(k.box(0.95, 2.4, 0.9, 0.05), '#33406f', [-0.3, 1.2, 0]).add(k.box(0.72, 1.3, 0.7, 0.05), '#3d4c82', [-0.3, 3.0, 0]).add(k.cyl, '#eef2fb', [-0.5, 4.1, 0], null, [0.04, 0.95, 0.04]).add(k.cyl, '#eef2fb', [-0.1, 4.0, 0], null, [0.04, 0.75, 0.04]); windows(k, b, -0.3, 0.5, 0.46, 3, 6, '#bfe3ff');
      b.add(k.box(0.9, 1.7, 0.8, 0.05), '#5bb1d8', [-1.4, 0.85, 0.05]).add(k.box(0.86, 2.2, 0.8, 0.05), '#7f8fc4', [0.8, 1.1, -0.1]); windows(k, b, 0.8, 0.5, 0.31, 3, 4, '#ffd76a');
      for (var i = 0; i < 5; i++) b.add(k.cyl, '#8b98c4', [-1.6 + i * 0.95, 0.45, 1.05], null, [0.05, 0.9, 0.05]); b.add(k.box(4.2, 0.12, 0.44, 0.03), '#6c7894', [0.3, 0.94, 1.05]); b.add(k.box(1.5, 0.46, 0.4, 0.08), '#e9eefc', [0.4, 1.24, 1.05]).add(k.box(1.3, 0.16, 0.42, 0.03), '#2f5fe0', [0.4, 1.3, 1.05]);
    },
    de: function (k, b) {
      b.add(k.box(2.2, 1.3, 1, 0.05), '#a9b4cc', [-0.6, 0.65, -0.6]); [-1.3, -0.6, 0.1].forEach(function (x) { b.add(k.box(0.5, 0.5, 0.96, 0.03), '#7e8cab', [x, 1.32, -0.6], [0, 0, Math.PI / 4]); }); b.add(k.cyl, '#c8573f', [0.72, 1.3, -0.7], null, [0.15, 2.6, 0.15]).add(k.cyl, '#fff', [0.72, 2.4, -0.7], null, [0.16, 0.24, 0.16]);
      b.add(k.cyl, '#6c7894', [1.55, 1.15, -0.2], [Math.PI / 2, 0, 0], [0.82, 0.26, 0.82]).add(k.cyl, '#dfe5f2', [1.55, 1.15, -0.2], [Math.PI / 2, 0, 0], [0.32, 0.3, 0.32]); for (var i = 0; i < 9; i++) { var a = i / 9 * 6.283; b.add(k.box(0.3, 0.3, 0.26, 0.04), '#6c7894', [1.55 + Math.cos(a) * 0.9, 1.15 + Math.sin(a) * 0.9, -0.2], [0, 0, a]); }
      b.add(k.box(1.9, 0.36, 0.8, 0.12), '#2f5fe0', [-0.5, 0.42, 0.75]).add(k.box(1.0, 0.36, 0.7, 0.14), '#bfe3ff', [-0.6, 0.72, 0.75]); [-1.1, 0.1].forEach(function (x) { b.add(k.cyl, '#1d2238', [x, 0.24, 1.16], [Math.PI / 2, 0, 0], [0.24, 0.12, 0.24]).add(k.cyl, '#fff', [x, 0.24, 1.18], [Math.PI / 2, 0, 0], [0.13, 0.12, 0.13]); });
    },
    gc: function (k, b) {
      function mesa(x, z, s, n) { for (var i = 0; i < n; i++) b.add(k.low, ['#c4582e', '#e8915f', '#d9774b', '#f0b083'][i % 4], [x, (i + 0.5) * 0.5 * s, z], [0, i * 0.4, 0], [(1.15 - i * 0.12) * s, 0.5 * s, (0.95 - i * 0.1) * s]); }
      mesa(-0.9, -0.5, 1.25, 5); mesa(1.15, -0.7, 1, 6); mesa(0.35, 0.35, 0.62, 3);
      [[-1.9, 0.9, 1], [1.75, 0.8, 0.75]].forEach(function (c) { var s = c[2]; b.add(k.ball, '#4f9a55', [c[0], 0.62 * s, c[1]], null, [0.17 * s, 0.66 * s, 0.17 * s]).add(k.ball, '#4f9a55', [c[0] + 0.3 * s, 0.76 * s, c[1]], null, [0.11 * s, 0.3 * s, 0.11 * s]).add(k.ball, '#4f9a55', [c[0] + 0.18 * s, 0.55 * s, c[1]], null, [0.2 * s, 0.09 * s, 0.09 * s]); });
    },
    lv: function (k, b) {
      b.add(k.box(1.1, 2.6, 0.9, 0.06), '#e07a5f', [-1.45, 1.3, -0.5]); windows(k, b, -1.45, 0.6, -0.03, 3, 6, '#fff3cf'); b.add(k.box(1.0, 1.7, 0.8, 0.06), '#b05fc0', [1.6, 0.85, -0.6]); windows(k, b, 1.6, 0.5, -0.18, 3, 4, '#ffd76a');
      [-0.45, 0.45].forEach(function (x) { b.add(k.cyl, '#9aa3b8', [x + 0.1, 1.2, 0.2], null, [0.07, 2.4, 0.07]); }); b.add(k.box(1.75, 1.05, 0.22, 0.1), '#e0457b', [0.1, 2.6, 0.2], [0, 0, 0.03]).add(k.box(1.45, 0.76, 0.26, 0.08), '#fff6ea', [0.1, 2.6, 0.2], [0, 0, 0.03]).add(k.star(0.5, 0.14), '#ffc531', [0.1, 3.52, 0.2]);
      for (var i = 0; i < 9; i++) b.add(k.ball, '#ffd76a', [-0.66 + i * 0.19, 3.08, 0.36], null, 0.055).add(k.ball, '#ffd76a', [-0.66 + i * 0.19, 2.12, 0.36], null, 0.055); [0, 1, 2].forEach(function (i) { b.add(k.ball, ['#c8102e', '#2f5fe0', '#c8102e'][i], [-0.3 + i * 0.4, 2.6, 0.36], null, [0.14, 0.14, 0.04]); }); palm(k, b, 0.95, 0.9, 1.5);
    },
    hw: function (k, b) {
      b.add(k.ball, '#8fbf6b', [0.2, -0.3, -1.2], null, [2.6, 2.1, 1.2]); palm(k, b, -1.75, 0.5, 2.7); palm(k, b, -1.15, 0.9, 1.9); palm(k, b, 1.95, 0.6, 2.3);
      b.add(k.cyl, '#2a2f4f', [0.45, 1.15, 0.35], [Math.PI / 2, 0, 0], [0.95, 0.24, 0.95]).add(k.cyl, '#8b98c4', [0.45, 1.15, 0.36], [Math.PI / 2, 0, 0], [0.8, 0.26, 0.8]); for (var i = 0; i < 5; i++) { var a = i / 5 * 6.283; b.add(k.cyl, '#2a2f4f', [0.45 + Math.cos(a) * 0.48, 1.15 + Math.sin(a) * 0.48, 0.38], [Math.PI / 2, 0, 0], [0.2, 0.27, 0.2]); }
      b.add(k.star(0.62, 0.18), '#ffc531', [0.45, 2.75, 0.2]); b.add(k.cyl, '#fff', [0.45, 0.1, 0.35], null, [0.8, 0.2, 0.5]);
    }
  };
  var GROUND = { ny: '#9fc98a', na: '#86c878', no: '#a7cf86', ch: '#93c993', de: '#a3c492', gc: '#e9b483', lv: '#f0cf8e', hw: '#a5cf80' };

  // ------------------------------------------------------------------ the landing scene
  function pipeGeo(T, h, r) { return new T.LatheGeometry([[0, 0], [r * 0.42, 0], [r * 0.5, 0.05], [r * 0.96, r * 1.25], [r, r * 1.4], [r, h - 0.05], [r * 0.97, h], [r * 0.86, h], [r * 0.84, h - 0.3], [0, h - 0.3]].map(function (p) { return new T.Vector2(p[0], p[1]); }), 26); }
  PPN.hero = function (el, o) {
    var base = 60, cur = -1, voice = 0, heard = [], micOn = false, stage = null, S = null, lastVoice = 0;
    var X = function (p) { return -3.7 + p * 1.057; }, H = function (p) { return 0.95 + p * 0.29; };   // p = position on the scale, 0 to 7
    function pos(rel) { for (var i = 0; i < 7; i++) if (rel <= REL[i + 1]) return i + Math.max(-0.4, (rel - REL[i]) / (REL[i + 1] - REL[i])); return 7 + Math.min(0.4, (rel - 12) / 2); }
    var still = el.querySelector('.ppn-still-pip');
    function place(p) { if (still) still.setAttribute('transform', 'translate(' + (71 + p * 58) + ' ' + (196 - p * 13.5) + ') scale(.62)'); }
    function build(ctx) {
      var T = ctx.THREE, k = kit(T), night = dark(), sc = ctx.scene, b = Bag(T); light(ctx, night, 11);
      var wide = el.clientWidth > 900, cam = ctx.camera;
      function frameIt(w, h) { wide = w > 900; var a = w / h; if (wide) { cam.position.set(-3.1, 3.1, 14); cam.lookAt(-3.1, 2.75, 0); } else { cam.position.set(0, 3.2, Math.max(10.4, 9.4 / a + 3.2)); cam.lookAt(0, 1.75, 0); } cam.updateMatrixWorld(); }
      frameIt(el.clientWidth, el.clientHeight);
      // land: a wide meadow, hills behind it, the road from the front to the horizon
      var green = night ? '#2c5a55' : '#8fce7c', g2 = night ? '#24504f' : '#76bd70', g3 = night ? '#1e4550' : '#5fab6d';
      b.add(new T.CylinderGeometry(40, 40, 0.4, 48), green, [0, -0.2, -14]);
      [[-13, -15, 7, 2.6, g2], [-3, -18, 9, 3.4, g3], [8, -16, 8, 2.8, g2], [18, -18, 8, 3.8, g3], [-23, -18, 8, 3.6, g3]].forEach(function (h) { b.add(k.ball, h[4], [h[0], -0.4, h[1]], null, [h[2], h[3], 3.6]); });
      var road = new T.CatmullRomCurve3([[-13, 5.4], [-7, 4.3], [-1, 3.8], [5.2, 3.1], [8.2, -0.4], [4.4, -4.4], [0.4, -7.2], [2.2, -11.4], [5, -14.4]].map(function (p) { return new T.Vector3(p[0], 0, p[1]); }));
      strip(T, b, road, 1.9, 0.02, night ? '#1a2550' : '#fff6e3', 0, 1, 90); strip(T, b, road, 1.62, 0.035, night ? '#334477' : '#3a4a7c', 0, 1, 90);
      for (var d = 0; d < 34; d++) strip(T, b, road, 0.09, 0.05, '#ffd76a', d / 34, d / 34 + 0.014, 2);
      for (var t = 0; t < 26; t++) { var a = t * 2.4, tx = Math.cos(a) * (9 + t * 0.6) + 2, tz = -5 - Math.abs(Math.sin(a)) * 8; if (Math.abs(tx - 3) < 3.6 && tz > -8) continue; b.add(k.cyl, '#8a5a2b', [tx, 0.25, tz], null, [0.09, 0.5, 0.09]).add(k.cone, t % 3 ? g3 : g2, [tx, 1.0, tz], null, [0.5, 1.3, 0.5]); }
      var land = b.mesh(k.paint); land.castShadow = false; sc.add(land);
      [['ny', -2.7, -9.6, 0.8, 0.25], ['gc', 11.6, -7.6, 1.05, -0.3], ['hw', 6.4, -10.8, 0.72, -0.1], ['na', -14.6, -8.4, 0.85, 0.35]].forEach(function (c) { var q = Bag(T); CITY[c[0]](k, q); var m = q.mesh(k.paint); m.position.set(c[1], 0, c[2]); m.scale.setScalar(c[3]); m.rotation.y = c[4]; sc.add(m); });
      // the pipes
      var pipes = REL.map(function (_, i) {
        var h = H(i), m = new T.MeshStandardMaterial({ color: ['#d7263d', '#fff8ec', '#2f5fe0'][i % 3], roughness: 0.34, metalness: 0.12 }), g = new T.Group(), body = new T.Mesh(pipeGeo(T, h, 0.36), m); body.castShadow = body.receiveShadow = true; body.userData.i = i; g.add(body);
        var trim = Bag(T).add(k.cyl, '#ffc531', [0, 0.52, 0], null, [0.375, 0.05, 0.375]).add(k.ball, '#14204a', [0, 0.68, 0.24], null, [0.2, 0.13, 0.16]).add(k.box(0.44, 0.05, 0.1, 0.02), '#ffc531', [0, 0.83, 0.35]).mesh(k.paint); g.add(trim);   // the mouth of an organ pipe
        g.position.set(X(i), 0, 0.1 * Math.abs(i - 3.5) - 0.3); sc.add(g); ctx.pickables.push(body); return { m: m, base: m.color.clone(), glow: 0, body: body, g: g };
      });
      var gold = new T.Color('#ffc531'), bird = pip(k, o.outfit); bird.scale.setScalar(0.52); bird.rotation.y = -0.5; sc.add(bird);
      var car = van(k); car.scale.setScalar(0.6); sc.add(car); var vu = 0.13, vt = 0.13;
      var stars = [], sg = k.star(0.13, 0.05), sm = new T.MeshStandardMaterial({ color: '#ffc531', roughness: 0.4, emissive: '#ffa800', emissiveIntensity: 0.35 });
      for (var i = 0; i < 14; i++) { var st = new T.Mesh(sg, sm); st.visible = false; sc.add(st); stars.push({ m: st, life: 0, v: new T.Vector3() }); }
      var px = X(2), py = H(2) + 1.2, si = 0;
      S = {
        burst: function (i) { for (var n = 0; n < 5; n++) { var s = stars[si++ % stars.length]; s.life = 1; s.m.visible = true; s.m.position.set(X(i), H(i) + 0.15, 0.2); s.v.set((Math.random() - 0.5) * 2.6, 2.2 + Math.random() * 1.8, Math.random() * 1.4); } },
        go: function () { vt += 0.035; },
        toScreen: function (i) { var v = new T.Vector3(X(i), H(i) * 0.6, 0).project(cam); return (v.x + 1) / 2 * el.clientWidth; }
      };
      function put(t, dt, snap) {
        var p = voice || cur >= 0 ? (voice ? pos(voice - base) : cur) : 2, tx = X(p), ty = H(p) + 1.05, near = Math.round(Math.max(0, Math.min(7, p))), k2 = snap ? 1 : 1 - Math.exp(-dt * 11);
        px += (tx - px) * k2; py += (ty - py) * k2; bird.position.set(px, py + (snap ? 0 : Math.sin(t * 2.4) * 0.06), 0.35); bird.rotation.z = snap ? 0 : Math.max(-0.35, Math.min(0.35, (ty - py) * 0.6));
        var singing = voice > 0 || (cur >= 0 && performance.now() - lastVoice < 900); bird.pose(snap ? 0.1 : t, singing, singing);
        pipes.forEach(function (q, i) { var on = singing && i === near && (!voice || Math.abs(p - near) < 0.32); q.glow += ((on ? 1 : 0) - q.glow) * (snap ? 1 : Math.min(1, dt * 12)); q.m.color.copy(q.base).lerp(gold, q.glow); q.m.emissive.copy(gold).multiplyScalar(q.glow * 0.25); q.body.scale.set(1 + q.glow * 0.05, 1, 1 + q.glow * 0.05); });
        vu += (vt - vu) * (snap ? 1 : Math.min(1, dt * 2.5)); if (vu > 0.93) { vu = 0.02; vt = 0.1; } var c = road.getPointAt(vu), n = road.getTangentAt(vu); car.position.set(c.x, 0.04 + (snap ? 0 : Math.abs(Math.sin(t * 7)) * 0.015), c.z); car.rotation.y = Math.atan2(-n.z, n.x);
        stars.forEach(function (s) { if (s.life <= 0) return; s.life -= dt * 1.1; s.v.y -= dt * 5; s.m.position.addScaledVector(s.v, dt); s.m.rotation.y += dt * 5; s.m.scale.setScalar(Math.max(0.01, s.life)); if (s.life <= 0) s.m.visible = false; });
      }
      return { frame: function (t, dt) { if (micOn) listen(t); put(t, dt, ctx.still); }, resize: function (w, h) { frameIt(w, h); }, dispose: function () { S = null; } };
    }
    // the visitor's own voice: the first steady note becomes "mi", so a low and a high voice both start in the middle
    function listen(t) {
      var m = root.PP.mic.read(t).midi || 0;
      if (m) { heard.push(m); if (heard.length === 12) { var s = heard.slice().sort(function (a, b) { return a - b; }); base = Math.round(s[6]) - 4; } if (heard.length < 12) m = 0; else { while (m - base > 14) base += 12; while (m - base < -2) base -= 12; } }
      voice = m; if (m) { lastVoice = performance.now(); var p = pos(m - base), i = Math.round(Math.max(0, Math.min(7, p))); if (i !== cur && Math.abs(p - i) < 0.3) { cur = i; if (S) { S.burst(i); S.go(); } } place(p); }
      if (o.onVoice && (!listen.t || t - listen.t > 0.12)) { listen.t = t; o.onVoice(m, m ? root.PP.letter(m) : ''); }
    }
    var api = {
      note: function (i, silent) { i = Math.max(0, Math.min(7, i)); var again = i === cur && silent; cur = i; lastVoice = performance.now(); if (!again) { if (!silent) { root.PP.audio.stopAll(); root.PP.audio.play(60 + REL[i], 0.8); } if (S) { S.burst(i); S.go(); } } place(i); if (stage) stage.redraw(); if (o.onNote) o.onNote(i, 60 + REL[i], NAMES[i]); },
      step: function (d) { api.note((cur < 0 ? 2 : cur) + d); },
      at: function () { return cur; },
      mic: function () { return root.PP.mic.start().then(function (r) { micOn = r === true; heard = []; if (micOn && root.ND && root.ND.calm()) { (function tick() { if (!micOn) return; listen(performance.now() / 1000); if (stage) stage.redraw(); setTimeout(tick, 60); })(); } return r; }); },
      stop: function () { micOn = false; voice = 0; root.PP.mic.stop(); root.PP.audio.stopAll(); mo.disconnect(); off(); if (stage) stage.dispose(); stage = null; }
    };
    var down = false, moved = -1;
    function which(e) { var r = el.getBoundingClientRect(), x = e.clientX - r.left, best = 0, bd = 1e9, z = Math.min(r.width / 560, r.height / 330); for (var i = 0; i < 8; i++) { var q = Math.abs((S ? S.toScreen(i) : r.width / 2 + (71 + i * 58 - 280) * z) - x); if (q < bd) { bd = q; best = i; } } return bd < 90 ? best : -1; }
    function onDown(e) { if (e.target.closest('a,button,input')) return; var i = which(e); if (i < 0) return; down = true; moved = i; api.note(i); }
    function onMove(e) { if (!down) return; var i = which(e); if (i >= 0 && i !== moved) { moved = i; api.note(i); } }
    function onUp() { down = false; }
    function off() { el.removeEventListener('pointerdown', onDown); root.removeEventListener('pointermove', onMove); root.removeEventListener('pointerup', onUp); root.removeEventListener('pointercancel', onUp); }
    el.addEventListener('pointerdown', onDown); root.addEventListener('pointermove', onMove); root.addEventListener('pointerup', onUp); root.addEventListener('pointercancel', onUp);
    function mount() { if (root.ND) stage = root.ND.stage(el, { fov: 34, build: build }); }
    var shade = dark(), mo = new MutationObserver(function () { if (dark() !== shade) { shade = dark(); mount(); } });
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    place(2); mount(); return api;
  };

  // ------------------------------------------------------------------ the trip: a real road through the eight cities
  PPN.drive = function (el, o) {
    var data = null, stage = null, S = null, GAP = 8.6;
    function build(ctx) {
      var T = ctx.THREE, k = kit(T), night = dark(), sc = ctx.scene, b = Bag(T), sun = light(ctx, night, 15), cam = ctx.camera, N = data.cities.length;
      var pts = [new T.Vector3(-12, 0, 1.6)]; for (var i = 0; i < N; i++) { pts.push(new T.Vector3(i * GAP - 2.2, 0, 2.2 + (i % 2) * 0.9), new T.Vector3(i * GAP + 2.2, 0, 2.6 - (i % 2) * 0.5)); } pts.push(new T.Vector3(N * GAP + 4, 0, 1.4));
      var road = new T.CatmullRomCurve3(pts), L = 640, xs = []; for (i = 0; i <= L; i++) xs.push(road.getPointAt(i / L).x);
      function uAt(x) { for (var j = 1; j <= L; j++) if (xs[j] >= x) return (j - 1 + (x - xs[j - 1]) / (xs[j] - xs[j - 1])) / L; return 1; }
      function stopX(c, s) { return c * GAP - 3 + s * 1.5; }
      var mid = (N - 1) * GAP / 2, green = night ? '#27524f' : '#8fce7c'; b.add(k.box(N * GAP + 60, 0.4, 40, 0.1), green, [mid, -0.2, -8]);
      for (i = 0; i < N + 4; i++) b.add(k.ball, i % 2 ? (night ? '#1f4650' : '#6db670') : (night ? '#245150' : '#7ec275'), [(i - 2) * GAP * 0.95 + 3, -0.5, -9 - (i % 3)], null, [6.2, 2.2 + (i * 7 % 4) * 0.45, 2.6]);
      data.cities.forEach(function (c, ci) { b.add(k.cyl, night ? new T.Color(GROUND[c.key]).multiplyScalar(0.42) : GROUND[c.key], [ci * GAP, 0.012, -0.2], null, [3.9, 0.03, 2.7]); });
      strip(T, b, road, 1.7, 0.05, night ? '#1a2550' : '#fff6e3', 0, 1, 260); strip(T, b, road, 1.44, 0.065, night ? '#334477' : '#3a4a7c', 0, 1, 260); for (i = 0; i < 110; i++) strip(T, b, road, 0.09, 0.08, '#ffd76a', i / 110, i / 110 + 0.0045, 2);
      var land = b.mesh(k.paint); land.castShadow = false; sc.add(land);
      var cities = data.cities.map(function (c, ci) {
        var q = Bag(T); (CITY[c.key] || CITY.ny)(k, q); var m = q.mesh(k.paint); m.position.set(ci * GAP, 0.02, -0.4); m.userData.key = c.key; sc.add(m); ctx.pickables.push(m); return m;
      });
      // name boards on posts
      data.cities.forEach(function (c, ci) {
        var cv = document.createElement('canvas'); cv.width = 512; cv.height = 128; var g = cv.getContext('2d'); g.fillStyle = '#c8102e'; g.fillRect(0, 0, 512, 128); g.fillStyle = '#ffffff'; g.fillRect(9, 9, 494, 110); g.fillStyle = '#14204a'; g.font = '400 66px "Lilita One", Nunito, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(c.city, 256, 68, 470);
        var tex = new T.CanvasTexture(cv); tex.colorSpace = T.SRGBColorSpace; tex.anisotropy = 4; var s = new T.Mesh(new T.PlaneGeometry(2.5, 0.62), new T.MeshBasicMaterial({ map: tex })); s.position.set(ci * GAP - 2.3, 1.42, 1.2); s.rotation.y = 0.12; s.userData.key = c.key; sc.add(s); ctx.pickables.push(s);
        var p = Bag(T).add(k.cyl, '#9aa3b8', [ci * GAP - 2.3, 0.56, 1.15], null, [0.05, 1.12, 0.05]).mesh(k.paint); sc.add(p);
      });
      // one little pipe a stop: gold = passed, red = open, grey = still ahead
      var total = N * 5, pg = pipeGeo(T, 0.7, 0.16), pm = new T.MeshStandardMaterial({ roughness: 0.4, metalness: 0.1 }), pipes = new T.InstancedMesh(pg, pm, total), mt = new T.Matrix4(); pipes.castShadow = true; sc.add(pipes);
      function stops() { data.cities.forEach(function (c, ci) { c.stops.forEach(function (st, si) { var u = uAt(stopX(ci, si)), p = road.getPointAt(u), boss = si === 4 ? 1.5 : 1; mt.makeScale(boss, boss, boss); mt.setPosition(p.x, 0.04, p.z - 1.15); pipes.setMatrixAt(ci * 5 + si, mt); pipes.setColorAt(ci * 5 + si, new T.Color(st > 0 ? '#ffc531' : st === 0 ? '#d7263d' : night ? '#53618f' : '#b3bdd6')); }); }); pipes.instanceMatrix.needsUpdate = true; if (pipes.instanceColor) pipes.instanceColor.needsUpdate = true; }
      stops();
      var car = van(k), bird = pip(k, data.outfit); car.scale.setScalar(0.62); bird.scale.setScalar(0.62); bird.position.set(-0.1, 2.42, 0); bird.rotation.y = -0.35; car.add(bird); sc.add(car);
      var seen = 0; try { seen = +root.localStorage.getItem('powerpipes.van') || 0; } catch (e) {}
      function here() { return uAt(stopX(data.at[0], data.at[1])); }
      var u = seen > 0 && seen < here() && here() - seen < 0.2 ? seen : here(), fx = data.chosen * GAP;
      function aim(w, h) { var a = w / h, z = a > 2.2 ? 11.5 : a > 1.3 ? 13 : 15; cam.userData.z = z; }
      aim(el.clientWidth, el.clientHeight);
      S = { update: stops };
      return {
        frame: function (t, dt) {
          var goal = here(), still = ctx.still; u += still ? goal - u : (goal - u) * Math.min(1, dt * 1.1); if (Math.abs(goal - u) < 0.0004 && u !== goal) { u = goal; try { root.localStorage.setItem('powerpipes.van', String(goal)); } catch (e) {} }
          var p = road.getPointAt(u), n = road.getTangentAt(u); car.position.set(p.x, 0.07 + (still ? 0 : Math.abs(Math.sin(t * 6)) * 0.012), p.z); car.rotation.y = Math.atan2(-n.z, n.x); bird.pose(still ? 0.1 : t, false, Math.abs(goal - u) > 0.002);
          var tx = data.chosen * GAP; fx += still ? tx - fx : (tx - fx) * Math.min(1, dt * 3.2); cam.position.set(fx + 0.4, 5.0, cam.userData.z); cam.lookAt(fx, 1.25, 0); sun.position.set(fx - 6, 11, 9); sun.target.position.set(fx, 0, 0);
          cities.forEach(function (m, i) { var s = i === data.chosen ? 1.06 : 1; m.scale.setScalar(still ? s : m.scale.x + (s - m.scale.x) * Math.min(1, dt * 6)); });
        },
        pick: function (m) { if (m.userData.key && o.onPick) o.onPick(m.userData.key); }, resize: aim, dispose: function () { S = null; }
      };
    }
    function mount() { if (root.ND && data) { var go = function () { if (data) stage = root.ND.stage(el, { fov: 36, build: build }); }; document.fonts && document.fonts.load ? document.fonts.load('400 66px "Lilita One"').then(go, go) : go(); } }
    var shade = dark(), mo = new MutationObserver(function () { if (dark() !== shade) { shade = dark(); mount(); } });
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    return {
      show: function (d) { var first = !data; data = typeof d === 'string' ? JSON.parse(d) : d; if (first) mount(); else { if (S) S.update(); if (stage) stage.redraw(); } },
      info: function () { var r = stage && stage.ctx && stage.ctx.renderer; return r ? r.info.render.calls : 0; },
      stop: function () { mo.disconnect(); data = null; if (stage) stage.dispose(); stage = null; }
    };
  };
})(window);
