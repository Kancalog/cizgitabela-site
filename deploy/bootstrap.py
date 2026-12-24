import os, sys, time, shutil, tarfile, urllib.request
ref = os.environ['APP_REF']
repo = os.environ.get('APP_REPO', 'Kancalog/cizgitabela-site')
url = os.environ.get('APP_URL') or 'https://codeload.github.com/%s/tar.gz/%s' % (repo, ref)
data = os.environ.get('PANEL_DATA', '/data')
dest = os.environ.get('APP_ROOT', '/tmp/app')
cache = os.path.join(data, 'cache')
tgz = os.path.join(cache, 'app-%s.tgz' % ref)
fixed = len(ref) == 40 and all(c in '0123456789abcdef' for c in ref)
def say(*a):
    print('[bootstrap]', *a, flush=True)
def fetch():
    os.makedirs(cache, exist_ok=True)
    for i in range(1, 7):
        try:
            say('indiriliyor:', url, '(deneme %d)' % i)
            with urllib.request.urlopen(url, timeout=60) as r, open(tgz + '.part', 'wb') as f:
                shutil.copyfileobj(r, f)
            os.replace(tgz + '.part', tgz)
            return True
        except Exception as e:
            say('indirilemedi:', repr(e))
            time.sleep(4 * i)
    return False
def unpack():
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    with tarfile.open(tgz, 'r:gz') as tf:
        for m in tf:
            parts = m.name.split('/')[1:]
            if not parts or '..' in parts or not (m.isfile() or m.isdir()):
                continue
            m.name = '/'.join(parts)
            tf.extract(m, dest, filter='data')
if not (fixed and os.path.exists(tgz)):
    fetch()
ok = False
for attempt in (1, 2):
    try:
        if not os.path.exists(tgz) and not fetch():
            break
        unpack()
        ok = os.path.isfile(os.path.join(dest, 'deploy', 'boot.py'))
        if ok:
            break
    except Exception as e:
        say('açılamadı:', repr(e))
        try:
            os.remove(tgz)
        except OSError:
            pass
if not ok:
    sys.exit('uygulama kodu alınamadı')
say('kod hazır:', ref)
os.execv(sys.executable, [sys.executable, os.path.join(dest, 'deploy', 'boot.py')])
