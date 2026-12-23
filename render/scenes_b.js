/* B grubu: pergola, cam tavan, giyotin, tente, kapı-pencere, otomatik kapı, panjur, cephe, geleneksel */
const SOFA = (x, z, ry, w, c) => sofa(scene, x, z, ry, w, c);
const lounge = (cx, cz) => { RUG(3.4, 2.5, cx, cz); sofa(scene, cx, cz - .95, 0, 2.3, 0xe3dccd); sofa(scene, cx - 1.45, cz + .1, Math.PI / 2, 1.3, 0xe3dccd); lowTable(scene, cx + .1, cz + .05, 0); };
const WALLWIN = (x, y, z, w, h) => windowOnWall(x, y, z, w, h);

/* ---------- Bioklimatik pergola ---------- */
SCENES['bioklimatik-pergola'] = function () {
  stage({ light: { sunPos: [-8, 12.5, 5], hemi: .38 } });
  deck(13, 9.5, 0, 0);
  const al = MAT.al(), P = groupAt(0, 0, 0), hx = 2.15, hz = 1.85, H = 2.65;
  [[-hx, -hz], [hx, -hz], [-hx, hz], [hx, hz]].forEach(p => box(P, .17, H, .17, al, p[0], H / 2, p[1]));
  box(P, 2 * hx + .34, .24, .17, al, 0, H + .02, -hz); box(P, 2 * hx + .34, .24, .17, al, 0, H + .02, hz);
  [-hx, hx].forEach(x => box(P, .17, .24, 2 * hz + .17, al, x, H + .02, 0));
  const n = 14, pitch = (2 * hz - .17) / n, bm = new T.MeshStandardMaterial({ color: 0x4a5057, metalness: .5, roughness: .38, envMapIntensity: 1 });
  for (let i = 0; i < n; i++) { const b = box(P, 2 * hx - .17, .03, pitch * .86, bm, 0, H + .02, -hz + .085 + pitch * (i + .5)); b.rotation.x = 1.22; }
  const led = new T.MeshBasicMaterial({ color: 0xffefc8 });
  box(P, 2 * hx - .2, .015, .02, led, 0, H - .1, -hz + .1, { cast: false }); box(P, 2 * hx - .2, .015, .02, led, 0, H - .1, hz - .1, { cast: false });
  RUG(3.6, 2.7, 0, 0); sofa(scene, 0, -1.2, 0, 2.5, 0xe3dccd); sofa(scene, -1.6, .15, Math.PI / 2, 1.5, 0xe3dccd); lowTable(scene, .05, .1, 0);
  chair(scene, 1.2, .9, -Math.PI * .75, 0x30343a); chair(scene, 1.35, .15, -Math.PI * .5);
  tallPlant(scene, hx + .9, -hz + .3, 1.1); plant(scene, -hx - 1.0, hz + .2, 1.2); plant(scene, hx + .7, hz + .5, 1);
  fitCam(P, { az: 30, el: 30, fx: .8, fy: .76, dy: -.3, hfx: .42 });
};

