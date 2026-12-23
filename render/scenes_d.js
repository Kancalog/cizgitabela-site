/* D grubu: açılır kapanır (teleskopik) kavisli cam çatı — raylı, iç içe geçen kemer modülleri.
   Üç konum: 'yari' (kısmen açık, ürün kartı), 'acik' (toplanmış), 'kapali' (tamamen kapalı). */

/* yardımcı: bir masanın etrafına sandalye diz */
function seatsAround(tx, tz, n, rad, off, col) {
  for (let i = 0; i < n; i++) {
    const ang = off + i * (Math.PI * 2 / n), x = tx + Math.sin(ang) * rad, z = tz + Math.cos(ang) * rad;
    chair(scene, x, z, Math.atan2(tx - x, tz - z), col);
  }
}

/* tek kemer modülü: kaburgalar, çıtalar, çatı + yan camlar; istenirse camlı ön cephe ve çift kanatlı kapı */
function archModule(V, o) {
  const al = MAT.al(), roofGlass = MAT.glass(0x9fc4d4, .24, 1.2), sideGlass = GLASS();
  const a = o.a, h0 = o.h0, b = o.b, N = 12, nb = o.nb, bay = o.bay, z0 = o.z0;
  const dep = nb * bay, zE = z0 + dep, zM = z0 + dep / 2;
  const pts = [];
  for (let k = 0; k <= N; k++) { const t = Math.PI * k / N; pts.push([a * Math.cos(t), h0 + b * Math.sin(t)]); }

  /* kaburgalar + dikey ayaklar */
  for (let k = 0; k <= nb; k++) {
    const z = z0 + k * bay;
    [-1, 1].forEach(s => box(V, .16, h0, .09, al, s * a, h0 / 2, z));
    for (let i = 0; i < N; i++) {
      const p = pts[i], q = pts[i + 1];
      const len = Math.hypot(q[0] - p[0], q[1] - p[1]), ang = Math.atan2(q[1] - p[1], q[0] - p[0]);
      const r = box(V, len + .04, .17, .09, al, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z);
      r.rotation.z = ang;
    }
  }
  /* kemer boyunca yatay çıtalar, saçak kirişi ve alt (raylı) kiriş */
  for (let i = 1; i < N; i++) box(V, .07, .08, dep + .09, al, pts[i][0], pts[i][1], zM);
  [-1, 1].forEach(s => {
    box(V, .2, .2, dep + .09, al, s * a, h0, zM);
    box(V, .22, .22, dep + .09, al, s * a, .11, zM);
  });

  /* çatı camları (düz, kesitli) + dikey yan camlar */
  for (let k = 0; k < nb; k++) {
    const zc = z0 + (k + .5) * bay;
    for (let i = 0; i < N; i++) {
      const p = pts[i], q = pts[i + 1];
      const tx = q[0] - p[0], ty = q[1] - p[1], len = Math.hypot(tx, ty);
      const tv = new T.Vector3(tx / len, ty / len, 0), xv = new T.Vector3(0, 0, 1), zv = new T.Vector3().crossVectors(xv, tv);
      const g = new T.Group(); g.position.set((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, zc);
      g.setRotationFromMatrix(new T.Matrix4().makeBasis(xv, tv, zv));
      V.add(g);
      gpane(g, bay - .13, len - .06, 0, 0, 0, roofGlass, { th: .016, so: .55 });
    }
    [-1, 1].forEach(s => gpane(V, bay - .13, h0 - .26, s * a, .22 + (h0 - .26) / 2, zc, sideGlass, { ry: Math.PI / 2, th: .016, so: .5 }));
  }

  /* tepe ışık çizgisi */
  box(V, .03, .02, dep - .2, new T.MeshBasicMaterial({ color: 0xffefc8 }), 0, h0 + b - .07, zM, { cast: false });

  /* camlı ön cephe: kemer biçiminde cam, dikey çıtalar, yatay çıta, çift kanatlı kapı */
  if (o.endWall) {
    const sh = new T.Shape(); sh.moveTo(-a + .09, .22); sh.lineTo(a - .09, .22);
    for (let i = 0; i <= N; i++) sh.lineTo(pts[i][0] * .975, h0 + (pts[i][1] - h0) * .965);
    sh.closePath();
    const geo = new T.ExtrudeGeometry(sh, { depth: .016, bevelEnabled: false }); geo.translate(0, 0, -.008);
    const eg = new T.Mesh(geo, sideGlass); eg.position.z = zE; eg.renderOrder = 2; V.add(eg);
    const archY = x => h0 + b * Math.sqrt(Math.max(0, 1 - (x / a) * (x / a)));
    [-.8, -.54, -.3, .3, .54, .8].forEach(f => { const x = f * a, hh = archY(x) - .22 - .1; box(V, .07, hh, .08, al, x, .22 + hh / 2, zE); });
    const yT = 2.3, xt = yT > h0 ? a * Math.sqrt(Math.max(0, 1 - Math.pow((yT - h0) / b, 2))) : a;
    box(V, 2 * xt - .12, .06, .08, al, 0, yT, zE);
    [-1, 1].forEach(s => {
      frame(V, .8, 2.04, .06, .07, al, s * .42, .22 + 1.02, zE + .02);
      gpane(V, .68, 1.92, s * .42, .22 + 1.02, zE + .02, sideGlass, { th: .014, so: .4, edge: false });
      cyl(V, .012, .012, .55, MAT.steel(), s * .08, 1.15, zE + .07);
    });
  }
  return zE;
}

function retractable(state) {
  stage({ light: { sunPos: [-9, 13, 8], hemi: .4 } });
  const al = MAT.al();
  deck(15, 12.5, 0, .6);

  const zA = -3.3, bay = 1.05, nb = 2;
  const BASE = { a: 3.6, h0: 1.5, b: 2.6 };
  const SC = [1, .9, .8];                                           // sabit büyük modül + iki kayan modül
  const OFF = { yari: [0, .55, 2.1], acik: [0, .22, .44], kapali: [0, 1.8, 3.6] }[state];
  const railEnd = 2.7;                                              // ray boyu: tam kapalı konuma kadar

  /* arka bina duvarı + pencereler */
  wall(18, 7.6, 0, zA - .21, .3);
  windowOnWall(-5.4, 3.95, zA - .06, 1.4, 1.7); windowOnWall(5.4, 3.95, zA - .06, 1.4, 1.7);

  /* taş döşeme (ray alanı dahil) */
  box(scene, 8.2, .03, 7.0, new T.MeshStandardMaterial({ map: stoneTex([4, 4], [150, 142, 131]), roughness: .6 }), 0, .015, (zA + 3.7) / 2, { cast: false });

  const V = groupAt(0, 0, 0);
  SC.forEach((s, i) => archModule(V, { a: BASE.a * s, h0: BASE.h0 * s, b: BASE.b * s, nb, bay, z0: zA + OFF[i], endWall: i === 2 }));

  /* raylar: kayan her modülün kendi ray çifti, ön uca kadar uzanır; uçta tampon */
  const railLen = railEnd - zA;
  [1, 2].forEach(i => [-1, 1].forEach(sg => {
    const x = sg * BASE.a * SC[i];
    box(V, .09, .035, railLen, al, x, .0475, zA + railLen / 2, { cast: false });
    box(V, .16, .11, .1, al, x, .085, railEnd);
  }));

  /* bar: ahşap panel, raflar, şişeler, tezgâh, tabureler */
  box(scene, 3.9, 2.7, .05, MAT.wood(0x6b4f37), 0, 1.35, zA - .035);
  [1.35, 1.9].forEach(y => box(scene, 3.6, .035, .2, MAT.wood(0x8a6a49), 0, y, zA + .08));
  const bottleCols = [0x3f6b4a, 0x8b5a2b, 0xcfd6d3, 0x2f4f6d, 0x7a3b2e];
  for (let r = 0; r < 2; r++) for (let i = 0; i < 9; i++) {
    const y = r ? 1.9 : 1.35, x = -1.55 + i * .39;
    cyl(scene, .032, .032, .22, new T.MeshStandardMaterial({ color: bottleCols[(i + r * 2) % 5], roughness: .25, metalness: .1 }), x, y + .13, zA + .08, null, 12);
  }
  box(scene, 3.4, 1.0, .6, MAT.wood(0x3e3026), 0, .5, zA + 1.0);
  box(scene, 3.55, .05, .72, new T.MeshStandardMaterial({ color: 0xdcd6cc, roughness: .35 }), 0, 1.025, zA + 1.0);
  [-1.2, 0, 1.2].forEach(x => { cyl(scene, .2, .17, .045, al, x, .7, zA + 1.8, null, 20); cyl(scene, .025, .025, .68, al, x, .35, zA + 1.8, null, 8); });

  /* masalar: konuma göre kapalı alanın altında ya da açıkta */
  const TABLES = {
    yari:   [[-1.75, -.3, 3, .5], [1.75, -.3, 3, 3.6], [-2.0, 2.2, 3, .2], [2.0, 2.3, 3, 3.4]],
    acik:   [[-1.9, .3, 3, .4], [1.9, .2, 3, 3.5], [-1.9, 2.1, 3, .2], [1.9, 2.2, 3, 3.4]],
    kapali: [[-1.75, -.2, 3, .5], [1.75, -.2, 3, 3.6], [-1.75, 1.15, 3, .3], [1.75, 1.2, 3, .6]],
  }[state];
  TABLES.forEach(t => { roundTable(scene, t[0], t[1], .46); seatsAround(t[0], t[1], t[2], .78, t[3], 0x30343a); });

  /* bitkiler */
  tallPlant(scene, -2.3, zA + .7, 1.2); tallPlant(scene, 2.3, zA + .7, 1.15);
  plant(scene, -4.6, 3.2, 1.2); plant(scene, 4.5, 3.1, 1.1); plant(scene, 5.1, 2.4, .85, 'dark');
  tallPlant(scene, -5.3, -2.6, 1.2); tallPlant(scene, 5.4, -2.7, 1.05);

  fitCam(V, { az: 34, el: 19, fx: .86, fy: .8, dy: -.2 });
}

SCENES['acilir-kapanir-cam-cati'] = function () { retractable('yari'); };
SCENES['acilir-kapanir-cam-cati-acik'] = function () { retractable('acik'); };
SCENES['acilir-kapanir-cam-cati-kapali'] = function () { retractable('kapali'); };
