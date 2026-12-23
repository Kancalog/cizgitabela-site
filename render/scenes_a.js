/* A grubu: teras ve balkon sistemleri */
const BG_LIGHT = 0xe6e2da;
function stage(o) {
  o = o || {};
  const bg = o.bg || BG_LIGHT;
  scene.background = new T.Color(bg);
  scene.fog = new T.Fog(bg, o.fogNear || 28, o.fogFar || 85);
  scene.environment = makeEnv(o.env);
  lights(o.light);
  const g0 = new T.Mesh(new T.PlaneGeometry(500, 500), new T.MeshStandardMaterial({ color: o.ground || 0xd8d4ca, roughness: 1 }));
  g0.rotation.x = -Math.PI / 2; g0.position.y = o.groundY === undefined ? -.14 : o.groundY; g0.receiveShadow = true; scene.add(g0);
}
function seaStage(o) {
  o = o || {};
  const hor = new T.Color(o.hor || 0xe6eef4);
  scene.background = hor; scene.fog = new T.Fog(hor, 260, 900);
  skyDome(o);
  scene.environment = makeEnv({ hor: '#eef4f8', mid: '#a9c8e6' });
  lights(o.light);
  seaPlane(o.seaY === undefined ? -3.6 : o.seaY, o.sea);
}
function deck(w, d, cx, cz, rep) {
  const tex = woodTex(rep || [w / 2.2, d / 1.12]);
  return box(scene, w, .14, d, new T.MeshStandardMaterial({ map: tex, roughness: .72 }), cx, -.07, cz, { cast: false });
}
function wall(w, h, x, z, d, color) {
  return box(scene, w, h, d || .3, new T.MeshStandardMaterial({ map: plasterTex([w / 2.5, h / 2.5]), roughness: .95, color: color || 0xffffff }), x, h / 2, z);
}
function windowOnWall(x, y, z, w, h) {
  const al = MAT.al(0x2c3035);
  box(scene, w + .16, h + .16, .1, al, x, y, z + .02);
  box(scene, w, h, .04, new T.MeshStandardMaterial({ color: 0x41586a, roughness: .12, metalness: .5, envMapIntensity: 1.5 }), x, y, z + .06, { cast: false });
  box(scene, .05, h, .06, al, x, y, z + .09); box(scene, w, .05, .06, al, x, y + h * .12, z + .09);
}
const GLASS = () => MAT.glass(0xa9cdd6, .2, 1.4);
const RUG = (w, d, x, z) => box(scene, w, .012, d, new T.MeshStandardMaterial({ color: 0xd0c5b3, roughness: 1 }), x, .008, z, { cast: false });