/* ---------- Cam tavan (açılır) ---------- */
SCENES['cam-tavan'] = function () {
  stage({ light: { sunPos: [-8, 13, 8], hemi: .38 } });
  deck(13, 9.5, 0, .6);
  const z0 = -2.4, z1 = 1.9, hb = 3.4, hf = 2.75, hw = 2.7, al = MAT.al();
  wall(14, 6.2, 0, z0 - .15, .3); windowOnWall(-3.0, 3.0, z0, 1.4, 1.7); windowOnWall(3.0, 3.0, z0, 1.4, 1.7);
  const P = groupAt(0, 0, 0);
  [-hw, -hw / 3, hw / 3, hw].forEach(x => box(P, .13, hf, .13, al, x, hf / 2, z1));
  const L = Math.hypot(z1 - z0, hb - hf), th = Math.atan2(hb - hf, z1 - z0), cy = (hb + hf) / 2, cz = (z0 + z1) / 2;
  box(P, 2 * hw + .3, .2, .16, al, 0, hf, z1); box(P, 2 * hw + .3, .18, .14, al, 0, hb, z0 + .08);
  const cols = 5, cw = 2 * hw / cols;
  for (let i = 0; i <= cols; i++) { const r = box(P, .07, .14, L, al, -hw + i * cw, cy, cz); r.rotation.x = th; }
  const rg = MAT.glass(0x9fc4d4, .28, 1.2), nx = Math.cos(th), nz = Math.sin(th);
  for (let i = 0; i < cols; i++) {
    const x = -hw + cw * (i + .5), slide = (i === 2) ? 1.25 : 0, lift = (i === 2) ? .09 : 0;
    const along = slide, pL = L - .1 - slide * .0;
    // levha: yamaç boyunca kaydırılır (yukarı doğru), açık konumda komşunun üstünde durur
    const cyp = cy + .08 * nx + Math.sin(th) * 0 + (slide * Math.sin(th)) + lift * nx, czp = cz + .08 * nz - (slide * Math.cos(th)) + lift * nz;
    gpane(P, cw - .1, L - .12, x, cyp, czp, rg, { rx: th - Math.PI / 2, th: .016, so: .6 });
  }
  box(scene, 4, .012, 3, new T.MeshStandardMaterial({ color: 0xd0c5b3, roughness: 1 }), 0, .008, -.1, { cast: false });
  const tb = new T.Mesh(new T.BoxGeometry(2.0, .05, .95), new T.MeshStandardMaterial({ map: woodTex([1, 1]), roughness: .6 })); tb.position.set(0, .76, -.2); tb.castShadow = true; scene.add(tb);
  [[-.9, -.55], [.9, -.55], [-.9, .15], [.9, .15]].forEach(p => box(scene, .06, .74, .06, MAT.al(), p[0], .37, p[1] - .0));
  [-.6, .6].forEach(x => { chair(scene, x, -1.05, 0); chair(scene, x, .7, Math.PI); });
  chair(scene, -1.35, -.2, Math.PI / 2); chair(scene, 1.35, -.2, -Math.PI / 2);
  box(scene, .1, .1, .1, MAT.al(), 0, .8, -.2); cyl(scene, .07, .05, .2, new T.MeshStandardMaterial({ color: 0xe9e4da, roughness: .4 }), 0, .88, -.2);
  tallPlant(scene, -hw - .5, z0 + .5, 1.1); tallPlant(scene, hw + .5, z0 + .5, 1.0); plant(scene, -hw - .7, z1, 1.2); plant(scene, hw + .8, z1 - .3, 1.1);
  fitCam(P, { az: 30, el: 25, fx: .8, fy: .74, dy: -.3 });
};

