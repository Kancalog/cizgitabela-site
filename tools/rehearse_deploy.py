# -*- coding: utf-8 -*-
"""Kapsayıcı başlatma zincirinin yerel provası (Docker olmadan):
compose içindeki satır içi başlatıcı → kodu 'GitHub'dan' indirir (yerel HTTP) → boot.py → yetkisiz kullanıcıya geçer → panel açılır.
Python 3.12 yorumlayıcısı herkesin erişebildiği bir yolda (ör. /opt/py312) ve kök yetkisi gerekir.
Kullanım: python3 tools/rehearse_deploy.py /opt/py312/bin/python3.12"""
import http.client, http.server, json, os, shutil, signal, socket, subprocess, sys, tarfile, tempfile, threading, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.argv[1] if len(sys.argv) > 1 else sys.executable
REF = '0123456789abcdef0123456789abcdef01234567'
EXCLUDE = {'legacy', '__pycache__', '.pytest_cache', '.git'}
problems = []


def check(cond, msg):
    print(('  OK   ' if cond else '  FAIL ') + msg)
    if not cond:
        problems.append(msg)


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def make_tar(dst):
    def filt(ti):
        parts = ti.name.split('/')
        return None if EXCLUDE & set(parts) else ti
    with tarfile.open(dst, 'w:gz') as tf:
        tf.add(ROOT, arcname='cizgitabela-site-' + REF, filter=filt)


def inline_script():
    env = dict(os.environ, APP_REF=REF)
    out = subprocess.run(['docker', 'compose', '-f', os.path.join(ROOT, 'deploy', 'docker-compose.inline.yml'), 'config', '--format', 'json'],
                         capture_output=True, text=True, env=env, check=True).stdout
    cfg = json.loads(out)
    cmd = cfg['services']['panel']['command']
    assert cfg['services']['panel']['entrypoint'] == ['python3', '-c'] and len(cmd) == 1
    return cmd[0]


