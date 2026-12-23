/* Çizgi Yapı — temsili 3B görsel kitaplığı (three.js r128) */
'use strict';
const T = THREE;
const Q = new URLSearchParams(location.search);
const SLUG = Q.get('scene') || 'kis-bahcesi';
const VIEW = Q.get('view') || 'card';                 // card | hero
const W = +Q.get('w') || (VIEW === 'hero' ? 2000 : 1200);
const H = +Q.get('h') || (VIEW === 'hero' ? 1000 : 900);

/* ---- rastgele (tekrarlanabilir) ---- */
let _seed = 1234567;
function rnd() { _seed = (_seed * 1664525 + 1013904223) >>> 0; return _seed / 4294967296; }
function rr(a, b) { return a + (b - a) * rnd(); }

/* ---- renderer / sahne ---- */
const canvas = document.getElementById('c');
const renderer = new T.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(window.devicePixelRatio || 1);
renderer.setSize(W, H);
renderer.outputEncoding = T.sRGBEncoding;
renderer.toneMapping = T.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.9;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T.PCFSoftShadowMap;
const scene = new T.Scene();
const camera = new T.PerspectiveCamera(32, W / H, 0.1, 400);

/* ---- ortam yansıması (gökyüzü + yumuşak ışık kutuları) ---- */
function makeEnv(opt) {
  opt = opt || {};
  const s = new T.Scene();
  const c = document.createElement('canvas'); c.width = 1024; c.height = 512;
  const g = c.getContext('2d');
  const gr = g.createLinearGradient(0, 0, 0, 512);
  const top = opt.top || '#6f9fd6', mid = opt.mid || '#bcd3ea', hor = opt.hor || '#f4f6f8', gnd = opt.gnd || '#b9b2a6', gnd2 = opt.gnd2 || '#8c8478';
  gr.addColorStop(0, top); gr.addColorStop(.34, mid); gr.addColorStop(.49, hor); gr.addColorStop(.52, gnd); gr.addColorStop(1, gnd2);
  g.fillStyle = gr; g.fillRect(0, 0, 1024, 512);
  const tex = new T.CanvasTexture(c); tex.encoding = T.sRGBEncoding;
  const dome = new T.Mesh(new T.SphereGeometry(100, 48, 24), new T.MeshBasicMaterial({ map: tex, side: T.BackSide }));
  dome.rotation.y = opt.rot || 0;
  s.add(dome);
  const panel = (w, h, x, y, z, k, tint) => {
    const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(k * tint[0], k * tint[1], k * tint[2]), side: T.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m);
  };
  panel(60, 26, -42, 52, 34, opt.sun || 9, [1, .95, .86]);          // güneş
  panel(90, 12, 0, 70, -10, 2.2, [.9, .95, 1]);                       // gökyüzü kutusu
  panel(40, 30, 62, 18, 24, 1.5, [.95, .97, 1]);                      // sağ dolgu
  panel(70, 10, 0, 9, 80, 1.1, [1, .96, .9]);                         // ön yumuşak ışık
  const pm = new T.PMREMGenerator(renderer);
  const rt = pm.fromScene(s, .02); pm.dispose();
  return rt.texture;
}

/* ---- ışıklar ---- */
let sun = null;
function lights(opt) {
  opt = opt || {};
  scene.add(new T.HemisphereLight(opt.sky || 0xd5e6ff, opt.gnd || 0x9b9285, opt.hemi === undefined ? .32 : opt.hemi));
  sun = new T.DirectionalLight(opt.sunColor || 0xfff0da, opt.sunI || 2.35);
  const sp = opt.sunPos || [-9, 13, 9];
  sun.position.set(sp[0], sp[1], sp[2]);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  const b = opt.shadowBox || 10;
  Object.assign(sun.shadow.camera, { left: -b, right: b, top: b, bottom: -b, near: 1, far: 60 });
  sun.shadow.bias = -0.0003; sun.shadow.normalBias = 0.025;
  sun.target.position.set(0, 0, 0);
  scene.add(sun); scene.add(sun.target);
}