/* ---------- Giyotin cam ---------- */
SCENES['giyotin-cam'] = function () {
  stage({});
  deck(14, 7.4, 0, -1.1);
  const al = MAT.al(), steel = MAT.steel(), glass = GLASS();
  const bayW = 1.55, nb = 3, tw = nb * bayW, post = .12, y0 = .12, y1 = 2.5, hh = .42, mid = (y0 + y1) / 2 + .02;
  wall(5, 4.4, -tw / 2 - 2.5, -.1, .4); wall(5, 4.4, tw / 2 + 2.5, -.1, .4); wall(tw + .02, 4.4 - (y1 + hh), 0, -.1, .4).position.y = y1 + hh + (4.4 - (y1 + hh)) / 2;
  const P = groupAt(0, 0, 0);
  box(P, tw + .02, hh, .34, al, 0, y1 + hh / 2, 0);
  box(P, tw + .02, y0, .34, al, 0, y0 / 2, 0);
  for (let i = 0; i <= nb; i++) box(P, post, y1 - y0, .28, al, -tw / 2 + i * bayW, (y0 + y1) / 2, 0);
  const hP = (y1 - y0) * .5 + .0;                                    // sabit üst / hareketli alt camlar
  for (let b = 0; b < nb; b++) {
    const cx = -tw / 2 + bayW * (b + .5), gw = bayW - post - .02;
    gpane(P, gw, hP - .04, cx, y1 - hP / 2, -.05, glass, { th: .012 });                     // sabit üst
    const raise = [0, .62, hP - .04][b];                                                      // kapalı / yarı açık / tam açık
    const ym = y0 + hP / 2 + .02 + raise;
    const g = new T.Group(); g.position.set(cx, ym, .05); P.add(g);
    frame(g, gw, hP - .02, .045, .05, al, 0, 0, 0);
    gpane(g, gw - .08, hP - .1, 0, 0, 0, glass, { th: .01 });
    box(g, gw * .32, .03, .05, steel, 0, -(hP - .02) / 2 + .09, .04);
  }
  box(scene, tw + 1.2, .08, .7, new T.MeshStandardMaterial({ color: 0xcfc9bd, roughness: .85 }), 0, .04, .9);   // eşik/ tezgâh
  RUG(4.2, 2.8, 0, -2.0);
  [-1.5, 0, 1.5].forEach((x, i) => { roundTable(scene, x, -1.5, .42); chair(scene, x - .55, -1.5, Math.PI / 2); chair(scene, x + .55, -1.5, -Math.PI / 2); });
  box(scene, 4.5, 1.05, .5, MAT.al(0x3a3d42), 0, .53, -3.7); box(scene, 4.7, .05, .6, MAT.wood(0xc9a073), 0, 1.07, -3.7);
  tallPlant(scene, -tw / 2 + .5, -3.0, 1.1); tallPlant(scene, tw / 2 - .5, -3.1, 1.0);
  fitCam(P, { az: 24, el: 7, fx: .78, fy: .74, dy: -.05, hfx: .44 });
};

/* ---------- Tenteli sistemler ---------- */
SCENES['tenteli-sistemler'] = function () {
  stage({ light: { sunPos: [-8, 13, 7], hemi: .4 } });
  deck(13, 9.5, 0, 0);
  const al = MAT.al(), P = groupAt(0, 0, 0), hx = 2.2, hz = 1.9, H = 2.6, fab = MAT.fabric(0xdfd3bb);
  [[-hx, -hz], [hx, -hz], [-hx, hz], [hx, hz]].forEach(p => box(P, .15, H, .15, al, p[0], H / 2, p[1]));
  [-hx, hx].forEach(x => box(P, .15, .2, 2 * hz + .15, al, x, H + .02, 0));
  box(P, 2 * hx + .3, .22, .15, al, 0, H + .02, -hz); box(P, 2 * hx + .3, .22, .15, al, 0, H + .02, hz);
  const len = 2 * hz - .3, stackLen = .55, cover = .56, fl = len * cover, zb = -hz + .15 + stackLen;
  const sheet = box(P, 2 * hx - .2, .016, fl, fab, 0, H - .02, zb + fl / 2); sheet.castShadow = true;
  box(P, 2 * hx - .1, .06, .09, al, 0, H - .02, zb + fl + .02);
  for (let i = 0; i < 11; i++) { const f = box(P, 2 * hx - .2, .012, .17, fab, 0, H - .02 + (i % 2 ? .035 : -.0), -hz + .15 + .05 + i * .045); f.rotation.x = (i % 2 ? .75 : -.75); }
  box(P, 2 * hx - .1, .08, .09, al, 0, H - .02, -hz + .12);
  RUG(3.6, 2.7, 0, .15); sofa(scene, 0, -1.2, 0, 2.5, 0xe0d8c8); sofa(scene, 1.65, .2, -Math.PI / 2, 1.5, 0xe0d8c8); lowTable(scene, -.1, .1, 0);
  chair(scene, -1.3, .95, Math.PI * .85, 0x30343a); chair(scene, -.55, 1.1, Math.PI * 1.05);
  tallPlant(scene, -hx - .9, -hz + .3, 1.1); plant(scene, hx + 1.0, hz + .2, 1.2); plant(scene, -hx - .8, hz + .4, 1);
  fitCam(P, { az: 30, el: 31, fx: .8, fy: .76, dy: -.35 });
};