/* ---------- Kış bahçesi ---------- */
SCENES['kis-bahcesi'] = function () {
  stage({});
  const al = MAT.al(), glass = GLASS(), roofGlass = MAT.glass(0x9fc4d4, .26, 1.2);
  deck(13, 9, 0, 1.1);
  const z0 = -2.7, z1 = .9, hb = 3.45, hf = 2.55, hw = 3.2;
  wall(15, 6.4, 0, z0 - .15, .3);
  windowOnWall(-2.4, 4.85, z0, 1.3, 1.5); windowOnWall(2.4, 4.85, z0, 1.3, 1.5);
  const C = groupAt(0, 0, 0);
  [-hw, -hw / 3, hw / 3, hw].forEach(x => box(C, .11, hf, .11, al, x, hf / 2, z1));
  [-hw, hw].forEach(x => { box(C, .11, hb, .11, al, x, hb / 2, z0 + .06); box(C, .11, (hb + hf) / 2, .11, al, x, (hb + hf) / 4, (z0 + z1) / 2); });
  box(C, hw * 2 + .2, .3, .13, al, 0, .15, z1); [-hw, hw].forEach(x => box(C, .13, .3, z1 - z0, al, x, .15, (z0 + z1) / 2));
  box(C, hw * 2 + .2, .15, .15, al, 0, hf, z1);
  const L = Math.hypot(z1 - z0, hb - hf), th = Math.atan2(hb - hf, z1 - z0), cy = (hb + hf) / 2, cz = (z0 + z1) / 2;
  for (let x = -hw; x <= hw + .01; x += hw / 4) { const r = box(C, .07, .12, L, al, x, cy, cz); r.rotation.x = th; }
  for (let i = 0; i < 8; i++) {
    const x = -hw + hw / 4 * (i + .5);
    gpane(C, hw / 4 - .09, L - .08, x, cy + .075 * Math.cos(th), cz + .075 * Math.sin(th), roofGlass, { rx: th - Math.PI / 2, th: .014, so: .6 });
  }
  box(C, hw * 2 + .4, .11, .2, al, 0, hf - .02, z1 + .1);
  const bw = hw * 2 / 3 - .11;
  [-1, 1].forEach(i => gpane(C, bw, hf - .42, i * hw * 2 / 3, (hf + .3) / 2, z1, glass));
  frame(C, bw - .06, hf - .45, .07, .09, al, 0, (hf + .3) / 2, z1);
  gpane(C, bw - .14, hf - .6, 0, (hf + .3) / 2, z1, glass); box(C, .06, hf - .52, .08, al, 0, (hf + .3) / 2, z1);
  cyl(C, .014, .014, .28, MAT.steel(), -.14, 1.12, z1 + .07); cyl(C, .014, .014, .28, MAT.steel(), .14, 1.12, z1 + .07);
  box(C, bw, .05, .09, al, 0, hf - .12, z1);
  [-hw, hw].forEach(x => [0, 1].forEach(k => {
    const za = z0 + .1 + (z1 - z0 - .2) / 2 * k, zb = z0 + .1 + (z1 - z0 - .2) / 2 * (k + 1);
    const top = z => hb - (hb - hf) * (z - z0) / (z1 - z0) - .09;
    trapPane(C, za + .03, zb - .03, .32, top(za + .03) - .32, top(zb - .03) - .32, x, glass);
  }));
  RUG(3.4, 2.4, -.1, -1.1);
  roundTable(scene, -.5, -1.1, .5); chair(scene, -.5, -.45, Math.PI, 0x30343a); chair(scene, -1.15, -1.1, -Math.PI / 2); chair(scene, .15, -1.1, Math.PI / 2);
  sofa(scene, 1.9, -2.0, 0, 1.5, 0xe0d8c8); lowTable(scene, 1.9, -1.2, 0);
  tallPlant(scene, -2.7, -2.15, 1.1); tallPlant(scene, 2.8, -2.2, .9);
  plant(scene, -4.3, 1.8, 1.2); plant(scene, 4.4, 2.0, 1.1); plant(scene, 4.9, 1.2, .8, 'dark');
  roundTable(scene, -1.8, 2.7, .42); chair(scene, -2.2, 3.2, Math.PI * .85); chair(scene, -1.4, 3.5, Math.PI * .95);
  fitCam(C, { az: 32, el: 12, fx: .72, fy: .7, dy: -.1, hfx: .45 });
};

/* ---------- Katlanır cam (yarı açık, akordeon) ---------- */
SCENES['katlanir-cam'] = function () {
  stage({});
  const steel = MAT.steel(), glass = GLASS(), dark = MAT.al();
  const hw = 2.75, ph = 2.3, N = 8, pw = 2 * hw / N, dx = hw / N, dz = Math.sqrt(pw * pw - dx * dx);
  deck(14, 7.2, 0, -1.2);
  const wh = 3.3;
  wall(5, wh, -hw - 2.5, 0, .5); wall(5, wh, hw + 2.5, 0, .5);
  wall(2 * hw + .02, wh - (ph + .34), 0, 0, .5).position.y = (ph + .34) + (wh - (ph + .34)) / 2;
  box(scene, 2 * hw + 5.2, .2, 4.8, new T.MeshStandardMaterial({ color: 0xd9d4c9, roughness: .95 }), 0, wh + .1, -2.1);
  const P = groupAt(0, 0, 0);
  box(P, 2 * hw, .1, .14, dark, 0, ph + .27, 0); box(P, 2 * hw, .03, .1, steel, 0, .015, 0);
  let vx = hw, vz = 0;
  for (let i = 0; i < N; i++) {
    const nx = hw - (i + 1) * dx, nz = ((i + 1) % 2) * -dz;
    const cx = (vx + nx) / 2, cz = (vz + nz) / 2, th = Math.atan2(-(nz - vz), nx - vx);
    gpane(P, pw - .012, ph, cx, .1 + ph / 2 + .02, cz, glass, { ry: th, th: .014 });
    box(P, .05, .1, .05, steel, vx, ph + .16, vz); box(P, .05, .1, .05, steel, vx, .14, vz);
    vx = nx; vz = nz;
  }
  box(P, .05, ph + .1, .06, dark, vx, .1 + ph / 2 + .05, vz);
  RUG(3.8, 2.6, -.8, -2.0);
  sofa(scene, -.6, -2.9, 0, 2.4, 0xe3dccd); lowTable(scene, -.6, -1.8, 0);
  chair(scene, 2.1, -2.0, -Math.PI * .6); roundTable(scene, 2.6, -1.3, .4);
  tallPlant(scene, -hw + .4, -3.4, 1.1); tallPlant(scene, hw - .5, -3.5, .9);
  plant(scene, -3.9, 1.6, 1.1);
  fitCam(P, { az: 36, el: 7, fx: .86, fy: .76, dy: -.1, hfx: .42 });
};

