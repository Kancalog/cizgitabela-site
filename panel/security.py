# -*- coding: utf-8 -*-
"""Panel güvenliği: yönetici hesabı, kurulum bağlantısı, deneme sınırı, denetim günlüğü.

Varsayılan parola YOKTUR. İlk açılışta kurulum anahtarı (token) konteyner günlüğüne yazılır;
yönetici kullanıcı adı ve parolasını o bağlantıdan kendisi belirler. Parolalar scrypt ile saklanır.
"""
import os, re, json, time, hmac, hashlib, secrets, threading, tempfile

from werkzeug.security import generate_password_hash, check_password_hash

SETUP_TTL = 7 * 24 * 3600
FAIL_WINDOW = 15 * 60
FAIL_LIMIT_IP = 5
FAIL_LIMIT_ALL = 60
COMMON = {
    '1234567890', '12345678901', '0123456789', 'password1', 'password12', 'password123', 'qwertyuiop', 'qwerty12345',
    'qwerty123456', 'iloveyou12', 'admin12345', 'administrator', 'cizgiyapi123', 'cizgiyapi1234', '1q2w3e4r5t',
    'abcdefghij', 'abc1234567', 'parola1234', 'sifre12345', 'sifre123456', 'turkiye1923', 'tekirdag1234', 'tekirdag59',
}
USER_RE = re.compile(r'^[a-z0-9][a-z0-9._-]{2,31}$')


class AuthError(Exception):
    def __init__(self, msg, status=400, retry_after=None):
        super().__init__(msg)
        self.msg, self.status, self.retry_after = msg, status, retry_after


def _write_atomic(path, data, mode=0o600):
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix='.tmp-')
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def check_password_rules(username, pw):
    if not isinstance(pw, str):
        raise AuthError('Parola geçersiz.')
    if len(pw) < 10:
        raise AuthError('Parola en az 10 karakter olmalı.')
    if len(pw) > 200:
        raise AuthError('Parola çok uzun (en fazla 200 karakter).')
    if len(set(pw)) < 5:
        raise AuthError('Parola çok basit: daha farklı karakterler kullanın.')
    low = pw.lower()
    if low in COMMON:
        raise AuthError('Bu parola çok yaygın ve kolay tahmin edilir. Başka bir parola seçin.')
    if username and len(username) >= 4 and username in low:
        raise AuthError('Parola kullanıcı adını içermemeli.')
    if re.fullmatch(r'(.)\1+', pw) or low in ('abcdefghijkl', 'abcdefghijklmnop'):
        raise AuthError('Parola çok basit.')