def main():
    work = tempfile.mkdtemp(prefix='rehearsal-')
    os.chmod(work, 0o755)                                      # yetkisiz kullanıcı (10001) içinden geçebilsin
    srv = os.path.join(work, 'srv'); os.makedirs(srv)
    make_tar(os.path.join(srv, 'app.tgz'))
    hits = []

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=srv, **k)

        def log_message(self, fmt, *a):
            hits.append(fmt % a)

    hp = free_port()
    httpd = http.server.ThreadingHTTPServer(('127.0.0.1', hp), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    data, site, app = [os.path.join(work, x) for x in ('data', 'site', 'app')]
    for d in (data, site):
        os.makedirs(d)                                        # Docker bind klasörü gibi: kök sahibi
    port = free_port()
    env = dict(os.environ, APP_REF=REF, APP_URL='http://127.0.0.1:%d/app.tgz' % hp, PANEL_DATA=data, PANEL_SITE=site, APP_ROOT=app,
               PUBLIC_URL='https://cizgiyapisistemleri.com', PORT=str(port), HOST='127.0.0.1', PANEL_INSECURE_COOKIES='1',
               NO_PROXY='127.0.0.1,localhost', no_proxy='127.0.0.1,localhost')
    code = inline_script()
    print('1. ilk başlatma (indirme + bağımlılık kurulumu)')
    log1 = open(os.path.join(work, 'run1.log'), 'w')
    p = subprocess.Popen([PY, '-c', code], env=env, stdout=log1, stderr=subprocess.STDOUT, start_new_session=True)
    ok = False
    t0 = time.time()
    while time.time() - t0 < 240:
        try:
            with urllib.request.urlopen('http://127.0.0.1:%d/yonetim/saglik' % port, timeout=2) as r:
                ok = r.status == 200
                break
        except Exception:
            time.sleep(1)
        if p.poll() is not None:
            break
    log1.flush()
    text = open(os.path.join(work, 'run1.log'), encoding='utf-8').read()
    print('   (%.0f sn)' % (time.time() - t0))
    check(ok, 'sağlık adresi 200 döndü')
    check('[bootstrap] kod hazır' in text and '[boot] bağımlılıklar kuruldu' in text, 'indirme ve bağımlılık kurulumu günlükte')
    check('yetkisiz kullanıcıya geçildi (uid 10001)' in text, 'yetkisiz kullanıcıya geçildi')
    check('SELFTEST OK pages=216' in text, 'açılış kendi kendine testi geçti (216 sayfa: 186 + 30 proje sayfası)')
    check('KURULUM BAĞLANTISI' in text, 'kurulum bağlantısı günlüğe yazıldı')
    try:
        uid = subprocess.run(['ps', '-o', 'uid=', '-p', str(p.pid)], capture_output=True, text=True).stdout.strip()
        check(uid == '10001', 'panel süreci uid 10001 ile çalışıyor (%s)' % uid)
    except Exception as e:
        check(False, 'ps: %r' % e)
    cur = os.path.join(site, 'current')
    check(os.path.islink(cur) and os.path.isfile(os.path.join(cur, 'index.html')), 'site/current → yayın klasörü, index.html var')
    st = os.stat(site)
    check(st.st_uid == 10001 and oct(st.st_mode & 0o777) == '0o755', 'site klasörü 10001 sahibi, 755: %s %s' % (st.st_uid, oct(st.st_mode & 0o777)))
    st = os.stat(data)
    check(st.st_uid == 10001 and oct(st.st_mode & 0o777) == '0o750', 'veri klasörü 10001 sahibi, 750')
    bad = []
    for dp, dn, fn in os.walk(os.path.join(site, 'releases')):
        if os.stat(dp).st_mode & 0o005 != 0o005:
            bad.append(dp)
        for f in fn:
            if os.stat(os.path.join(dp, f)).st_mode & 0o004 == 0:
                bad.append(os.path.join(dp, f))
    check(not bad, 'yayın dosyalarının hepsi başkaları tarafından okunabilir (%d sorun)' % len(bad))
    for f in ('users.json', 'secret_key'):
        pth = os.path.join(data, f)
        if os.path.exists(pth):
            check(os.stat(pth).st_mode & 0o077 == 0, '%s yalnızca sahibi tarafından okunabilir' % f)
    for path, want in (('/yonetim/giris', 200), ('/yonetim/api/oturum', 200), ('/yonetim/api/ozet', 401), ('/yonetim/api/yedek', 401), ('/yonetim/', 302)):
        class NoRedir(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        op = urllib.request.build_opener(NoRedir)
        try:
            code_ = op.open('http://127.0.0.1:%d%s' % (port, path), timeout=5).status
        except urllib.error.HTTPError as e:
            code_ = e.code
        check(code_ == want, '%s → %s (beklenen %s)' % (path, code_, want))

    def proxied(origin):                                       # Traefik'in ilettiği başlıklarla yazma isteği
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
        c.request('POST', '/yonetim/api/oturum', body='{}', headers={
            'Host': 'cizgiyapisistemleri.com', 'X-Forwarded-Proto': 'https', 'X-Forwarded-Host': 'cizgiyapisistemleri.com',
            'X-Forwarded-For': '203.0.113.7', 'Origin': origin, 'Content-Type': 'application/json'})
        st = c.getresponse().status
        c.close()
        return st
    check(proxied('https://cizgiyapisistemleri.com') == 405, 'Traefik benzeri başlıklarla POST kaynak denetimini geçiyor (405; 403 olmamalı)')
    check(proxied('https://kotu.example') == 403, 'yabancı kaynaklı POST reddediliyor')

    print('2. yeniden başlatma (önbellekten, ağ olmadan)')
    n_before = len(hits)
    os.killpg(p.pid, signal.SIGTERM); p.wait(timeout=20)
    log2 = open(os.path.join(work, 'run2.log'), 'w')
    p2 = subprocess.Popen([PY, '-c', code], env=dict(env, APP_URL='http://127.0.0.1:1/yok.tgz'), stdout=log2, stderr=subprocess.STDOUT, start_new_session=True)
    ok2 = False
    t0 = time.time()
    while time.time() - t0 < 120:
        try:
            with urllib.request.urlopen('http://127.0.0.1:%d/yonetim/saglik' % port, timeout=2) as r:
                ok2 = r.status == 200
                break
        except Exception:
            time.sleep(0.5)
    print('   (%.1f sn)' % (time.time() - t0))
    text2 = open(os.path.join(work, 'run2.log'), encoding='utf-8').read()
    check(ok2, 'yeniden başlatma sonrası sağlık adresi 200')
    check('bağımlılıklar hazır' in text2, 'bağımlılıklar yeniden kurulmadı (önbellekten)')
    check('indiriliyor' not in text2, 'sabit commit kimliği olduğu için yeniden indirilmedi')
    check('SELFTEST OK' in text2 and 'yayınlandı' not in text2, 'yeniden başlangıçta yeni ilk yayın yapılmadı')

    print('3. bozuk önbellek → yeniden indirme')
    os.killpg(p2.pid, signal.SIGTERM); p2.wait(timeout=20)
    with open(os.path.join(data, 'cache', 'app-%s.tgz' % REF), 'wb') as f:
        f.write(b'bu bir tar dosyasi degil')
    log3 = open(os.path.join(work, 'run3.log'), 'w')
    p3 = subprocess.Popen([PY, '-c', code], env=env, stdout=log3, stderr=subprocess.STDOUT, start_new_session=True)
    ok3 = False
    t0 = time.time()
    while time.time() - t0 < 120:
        try:
            with urllib.request.urlopen('http://127.0.0.1:%d/yonetim/saglik' % port, timeout=2) as r:
                ok3 = r.status == 200
                break
        except Exception:
            time.sleep(0.5)
    text3 = open(os.path.join(work, 'run3.log'), encoding='utf-8').read()
    check(ok3 and 'açılamadı' in text3 and 'indiriliyor' in text3, 'bozuk önbellek algılandı, yeniden indirildi, panel açıldı')
    os.killpg(p3.pid, signal.SIGTERM); p3.wait(timeout=20)
    httpd.shutdown()
    shutil.rmtree(work, ignore_errors=True)
    print('\nSONUÇ:', 'HEPSİ GEÇTİ' if not problems else '%d BAŞARISIZ: %s' % (len(problems), problems))
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