/* ---------- Sürme cam ---------- */
SCENES['surme-cam'] = function () {
  stage({});
  const al = MAT.al(), glass = GLASS(), steel = MAT.steel();
  const ow = 5.4, oh = 2.6, sash = (ow + .2) / 3;
  deck(14, 7, 0, -.7);
  wall(5, 5.6, -ow / 2 - 2.5, -.15, .35); wall(5, 5.6, ow / 2 + 2.5, -.15, .35);
  wall(ow + .1, 5.6 - oh, 0, -.15, .35).position.y = oh + (5.6 - oh) / 2;
  const P = groupAt(0, 0, 0);
  box(P, ow + .1, .12, .3, al, 0, .06, 0); box(P, ow + .1, .14, .3, al, 0, oh - .07, 0);
  [-ow / 2, ow / 2].forEach(x => box(P, .1, oh, .3, al, x, oh / 2, 0));
  [0, 1, 2].forEach(k => {
    const cx = -ow / 2 + .1 + sash / 2 + k * (sash - .1) + (k === 1 ? 0 : 0), zz = (k - 1) * .085;
    const g = new T.Group(); g.position.set(cx + (k - 1) * .0, 0, zz); P.add(g);
    frame(g, sash, oh - .28, .07, .06, al, 0, .14 + (oh - .28) / 2, 0);
    gpane(g, sash - .12, oh - .42, 0, .14 + (oh - .28) / 2, 0, glass, { th: .01 });
    box(g, .035, .4, .045, steel, (k === 0 ? 1 : -1) * (sash / 2 - .1), 1.08, .04);
  });
  RUG(3.8, 2.6, -.8, -2.1);
  sofa(scene, -1.2, -2.9, 0, 2.4); lowTable(scene, -1.2, -1.8, 0); chair(scene, 1.6, -2.1, -Math.PI * .65); roundTable(scene, 2.2, -1.5, .38);
  tallPlant(scene, -ow / 2 + .5, -3.3, 1.2); tallPlant(scene, ow / 2 - .5, -3.5, 1);
  plant(scene, -3.9, 1.9, 1.1); plant(scene, 4.0, 1.7, 1); roundTable(scene, 1.4, 1.9, .42); chair(scene, 1.0, 2.35, Math.PI * .9); chair(scene, 1.9, 2.4, Math.PI * 1.05);
  fitCam(P, { az: 24, el: 8, fx: .74, fy: .7, dy: 0 });
};

/* ---------- Cam korkuluk ---------- */
SCENES['cam-korkuluk'] = function () {
  seaStage({ light: { sunPos: [9, 12, 7], hemi: .45 } });
  const glass = MAT.glass(0x8cc9d8, .3, 1.7), steel = MAT.steel();
  const fz = -2.2, ph = 1.06, pw = 1.28, gap = .03, ry0 = .14;
  box(scene, 26, 3.6, 24, new T.MeshStandardMaterial({ color: 0xcfc9bd, roughness: .95 }), 8, -1.94, 8.6);
  deck(25.4, 23.4, 8, 8.6, [25.4 / 2.2, 23.4 / 1.12]);
  const P = groupAt(0, 0, 0), P2 = groupAt(0, 0, 0);
  const run = (g, ax, from, to, fixed) => {
    const len = to - from, cnt = Math.max(1, Math.round(len / (pw + gap))), w = len / cnt - gap, mid = (from + to) / 2;
    box(g, ax === 'x' ? len + .14 : .14, .14, ax === 'x' ? .14 : len + .14, steel, ax === 'x' ? mid : fixed, .07, ax === 'x' ? fixed : mid);
    const rail = cyl(g, .026, .026, len + .1, steel, 0, 0, 0, { cast: true }, 18);
    if (ax === 'x') { rail.rotation.z = Math.PI / 2; rail.position.set(mid, ry0 + ph + .03, fixed); } else { rail.rotation.x = Math.PI / 2; rail.position.set(fixed, ry0 + ph + .03, mid); }
    for (let i = 0; i < cnt; i++) {
      const c = from + (w + gap) * i + w / 2 + gap / 2;
      if (ax === 'x') gpane(g, w, ph, c, ry0 + ph / 2, fixed, glass, { th: .016 }); else gpane(g, w, ph, fixed, ry0 + ph / 2, c, glass, { th: .016, ry: Math.PI / 2 });
      [-1, 1].forEach(k => { const o = c + k * (w / 2 - .12); if (ax === 'x') box(g, .05, .03, .06, steel, o, ry0 + ph - .04, fixed + .02); else box(g, .06, .03, .05, steel, fixed + .02, ry0 + ph - .04, o); });
    }
  };
  run(P, 'x', -3.0, 3.8, fz); run(P2, 'x', 3.8, 24, fz); run(P, 'z', fz, .6, -3.0); run(P2, 'z', .6, 20, -3.0);
  const kn = new T.Mesh(new T.SphereGeometry(.028, 16, 12), steel); kn.position.set(-3.0, ry0 + ph + .03, fz); P.add(kn);
  const lounger = (x, z, ry) => { const g = new T.Group(); g.position.set(x, 0, z); g.rotation.y = ry; scene.add(g);
    const cu = new T.MeshStandardMaterial({ color: 0xe6dfd0, roughness: .95 });
    box(g, .7, .08, 1.9, MAT.al(0x2d3035), 0, .28, 0); const bk = box(g, .66, .09, .85, cu, 0, .6, -.8); bk.rotation.x = -.7;
    box(g, .62, .1, 1.1, cu, 0, .37, .35); [[-.3, -.9], [.3, -.9], [-.3, .9], [.3, .9]].forEach(p => box(g, .04, .28, .04, MAT.al(), p[0], .14, p[1])); };
  lounger(.9, -1.1, Math.PI + .25); lounger(2.4, -1.25, Math.PI + .2);
  roundTable(scene, -1.6, -.9, .4); chair(scene, -1.9, -.3, Math.PI * .85); chair(scene, -1.3, -.25, Math.PI * 1.1);
  plant(scene, 4.6, -1.7, 1.2);
  fitCam(P, { az: 40, el: 4, fx: 1.18, fy: .8, dy: .3, fov: 26 });
};

