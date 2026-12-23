/* lib2: cam levha (kenar + yansıma), otomatik kadraj, gökyüzü/deniz */
'use strict';
const _EDGE = new T.MeshStandardMaterial({ color: 0x86cfc2, roughness: .25, metalness: 0, transparent: true, opacity: .8, envMapIntensity: 1.4, depthWrite: false });
function _streakTex(v) {
  const c = document.createElement('canvas'); c.width = 256; c.height = 256;
  const g = c.getContext('2d'); g.clearRect(0, 0, 256, 256);
  g.translate(128, 128); g.rotate(-.62);
  const band = (off, w, a) => {
    const gr = g.createLinearGradient(off - w, 0, off + w, 0);
    gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(.5, 'rgba(255,255,255,' + a + ')'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr; g.fillRect(off - w, -400, 2 * w, 800);
  };
  if (v === 0) { band(-46, 44, .38); band(22, 11, .5); band(48, 5, .32); }
  else if (v === 1) { band(-10, 50, .34); band(58, 9, .46); band(-70, 6, .3); }
  else { band(-60, 30, .32); band(-6, 12, .5); band(40, 38, .26); }
  const t = new T.CanvasTexture(c); t.encoding = T.sRGBEncoding; return t;
}
const _STREAKS = [_streakTex(0), _streakTex(1), _streakTex(2)];
let _sk = 0;

/* cam levha: grup döner (rx,ry,rz), yüzü +z */
function gpane(parent, w, h, x, y, z, mat, o) {
  o = o || {};
  const th = o.th || .012, g = new T.Group(); g.position.set(x, y, z);
  g.rotation.set(o.rx || 0, o.ry || 0, o.rz || 0); parent.add(g);
  const m = new T.Mesh(new T.BoxGeometry(w, h, th), mat); m.renderOrder = 2; g.add(m);
  if (o.edge !== false) {
    const e = Math.max(th * 1.1, .014), t2 = th * 1.06;
    [[w, e, 0, h / 2 - e / 2], [w, e, 0, -h / 2 + e / 2], [e, h - 2 * e, -w / 2 + e / 2, 0], [e, h - 2 * e, w / 2 - e / 2, 0]].forEach(a => {
      const b = new T.Mesh(new T.BoxGeometry(a[0], a[1], t2), _EDGE); b.position.set(a[2], a[3], 0); b.renderOrder = 3; g.add(b);
    });
  }
  if (o.streak !== false) {
    const sm = new T.Mesh(new T.PlaneGeometry(w - .03, h - .03), new T.MeshBasicMaterial({ map: _STREAKS[(_sk++) % 3], transparent: true, opacity: o.so || .55, depthWrite: false, side: T.DoubleSide }));
    sm.position.z = th / 2 + .003; sm.renderOrder = 4; g.add(sm);
  }
  return g;
}
/* yamuk cam levha (u,v düzleminde; kalınlık x yönünde) — yan duvarlar için */
function trapPane(parent, zA, zB, y0, hA, hB, x, mat, th) {
  th = th || .012;
  const sh = new T.Shape(); sh.moveTo(zA, y0); sh.lineTo(zB, y0); sh.lineTo(zB, y0 + hB); sh.lineTo(zA, y0 + hA); sh.closePath();
  const geo = new T.ExtrudeGeometry(sh, { depth: th, bevelEnabled: false }); geo.translate(0, 0, -th / 2);
  const g = new T.Group(); g.position.x = x; g.rotation.y = -Math.PI / 2; parent.add(g);
  const m = new T.Mesh(geo, mat); m.renderOrder = 2; g.add(m);
  const pts = [[zA, y0], [zB, y0], [zB, y0 + hB], [zA, y0 + hA]];
  for (let i = 0; i < 4; i++) {
    const a = pts[i], b = pts[(i + 1) % 4], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const e = new T.Mesh(new T.BoxGeometry(len, .016, th * 1.06), _EDGE);
    e.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0); e.rotation.z = Math.atan2(b[1] - a[1], b[0] - a[0]); e.renderOrder = 3; g.add(e);
  }
  return g;
}