class Security:
    def __init__(self, data_dir):
        self.dir = data_dir
        self.keyf = os.path.join(data_dir, 'secret_key')
        self.usersf = os.path.join(data_dir, 'users.json')
        self.setupf = os.path.join(data_dir, 'setup.json')
        self.auditf = os.path.join(data_dir, 'audit.log')
        self._fails = {}                 # ip -> [zaman damgaları]
        self._lock = threading.Lock()
        self._dummy = generate_password_hash('x' * 12, method='scrypt')
        os.makedirs(data_dir, exist_ok=True)

    # ------------------------------------------------------------------ gizli anahtar
    def secret_key(self):
        try:
            with open(self.keyf, 'rb') as f:
                k = f.read()
            if len(k) >= 32:
                return k
        except OSError:
            pass
        k = secrets.token_bytes(48)
        _write_atomic(self.keyf, k)
        return k

    # ------------------------------------------------------------------ kullanıcılar
    def _users(self):
        try:
            with open(self.usersf, encoding='utf-8') as f:
                d = json.load(f)
            return d if isinstance(d, dict) and isinstance(d.get('users'), dict) else {'users': {}}
        except (OSError, ValueError):
            return {'users': {}}

    def has_admin(self):
        return bool(self._users()['users'])

    def user_version(self, username):
        u = self._users()['users'].get(username)
        return u['sv'] if u else None

    def username(self):
        us = self._users()['users']
        return next(iter(us), None)

    def create_admin(self, username, password):
        username = (username or '').strip().lower()
        if not USER_RE.match(username):
            raise AuthError('Kullanıcı adı 3–32 karakter olmalı; yalnızca küçük harf, rakam, nokta, tire ve alt çizgi kullanılabilir.')
        check_password_rules(username, password)
        with self._lock:
            d = self._users()
            if d['users']:
                raise AuthError('Yönetici hesabı zaten oluşturulmuş.', 409)
            d['users'][username] = {'hash': generate_password_hash(password, method='scrypt'), 'sv': 1,
                                    'created': int(time.time())}
            _write_atomic(self.usersf, json.dumps(d).encode())
        return username

    def verify(self, username, password):
        """Doğruysa kullanıcı adını döndürür, değilse None. Zamanlama farkını azaltmak için her durumda hash hesaplanır."""
        username = (username or '').strip().lower()
        u = self._users()['users'].get(username) if isinstance(username, str) else None
        ok = check_password_hash(u['hash'] if u else self._dummy, password if isinstance(password, str) else '')
        return username if (u and ok) else None

    def change_password(self, username, current, new):
        if not self.verify(username, current):
            raise AuthError('Mevcut parola yanlış.', 403)
        check_password_rules(username, new)
        if new == current:
            raise AuthError('Yeni parola eskisiyle aynı olamaz.')
        with self._lock:
            d = self._users()
            u = d['users'][username]
            u['hash'] = generate_password_hash(new, method='scrypt')
            u['sv'] = int(u['sv']) + 1                    # eski oturumlar geçersiz olur
            _write_atomic(self.usersf, json.dumps(d).encode())
        return u['sv']

    def logout_everywhere(self, username):
        with self._lock:
            d = self._users()
            if username in d['users']:
                d['users'][username]['sv'] += 1
                _write_atomic(self.usersf, json.dumps(d).encode())
                return d['users'][username]['sv']

    def reset_admin(self):
        """Yönetici hesabını siler (yeniden kurulum için). Yalnızca PANEL_RESET_ADMIN=1 ile başlangıçta çağrılır."""
        with self._lock:
            try:
                os.unlink(self.usersf)
            except OSError:
                pass

    # ------------------------------------------------------------------ kurulum anahtarı
    def new_setup_token(self):
        tok = secrets.token_urlsafe(24)
        data = {'hash': hashlib.sha256(tok.encode()).hexdigest(), 'exp': int(time.time()) + SETUP_TTL}
        _write_atomic(self.setupf, json.dumps(data).encode())
        return tok

    def setup_token_ok(self, token):
        if not isinstance(token, str) or not 20 <= len(token) <= 80:
            return False
        try:
            with open(self.setupf, encoding='utf-8') as f:
                d = json.load(f)
        except (OSError, ValueError):
            return False
        if int(d.get('exp', 0)) < time.time():
            return False
        return hmac.compare_digest(d.get('hash', ''), hashlib.sha256(token.encode()).hexdigest())

    def consume_setup_token(self):
        try:
            os.unlink(self.setupf)
        except OSError:
            pass

    # ------------------------------------------------------------------ deneme sınırı
    def _prune(self, now):
        for ip in list(self._fails):
            self._fails[ip] = [t for t in self._fails[ip] if now - t < FAIL_WINDOW]
            if not self._fails[ip]:
                del self._fails[ip]

    def check_rate(self, ip):
        now = time.time()
        with self._lock:
            self._prune(now)
            mine = self._fails.get(ip, [])
            total = sum(len(v) for v in self._fails.values())
            if len(mine) >= FAIL_LIMIT_IP or total >= FAIL_LIMIT_ALL:
                wait = int(FAIL_WINDOW - (now - (mine[0] if mine else min(min(v) for v in self._fails.values())))) + 1
                raise AuthError('Çok fazla başarısız deneme. %d dakika sonra tekrar deneyin.' % max(1, (wait + 59) // 60),
                                429, retry_after=max(1, wait))

    def record_fail(self, ip):
        with self._lock:
            self._fails.setdefault(ip, []).append(time.time())

    def record_ok(self, ip):
        with self._lock:
            self._fails.pop(ip, None)

    # ------------------------------------------------------------------ denetim günlüğü
    def audit(self, who, action, detail='', ip=''):
        rec = {'t': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'u': who or '-', 'a': action,
               'd': str(detail)[:300], 'ip': ip or ''}
        line = (json.dumps(rec, ensure_ascii=False) + '\n').encode('utf-8')
        with self._lock:
            try:
                if os.path.exists(self.auditf) and os.path.getsize(self.auditf) > 1_000_000:
                    for i in (2, 1):
                        a = '%s.%d' % (self.auditf, i)
                        if os.path.exists(a):
                            os.replace(a, '%s.%d' % (self.auditf, i + 1))
                    os.replace(self.auditf, self.auditf + '.1')
                with open(self.auditf, 'ab') as f:
                    f.write(line)
            except OSError:
                pass

    def read_audit(self, limit=100):
        try:
            with open(self.auditf, 'rb') as f:
                f.seek(0, 2)
                size = f.tell()
                f.seek(max(0, size - 200_000))
                lines = f.read().decode('utf-8', 'replace').splitlines()
        except OSError:
            return []
        out = []
        for ln in lines[-limit:]:
            try:
                out.append(json.loads(ln))
            except ValueError:
                continue
        return list(reversed(out))
