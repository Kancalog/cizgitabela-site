/* C grubu: ofis bölme, cam kombinasyonları, mesh panel */

/* ---------- Ofis bölme ---------- */
SCENES['ofis-bolme'] = function () {
  stage({ ground: 0xd5d1c8 });
  box(scene, 15, .1, 10.4, new T.MeshStandardMaterial({ color: 0xd2d0c9, roughness: .95 }), 0, -.05, 0, { cast: false });
  const al = MAT.al(), steel = MAT.steel(), glass = GLASS(), P = groupAt(0, 0, 0);
  const wall1 = new T.MeshStandardMaterial({ color: 0xf1eee8, roughness: .95 });
  box(scene, 15, 3.1, .2, wall1, 0, 1.55, -5.1); box(scene, .2, 3.1, 10.4, wall1, -7.5, 1.55, 0);
  [-5.0, -1.6, 1.8].forEach(x => box(scene, 2.2, 1.5, .06, new T.MeshStandardMaterial({ color: 0xa9bccb, roughness: .15, metalness: .3, envMapIntensity: 1.2 }), x, 1.75, -4.97));
  const H = 2.65, rz = -3.0, rx0 = -2.2, rx1 = 3.0, rz1 = 1.0;
  const band = new T.MeshStandardMaterial({ color: 0xaab4bc, roughness: .55, transparent: true, opacity: .94, depthWrite: true });
  const seg = (x, z, w, ry, isDoor) => {
    const g = new T.Group(); g.position.set(x, 0, z); g.rotation.y = ry; P.add(g);
    box(g, w, .06, .08, al, 0, .03, 0); box(g, w, .07, .08, al, 0, H - .035, 0);
    box(g, .06, H, .08, al, -w / 2 + .03, H / 2, 0); box(g, .06, H, .08, al, w / 2 - .03, H / 2, 0);
    gpane(g, w - .12, H - .12, 0, H / 2, 0, glass, { th: .012 });
    if (isDoor) { box(g, .03, .6, .05, steel, w / 2 - .22, 1.05, .05); box(g, w - .02, .06, .1, al, 0, H - .12, 0); box(g, .035, H, .05, al, 0, H / 2, 0); }
    else { box(g, w - .12, .4, .022, band, 0, 1.2, 0); box(g, w - .12, .025, .05, al, 0, 1.41, 0); box(g, w - .12, .025, .05, al, 0, .99, 0); }
  };
  const nA = 4, wA = (rx1 - rx0) / nA;
  for (let i = 0; i < nA; i++) seg(rx0 + wA * (i + .5), rz1, wA, 0, i === 2);
  const nB = 3, wB = (rz1 - rz) / nB;
  for (let i = 0; i < nB; i++) seg(rx1, rz + wB * (i + .5), wB, Math.PI / 2, false);
  for (let i = 0; i < nA; i++) seg(rx0 + wA * (i + .5), rz, wA, 0, false);
  for (let i = 0; i < nB; i++) seg(rx0, rz + wB * (i + .5), wB, Math.PI / 2, false);
  box(scene, rx1 - rx0 - .1, .012, rz1 - rz - .1, new T.MeshStandardMaterial({ color: 0x6f767d, roughness: 1 }), (rx0 + rx1) / 2, .006, (rz + rz1) / 2, { cast: false });
  const tcx = .4, tcz = -1.0;
  box(scene, 2.4, .05, 1.0, MAT.wood(0x4f3a28), tcx, .74, tcz); box(scene, .08, .72, .8, MAT.al(), tcx - .95, .36, tcz); box(scene, .08, .72, .8, MAT.al(), tcx + .95, .36, tcz);
  [-.6, .2, 1.0].forEach(dx => { chair(scene, tcx + dx, tcz - .85, 0, 0x30343a); chair(scene, tcx + dx, tcz + .85, Math.PI, 0x30343a); });
  desk(scene, -5.4, -1.2, Math.PI / 2); desk(scene, -5.4, .6, Math.PI / 2); desk(scene, -5.4, 2.4, Math.PI / 2);
  [-1.2, .6, 2.4].forEach(z => chair(scene, -4.45, z, Math.PI / 2, 0x30343a));
  desk(scene, 5.6, -1.2, -Math.PI / 2); desk(scene, 5.6, .6, -Math.PI / 2);
  [-1.2, .6].forEach(z => chair(scene, 4.65, z, -Math.PI / 2, 0x30343a));
  tallPlant(scene, -6.9, -4.5, 1.2); tallPlant(scene, 6.7, -4.4, 1.1); plant(scene, 4.6, 2.4, 1.3);
  fitCam(P, { az: 24, el: 16, fx: .76, fy: .76, dy: -.05 });
};