/* otomatik kadraj: obj sınır kutusu kadrajı dolduracak şekilde kamerayı yerleştirir */
function fitCam(obj, o) {
  o = o || {};
  obj.updateMatrixWorld(true);
  const hero = VIEW === 'hero';
  const fov = o.fov || 30, az = (o.az === undefined ? 32 : o.az) * Math.PI / 180, el = (o.el === undefined ? 12 : o.el) * Math.PI / 180;
  const fx = hero ? (o.hfx || .5) : (o.fx || .8), fy = hero ? (o.hfy || .8) : (o.fy || .78), shift = hero ? (o.hshift === undefined ? .22 : o.hshift) : (o.shift || 0);
  const vbox = (root) => { const b = new T.Box3(); root.traverse(m => { if (!m.isMesh) return; let v = true, a = m; while (a) { if (!a.visible) v = false; a = a.parent; } if (v) b.expandByObject(m); }); return b; };
  const box = vbox(obj);
  (o.include || []).forEach(q => box.union(vbox(q)));
  const c = box.getCenter(new T.Vector3());
  const tgt = c.clone(); tgt.y += (o.dy || 0);
  camera.aspect = W / H; camera.fov = fov; camera.clearViewOffset(); camera.updateProjectionMatrix();
  const dir = new T.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el));
  const cs = [];
  [box.min.x, box.max.x].forEach(x => [box.min.y, box.max.y].forEach(y => [box.min.z, box.max.z].forEach(z => cs.push(new T.Vector3(x, y, z)))));
  let lo = 1, hi = 300;
  for (let i = 0; i < 42; i++) {
    const d = (lo + hi) / 2;
    camera.position.copy(tgt).addScaledVector(dir, d); camera.lookAt(tgt); camera.updateMatrixWorld(true);
    let mx = 0, my = 0;
    cs.forEach(p => { const q = p.clone().project(camera); mx = Math.max(mx, Math.abs(q.x)); my = Math.max(my, Math.abs(q.y)); });
    if (mx <= fx && my <= fy) hi = d; else lo = d;
  }
  camera.position.copy(tgt).addScaledVector(dir, hi); camera.lookAt(tgt); camera.updateMatrixWorld(true);
  if (shift) camera.setViewOffset(W, H, -shift * W, 0, W, H);
  return { box, tgt, dist: hi };
}

/* gökyüzü + deniz (ufuk çizgisi, sis ile birleşir) */
function skyDome(o) {
  o = o || {};
  const c = document.createElement('canvas'); c.width = 8; c.height = 512; const g = c.getContext('2d');
  const gr = g.createLinearGradient(0, 0, 0, 512);
  gr.addColorStop(0, o.top || '#4f8fd0'); gr.addColorStop(.28, o.mid || '#9cc4e8'); gr.addColorStop(.47, o.hor || '#e6eef4'); gr.addColorStop(1, o.hor || '#e6eef4');
  g.fillStyle = gr; g.fillRect(0, 0, 8, 512);
  const tex = new T.CanvasTexture(c); tex.encoding = T.sRGBEncoding;
  const dome = new T.Mesh(new T.SphereGeometry(300, 32, 16), new T.MeshBasicMaterial({ map: tex, side: T.BackSide, fog: false, depthWrite: false, toneMapped: false }));
  dome.renderOrder = -10; scene.add(dome); return dome;
}
function seaPlane(y, color) {
  const tex = canvasTex(512, 512, (g, w, h) => {
    g.fillStyle = '#ffffff'; g.fillRect(0, 0, w, h);
    for (let k = 0; k < 1800; k++) { g.fillStyle = 'rgba(' + (rr(0, 1) > .5 ? '120,170,205' : '255,255,255') + ',' + rr(.03, .1) + ')'; g.fillRect(rr(0, w), rr(0, h), rr(10, 60), rr(1, 3)); }
  }, [120, 120]);
  const m = new T.Mesh(new T.PlaneGeometry(2400, 2400), new T.MeshStandardMaterial({ color: color || 0x0f4f7d, map: tex, roughness: .42, metalness: 0, envMapIntensity: .45 }));
  m.rotation.x = -Math.PI / 2; m.position.y = y; m.receiveShadow = true; scene.add(m); return m;
}
