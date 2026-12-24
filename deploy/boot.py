# -*- coding: utf-8 -*-
"""Panel kapsayıcısı — ikinci aşama başlatıcı (compose içindeki kısa başlatıcı bunu indirip çalıştırır).

Kök olarak çalışır ve şunları yapar:
  1. /data ve /site klasörlerinin sahibini panel kullanıcısına (10001) verir,
  2. requirements.txt değiştiyse bağımlılıkları /data/pylib/<anahtar> içine kurar (aynıysa atlar),
  3. yetkisiz kullanıcıya geçer ve paneli (waitress) başlatır.
Yalnızca standart kütüphane kullanır.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import time

UID = GID = 10001
DATA = os.environ.get('PANEL_DATA', '/data')
SITE = os.environ.get('PANEL_SITE', '/site')
APP = os.environ.get('APP_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def say(*a):
    print('[boot]', *a, flush=True)


def own(path, mode):
    os.makedirs(path, exist_ok=True)
    st = os.stat(path)
    if os.geteuid() == 0:
        if st.st_uid != UID or st.st_gid != GID:
            os.chown(path, UID, GID)
        os.chmod(path, mode)


def install_deps():
    req = os.path.join(APP, 'requirements.txt')
    with open(req, 'rb') as f:
        body = f.read()
    key = hashlib.sha1(body + sys.version.encode()).hexdigest()[:10]
    root = os.path.join(DATA, 'pylib')
    lib = os.path.join(root, key)
    if os.path.isfile(os.path.join(lib, '.ok')):
        say('bağımlılıklar hazır (%s)' % key)
        return lib
    os.makedirs(root, exist_ok=True)
    tmp = lib + '.tmp'
    last = None
    for i in range(1, 5):
        shutil.rmtree(tmp, ignore_errors=True)
        say('bağımlılıklar kuruluyor (deneme %d)…' % i)
        r = subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-cache-dir', '--disable-pip-version-check', '--no-input',
                            '--only-binary=:all:', '--no-compile', '--target', tmp, '-r', req],
                           env=dict(os.environ, HOME='/tmp', PIP_NO_CACHE_DIR='1'), capture_output=True, text=True)
        if r.returncode == 0:
            break
        last = (r.stdout + r.stderr)[-1500:]
        say('pip başarısız:', last.strip().splitlines()[-1] if last.strip() else r.returncode)
        time.sleep(6 * i)
    else:
        say('BAĞIMLILIK KURULAMADI:\n' + (last or ''))
        sys.exit(1)
    with open(os.path.join(tmp, '.ok'), 'w') as f:
        f.write(key)
    shutil.rmtree(lib, ignore_errors=True)
    os.rename(tmp, lib)
    for d in os.listdir(root):                                   # eski sürümleri temizle
        if d != key:
            shutil.rmtree(os.path.join(root, d), ignore_errors=True)
    say('bağımlılıklar kuruldu (%s)' % key)
    return lib


def main():
    os.umask(0o022)
    own(DATA, 0o750)                                             # yalnızca panel kullanıcısı (içinde parola özetleri var)
    own(SITE, 0o755)                                             # nginx (başka kullanıcı) okuyacak
    lib = install_deps()
    env = dict(os.environ)
    env.update(PYTHONPATH=lib, PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1', HOME='/tmp',
               APP_ROOT=APP, DATA_DIR=DATA, SITE_DIR=SITE)
    env.pop('PANEL_DATA', None)
    env.pop('PANEL_SITE', None)
    if os.geteuid() == 0:
        os.setgroups([])
        os.setgid(GID)
        os.setuid(UID)
        say('yetkisiz kullanıcıya geçildi (uid %d)' % os.geteuid())
    say('panel başlatılıyor…')
    os.execve(sys.executable, [sys.executable, os.path.join(APP, 'panel', 'serve.py')], env)


if __name__ == '__main__':
    main()
