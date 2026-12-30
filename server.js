'use strict';
// Çizgi Yapı Müşteri Takibi sunucusu: Node.js (yerleşik sqlite) — dış bağımlılık yok. Giriş yapısı Çizgi Stok ile aynıdır.
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { DatabaseSync } = require('node:sqlite');

const DATA = process.env.DATA_DIR || path.join(__dirname, 'data');
const BACKUPS = path.join(DATA, 'backups');
const SETUP_CODE = process.env.SETUP_CODE || '';
const PORT = Number(process.env.PORT || 3000);
const SECURE_COOKIE = process.env.INSECURE_COOKIE ? '' : '; Secure';
fs.mkdirSync(BACKUPS, { recursive: true });

const db = new DatabaseSync(path.join(DATA, 'musteri.db'));
db.exec(`
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, name TEXT NOT NULL, pass TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user');
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS musteri(id TEXT PRIMARY KEY, sira INTEGER NOT NULL, v INTEGER NOT NULL, doc TEXT NOT NULL, kim TEXT NOT NULL DEFAULT '', t INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
`);
const stmts = new Map();
const st = sql => { let s = stmts.get(sql); if (!s) { s = db.prepare(sql); stmts.set(sql, s); } return s; };
const get = (sql, ...a) => st(sql).get(...a);
const all = (sql, ...a) => st(sql).all(...a);
const run = (sql, ...a) => st(sql).run(...a);
const setting = k => { const r = get('SELECT value FROM settings WHERE key=?', k); return r ? r.value : null; };
const setSetting = (k, v) => run('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', k, v);
const dayKey = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
const kadi = s => str(s, 40).toLocaleLowerCase('tr').replace(/ı/g, 'i');

class HttpError extends Error { constructor(code, msg) { super(msg); this.code = code; } }
const fail = (code, msg) => { throw new HttpError(code, msg); };

/* ---------- şifre ve oturum ---------- */
function hashPass(p) {
  const salt = crypto.randomBytes(16);
  return salt.toString('hex') + ':' + crypto.scryptSync(p, salt, 64).toString('hex');
}
function checkPass(p, stored) {
  const [s, h] = String(stored).split(':');
  if (!s || !h) return false;
  const calc = crypto.scryptSync(p, Buffer.from(s, 'hex'), 64);
  const want = Buffer.from(h, 'hex');
  return want.length === calc.length && crypto.timingSafeEqual(calc, want);
}
function safeEq(a, b) {
  const x = Buffer.from(String(a)), y = Buffer.from(String(b));
  return x.length === y.length && crypto.timingSafeEqual(x, y);
}
const SESSION_DAYS = 30;
function createSession(res, uid) {
  const token = crypto.randomBytes(32).toString('hex');
  run('INSERT INTO sessions(token,user_id,expires) VALUES(?,?,?)', token, uid, Date.now() + SESSION_DAYS * 864e5);
  res.setHeader('Set-Cookie', `sid=${token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=${SESSION_DAYS * 86400}${SECURE_COOKIE}`);
}
function cookie(req, name) {
  const m = String(req.headers.cookie || '').match(new RegExp('(?:^|;\\s*)' + name + '=([^;]+)'));
  return m ? m[1] : null;
}
function currentUser(req) {
  const t = cookie(req, 'sid');
  if (!t || !/^[a-f0-9]{64}$/.test(t)) return null;
  const s = get('SELECT user_id,expires FROM sessions WHERE token=?', t);
  if (!s || s.expires < Date.now()) return null;
  return get('SELECT id,username,name,role FROM users WHERE id=?', s.user_id) || null;
}
const loginFails = new Map();
function ipOf(req) { return String(req.headers['x-forwarded-for'] || req.socket.remoteAddress || '').split(',')[0].trim(); }
function checkRate(ip) {
  const r = loginFails.get(ip);
  if (r && r.n >= 10 && r.until > Date.now()) fail(429, 'Çok fazla hatalı deneme. 15 dakika sonra tekrar deneyin.');
}
function noteFail(ip) {
  const r = loginFails.get(ip);
  if (!r || r.until < Date.now()) loginFails.set(ip, { n: 1, until: Date.now() + 15 * 6e4 });
  else r.n++;
}

