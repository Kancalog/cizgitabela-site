/* D grubu: kavisli (tonoz) cam çatı — restoran/teras üstü, çokgen (kesitli) kemerler, dikey yan cam, camlı ön cephe */

/* yardımcı: bir masanın etrafına sandalye diz */
function seatsAround(tx, tz, n, rad, off, col) {
  for (let i = 0; i < n; i++) {
    const ang = off + i * (Math.PI * 2 / n), x = tx + Math.sin(ang) * rad, z = tz + Math.cos(ang) * rad;
    chair(scene, x, z, Math.atan2(tx - x, tz - z), col);
  }
}

SCENES['kavisli-cam-cati'] = function () {
  stage({ light: { sunPos: [-9, 13, 8], hemi: .4 } });
  const al = MAT.al();
  const roofGlass = MAT.glass(0x9fc4d4, .24, 1.2), sideGlass = GLASS();
  deck(15, 12.5, 0, .6);

  /* ölçüler (m): yarı açıklık a, dikey yan yükseklik h0, kemer yüksekliği b */
  const a = 3.6, h0 = 1.5, b = 2.6, N = 12, bays = 5, bay = 1.3;
  const zA = -3.3, zB = zA + bays * bay, zMid = (zA + zB) / 2, dep = zB - zA;

  /* arka bina duvarı + kemerin dışındaki pencereler */
  wall(18, 7.6, 0, zA - .21, .3);
  windowOnWall(-5.3, 3.95, zA - .06, 1.4, 1.7); windowOnWall(5.3, 3.95, zA - .06, 1.4, 1.7);

  /* kemer noktaları (yarım elips, sağ ayaktan sol ayağa) */
  const pts = [];
  for (let k = 0; k <= N; k++) { const t = Math.PI * k / N; pts.push([a * Math.cos(t), h0 + b * Math.sin(t)]); }

  const V = groupAt(0, 0, 0);

  /* iç zemin: taş karo */
  box(scene, 2 * a - .3, .03, dep - .05, new T.MeshStandardMaterial({ map: stoneTex([4, 4], [150, 142, 131]), roughness: .6 }), 0, .015, zMid, { cast: false });

  /* kemer kaburgaları + dikey ayaklar */
  for (let k = 0; k <= bays; k++) {
    const z = zA + k * bay;
    [-1, 1].forEach(s => box(V, .16, h0, .09, al, s * a, h0 / 2, z));
    for (let i = 0; i < N; i++) {
      const p = pts[i], q = pts[i + 1];
      const len = Math.hypot(q[0] - p[0], q[1] - p[1]), ang = Math.atan2(q[1] - p[1], q[0] - p[0]);
      const r = box(V, len + .04, .17, .09, al, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z);
      r.rotation.z = ang;
    }
  }
  /* yatay bağlantı çıtaları (kemer boyunca düğüm noktalarında), saçak kirişi ve alt eşik */
  for (let i = 1; i < N; i++) box(V, .07, .08, dep + .09, al, pts[i][0], pts[i][1], zMid);
  [-1, 1].forEach(s => {
    box(V, .2, .2, dep + .09, al, s * a, h0, zMid);
    box(V, .22, .22, dep + .09, al, s * a, .11, zMid);
  });

  /* çatı camları: her kemer parçası × her aks arası düz (kesitli) cam */
  for (let k = 0; k < bays; k++) {
    const zc = zA + (k + .5) * bay;
    for (let i = 0; i < N; i++) {
      const p = pts[i], q = pts[i + 1];
      const tx = q[0] - p[0], ty = q[1] - p[1], len = Math.hypot(tx, ty);
      const tv = new T.Vector3(tx / len, ty / len, 0), xv = new T.Vector3(0, 0, 1), zv = new T.Vector3().crossVectors(xv, tv);
      const g = new T.Group(); g.position.set((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, zc);
      g.setRotationFromMatrix(new T.Matrix4().makeBasis(xv, tv, zv));
      V.add(g);
      gpane(g, bay - .13, len - .06, 0, 0, 0, roofGlass, { th: .016, so: .55 });
    }
    /* dikey yan camlar */
    [-1, 1].forEach(s => gpane(V, bay - .13, h0 - .26, s * a, .22 + (h0 - .26) / 2, zc, sideGlass, { ry: Math.PI / 2, th: .016, so: .5 }));
  }

  /* camlı ön cephe (kemer biçiminde tek cam levha + dikey çıtalar + çift kanatlı kapı) */
  const sh = new T.Shape(); sh.moveTo(-a + .09, .22); sh.lineTo(a - .09, .22);
  for (let i = 0; i <= N; i++) sh.lineTo(pts[i][0] * .975, h0 + (pts[i][1] - h0) * .965);
  sh.closePath();
  const geo = new T.ExtrudeGeometry(sh, { depth: .016, bevelEnabled: false }); geo.translate(0, 0, -.008);
  const endGlass = new T.Mesh(geo, sideGlass); endGlass.position.z = zB; endGlass.renderOrder = 2; V.add(endGlass);
  const archY = x => h0 + b * Math.sqrt(Math.max(0, 1 - (x / a) * (x / a)));
  [-2.7, -1.8, -.85, .85, 1.8, 2.7].forEach(x => { const hh = archY(x) - .22 - .1; box(V, .07, hh, .08, al, x, .22 + hh / 2, zB); });
  box(V, 2 * a - .2, .06, .08, al, 0, 2.3, zB);                                    // kapı başlığı / yatay çıta
  [-1, 1].forEach(s => {
    frame(V, .8, 2.04, .06, .07, al, s * .42, .22 + 1.02, zB + .02);
    gpane(V, .68, 1.92, s * .42, .22 + 1.02, zB + .02, sideGlass, { th: .014, so: .4, edge: false });
    cyl(V, .012, .012, .55, MAT.steel(), s * .08, 1.15, zB + .07);
  });

  /* tepe aydınlatma çizgisi + sarkıt lambalar */
  const led = new T.MeshBasicMaterial({ color: 0xffefc8 });
  box(V, .03, .02, dep - .2, led, 0, h0 + b - .07, zMid, { cast: false });
  [-1.7, 0, 1.7].forEach(z => {
    cyl(V, .006, .006, 1.3, MAT.al(), 0, h0 + b - .72, z, { cast: false }, 6);
    const dome = new T.Mesh(new T.SphereGeometry(.22, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), new T.MeshStandardMaterial({ color: 0x3a3f45, roughness: .5, metalness: .3, side: T.DoubleSide }));
    dome.position.set(0, h0 + b - 1.42, z); dome.castShadow = true; V.add(dome);
    const bulb = new T.Mesh(new T.SphereGeometry(.07, 12, 8), led); bulb.position.set(0, h0 + b - 1.46, z); V.add(bulb);
  });

  /* bar: ahşap panel, raf, şişeler, tezgâh */
  box(scene, 3.9, 2.7, .05, MAT.wood(0x6b4f37), 0, 1.35, zA - .035);
  [1.35, 1.9].forEach(y => box(scene, 3.6, .035, .2, MAT.wood(0x8a6a49), 0, y, zA + .08));
  const bottleCols = [0x3f6b4a, 0x8b5a2b, 0xcfd6d3, 0x2f4f6d, 0x7a3b2e];
  for (let r = 0; r < 2; r++) for (let i = 0; i < 9; i++) {
    const y = r ? 1.9 : 1.35, x = -1.55 + i * .39;
    cyl(scene, .032, .032, .22, new T.MeshStandardMaterial({ color: bottleCols[(i + r * 2) % 5], roughness: .25, metalness: .1 }), x, y + .13, zA + .08, null, 12);
  }
  box(scene, 3.4, 1.0, .6, MAT.wood(0x3e3026), 0, .5, zA + 1.15);
  box(scene, 3.55, .05, .72, new T.MeshStandardMaterial({ color: 0xdcd6cc, roughness: .35 }), 0, 1.025, zA + 1.15);
  [-1.2, 0, 1.2].forEach(x => { cyl(scene, .2, .17, .045, MAT.al(), x, .7, zA + 1.95, null, 20); cyl(scene, .025, .025, .68, MAT.al(), x, .35, zA + 1.95, null, 8); });

  /* salon: yuvarlak masalar + sandalyeler, iç ağaçlar */
  [[-1.95, -.5, 3, .3], [1.95, -.5, 3, 3.4], [-1.95, 1.5, 3, 3.1], [1.95, 1.55, 3, .6]].forEach(t => {
    roundTable(scene, t[0], t[1], .46);
    seatsAround(t[0], t[1], t[2], .78, t[3], 0x30343a);
  });
  tallPlant(scene, -3.0, zA + .65, 1.55); tallPlant(scene, 3.0, zA + .65, 1.45);
  tallPlant(scene, 3.02, zB - .55, 1.25);

  /* dış mekân: saksılar */
  plant(scene, -4.9, 3.6, 1.2); plant(scene, 4.5, 3.45, 1.1); plant(scene, 5.2, 2.7, .85, 'dark');
  tallPlant(scene, -5.3, -2.6, 1.2); tallPlant(scene, 5.4, -2.7, 1.05);

  fitCam(V, { az: 34, el: 19, fx: .86, fy: .82, dy: -.2 });
};