/* ---------- Cam kombinasyonları ---------- */
SCENES['cam-kombinasyonlari'] = function () {
  stage({ ground: 0xdedad1 });
  const P = groupAt(0, 0, 0), W = .98, Hh = 1.5, edgeBase = MAT.al(0x2b2f34);
  box(scene, 16, 5.0, .3, new T.MeshStandardMaterial({ color: 0x56626d, roughness: .92 }), 0, 2.5, -3.4);
  const stepM = new T.MeshStandardMaterial({ color: 0xe9e6df, roughness: .55 });
  box(P, 6.6, .16, 1.5, stepM, 0, .08, .55); box(P, 5.0, .46, 1.5, stepM, 0, .23, -.95);
  const label = (txt) => canvasTex(512, 128, (g, w, h) => { g.fillStyle = '#23272b'; g.fillRect(0, 0, w, h); g.fillStyle = '#ffffff'; g.font = '700 60px "DejaVu Sans", Arial, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, w / 2, h / 2 + 4); });
  const names = ['Temperli', 'Lamine', 'Isıcam', 'Buzlu', 'Füme', 'Bronz'];
  const clear = (c, op) => MAT.glass(c, op, 1.6);
  const build = [
    g => gpane(g, W, Hh, 0, 0, 0, clear(0xc4e2e6, .26), { th: .035, so: .85 }),
    g => { gpane(g, W, Hh, 0, 0, -.022, clear(0xc4e2e6, .22), { th: .018, so: .6 }); gpane(g, W, Hh, 0, 0, .022, clear(0xc4e2e6, .22), { th: .018, so: .6, edge: false }); box(g, W - .01, Hh - .01, .01, new T.MeshStandardMaterial({ color: 0xf3eee0, transparent: true, opacity: .6, roughness: .35, depthWrite: false }), 0, 0, 0, { cast: false }); },
    g => { gpane(g, W, Hh, 0, 0, -.036, clear(0xc4e2e6, .2), { th: .012, so: .5 }); gpane(g, W, Hh, 0, 0, .036, clear(0xc4e2e6, .2), { th: .012, so: .6, edge: false });
      const sp = new T.MeshStandardMaterial({ color: 0xd3d7dc, metalness: 1, roughness: .28, envMapIntensity: 1.4 });
      box(g, W - .03, .032, .06, sp, 0, Hh / 2 - .03, 0); box(g, W - .03, .032, .06, sp, 0, -Hh / 2 + .03, 0); box(g, .032, Hh - .06, .06, sp, -W / 2 + .03, 0, 0); box(g, .032, Hh - .06, .06, sp, W / 2 - .03, 0, 0); },
    g => gpane(g, W, Hh, 0, 0, 0, new T.MeshStandardMaterial({ color: 0xf3f6f6, roughness: .8, transparent: true, opacity: .8, depthWrite: false, side: T.DoubleSide }), { th: .03, streak: false }),
    g => { gpane(g, W, Hh, 0, 0, 0, MAT.glass(0x2d343a, .76, 1.4), { th: .03, so: .4 }); },
    g => { gpane(g, W, Hh, 0, 0, 0, MAT.glass(0x8d6137, .68, 1.4), { th: .03, so: .4 }); }
  ];
  for (let i = 0; i < 6; i++) {
    const row = i < 4 ? 0 : 1, k = row ? i - 4 : i, g = new T.Group();
    const x = row ? (k ? 1.7 : -1.7) : (k - 1.5) * 1.7, z = row ? -1.05 : .5, y0 = row ? .46 : .16;
    g.position.set(x, y0 + .06 + Hh / 2, z); g.rotation.y = (row ? (k ? -.08 : .08) : (k - 1.5) * -.07); P.add(g);
    build[i](g);
    box(g, W + .06, .1, .16, edgeBase, 0, -Hh / 2 - .05 + .0, 0);
    const pl = new T.Mesh(new T.PlaneGeometry(.64, .16), new T.MeshBasicMaterial({ map: label(names[i]), toneMapped: false }));
    pl.position.set(0, -Hh / 2 - .06 + .02, .5); pl.rotation.x = -1.2; g.add(pl);
  }
  fitCam(P, { az: 12, el: 14, fx: .9, fy: .84, dy: .35 });
};

/* ---------- Mesh panel ---------- */
SCENES['mesh-panel'] = function () {
  stage({ light: { sunPos: [-9, 11, 8], hemi: .38 } });
  deck(12, 5, 0, 1.4);
  wall(12, 5.0, 0, -1.2, .4, 0xe9e4d9); windowOnWall(-3.4, 2.6, -1.0, 1.6, 1.7); windowOnWall(3.4, 2.6, -1.0, 1.6, 1.7);
  const P = groupAt(0, 0, 0), al = MAT.al(0x2b2f34);
  const tex = meshTex(76, 10, '#ffffff'); tex.repeat.set(3, 3.6);
  const dep = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, map: tex, alphaTest: .45 });
  const pw = 1.45, ph = 2.35, n = 4, x0 = -(n * pw) / 2 + pw / 2;
  const meshM = new T.MeshStandardMaterial({ color: 0x86633a, metalness: .75, roughness: .4, map: tex, alphaTest: .45, side: T.DoubleSide, envMapIntensity: 1.2 });
  for (let i = 0; i < n; i++) {
    const cx = x0 + i * pw, g = new T.Group(); g.position.set(cx, 0, .55); P.add(g);
    frame(g, pw - .02, ph, .07, .09, al, 0, .1 + ph / 2, 0);
    const m = new T.Mesh(new T.PlaneGeometry(pw - .16, ph - .16), meshM); m.position.set(0, .1 + ph / 2, 0); m.castShadow = true; m.receiveShadow = true; m.customDepthMaterial = dep; g.add(m);
    box(g, .04, ph - .1, .07, al, 0, .1 + ph / 2, -.01);
  }
  box(P, n * pw + .2, .1, .3, al, 0, .05, .55); box(P, n * pw + .2, .1, .26, al, 0, ph + .17, .55);
  plant(scene, -3.6, 1.8, 1.4); plant(scene, 3.4, 2.0, 1.2); tallPlant(scene, -4.8, .8, 1.0);
  fitCam(P, { az: 28, el: 7, fx: .9, fy: .78, dy: 0 });
};