/* ---------- Kapı & pencere ---------- */
function holeWall(w, h, x, z, d, holes, color) {
  const sh = new T.Shape(); sh.moveTo(-w / 2, 0); sh.lineTo(w / 2, 0); sh.lineTo(w / 2, h); sh.lineTo(-w / 2, h); sh.closePath();
  holes.forEach(a => { const p = new T.Path(), cx = a[0], cy = a[1], hw = a[2], hh = a[3];
    p.moveTo(cx - hw / 2, cy - hh / 2); p.lineTo(cx + hw / 2, cy - hh / 2); p.lineTo(cx + hw / 2, cy + hh / 2); p.lineTo(cx - hw / 2, cy + hh / 2); p.closePath(); sh.holes.push(p); });
  const geo = new T.ExtrudeGeometry(sh, { depth: d, bevelEnabled: false }); geo.translate(x, 0, z - d / 2);
  const m = new T.Mesh(geo, new T.MeshStandardMaterial({ map: plasterTex([1 / 2.5, 1 / 2.5]), roughness: .95, color: color || 0xffffff }));
  m.castShadow = m.receiveShadow = true; scene.add(m); return m;
}
SCENES['kapi-pencere'] = function () {
  stage({});
  deck(13, 4.2, 0, 2.0);
  const al = MAT.al(), steel = MAT.steel(), glass = GLASS();
  const ww = 10, wh = 4.2, px = -2.5, py = 1.55, pwid = 1.7, phgt = 1.5, dx0 = 1.2, dw = 1.0, dh = 2.25;
  holeWall(ww, wh, 0, -.3, .4, [[px, py, pwid + .04, phgt + .04], [dx0 + dw, .05 + (dh - .05) / 2 + .02, 2 * dw + .04, dh - .05]], 0xefeae0);
  // iç mekân: sıcak duvar, zemin, koltuk
  box(scene, 11, 3.6, .1, new T.MeshStandardMaterial({ color: 0xb8a68c, roughness: 1 }), 0, 1.8, -2.6, { cast: false });
  box(scene, 11, .08, 3.0, new T.MeshStandardMaterial({ map: woodTex([4, 1.2], 6), roughness: .8 }), 0, 0.0, -1.2, { cast: false });
  sofa(scene, -2.5, -2.0, 0, 2.0, 0xd7cdbb); lowTable(scene, 2.6, -1.6, 0); tallPlant(scene, 4.2, -2.0, 1.0);
  const P = groupAt(0, 0, 0);
  frame(P, pwid + .12, phgt + .12, .08, .16, al, px, py, 0);
  box(P, pwid + .3, .06, .3, new T.MeshStandardMaterial({ color: 0xcfc9bd, roughness: .8 }), px, py - phgt / 2 - .1, .08);
  const sash = new T.Group(); sash.position.set(px, py - phgt / 2 + .04, .02); sash.rotation.x = -.2; P.add(sash);
  frame(sash, pwid - .06, phgt - .06, .075, .07, al, 0, (phgt - .06) / 2, 0);
  gpane(sash, pwid - .22, phgt - .22, 0, (phgt - .06) / 2, 0, glass, { th: .012 }); box(sash, .04, .22, .05, steel, pwid / 2 - .13, (phgt - .06) / 2, .06);
  frame(P, 2 * dw + .1, dh + .06, .09, .16, al, dx0 + dw, dh / 2 + .03, 0);
  const leaf = new T.Group(); leaf.position.set(dx0 + .05, 0, .04); leaf.rotation.y = -1.1; P.add(leaf);
  frame(leaf, dw - .02, dh - .08, .08, .07, al, (dw - .02) / 2, dh / 2, 0);
  gpane(leaf, dw - .18, dh - .2, (dw - .02) / 2, dh / 2, 0, glass, { th: .012 }); box(leaf, .04, .24, .05, steel, dw - .12, 1.05, .06);
  const fixd = new T.Group(); fixd.position.set(dx0 + dw + dw / 2, 0, 0); P.add(fixd);
  frame(fixd, dw - .06, dh - .1, .08, .07, al, 0, dh / 2, 0); gpane(fixd, dw - .2, dh - .22, 0, dh / 2, 0, glass, { th: .012 });
  box(P, 2 * dw + .5, .05, .5, new T.MeshStandardMaterial({ color: 0xcfc9bd, roughness: .85 }), dx0 + dw, .025, .25);
  plant(scene, -4.5, 1.5, 1.3); plant(scene, 4.3, 1.5, 1.1);
  fitCam(P, { az: 24, el: 7, fx: .94, fy: .8, dy: .1 });
};