/* ---- dokular ---- */
function canvasTex(w, h, fn, rep, srgb) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  fn(c.getContext('2d'), w, h);
  const t = new T.CanvasTexture(c);
  t.wrapS = t.wrapT = T.RepeatWrapping;
  t.anisotropy = 8;
  if (srgb !== false) t.encoding = T.sRGBEncoding;
  if (rep) t.repeat.set(rep[0], rep[1]);
  return t;
}
function woodTex(rep, tone) {
  tone = tone || 0;
  return canvasTex(1024, 1024, (g, w, h) => {
    const n = 8, pw = h / n;
    for (let i = 0; i < n; i++) {
      const hue = 26 + rr(-2, 2) + tone, sat = 27 + rr(-4, 4), lig = 36 + rr(-4, 4);
      g.fillStyle = `hsl(${hue},${sat}%,${lig}%)`; g.fillRect(0, i * pw, w, pw);
      for (let k = 0; k < 46; k++) {
        g.strokeStyle = `hsla(${hue},${sat}%,${lig - rr(5, 12)}%,${rr(.12, .35)})`; g.lineWidth = rr(.6, 2);
        const y = i * pw + rr(3, pw - 3), x0 = rr(0, w);
        g.beginPath(); g.moveTo(x0, y); g.bezierCurveTo(x0 + 200, y + rr(-3, 3), x0 + 420, y + rr(-3, 3), x0 + rr(500, 900), y + rr(-2, 2)); g.stroke();
      }
      g.fillStyle = 'rgba(20,14,8,.55)'; g.fillRect(0, i * pw, w, 2.5);
      const jx = rr(120, w - 120); g.fillRect(jx, i * pw, 2.5, pw);
    }
  }, rep);
}
function stoneTex(rep, base) {
  base = base || [200, 196, 188];
  return canvasTex(1024, 1024, (g, w, h) => {
    const n = 4, tw = w / n;
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const d = rr(-9, 9);
      g.fillStyle = `rgb(${base[0] + d},${base[1] + d},${base[2] + d})`; g.fillRect(i * tw, j * tw, tw, tw);
      for (let k = 0; k < 140; k++) { g.fillStyle = `rgba(${rr(0, 1) > .5 ? 255 : 90},${rr(0, 1) > .5 ? 255 : 90},${rr(0, 1) > .5 ? 255 : 90},${rr(.015, .05)})`; g.fillRect(i * tw + rr(0, tw), j * tw + rr(0, tw), rr(2, 9), rr(2, 9)); }
    }
    g.fillStyle = 'rgba(60,56,50,.55)';
    for (let i = 0; i <= n; i++) { g.fillRect(i * tw - 1.5, 0, 3, h); g.fillRect(0, i * tw - 1.5, w, 3); }
  }, rep);
}
function plasterTex(rep) {
  return canvasTex(512, 512, (g, w, h) => {
    g.fillStyle = '#e4dfd5'; g.fillRect(0, 0, w, h);
    for (let k = 0; k < 2600; k++) { const v = rr(0, 1) > .5 ? 255 : 120; g.fillStyle = `rgba(${v},${v},${v - 6},${rr(.012, .04)})`; g.fillRect(rr(0, w), rr(0, h), rr(1, 6), rr(1, 6)); }
  }, rep);
}
function meshTex(cell, wire, color) {
  // eşkenar dörtgen (genişletilmiş sac) deseni — alfa kanallı
  const c = document.createElement('canvas'); c.width = 512; c.height = 512;
  const g = c.getContext('2d'); g.clearRect(0, 0, 512, 512);
  g.strokeStyle = color || '#fff'; g.lineWidth = wire; g.lineCap = 'round';
  const dx = cell, dy = cell * .62;
  for (let y = -dy; y < 512 + dy; y += dy) {
    for (let x = -dx; x < 512 + dx; x += dx) {
      const ox = (Math.round(y / dy) % 2) ? dx / 2 : 0;
      g.beginPath(); g.moveTo(x + ox - dx / 2, y); g.lineTo(x + ox, y - dy); g.lineTo(x + ox + dx / 2, y); g.lineTo(x + ox, y + dy); g.closePath(); g.stroke();
    }
  }
  const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 8; t.encoding = T.sRGBEncoding;
  return t;
}