/* ---------- HTTP yardımcıları ---------- */
function readBody(req, limit) {
  return new Promise((resolve, reject) => {
    const chunks = []; let size = 0;
    req.on('data', c => { size += c.length; if (size > limit) { reject(new HttpError(413, 'Dosya çok büyük.')); req.destroy(); } else chunks.push(c); });
    req.on('end', () => resolve(Buffer.concat(chunks)));
    req.on('error', reject);
  });
}
async function readJson(req, limit = 1e6) {
  const b = await readBody(req, limit);
  if (!b.length) return {};
  try { return JSON.parse(b.toString('utf8')); } catch (e) { fail(400, 'Geçersiz istek.'); }
}
function send(res, code, obj) {
  const b = Buffer.from(JSON.stringify(obj));
  res.writeHead(code, { 'Content-Type': 'application/json; charset=utf-8', 'Content-Length': b.length, 'Cache-Control': 'no-store' });
  res.end(b);
}
const str = (v, max) => String(v ?? '').trim().slice(0, max);

/* ---------- kayıtlar ---------- */
const DURUM = new Set(['yeni', 'ortakta', 'geldi', 'verildi', 'onay', 'red']);
const rev = () => Number(setting('rev') || 0);
const degisti = () => setSetting('rev', String(rev() + 1));
const oku = r => ({ ...JSON.parse(r.doc), sira: r.sira, _v: r.v });
function kaydet(id, d, kim) {
  if (!d || typeof d !== 'object' || d.id !== id || !Array.isArray(d.kalemler) || !DURUM.has(d.durum)) fail(400, 'Kayıt geçersiz.');
  const eski = get('SELECT sira,v FROM musteri WHERE id=?', id);
  // Başkası araya değişiklik yazdıysa üzerine yazılmaz.
  if (eski && Number(d._v) !== eski.v) fail(409, 'Bu kaydı bu arada başka biri değiştirdi. Güncel hali yüklendi, değişikliğinizi yeniden yapın.');
  let sira = eski ? eski.sira : Math.trunc(Number(d.sira)) || 0;
  if (!eski && (sira < 1 || get('SELECT 1 FROM musteri WHERE sira=?', sira))) sira = (get('SELECT MAX(sira) AS m FROM musteri').m || 0) + 1;
  const v = (eski ? eski.v : 0) + 1, doc = { ...d, sira, acildi: Number(d.acildi) || Date.now(), asama: Number(d.asama) || Date.now() };
  delete doc._v;
  const js = JSON.stringify(doc);
  if (js.length > 100000) fail(413, 'Kayıt çok büyük.');
  run('INSERT INTO musteri(id,sira,v,doc,kim,t) VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET v=excluded.v,doc=excluded.doc,kim=excluded.kim,t=excluded.t', id, sira, v, js, kim, Date.now());
  degisti();
  return { _v: v, sira };
}
// Önceki sürümden taşınan kayıtlar yalnızca ilk açılışta eklenir (base64 JSON; müşteri bilgisi olduğu için depoya yazılmaz).
if (process.env.ILK_KAYITLAR && !setting('tasindi')) {
  try {
    const ilk = JSON.parse(Buffer.from(process.env.ILK_KAYITLAR, 'base64').toString('utf8'));
    if (ilk.ayar) setSetting('ayar', JSON.stringify(ilk.ayar));
    for (const d of ilk.musteri) if (!get('SELECT 1 FROM musteri WHERE id=?', d.id)) kaydet(d.id, d, 'Aktarım');
    setSetting('tasindi', '1');
    console.log('İlk kayıtlar aktarıldı:', get('SELECT COUNT(*) AS n FROM musteri').n);
  } catch (e) { console.error('İlk kayıtlar aktarılamadı:', e.message); }
}

/* ---------- günlük yedek ---------- */
function dailyBackup() {
  try {
    const target = path.join(BACKUPS, 'musteri-' + dayKey(new Date()) + '.db');
    if (!fs.existsSync(target)) db.exec(`VACUUM INTO '${target.replace(/'/g, "''")}'`);
    const files = fs.readdirSync(BACKUPS).filter(f => /^musteri-\d{4}-\d{2}-\d{2}\.db$/.test(f)).sort();
    for (const f of files.slice(0, Math.max(0, files.length - 14))) fs.unlinkSync(path.join(BACKUPS, f));
  } catch (e) { console.error('Yedek alınamadı:', e.message); }
}
dailyBackup();
setInterval(dailyBackup, 3600e3).unref();
setInterval(() => run('DELETE FROM sessions WHERE expires<?', Date.now()), 6 * 3600e3).unref();