/* ---------- Otomatik kapı ---------- */
SCENES['otomatik-kapi'] = function () {
  stage({ ground: 0xcfcbc2 });
  box(scene, 16, .14, 6, new T.MeshStandardMaterial({ map: stoneTex([5, 2], [205, 201, 193]), roughness: .85 }), 0, -.07, 2.8, { cast: false });
  const al = MAT.al(), glass = GLASS(), P = groupAt(0, 0, 0);
  const ww = 12, wh = 4.6, ow = 4.4, oh = 2.5, x0 = -ow / 2;
  wall(ww / 2 - ow / 2, wh, -(ow / 2 + (ww / 2 - ow / 2) / 2), -.2, .4, 0xdedad0); wall(ww / 2 - ow / 2, wh, (ow / 2 + (ww / 2 - ow / 2) / 2), -.2, .4, 0xdedad0);
  wall(ow, wh - oh - .5, 0, -.2, .4, 0xdedad0).position.y = oh + .5 + (wh - oh - .5) / 2;
  // tabela bandı (marka içermeyen düz band)
  box(scene, ww, .7, .1, MAT.al(0x23272b), 0, 4.0, .02);
  // üst kutu + sensör
  box(P, ow, .5, .3, al, 0, oh + .25, 0);
  [-.7, .7].forEach(x => { box(P, .16, .05, .06, new T.MeshStandardMaterial({ color: 0x0c1117, roughness: .1, metalness: .7 }), x, oh - .02, .17, { cast: false }); box(P, .03, .03, .02, new T.MeshBasicMaterial({ color: 0x4fb2ff }), x + .04, oh - .02, .2, { cast: false }); });
  box(P, ow, .1, .3, al, 0, .05, 0);
  [-ow / 2, ow / 2].forEach(x => box(P, .1, oh, .26, al, x, oh / 2, 0));
  // sabit yan camlar (dışta) + sürgülü kanatlar (içte), açık konum
  const lw = (ow - .2) / 4, fixW = lw;
  [-1, 1].forEach(s => { const cx = s * (ow / 2 - .05 - fixW / 2);
    const g = new T.Group(); g.position.set(cx, 0, -.06); P.add(g);
    frame(g, fixW, oh - .14, .06, .05, al, 0, oh / 2 + .02, 0); gpane(g, fixW - .1, oh - .26, 0, oh / 2 + .02, 0, glass, { th: .01 });
    const sl = new T.Group(); sl.position.set(s * (ow / 2 - .05 - fixW - lw / 2 - .0) * 0 + s * (fixW * .5 + lw * .5) - s * .0 - (0), 0, .07);
    sl.position.set(s * (ow / 2 - .05 - fixW - lw / 2 + lw * .0) + s * -.0, 0, .08); sl.position.x = s * (fixW + lw / 2 + .0) * 0 + s * (ow / 2 - .05 - fixW / 2 - .3 - lw / 2);
    sl.position.x = s * (ow / 2 - .05 - fixW / 2 - lw / 2 - .1); P.add(sl);
    frame(sl, lw, oh - .14, .07, .05, al, 0, oh / 2 + .02, 0); gpane(sl, lw - .12, oh - .28, 0, oh / 2 + .02, 0, glass, { th: .01 });
    box(sl, .03, .5, .03, MAT.steel(), -s * (lw / 2 - .12), 1.1, .05);
  });
  // iç mekân: aydınlık zemin, raflar, sıcak ışıklar
  box(scene, 10, .02, 6, new T.MeshStandardMaterial({ color: 0xf1ede6, roughness: .5, metalness: 0 }), 0, .01, -3.3, { cast: false });
  box(scene, 2.2, .02, 1.0, new T.MeshStandardMaterial({ color: 0x23272b, roughness: 1 }), 0, .02, .55, { cast: false });
  box(scene, 11.6, 2.6, .5, new T.MeshStandardMaterial({ color: 0xf3f0ea, roughness: .9 }), 0, 1.3, -6.1);
  [-3.9, -1.3, 1.3, 3.9].forEach((x, i) => { const sh = new T.Group(); sh.position.set(x, 0, -5.7); scene.add(sh);
    box(sh, 2.0, 2.0, .38, MAT.al(0x3a3d42), 0, 1.0, 0); [0.35, .85, 1.35, 1.85].forEach((y, j) => { box(sh, 1.9, .03, .36, MAT.wood(0xd7c3a2), 0, y, 0.0);
      for (let k = 0; k < 5; k++) box(sh, .22, .3, .24, new T.MeshStandardMaterial({ color: [0xe8b48a, 0xc7d7c8, 0xe9e2d3, 0xb8c6d9, 0xe6c35a][(i + j + k) % 5], roughness: .8 }), -.8 + k * .4, y + .17, 0); }); });
  box(scene, 3.0, 1.0, .7, MAT.al(0x3a3d42), -2.6, .5, -3.0); box(scene, 3.1, .05, .8, MAT.wood(0xd7c3a2), -2.6, 1.02, -3.0);
  const warm = new T.MeshBasicMaterial({ color: 0xfff0cf });
  [-3, 0, 3].forEach(x => [-2, -4.5].forEach(z => box(scene, 1.6, .04, .4, warm, x, 2.55, z, { cast: false })));
  plant(scene, -5.2, 1.0, 1.3); plant(scene, 5.2, 1.0, 1.3); tallPlant(scene, 5.6, -2, 1.1);
  fitCam(P, { az: 20, el: 6, fx: .86, fy: .78, dy: .05 });
};