/* ---- malzemeler ---- */
const MAT = {
  al: (c) => new T.MeshStandardMaterial({ color: c || 0x14171a, metalness: .18, roughness: .58, envMapIntensity: .7 }),
  alWhite: () => new T.MeshStandardMaterial({ color: 0xe9e9e6, metalness: .25, roughness: .45 }),
  steel: () => new T.MeshStandardMaterial({ color: 0xcfd3d8, metalness: 1, roughness: .26, envMapIntensity: 1.3 }),
  plaster: (c) => new T.MeshStandardMaterial({ color: c || 0xefece5, roughness: .96, map: null }),
  wood: (c) => new T.MeshStandardMaterial({ color: c || 0xb98a5a, roughness: .7 }),
  fabric: (c) => new T.MeshStandardMaterial({ color: c || 0xe9e0cf, roughness: .95, side: T.DoubleSide }),
  leaf: (c) => new T.MeshStandardMaterial({ color: c || 0x4c7a4a, roughness: .85, flatShading: false }),
  clay: (c) => new T.MeshStandardMaterial({ color: c || 0xc9c3b8, roughness: .9 }),
  glass: (tint, op, ei) => new T.MeshPhysicalMaterial({
    color: tint || 0xc4e2e6, metalness: 0, roughness: .03, transparent: true, opacity: op === undefined ? .2 : op,
    envMapIntensity: ei === undefined ? 2.0 : ei, side: T.DoubleSide, depthWrite: false, clearcoat: 1, clearcoatRoughness: .02
  }),
};