/* ---------- istek yönlendirme ---------- */
const TUR = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8' };
const DOSYA = new Map(fs.readdirSync(path.join(__dirname, 'public')).filter(f => TUR[path.extname(f)]).map(f => {
  const b = fs.readFileSync(path.join(__dirname, 'public', f));
  return ['/' + f, { b, tur: TUR[path.extname(f)], etag: '"' + crypto.createHash('sha256').update(b).digest('hex').slice(0, 20) + '"' }];
}));
const SEC_HEADERS = {
  'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY', 'Referrer-Policy': 'same-origin', 'X-Robots-Tag': 'noindex, nofollow',
  'Strict-Transport-Security': 'max-age=15552000',
  'Content-Security-Policy': "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data: blob:; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
};

async function handle(req, res) {
  for (const [k, v] of Object.entries(SEC_HEADERS)) res.setHeader(k, v);
  const url = new URL(req.url, 'http://x');
  const p = url.pathname, m = req.method;

  const f = (m === 'GET' || m === 'HEAD') && DOSYA.get(p === '/' ? '/index.html' : p);
  if (f) {
    const h = { 'Content-Type': f.tur, 'Cache-Control': 'no-cache', ETag: f.etag };
    if (req.headers['if-none-match'] === f.etag) { res.writeHead(304, h); return res.end(); }
    res.writeHead(200, h);
    return res.end(m === 'HEAD' ? undefined : f.b);
  }
  if (m === 'GET' && p === '/healthz') return send(res, 200, { ok: true });

  const mutating = m !== 'GET' && m !== 'HEAD';
  if (mutating && req.headers['x-cizgi'] !== '1') fail(403, 'Geçersiz istek.');

  // giriş gerektirmeyenler
  if (m === 'GET' && p === '/api/setup-needed') return send(res, 200, { needed: get('SELECT COUNT(*) AS n FROM users').n === 0 });
  if (m === 'POST' && p === '/api/setup') {
    const ip = ipOf(req); checkRate(ip);
    const b = await readJson(req);
    if (get('SELECT COUNT(*) AS n FROM users').n > 0) fail(409, 'Kurulum zaten yapılmış.');
    if (!SETUP_CODE || !safeEq(str(b.code, 100), SETUP_CODE)) { noteFail(ip); fail(403, 'Kurulum kodu hatalı.'); }
    const username = kadi(b.username), name = str(b.name, 60), pw = String(b.password || '');
    if (!/^[a-z0-9._-]{3,40}$/.test(username)) fail(400, 'Kullanıcı adı en az 3 karakter olmalı; harf, rakam, nokta ya da tire kullanın.');
    if (pw.length < 8) fail(400, 'Şifre en az 8 karakter olmalı.');
    const r = run('INSERT INTO users(username,name,pass,role) VALUES(?,?,?,?)', username, name || username, hashPass(pw), 'admin');
    createSession(res, Number(r.lastInsertRowid));
    return send(res, 200, { ok: true });
  }
  if (m === 'POST' && p === '/api/login') {
    const ip = ipOf(req); checkRate(ip);
    const b = await readJson(req);
    const u = get('SELECT * FROM users WHERE username=?', kadi(b.username));
    if (!u || !checkPass(String(b.password || ''), u.pass)) { noteFail(ip); fail(401, 'Kullanıcı adı ya da şifre hatalı.'); }
    loginFails.delete(ip);
    createSession(res, u.id);
    return send(res, 200, { ok: true });
  }

  const me = currentUser(req);
  if (!me) fail(401, 'Oturum açın.');
  const admin = me.role === 'admin';
  const needAdmin = () => { if (!admin) fail(403, 'Bu işlem için yönetici yetkisi gerekir.'); };

  if (m === 'POST' && p === '/api/logout') {
    run('DELETE FROM sessions WHERE token=?', cookie(req, 'sid'));
    res.setHeader('Set-Cookie', `sid=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0${SECURE_COOKIE}`);
    return send(res, 200, { ok: true });
  }
  if (m === 'GET' && p === '/api/me') return send(res, 200, me);

  let mm;
  if (m === 'GET' && p === '/api/state') {
    const r = rev();
    if (url.searchParams.get('rev') === String(r)) return send(res, 200, { rev: r });
    return send(res, 200, { rev: r, musteri: all('SELECT * FROM musteri ORDER BY sira').map(oku), ayar: JSON.parse(setting('ayar') || 'null') });
  }
  if ((mm = p.match(/^\/api\/musteri\/([a-z0-9]{4,40})$/))) {
    if (m === 'PUT') { const d = await readJson(req, 2e5); return send(res, 200, kaydet(mm[1], d, me.name)); }
    if (m === 'DELETE') { needAdmin(); run('DELETE FROM musteri WHERE id=?', mm[1]); degisti(); return send(res, 200, { ok: true }); }
  }
  if (m === 'PUT' && p === '/api/ayar') {
    const b = await readJson(req), y = {};
    for (const k of ['oad', 'otel', 'pesin', 'termin', 'kdv']) y[k] = str(b[k], 80);
    setSetting('ayar', JSON.stringify(y)); degisti();
    return send(res, 200, { ok: true });
  }

  /* kullanıcılar */
  if (p === '/api/users' && m === 'GET') { needAdmin(); return send(res, 200, all('SELECT id,username,name,role FROM users ORDER BY id')); }
  if (p === '/api/users' && m === 'POST') {
    needAdmin();
    const b = await readJson(req);
    const username = kadi(b.username), pw = String(b.password || '');
    if (!/^[a-z0-9._-]{3,40}$/.test(username)) fail(400, 'Kullanıcı adı en az 3 karakter olmalı; harf, rakam, nokta ya da tire kullanın.');
    if (pw.length < 8) fail(400, 'Şifre en az 8 karakter olmalı.');
    if (get('SELECT 1 FROM users WHERE username=?', username)) fail(409, 'Bu kullanıcı adı zaten var.');
    run('INSERT INTO users(username,name,pass,role) VALUES(?,?,?,?)', username, str(b.name, 60) || username, hashPass(pw), b.role === 'admin' ? 'admin' : 'user');
    return send(res, 200, { ok: true });
  }
  if ((mm = p.match(/^\/api\/users\/(\d+)(\/password)?$/))) {
    const uid = Number(mm[1]);
    if (m === 'PUT' && mm[2]) {
      if (uid !== me.id) needAdmin();
      const b = await readJson(req); const pw = String(b.password || '');
      if (pw.length < 8) fail(400, 'Şifre en az 8 karakter olmalı.');
      run('UPDATE users SET pass=? WHERE id=?', hashPass(pw), uid);
      run('DELETE FROM sessions WHERE user_id=? AND token<>?', uid, cookie(req, 'sid'));
      return send(res, 200, { ok: true });
    }
    if (m === 'DELETE' && !mm[2]) {
      needAdmin();
      if (uid === me.id) fail(400, 'Kendi hesabınızı silemezsiniz.');
      run('DELETE FROM sessions WHERE user_id=?', uid); run('DELETE FROM users WHERE id=?', uid);
      return send(res, 200, { ok: true });
    }
  }

  if (m === 'GET' && p === '/api/yedek') {
    needAdmin();
    const b = Buffer.from(JSON.stringify({ format: 'cizgi-musteri', version: 1, tarih: new Date().toISOString(), musteri: all('SELECT * FROM musteri ORDER BY sira').map(oku), ayar: JSON.parse(setting('ayar') || 'null') }, null, 1));
    res.writeHead(200, { 'Content-Type': 'application/json', 'Content-Length': b.length, 'Cache-Control': 'no-store', 'Content-Disposition': `attachment; filename="cizgi-musteri-yedek-${dayKey(new Date())}.json"` });
    return res.end(b);
  }

  fail(404, 'Bulunamadı.');
}

http.createServer((req, res) => {
  handle(req, res).catch(e => {
    if (res.headersSent) return res.end();
    if (e instanceof HttpError) return send(res, e.code, { error: e.message });
    console.error(e);
    send(res, 500, { error: 'Sunucu hatası. Tekrar deneyin.' });
  });
}).listen(PORT, () => console.log('Çizgi Müşteri Takibi ' + PORT + ' portunda çalışıyor'));