/* ---------- Panjur ---------- */
SCENES['panjur'] = function () {
  stage({});
  deck(12, 4.4, 0, 1.9);
  const P = groupAt(0, 0, 0), dark = new T.MeshStandardMaterial({ color: 0x4c5258, roughness: .42, metalness: .45, envMapIntensity: .9 });
  wall(10, 5.2, 0, -.3, .4, 0xefeae0);
  const winW = 1.9, winH = 1.55, wy0 = 1.2, boxH = .3, wf = MAT.al(0xf0efec);
  [[-2.4, .62], [2.4, 0]].forEach(([cx, drop]) => {
    box(P, winW + .1, winH + .1, .12, wf, cx, wy0 + winH / 2, .02);
    box(P, winW, winH, .05, new T.MeshStandardMaterial({ color: 0x41586a, roughness: .12, metalness: .55, envMapIntensity: 1.5 }), cx, wy0 + winH / 2, .08, { cast: false });
    box(P, .05, winH, .06, wf, cx, wy0 + winH / 2, .11); box(P, winW, .05, .06, wf, cx, wy0 + winH / 2, .11);
    box(P, winW + .5, .06, .34, new T.MeshStandardMaterial({ color: 0xcfc9bd, roughness: .85 }), cx, wy0 - .05, .16);
    box(P, winW + .22, boxH, .3, dark, cx, wy0 + winH + boxH / 2 + .02, .2);
    [-1, 1].forEach(s2 => box(P, .06, winH + .04, .1, dark, cx + s2 * (winW / 2 + .06), wy0 + winH / 2 + .02, .12));
    const top = wy0 + winH + .02, n = Math.round(winH * drop / .052);
    for (let i = 0; i < n; i++) box(P, winW + .02, .047, .028, dark, cx, top - .026 - i * .052, .12);
    if (n) box(P, winW + .02, .06, .04, MAT.al(0x2b2f34), cx, top - n * .052 - .01, .12);
  });
  plant(scene, -.1, 1.3, 1.3); plant(scene, 4.8, 1.6, 1.1);
  fitCam(P, { az: 22, el: 7, fx: .9, fy: .8, dy: .0 });
};