/* ---- yapı taşları ---- */
function add(parent, mesh, x, y, z, o) {
  mesh.position.set(x || 0, y || 0, z || 0);
  o = o || {};
  mesh.castShadow = o.cast !== false; mesh.receiveShadow = o.recv !== false;
  parent.add(mesh); return mesh;
}
function box(parent, w, h, d, mat, x, y, z, o) { return add(parent, new T.Mesh(new T.BoxGeometry(w, h, d), mat), x, y, z, o); }
function cyl(parent, rt, rb, h, mat, x, y, z, o, seg) { return add(parent, new T.Mesh(new T.CylinderGeometry(rt, rb, h, seg || 24), mat), x, y, z, o); }
function pane(parent, w, h, x, y, z, mat, th) {                  // cam levha (gölge düşürmez)
  const m = box(parent, w, h, th || .012, mat, x, y, z, { cast: false });
  m.renderOrder = 2; return m;
}
function groupAt(x, y, z, ry) { const g = new T.Group(); g.position.set(x || 0, y || 0, z || 0); g.rotation.y = ry || 0; scene.add(g); return g; }
function frame(parent, w, h, t, d, mat, x, y, z) {               // dikdörtgen çerçeve (merkez x,y)
  const g = new T.Group(); g.position.set(x || 0, y || 0, z || 0); parent.add(g);
  box(g, w, t, d, mat, 0, h / 2 - t / 2, 0); box(g, w, t, d, mat, 0, -h / 2 + t / 2, 0);
  box(g, t, h - 2 * t, d, mat, -w / 2 + t / 2, 0, 0); box(g, t, h - 2 * t, d, mat, w / 2 - t / 2, 0, 0);
  return g;
}
function plant(parent, x, z, s, kind) {
  s = s || 1; const g = new T.Group(); g.position.set(x, 0, z); parent.add(g);
  const pot = new T.Mesh(new T.CylinderGeometry(.2 * s, .15 * s, .34 * s, 20), new T.MeshStandardMaterial({ color: kind === 'dark' ? 0x3b3d40 : 0xcdc6ba, roughness: .8 }));
  pot.position.y = .17 * s; pot.castShadow = pot.receiveShadow = true; g.add(pot);
  const n = 7;
  for (let i = 0; i < n; i++) {
    const m = new T.Mesh(new T.IcosahedronGeometry(rr(.16, .26) * s, 2), MAT.leaf(new T.Color().setHSL(rr(.25, .32), rr(.45, .6), rr(.2, .3)).getHex()));
    m.position.set(rr(-.2, .2) * s, (.5 + rr(0, .5)) * s, rr(-.2, .2) * s); m.scale.y = rr(.9, 1.3);
    m.castShadow = m.receiveShadow = true; g.add(m);
  }
  const st = new T.Mesh(new T.CylinderGeometry(.02 * s, .03 * s, .5 * s, 8), new T.MeshStandardMaterial({ color: 0x5a4632, roughness: .9 }));
  st.position.y = .5 * s; st.castShadow = true; g.add(st);
  return g;
}
function tallPlant(parent, x, z, s) {                           // yaprak topluluğu
  s = s || 1; const g = plant(parent, x, z, s * .9);
  for (let i = 0; i < 5; i++) {
    const m = new T.Mesh(new T.IcosahedronGeometry(rr(.22, .3) * s, 1), MAT.leaf(new T.Color().setHSL(rr(.25, .31), .5, rr(.2, .28)).getHex()));
    m.position.set(rr(-.28, .28) * s, (1.1 + rr(0, .8)) * s, rr(-.28, .28) * s); m.castShadow = true; g.add(m);
  }
  return g;
}
function chair(parent, x, z, ry, col) {
  const g = new T.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; parent.add(g);
  const m = MAT.al(col || 0x30343a);
  box(g, .46, .04, .46, MAT.wood(0xc9a073), 0, .45, 0); box(g, .46, .36, .03, MAT.wood(0xc9a073), 0, .68, -.215);
  [[-.2, -.2], [.2, -.2], [-.2, .2], [.2, .2]].forEach(p => box(g, .03, .45, .03, m, p[0], .225, p[1]));
  return g;
}
function roundTable(parent, x, z, r) {
  r = r || .45; const g = new T.Group(); g.position.set(x, 0, z); parent.add(g);
  cyl(g, r, r, .035, new T.MeshStandardMaterial({ color: 0xe9e4da, roughness: .5 }), 0, .74, 0);
  cyl(g, .03, .03, .72, MAT.al(), 0, .37, 0); cyl(g, .25, .25, .02, MAT.al(), 0, .01, 0);
  return g;
}
function sofa(parent, x, z, ry, w, col) {
  w = w || 2.1; const g = new T.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; parent.add(g);
  const base = MAT.al(0x3a3d42), cush = new T.MeshStandardMaterial({ color: col || 0xe5ded0, roughness: .95 });
  box(g, w, .22, .9, base, 0, .2, 0); box(g, w, .5, .2, base, 0, .52, -.35);
  box(g, w / 2 - .06, .18, .68, cush, -w / 4, .4, .08); box(g, w / 2 - .06, .18, .68, cush, w / 4, .4, .08);
  box(g, w / 2 - .06, .34, .16, cush, -w / 4, .63, -.26); box(g, w / 2 - .06, .34, .16, cush, w / 4, .63, -.26);
  return g;
}
function lowTable(parent, x, z, ry) {
  const g = new T.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; parent.add(g);
  box(g, 1.0, .05, .6, new T.MeshStandardMaterial({ color: 0xdad4c8, roughness: .5 }), 0, .38, 0);
  box(g, .96, .3, .56, MAT.al(0x3a3d42), 0, .2, 0);
  return g;
}
function desk(parent, x, z, ry) {
  const g = new T.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; parent.add(g);
  box(g, 1.5, .04, .75, MAT.wood(0xd7c3a2), 0, .74, 0);
  box(g, .04, .72, .7, MAT.al(), -.7, .36, 0); box(g, .04, .72, .7, MAT.al(), .7, .36, 0);
  box(g, .5, .32, .03, new T.MeshStandardMaterial({ color: 0x15171a, roughness: .35 }), 0, .98, -.12);
  box(g, .06, .2, .06, MAT.al(), 0, .86, -.14);
  return g;
}

/* ---- kamera + çıktı ---- */
function setCam(pos, target, fov, heroShift) {
  camera.position.set(pos[0], pos[1], pos[2]);
  camera.fov = fov || 32; camera.updateProjectionMatrix();
  camera.lookAt(target[0], target[1], target[2]);
  if (VIEW === 'hero' && heroShift) {                           // konuyu sağa kaydır (solda metin alanı)
    camera.setViewOffset(W, H, -heroShift * W, 0, W, H);
  }
}
let ENV_K = .5;
function finish() {
  scene.traverse(o => {
    const ms = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : [];
    ms.forEach(m => { if (m.isMeshStandardMaterial && !m.isMeshPhysicalMaterial && !m._k) { m.envMapIntensity = (m.envMapIntensity === undefined ? 1 : m.envMapIntensity) * ENV_K; m._k = 1; } });
  });
  renderer.render(scene, camera);
  renderer.render(scene, camera);                                // cam saydamlıkları için ikinci geçiş güvenli
  window.__done = true;
}
const SCENES = {};