/* ---------- Rüzgârlık ---------- */
SCENES['ruzgarlik'] = function () {
  stage({});
  const glass = GLASS(), steel = MAT.steel();
  deck(15, 10, 0, -.5, [15 / 2.2, 10 / 1.12]);
  wall(15, 5.2, 0, -4.6, .4, 0xe9e3d8);
  [-3.6, 0, 3.6].forEach(x => { box(scene, 2.3, 2.5, .08, MAT.al(), x, 1.7, -4.35); box(scene, 2.1, 2.3, .05, new T.MeshStandardMaterial({ color: 0x5b7587, roughness: .1, metalness: .6, envMapIntensity: 1.4 }), x, 1.7, -4.32); box(scene, .05, 2.3, .08, MAT.al(), x, 1.7, -4.3); });
  const ph = 1.75, pw = 1.3, gap = .05, P = groupAt(0, 0, 0);
  const foot = (x, z) => { box(P, .1, .06, .1, steel, x, .03, z); cyl(P, .022, .022, .15, steel, x, .13, z, { cast: true }, 14); box(P, .07, .06, .07, steel, x, .2, z); };
  const col = (c, z) => { gpane(P, pw, ph, c, .14 + ph / 2, z, glass, { th: .014 }); [-1, 1].forEach(k => foot(c + k * (pw / 2 - .2), z)); };
  const row = (c, x) => { gpane(P, pw, ph, x, .14 + ph / 2, c, glass, { th: .014, ry: Math.PI / 2 }); [-1, 1].forEach(k => foot(x, c + k * (pw / 2 - .2))); };
  const zf = 1.9, xs = 2.05;
  [-1, 0, 1].forEach(i => col(i * (pw + gap), zf));
  [-1, 1].forEach(s => { row(zf - .85 - 0, s * xs); row(zf - .85 - (pw + gap), s * xs); });
  roundTable(scene, 0, .15, .5); [0, 1, 2, 3].forEach(i => { const a = i / 4 * Math.PI * 2 + .6; chair(scene, Math.cos(a) * .95, .15 + Math.sin(a) * .95, Math.PI / 2 - a + Math.PI); });
  roundTable(scene, -5.2, .0, .45); [0, 1, 2].forEach(i => { const a = i / 3 * Math.PI * 2 + .3; chair(scene, -5.2 + Math.cos(a) * .85, Math.sin(a) * .85, Math.PI / 2 - a + Math.PI); });
  roundTable(scene, 5.2, -.6, .45); [0, 1, 2].forEach(i => { const a = i / 3 * Math.PI * 2 + 1.1; chair(scene, 5.2 + Math.cos(a) * .85, -.6 + Math.sin(a) * .85, Math.PI / 2 - a + Math.PI); });
  plant(scene, -3.4, 1.8, 1.2); plant(scene, 3.6, 2.4, 1.2); tallPlant(scene, 6.5, -3.6, 1.1); tallPlant(scene, -6.5, -3.6, 1.0);
  fitCam(P, { az: 28, el: 13, fx: .74, fy: .7, dy: .05 });
};