/* ---------- Giydirme cephe ---------- */
SCENES['giydirme-cephe'] = function () {
  stage({ light: { sunPos: [-16, 24, 18], shadowBox: 26, hemi: .38 }, fogNear: 60, fogFar: 200, ground: 0xcdc9c0, groundY: -.1 });
  const al = MAT.al(), floors = 5, fh = 3.5, bw = 14, bd = 10, cols = 7, cw = bw / cols, tall = floors * fh;
  const P = groupAt(0, 0, 0);
  const glassM = () => new T.MeshStandardMaterial({ color: new T.Color().setHSL(.56 + rr(-.01, .01), .22, rr(.34, .42)), metalness: .9, roughness: .06, envMapIntensity: 1.6 });
  const spand = new T.MeshStandardMaterial({ color: 0x3a4148, metalness: .6, roughness: .35 });
  const facade = (w, x0, z0, ry) => {                                    // yerel +z bakan cephe
    const g = new T.Group(); g.position.set(x0, 0, z0); g.rotation.y = ry; P.add(g);
    const n = Math.round(w / cw);
    for (let f = 0; f < floors; f++) {
      const y = f * fh;
      box(g, w, .5, .26, spand, 0, y + .25, 0);                              // parapet / döşeme kenarı
      for (let c = 0; c < n; c++) {
        const cx = -w / 2 + cw * (c + .5);
        const m = glassM(); box(g, cw - .1, fh - .56, .05, m, cx, y + .5 + (fh - .56) / 2, -.02, { cast: false });
        box(g, cw - .1, .06, .08, al, cx, y + fh - .08, .02);
      }
      for (let c = 0; c <= n; c++) box(g, .09, fh, .2, al, -w / 2 + c * cw, y + fh / 2, .04);
      box(g, w, .08, .12, al, 0, y + fh - .03, .06);
    }
    box(g, w, .35, .32, MAT.al(0x23272b), 0, tall + .17, 0);
  };
  facade(bw, 0, bd / 2, 0); facade(bd, bw / 2, 0, Math.PI / 2);
  box(P, bw - .02, tall + .35, bd - .02, new T.MeshStandardMaterial({ color: 0x5a6168, roughness: 1 }), 0, (tall + .35) / 2 - .05, 0, { cast: false });
  box(scene, 22, .16, 16, new T.MeshStandardMaterial({ map: stoneTex([8, 6], [196, 192, 184]), roughness: .9 }), 3, -.08, 4, { cast: false });
  box(P, bw - 3, .22, 3.2, MAT.al(0x23272b), -1.5, 3.2, bd / 2 + 1.5);            // giriş saçağı (cephenin önüne)
  [-6, -1.7].forEach(x => cyl(P, .06, .06, 3.1, MAT.steel(), x, 1.6, bd / 2 + 2.9, { cast: true }, 14));
  for (let i = 0; i < 5; i++) { const x = -6.5 + i * 3.6; plant(scene, x, bd / 2 + 4.3, 1.4); }
  fitCam(P, { az: 34, el: 4, fx: .8, fy: .92, dy: .0, fov: 28, hfy: .94, hfx: .5 });
};

/* ---------- Geleneksel sistemler (vitrin cephesi) ---------- */
SCENES['geleneksel-sistemler'] = function () {
  stage({ ground: 0xcfcbc2 });
  box(scene, 16, .14, 5.6, new T.MeshStandardMaterial({ map: stoneTex([5, 1.9], [190, 186, 178]), roughness: .85 }), 0, -.07, 2.6, { cast: false });
  const sil = new T.MeshStandardMaterial({ color: 0xc9ccd0, metalness: .85, roughness: .36, envMapIntensity: 1.2 }), glass = MAT.glass(0x9fb5c0, .22, .7), P = groupAt(0, 0, 0);
  const ww = 12, wh = 4.6, ow = 6.2, oh = 2.7, wc = 0x9a8368;
  wall(ww / 2 - ow / 2, wh, -(ow / 2 + (ww / 2 - ow / 2) / 2), -.2, .4, wc); wall(ww / 2 - ow / 2, wh, (ow / 2 + (ww / 2 - ow / 2) / 2), -.2, .4, wc);
  wall(ow, wh - oh, 0, -.2, .4, wc).position.y = oh + (wh - oh) / 2;
  box(P, ww, .75, .12, MAT.al(0x2b2f34), 0, oh + .55, .04); box(P, ww - .6, .5, .02, new T.MeshStandardMaterial({ color: 0x3a4047, roughness: .6 }), 0, oh + .55, .11, { cast: false });
  const dW = 1.15, vit = (ow - dW - .12) / 2;
  [-1, 1].forEach(s => {
    const cx = s * (ow / 2 - vit / 2 - .03), g = new T.Group(); g.position.set(cx, 0, 0); P.add(g);
    frame(g, vit, oh - .3, .09, .12, sil, 0, .3 + (oh - .3) / 2, 0);
    box(g, vit, .08, .12, sil, 0, .75, 0);
    gpane(g, vit - .16, oh - 1.0, 0, .8 + (oh - 1.0) / 2 + .1, 0, glass, { th: .012 });
    box(g, vit, .5, .08, new T.MeshStandardMaterial({ color: 0x8e9399, roughness: .6, metalness: .4 }), 0, .27, 0);
    box(g, .06, oh - .4, .12, sil, 0, .3 + (oh - .3) / 2, 0);
  });
  const dg = new T.Group(); P.add(dg);
  frame(dg, dW + .12, oh, .1, .14, sil, 0, oh / 2, 0);
  frame(dg, dW - .06, oh - .45, .12, .07, sil, 0, (oh - .45) / 2 + .06, .02);
  gpane(dg, dW - .3, oh - .7, 0, (oh - .45) / 2 + .1, .02, glass, { th: .012 });
  box(dg, dW - .06, .3, .08, sil, 0, oh - .24, .02); box(dg, .035, .9, .05, MAT.steel(), dW / 2 - .15, 1.05, .09); box(dg, dW - .1, .22, .06, sil, 0, .2, .03);
  // iç mekân: koyu, sıcak ışıklı
  box(scene, 12, .02, 5, new T.MeshStandardMaterial({ color: 0x77736c, roughness: .55 }), 0, .01, -2.8, { cast: false });
  box(scene, 11.6, 3.0, .4, new T.MeshStandardMaterial({ color: 0x66625b, roughness: .9 }), 0, 1.5, -5.2);
  [-4, -2, 0, 2, 4].forEach((x, i) => { const sh = new T.Group(); sh.position.set(x, 0, -4.9); scene.add(sh);
    box(sh, 1.7, 2.0, .3, MAT.al(0x2b2f34), 0, 1.0, 0); [0.4, .95, 1.5].forEach((y, j) => { box(sh, 1.6, .03, .28, MAT.wood(0xd7c3a2), 0, y, 0);
      for (let k = 0; k < 4; k++) box(sh, .25, .3, .22, new T.MeshStandardMaterial({ color: [0xe8b48a, 0xc7d7c8, 0xe9e2d3, 0xb8c6d9, 0xe6c35a][(i + j + k * 2) % 5], roughness: .8 }), -.62 + k * .41, y + .17, 0); }); });
  box(scene, 2.2, .95, .6, MAT.al(0x2b2f34), 3.6, .48, -1.9); box(scene, 2.3, .05, .7, MAT.wood(0xd7c3a2), 3.6, .97, -1.9);
  const warm = new T.MeshBasicMaterial({ color: 0xfff0cf }); [-3, 0, 3].forEach(x => box(scene, 1.6, .04, .4, warm, x, 2.6, -2.0, { cast: false }));
  plant(scene, -5.2, 1.0, 1.3); plant(scene, 5.3, 1.0, 1.3);
  fitCam(P, { az: 20, el: 4, fx: .98, fy: .84, dy: .1 });
};
