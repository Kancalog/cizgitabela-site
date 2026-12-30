# -*- coding: utf-8 -*-
"""Panel sunucu testleri (Flask test istemcisi; gerçek üretici ile gerçek derleme yapılır)."""
import io, os, re, sys, json, time, zipfile, shutil, unicodedata
import pytest
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'panel'))
from app import create_app          # noqa: E402

PW = 'Kuvvetli-Parola-2026!'
HOST = 'http://localhost'


def make_app(tmp, **kw):
    cfg = dict(DATA_DIR=str(tmp / 'data'), SITE_DIR=str(tmp / 'site'), APP_ROOT=ROOT, PUBLIC_URL='https://cizgiyapisistemleri.com',
               INSECURE_COOKIES=True, TESTING=True)
    cfg.update(kw)
    return create_app(cfg)


class Cli:
    def __init__(self, app):
        self.app = app
        self.c = app.test_client()
        self.csrf = None
        self.store = app.extensions['panel']['store']
        self.sec = app.extensions['panel']['sec']

    def h(self, extra=None, panel=False):
        h = {'Origin': HOST}
        if self.csrf:
            h['X-CSRF-Token'] = self.csrf
        if panel:
            h['X-Panel'] = '1'
        h.update(extra or {})
        return h

    def get(self, url, **kw):
        return self.c.get(url, headers=self.h(kw.pop('headers', None)), **kw)

    def post(self, url, data=None, **kw):
        panel = kw.pop('panel', False)
        if isinstance(data, (dict, list)):
            return self.c.post(url, json=data, headers=self.h(kw.pop('headers', None), panel), **kw)
        return self.c.post(url, data=data, headers=self.h(kw.pop('headers', None), panel), **kw)

    def setup(self, user='sahip', pw=PW):
        tok = self.sec.new_setup_token()
        r = self.post('/yonetim/api/kurulum', {'token': tok, 'username': user, 'password': pw}, panel=True)
        assert r.status_code == 200, r.get_json()
        self.refresh()
        return r

    def login(self, user='sahip', pw=PW):
        r = self.post('/yonetim/api/giris', {'username': user, 'password': pw}, panel=True)
        if r.status_code == 200:
            self.refresh()
        return r

    def refresh(self):
        j = self.get('/yonetim/api/oturum').get_json()
        self.csrf = j.get('csrf')
        return j

    def api(self, method, path, data=None, **kw):
        url = '/yonetim/api/' + path
        return self.get(url, **kw) if method == 'GET' else self.post(url, data, **kw)


@pytest.fixture(scope='module')
def env(tmp_path_factory):
    tmp = tmp_path_factory.mktemp('panel')
    app = make_app(tmp)
    cli = Cli(app)
    cli.setup()
    return cli, tmp


def pages(site, rid=None):
    cur = os.path.join(site, 'current') if rid is None else os.path.join(site, 'releases', rid)
    return cur


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


PTR_TITLE = '/PRODUCTS/kis-bahcesi/title'
PTR_LEAD = '/PRODUCTS/kis-bahcesi/lead'


# ------------------------------------------------------------------------------------------------ açılış
def test_startup_publishes_seed(env):
    cli, tmp = env
    st = cli.store
    rid = st.current_id()
    assert rid
    site = tmp / 'site'
    assert os.path.islink(site / 'current') and not os.path.isabs(os.readlink(site / 'current'))
    assert (site / 'current' / 'index.html').is_file()
    assert (site / 'current' / 'sitemap.xml').is_file()
    s = cli.get('/yonetim/api/ozet').get_json()
    assert s['live'] and s['dirty'] is False and s['current']['pages'] == 216            # 186 ortak sayfa + 5 proje × 6 dil
    assert s['stale'] == {l: 0 for l in ['en', 'de', 'ru', 'ro', 'ar']}


def test_restart_is_idempotent(env):
    cli, tmp = env
    before = cli.store.current_id()
    app2 = make_app(tmp)
    st2 = app2.extensions['panel']['store']
    assert st2.current_id() == before
    assert len(st2.releases()) == len(cli.store.releases())
    assert app2.extensions['panel']['sec'].has_admin()


# ------------------------------------------------------------------------------------------------ kimlik doğrulama
def test_unauthenticated_is_blocked(tmp_path):
    cli = Cli(make_app(tmp_path))
    for p in ('ozet', 'bolumler', 'bolum/ui-menu', 'gorseller', 'ayarlar', 'surumler', 'yedek', 'gunluk', 'ara?q=cam'):
        r = cli.get('/yonetim/api/' + p)
        assert r.status_code == 401, p
    for p in ('metin', 'yayinla', 'onizle', 'geri-al', 'ayarlar', 'sifre'):
        r = cli.post('/yonetim/api/' + p, {})
        assert r.status_code == 401, p
    r = cli.c.get('/yonetim/')
    assert r.status_code == 302 and r.headers['Location'].endswith('/yonetim/giris')
    assert cli.c.get('/yonetim/onizleme/abcdef0123/').status_code == 302
    assert cli.get('/yonetim/saglik').get_json()['ok']
    assert cli.get('/yonetim/api/oturum').get_json()['needs_setup'] is True


def test_setup_rules(tmp_path):
    cli = Cli(make_app(tmp_path))
    ok = lambda tok, u, p: cli.post('/yonetim/api/kurulum', {'token': tok, 'username': u, 'password': p}, panel=True)
    assert ok('yanlis-anahtar-yanlis-anahtar', 'sahip', PW).status_code == 403
    tok = cli.sec.new_setup_token()
    assert ok(tok, 'sahip', 'kisa').status_code == 400
    assert ok(tok, 'sahip', 'password123').status_code == 400          # yaygın parola
    assert ok(tok, 'sahip', 'aaaaaaaaaaaa').status_code == 400
    assert ok(tok, 'Sa hip', PW).status_code == 400
    assert ok(tok, 'sahip', 'sahip-sahip-1234').status_code == 400     # kullanıcı adını içeriyor
    # başlık yok → reddedilir
    r = cli.c.post('/yonetim/api/kurulum', json={'token': tok, 'username': 'sahip', 'password': PW}, headers={'Origin': HOST})
    assert r.status_code == 403
    assert ok(tok, 'sahip', PW).status_code == 200
    assert cli.sec.has_admin()
    assert ok(tok, 'baska', PW).status_code == 409                      # ikinci kurulum olmaz
    assert not os.path.exists(cli.sec.setupf)                          # anahtar tüketildi
    # parola düz metin saklanmaz
    raw = open(cli.sec.usersf, encoding='utf-8').read()
    assert PW not in raw and 'scrypt' in raw


def test_login_logout_session(tmp_path):
    cli = Cli(make_app(tmp_path))
    cli.setup()
    j = cli.refresh()
    assert j['auth'] and j['user'] == 'sahip' and len(j['csrf']) > 30
    c2 = Cli(cli.app)
    assert c2.login('sahip', 'yanlis-parola-123').status_code == 401
    assert c2.login('yok', PW).status_code == 401
    assert c2.login().status_code == 200
    assert c2.get('/yonetim/api/ozet').status_code == 200
    assert c2.c.get('/yonetim/').status_code == 200
    ck = [h for h in c2.c.get('/yonetim/api/oturum').headers.getlist('Set-Cookie')]
    r = c2.post('/yonetim/api/cikis', {})
    assert r.status_code == 200
    assert c2.get('/yonetim/api/ozet').status_code == 401


def test_cookie_flags_when_secure(tmp_path):
    app = make_app(tmp_path, INSECURE_COOKIES=False)
    c = app.test_client()
    app.extensions['panel']['sec'].create_admin('sahip', PW)
    r = c.post('/yonetim/api/giris', json={'username': 'sahip', 'password': PW}, headers={'Origin': 'https://localhost', 'X-Panel': '1',
               'X-Forwarded-Proto': 'https', 'X-Forwarded-Host': 'localhost'})
    assert r.status_code == 200, r.get_json()
    ck = r.headers.get('Set-Cookie')
    assert 'cy_panel=' in ck and 'HttpOnly' in ck and 'Secure' in ck and 'SameSite=Lax' in ck and 'Path=/yonetim' in ck


def test_rate_limit(tmp_path):
    cli = Cli(make_app(tmp_path))
    cli.setup()
    c2 = Cli(cli.app)
    t0 = time.time()
    codes = [c2.login('sahip', 'yanlis-parola-%d' % i).status_code for i in range(7)]
    assert codes[:5] == [401] * 5 and codes[5:] == [429, 429], codes
    r = c2.login()                                                      # doğru parola bile kilit süresince reddedilir
    assert r.status_code == 429 and int(r.headers['Retry-After']) > 0
    assert time.time() - t0 >= 3                                       # her başarısız denemede gecikme var


def test_csrf_and_origin(env):
    cli, _ = env
    body = {'items': [{'ptr': PTR_LEAD, 'lang': 'tr', 'value': cli.store.text('tr', PTR_LEAD)}]}
    assert cli.c.post('/yonetim/api/metin', json=body, headers={'Origin': HOST}).status_code == 403             # csrf yok
    assert cli.c.post('/yonetim/api/metin', json=body, headers={'Origin': HOST, 'X-CSRF-Token': 'x' * 40}).status_code == 403
    assert cli.c.post('/yonetim/api/metin', json=body, headers={'Origin': 'https://evil.example', 'X-CSRF-Token': cli.csrf}).status_code == 403
    assert cli.c.post('/yonetim/api/metin', json=body, headers={'X-CSRF-Token': cli.csrf}).status_code == 403   # Origin/Referer yok
    assert cli.c.post('/yonetim/api/metin', json=body, headers={'Referer': HOST + '/yonetim/', 'X-CSRF-Token': cli.csrf}).status_code == 200
    assert cli.post('/yonetim/api/metin', body).status_code == 200


def test_security_headers(env):
    cli, _ = env
    for url in ('/yonetim/api/ozet', '/yonetim/', '/yonetim/giris', '/yonetim/static/app.js'):
        r = cli.get(url)
        h = r.headers
        assert h['X-Content-Type-Options'] == 'nosniff' and h['X-Frame-Options'] == 'DENY', url
        assert "frame-ancestors 'none'" in h['Content-Security-Policy'] and "script-src 'self'" in h['Content-Security-Policy']
        assert 'noindex' in h['X-Robots-Tag'] and h['Referrer-Policy'] == 'no-referrer'
        assert 'Strict-Transport-Security' not in h
    assert 'no-store' in cli.get('/yonetim/api/ozet').headers['Cache-Control']
    assert cli.get('/yonetim/static/../security.py').status_code == 404
    assert cli.get('/yonetim/static/index.html').status_code == 404
    assert cli.c.get('/baska-yol').status_code == 404


# ------------------------------------------------------------------------------------------------ metin düzenleme
def test_menu_and_section(env):
    cli, _ = env
    j = cli.get('/yonetim/api/bolumler').get_json()
    titles = [m['title'] for m in j['menu']]
    assert titles == ['Sayfalar', 'Ürünler', 'Rehber yazıları', 'Ortak metinler']
    ids = [i['id'] for m in j['menu'] for i in m['items']]
    assert len(ids) == 36 and 'urun-kis-bahcesi' in ids and 'ui-menu' in ids
    assert sum(i['count'] for m in j['menu'] for i in m['items']) == 1015
    s = cli.get('/yonetim/api/bolum/urun-kis-bahcesi').get_json()
    flds = [f for g in s['groups'] for f in g['fields']]
    assert len(flds) == 36 and flds[0]['ptr'] == PTR_TITLE and flds[0]['v'].startswith('Kış Bahçesi')
    en = cli.get('/yonetim/api/bolum/urun-kis-bahcesi?lang=en').get_json()
    f0 = [f for g in en['groups'] for f in g['fields']][0]
    assert f0['tr'] == flds[0]['v'] and f0['v'] and f0['stale'] is False
    assert cli.get('/yonetim/api/bolum/yok').status_code == 404
    assert cli.get('/yonetim/api/bolum/ui-menu?lang=xx').status_code == 400
    # ortak (shared) alan yalnızca Türkçe görünümde
    ar = cli.get('/yonetim/api/bolum/ui-alt?lang=ar').get_json()
    assert '/UI/footer_copy' not in [f['ptr'] for g in ar['groups'] for f in g['fields']]


def test_text_validation(env):
    cli, _ = env
    bad = [
        ({'ptr': '/UI/yok', 'lang': 'tr', 'value': 'x'}, 'düzenlenemez'),
        ({'ptr': '/PRODUCTS/kis-bahcesi/slug', 'lang': 'tr', 'value': 'x'}, 'düzenlenemez'),
        ({'ptr': PTR_TITLE, 'lang': 'xx', 'value': 'x'}, 'dil'),
        ({'ptr': PTR_TITLE, 'lang': 'tr', 'value': ''}, 'boş'),
        ({'ptr': PTR_TITLE, 'lang': 'tr', 'value': '   '}, 'boş'),
        ({'ptr': PTR_TITLE, 'lang': 'tr', 'value': 'a <b>x</b>'}, '<'),
        ({'ptr': PTR_TITLE, 'lang': 'tr', 'value': 'a {{x}} b'}, 'parantez'),
        ({'ptr': PTR_TITLE, 'lang': 'tr', 'value': 'a' * 3001}, 'uzun'),
        ({'ptr': PTR_TITLE, 'lang': 'tr', 'value': 123}, 'geçersiz'),
    ]
    before = json.dumps(cli.store.doc('tr'), sort_keys=True)
    for item, frag in bad:
        r = cli.post('/yonetim/api/metin', {'items': [item]})
        assert r.status_code == 422, item
        assert frag in json.dumps(r.get_json(), ensure_ascii=False), (item, r.get_json())
    # bir öğe geçersizse hiçbiri yazılmaz
    r = cli.post('/yonetim/api/metin', {'items': [{'ptr': PTR_LEAD, 'lang': 'tr', 'value': 'Geçerli yeni metin'},
                                                  {'ptr': PTR_TITLE, 'lang': 'tr', 'value': ''}]})
    assert r.status_code == 422
    assert json.dumps(cli.store.doc('tr'), sort_keys=True) == before
    assert cli.post('/yonetim/api/metin', {'items': []}).status_code == 400
    assert cli.post('/yonetim/api/metin', {'items': 'x'}).status_code == 400
    assert cli.post('/yonetim/api/metin', [1, 2]).status_code == 400


def test_edit_tr_flags_translations_stale_and_confirm(env):
    cli, _ = env
    old = cli.store.text('tr', PTR_LEAD)
    new = 'Kış bahçenizi yıl boyu kullanılan, aydınlık bir yaşam alanına dönüştürün.  \n  Yeni cümle'
    r = cli.post('/yonetim/api/metin', {'items': [{'ptr': PTR_LEAD, 'lang': 'tr', 'value': new}]})
    assert r.status_code == 200 and r.get_json()['saved'] == 1
    assert cli.store.text('tr', PTR_LEAD) == 'Kış bahçenizi yıl boyu kullanılan, aydınlık bir yaşam alanına dönüştürün. Yeni cümle'   # boşluk/satır sadeleşti
    s = cli.get('/yonetim/api/ozet').get_json()
    assert s['dirty'] is True
    assert all(s['stale'][l] == 1 for l in ('en', 'de', 'ru', 'ro', 'ar'))
    tr = [f for g in cli.get('/yonetim/api/bolum/urun-kis-bahcesi').get_json()['groups'] for f in g['fields'] if f['ptr'] == PTR_LEAD][0]
    assert sorted(tr['stale_langs']) == ['ar', 'de', 'en', 'ro', 'ru']
    # çeviriyi yaz → o dilde güncel olur
    r = cli.post('/yonetim/api/metin', {'items': [{'ptr': PTR_LEAD, 'lang': 'en', 'value': 'Turn your winter garden into a bright room.'}]})
    assert r.status_code == 200
    s = cli.get('/yonetim/api/ozet').get_json()
    assert s['stale']['en'] == 0 and s['stale']['de'] == 1
    # metne dokunmadan onayla
    r = cli.post('/yonetim/api/metin/onayla', {'lang': 'de', 'ptrs': [PTR_LEAD]})
    assert r.get_json()['marked'] == 1
    assert cli.get('/yonetim/api/ozet').get_json()['stale']['de'] == 0
    r = cli.post('/yonetim/api/metin/onayla', {'lang': 'ru', 'section': 'urun-kis-bahcesi'})
    assert r.get_json()['marked'] >= 1 and cli.get('/yonetim/api/ozet').get_json()['stale']['ru'] == 0
    assert cli.post('/yonetim/api/metin/onayla', {'lang': 'tr', 'ptrs': [PTR_LEAD]}).status_code == 400
    # çeviriyi boşaltırsak "çevrilmemiş" sayılır ve Türkçeye düşer
    cli.post('/yonetim/api/metin', {'items': [{'ptr': PTR_LEAD, 'lang': 'ro', 'value': ''}]})
    assert cli.get('/yonetim/api/ozet').get_json()['stale']['ro'] == 1
    ro = [f for g in cli.get('/yonetim/api/bolum/urun-kis-bahcesi?lang=ro').get_json()['groups'] for f in g['fields'] if f['ptr'] == PTR_LEAD][0]
    assert ro['empty'] and ro['stale']


def test_translation_token_warning_and_soft_limit(env):
    cli, _ = env
    ptr = '/UI/contact_meta'
    tr = cli.store.text('tr', ptr)
    r = cli.post('/yonetim/api/metin', {'items': [{'ptr': '/UI/home_desc', 'lang': 'tr', 'value': 'x' * 200}]})
    assert r.status_code == 200 and any('uzunluk' in w['warning'] for w in r.get_json()['warnings'])
    cli.post('/yonetim/api/metin', {'items': [{'ptr': '/UI/home_desc', 'lang': 'tr', 'value': cli.store.text('en', '/UI/home_desc')[:100] or 'Çizgi Yapı'}]})
    ptr_tel = next(p for p in cli.store.editable if '{{tel}}' in cli.store.text('tr', p))
    r = cli.post('/yonetim/api/metin', {'items': [{'ptr': ptr_tel, 'lang': 'en', 'value': 'No phone here'}]})
    assert any('{{tel}}' in w['warning'] for w in r.get_json()['warnings'])


def test_shared_and_optional(env):
    cli, _ = env
    r = cli.post('/yonetim/api/metin', {'items': [{'ptr': '/UI/footer_copy', 'lang': 'tr', 'value': '© 2027 Çizgi Yapı'}]})
    assert r.status_code == 200
    assert all(cli.store.text(l, '/UI/footer_copy') == '© 2027 Çizgi Yapı' for l in ('tr', 'en', 'de', 'ru', 'ro', 'ar'))
    assert cli.get('/yonetim/api/ozet').get_json()['stale']['en'] <= 1             # ortak alan çeviri bekletmez
    # isteğe bağlı alan: Türkçe boşaltılınca tüm diller boşalır
    r = cli.post('/yonetim/api/metin', {'items': [{'ptr': '/UI/footer_note', 'lang': 'tr', 'value': ''}]})
    assert r.status_code == 200
    assert all(cli.store.text(l, '/UI/footer_note') == '' for l in ('tr', 'en', 'de', 'ru', 'ro', 'ar'))
    assert cli.post('/yonetim/api/metin', {'items': [{'ptr': '/UI/footer_note', 'lang': 'tr', 'value': 'Görseller temsilidir.'}]}).status_code == 200


def test_search(env):
    cli, _ = env
    j = cli.get('/yonetim/api/ara?q=kis bahcesi').get_json()
    assert j['hits'] and any(h['section'] == 'urun-kis-bahcesi' for h in j['hits'])
    j = cli.get('/yonetim/api/ara?q=KIŞ BAHÇESİ').get_json()
    assert j['hits']
    assert cli.get('/yonetim/api/ara?q=a').get_json()['hits'] == []
    assert len(cli.get('/yonetim/api/ara?q=cam').get_json()['hits']) <= 60


# ------------------------------------------------------------------------------------------------ ayarlar
def test_settings_validation_and_apply(env):
    cli, tmp = env
    s = cli.get('/yonetim/api/ayarlar').get_json()
    assert s['phone'] == '0541 264 35 50' and s['wa_number'] == '905412643550'
    bad = [
        {'phone': 'abc', 'wa_number': '', 'address': 'Test adres 1', 'maps': 'https://www.google.com/maps/place/x'},
        {'phone': '0541 264 35 50', 'wa_number': '12', 'address': 'Test adres 1', 'maps': 'https://www.google.com/maps/place/x'},
        {'phone': '0541 264 35 50', 'wa_number': '', 'address': 'x', 'maps': 'https://www.google.com/maps/place/x'},
        {'phone': '0541 264 35 50', 'wa_number': '', 'address': 'Test <b>adres</b>', 'maps': 'https://www.google.com/maps/place/x'},
        {'phone': '0541 264 35 50', 'wa_number': '', 'address': 'Test adres 1', 'maps': 'javascript:alert(1)'},
        {'phone': '0541 264 35 50', 'wa_number': '', 'address': 'Test adres 1', 'maps': 'https://evil.example/maps/x'},
        {'phone': '0541 264 35 50', 'wa_number': '', 'address': 'Test adres 1', 'maps': 'https://www.google.com/maps/x" onclick="y'},
        {'phone': '541 264 35', 'wa_number': '', 'address': 'Test adres 1', 'maps': 'https://www.google.com/maps/place/x'},
    ]
    for d in bad:
        r = cli.post('/yonetim/api/ayarlar', d)
        assert r.status_code == 422, d
    assert cli.post('/yonetim/api/ayarlar', 'x').status_code == 400
    good = {'phone': '0532 111 22 33', 'wa_number': '', 'address': 'Yeni Mah. Deneme Sok. No:5, Süleymanpaşa / Tekirdağ',
            'maps': 'https://www.google.com/maps/search/?api=1&query=Tekirdag'}
    r = cli.post('/yonetim/api/ayarlar', good)
    assert r.status_code == 200 and r.get_json()['phone'] == '0532 111 22 33' and r.get_json()['wa_number'] == '905321112233'
    st = cli.store.settings()
    assert st['phone_intl'] == '+90 532 111 22 33' and st['phone_tel'] == '+905321112233'
    # farklı biçimler aynı sonucu verir
    for raw in ('+90 532 111 22 33', '05321112233', '5321112233', '+905321112233', '0090 532 111 22 33'):
        d = dict(good, phone=raw)
        assert cli.post('/yonetim/api/ayarlar', d).get_json()['phone'] == '0532 111 22 33', raw


def test_publish_applies_phone_everywhere(env):
    cli, tmp = env
    r = cli.post('/yonetim/api/yayinla', {'note': 'telefon + metin testi'})
    assert r.status_code == 200, r.get_json()
    j = r.get_json()
    assert j['pages'] == 216
    cur = str(tmp / 'site' / 'current')
    assert os.path.realpath(cur).endswith(j['id'])
    old_tr, old_intl, old_tel = '0541 264 35 50', '+90 541 264 35 50', '+905412643550'
    n_new = n_pages = 0
    for f in sorted(os.listdir(cur)):
        if not f.endswith('.html'):
            continue
        s = read(os.path.join(cur, f))
        n_pages += 1
        assert old_tr not in s and old_intl not in s and old_tel not in s and '905412643550' not in s, f
        assert '{{' not in s
        if '+905321112233' in s and '905321112233' in s:
            n_new += 1
    assert n_pages == 216 and n_new >= 210                                   # 404 sayfaları da altbilgide telefon taşır
    assert 'Yeni Mah. Deneme Sok. No:5' in read(os.path.join(cur, 'iletisim.html'))
    assert 'Yeni Mah. Deneme Sok. No:5' in read(os.path.join(cur, 'en-iletisim.html'))
    assert '0532 111 22 33' in read(os.path.join(cur, 'iletisim.html'))
    assert '+90 532 111 22 33' in read(os.path.join(cur, 'de-iletisim.html'))
    # düzenlenen metin yayında (Türkçe) ve çeviri (İngilizce)
    kb = read(os.path.join(cur, 'urun-kis-bahcesi.html'))
    assert 'Yeni cümle' in kb
    assert 'Turn your winter garden into a bright room.' in read(os.path.join(cur, 'en-urun-kis-bahcesi.html'))
    s = cli.get('/yonetim/api/ozet').get_json()
    assert s['dirty'] is False and s['current']['id'] == j['id'] and s['current']['by'] == 'sahip'
    assert len(cli.get('/yonetim/api/surumler').get_json()['items']) == 2
    assert 'Sitemap: https://cizgiyapisistemleri.com/sitemap.xml' in read(os.path.join(cur, 'robots.txt'))
    # ortak alt bilgi metni
    assert '© 2027 Çizgi Yapı' in read(os.path.join(cur, 'ar-index.html'))
    assert 'Görseller temsilidir.' in read(os.path.join(cur, 'index.html'))


def test_special_characters_are_escaped(env):
    cli, tmp = env
    weird = 'Cam & Alüminyum "Premium" \'sistem\' 100% — A/B'
    cli.post('/yonetim/api/metin', {'items': [{'ptr': PTR_TITLE, 'lang': 'tr', 'value': weird}]})
    r = cli.post('/yonetim/api/onizle', {})
    assert r.status_code == 200, r.get_json()
    url = r.get_json()['url']
    page = cli.get(url + 'urun-kis-bahcesi.html')
    assert page.status_code == 200
    s = page.get_data(as_text=True)
    assert 'Cam &amp; Alüminyum &quot;Premium&quot; &#x27;sistem&#x27; 100% — A/B' in s
    body_only = re.sub(r'<script.*?</script>', '', s, flags=re.S)
    assert 'Cam & Al' not in body_only and 'Premium"' not in body_only      # ham & ve tırnak sayfada çıplak kalmamalı
    ld = re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
    for blk in ld:
        json.loads(blk)                                                      # JSON-LD geçerli kalıyor
    # eski başlığı geri koy
    cli.post('/yonetim/api/metin', {'items': [{'ptr': PTR_TITLE, 'lang': 'tr', 'value': 'Kış Bahçesi Sistemleri'}]})


# ------------------------------------------------------------------------------------------------ önizleme
def test_preview(env):
    cli, tmp = env
    cli.post('/yonetim/api/metin', {'items': [{'ptr': PTR_LEAD, 'lang': 'tr', 'value': 'ÖNİZLEME-DENEME-METNİ yalnızca taslakta.'}]})
    r = cli.post('/yonetim/api/onizle', {})
    assert r.status_code == 200
    url = r.get_json()['url']
    assert re.fullmatch(r'/yonetim/onizleme/[0-9a-f]{10}/', url)
    idx = cli.get(url)
    assert idx.status_code == 200 and 'ÖNİZLEME — bu sayfa henüz yayında değil' in idx.get_data(as_text=True)
    assert "connect-src 'none'" in idx.headers['Content-Security-Policy']
    kb = cli.get(url + 'urun-kis-bahcesi.html').get_data(as_text=True)
    assert 'ÖNİZLEME-DENEME-METNİ' in kb and '<meta name="robots" content="noindex">' in kb
    assert 'href="https://cizgiyapisistemleri.com' not in kb                 # önizleme göreli adres kullanır
    assert cli.get(url + 'site.css').status_code == 200
    assert cli.get(url + 'img/kis-bahcesi.jpg').status_code == 200
    # yayında yok
    assert 'ÖNİZLEME-DENEME-METNİ' not in read(str(tmp / 'site' / 'current' / 'urun-kis-bahcesi.html'))
    # yol kaçışı ve geçersiz kimlik
    pid = url.split('/')[-2]
    assert cli.get('/yonetim/onizleme/%s/../../../etc/passwd' % pid).status_code in (404, 400)
    assert cli.get('/yonetim/onizleme/%s/%%2e%%2e/%%2e%%2e/secret_key' % pid).status_code == 404
    assert cli.get('/yonetim/onizleme/..%2f..%2fdraft/').status_code == 404
    assert cli.get('/yonetim/onizleme/yok/').status_code == 404
    # eski önizlemeler budanır (en çok 3)
    for _ in range(4):
        assert cli.post('/yonetim/api/onizle', {}).status_code == 200
    assert len(os.listdir(tmp / 'data' / 'previews')) == 3
    # geri al: taslaktaki deneme metnini kaldır
    cli.post('/yonetim/api/metin', {'items': [{'ptr': PTR_LEAD, 'lang': 'tr', 'value': 'Kış bahçenizi yıl boyu kullanılan, aydınlık bir yaşam alanına dönüştürün. Yeni cümle'}]})


# ------------------------------------------------------------------------------------------------ görseller
def png_bytes(w, h, mode='RGB', color=(10, 120, 200), exif=False):
    im = Image.new(mode, (w, h), color)
    b = io.BytesIO()
    if exif:
        e = Image.Exif()
        e[0x0112] = 6                                   # 90° döndürülmüş
        e[0x010F] = 'TestKamera'
        im.save(b, 'JPEG', exif=e.tobytes())
    else:
        im.save(b, 'PNG')
    return b.getvalue()


def test_image_upload_and_reset(env):
    cli, tmp = env
    name = 'kis-bahcesi'
    lst = cli.get('/yonetim/api/gorseller').get_json()
    assert len(lst['items']) == 25 and all(not i['custom'] for i in lst['items'])           # 25 ürün/ana sayfa görseli (proje fotoğrafları ayrı: Projeler bölümü)
    assert lst['items'][0]['hero'] is True and 'Ana sayfa kaydırıcısı' in lst['items'][0]['label']
    row = next(i for i in lst['items'] if i['name'] == name)
    assert (row['w'], row['h']) == (1200, 900) and 'Kış Bahçesi' in row['label']
    # geçerli yükleme: büyük, farklı oran → alan boyutuna kırpılır, JPEG olur
    r = cli.post('/yonetim/api/gorsel/%s?fx=0.2&fy=0.5' % name, png_bytes(3000, 1500, 'RGBA', (255, 0, 0, 128)),
                 headers={'Content-Type': 'application/octet-stream'})
    assert r.status_code == 200, r.get_json()
    p = tmp / 'data' / 'draft' / 'img' / (name + '.jpg')
    im = Image.open(p)
    assert im.format == 'JPEG' and im.size == (1200, 900) and not im.info.get('exif')
    assert cli.store.settings()['images']['versions'][name] == r.get_json()['v']
    # EXIF yön düzeltmesi ve üst veri temizliği (6 = 90° → 400x600 dikey olur; kapakla 1200x900)
    r = cli.post('/yonetim/api/gorsel/%s' % name, png_bytes(900, 1500, exif=True), headers={'Content-Type': 'image/jpeg'})
    assert r.status_code == 200
    im = Image.open(p)
    assert im.size == (1200, 900) and 'exif' not in im.info
    # küçük görsel uyarı verir
    r = cli.post('/yonetim/api/gorsel/%s' % name, png_bytes(800, 600), headers={'Content-Type': 'application/octet-stream'})
    assert r.status_code == 200 and r.get_json()['warning']
    # reddedilenler
    H = {'Content-Type': 'application/octet-stream'}
    assert cli.post('/yonetim/api/gorsel/%s' % name, b'<?php echo 1; ?>', headers=H).status_code == 400
    assert cli.post('/yonetim/api/gorsel/%s' % name, b'GIF89a' + b'\x00' * 100, headers=H).status_code == 400
    assert cli.post('/yonetim/api/gorsel/%s' % name, b'', headers=H).status_code == 400
    assert cli.post('/yonetim/api/gorsel/%s' % name, png_bytes(200, 200), headers=H).status_code == 400        # çok küçük
    assert cli.post('/yonetim/api/gorsel/%s' % name, b'x' * (13 * 1024 * 1024), headers=H).status_code == 413
    assert cli.post('/yonetim/api/gorsel/%s' % name, 'x', headers={'Content-Type': 'text/html'}).status_code == 400
    assert cli.post('/yonetim/api/gorsel/yok', png_bytes(800, 800), headers=H).status_code == 404
    assert cli.post('/yonetim/api/gorsel/..%2f..%2fsettings', png_bytes(800, 800), headers=H).status_code == 404
    assert cli.post('/yonetim/api/gorsel/..', png_bytes(800, 800), headers=H).status_code in (404, 405)
    bomb = io.BytesIO()
    Image.new('L', (9000, 9000)).save(bomb, 'PNG')                                                          # 81 MP
    assert cli.post('/yonetim/api/gorsel/%s' % name, bomb.getvalue(), headers=H).status_code == 400
    # taslak dosya ve küçük resim
    f = cli.get('/yonetim/api/gorsel-dosya/%s' % name)
    assert f.status_code == 200 and f.mimetype == 'image/jpeg'
    t = cli.get('/yonetim/api/gorsel-dosya/%s?w=300' % name)
    assert t.status_code == 200 and Image.open(io.BytesIO(t.data)).size[0] == 300
    assert cli.get('/yonetim/api/gorsel-dosya/yok').status_code == 404
    # bayrak ve toplu etiket
    assert cli.post('/yonetim/api/gorsel/%s/ayar' % name, {'real': True}).status_code == 200
    assert name in cli.store.settings()['images']['real']
    assert cli.post('/yonetim/api/gorsel-etiket', {'hide_all': True}).status_code == 200
    assert cli.store.settings()['images']['hide_tags_all'] is True
    # yayına yansır: sürüm parametresi, etiket yok
    rid = cli.post('/yonetim/api/yayinla', {'note': 'görsel testi'}).get_json()['id']
    html_ = read(str(tmp / 'site' / 'current' / 'urun-kis-bahcesi.html'))
    v = cli.store.settings()['images']['versions'][name]
    assert 'img/%s.jpg?v=%s' % (name, v) in html_
    assert 'Temsili görsel' not in html_
    assert (tmp / 'site' / 'current' / 'img' / (name + '.jpg')).stat().st_size == p.stat().st_size
    # sıfırla
    assert cli.post('/yonetim/api/gorsel/%s/sifirla' % name, {}).status_code == 200
    assert name not in cli.store.settings()['images']['versions']
    assert open(p, 'rb').read() == open(os.path.join(ROOT, 'seed', 'img', name + '.jpg'), 'rb').read()
    cli.post('/yonetim/api/gorsel/%s/ayar' % name, {'real': False})
    cli.post('/yonetim/api/gorsel-etiket', {'hide_all': False})


# ------------------------------------------------------------------------------------------------ geri alma, yedek, günlük
def test_rollback_restores_draft_and_live(env):
    cli, tmp = env
    items = cli.get('/yonetim/api/surumler').get_json()['items']
    assert len(items) >= 3 and items[0]['current']
    first = items[-1]                                                 # ilk yayın: tohum içerik
    assert first['kind'] == 'baslangic'
    # geçersiz ve olmayan sürüm
    assert cli.post('/yonetim/api/geri-al', {'id': '../x'}).status_code == 400
    assert cli.post('/yonetim/api/geri-al', {'id': '20200101-000000-abcd'}).status_code == 404
    assert cli.post('/yonetim/api/geri-al', {}).status_code == 400
    r = cli.post('/yonetim/api/geri-al', {'id': first['id']})
    assert r.status_code == 200
    assert os.path.realpath(str(tmp / 'site' / 'current')).endswith(first['id'])
    seed_tr = json.load(open(os.path.join(ROOT, 'seed', 'content', 'tr.json'), encoding='utf-8'))
    assert cli.store.text('tr', PTR_LEAD) == seed_tr['PRODUCTS']['kis-bahcesi']['lead']
    assert 'Yeni cümle' not in cli.store.text('tr', PTR_LEAD)
    s = cli.get('/yonetim/api/ozet').get_json()
    assert s['dirty'] is False and s['current']['id'] == first['id']
    assert cli.store.settings()['phone_display'] == '0541 264 35 50'
    assert cli.store.text('tr', '/UI/footer_copy') == '© 2026 Çizgi Yapı'
    assert '0541 264 35 50' in read(str(tmp / 'site' / 'current' / 'iletisim.html'))
    assert cli.store.settings()['images']['versions'] == {}
    # taslak tohum dosyalarıyla bayt bayt aynı
    for l in ('tr', 'en', 'de', 'ru', 'ro', 'ar'):
        assert open(tmp / 'data' / 'draft' / 'content' / (l + '.json'), 'rb').read() == open(os.path.join(ROOT, 'seed', 'content', l + '.json'), 'rb').read()
    # tohumla ve geri alınan sitenin sayfaları aynı
    assert sorted(f for f in os.listdir(tmp / 'site' / 'current') if f.endswith('.html')) == cli.store.expected_pages([1, 2, 3, 4, 5])


def test_release_pruning(tmp_path):
    from store import KEEP_RELEASES
    cli = Cli(make_app(tmp_path))
    cli.setup()
    ids = []
    for i in range(KEEP_RELEASES + 2):
        cli.post('/yonetim/api/metin', {'items': [{'ptr': PTR_LEAD, 'lang': 'tr', 'value': 'Deneme metni %d' % i}]})
        ids.append(cli.post('/yonetim/api/yayinla', {'note': str(i)}).get_json()['id'])
    items = cli.get('/yonetim/api/surumler').get_json()['items']
    assert len(items) == KEEP_RELEASES
    rel = os.listdir(tmp_path / 'site' / 'releases')
    snaps = os.listdir(tmp_path / 'data' / 'snapshots')
    assert len(rel) == KEEP_RELEASES and len(snaps) == KEEP_RELEASES
    assert items[0]['id'] == ids[-1] and items[0]['current']


def test_backup_and_audit(env):
    cli, _ = env
    r = cli.get('/yonetim/api/yedek')
    assert r.status_code == 200 and r.mimetype == 'application/zip' and 'attachment' in r.headers['Content-Disposition']
    z = zipfile.ZipFile(io.BytesIO(r.data))
    names = z.namelist()
    assert 'icerik/tr.json' in names and 'ayarlar.json' in names and 'BENI-OKU.txt' in names
    assert json.loads(z.read('icerik/tr.json'))['PRODUCTS']['kis-bahcesi']['slug'] == 'kis-bahcesi'
    log = cli.get('/yonetim/api/gunluk').get_json()['items']
    acts = {x['a'] for x in log}
    assert {'metin', 'yayın', 'görsel', 'ayarlar', 'önizleme', 'geri-al', 'yedek-indir'} <= acts
    assert all('parola' not in json.dumps(x, ensure_ascii=False).lower() or x['a'].startswith('parola') for x in log)
    assert PW not in json.dumps(log)


def test_password_change_invalidates_other_sessions(tmp_path):
    a = Cli(make_app(tmp_path))
    a.setup()
    b = Cli(a.app)
    assert b.login().status_code == 200
    assert b.get('/yonetim/api/ozet').status_code == 200
    r = a.post('/yonetim/api/sifre', {'current': 'yanlis', 'new': 'Yepyeni-Parola-999!'})
    assert r.status_code == 403
    assert a.post('/yonetim/api/sifre', {'current': PW, 'new': 'kisa'}).status_code == 400
    assert a.post('/yonetim/api/sifre', {'current': PW, 'new': PW}).status_code == 400
    assert a.post('/yonetim/api/sifre', {'current': PW, 'new': 'Yepyeni-Parola-999!'}).status_code == 200
    assert a.get('/yonetim/api/ozet').status_code == 200            # değiştiren oturum açık kalır
    assert b.get('/yonetim/api/ozet').status_code == 401            # diğeri kapanır
    c = Cli(a.app)
    assert c.login('sahip', PW).status_code == 401
    assert c.login('sahip', 'Yepyeni-Parola-999!').status_code == 200
    assert c.post('/yonetim/api/cikis-hepsi', {}).status_code == 200
    assert a.get('/yonetim/api/ozet').status_code == 401


def test_reset_admin_env(tmp_path, monkeypatch):
    cli = Cli(make_app(tmp_path))
    cli.setup()
    cli.sec.reset_admin()
    assert not cli.sec.has_admin()
    tok = cli.sec.new_setup_token()
    c2 = Cli(cli.app)
    r = c2.post('/yonetim/api/kurulum', {'token': tok, 'username': 'yeni', 'password': PW}, panel=True)
    assert r.status_code == 200


def test_publish_blocked_when_build_invalid(tmp_path):
    """Doğrulama başarısızsa canlı site değişmez."""
    cli = Cli(make_app(tmp_path))
    cli.setup()
    live = cli.store.current_id()
    st = cli.store
    orig = st.validate_build
    st.validate_build = lambda out, public=True, project_ids=(): ['sahte sorun']
    try:
        r = cli.post('/yonetim/api/yayinla', {})
        assert r.status_code == 500 and r.get_json()['problems'] == ['sahte sorun']
    finally:
        st.validate_build = orig
    assert st.current_id() == live
    assert not [d for d in os.listdir(tmp_path / 'site' / 'releases') if d.startswith('.build-')]
    assert len(st.releases()) == 1
    assert st.build_lock.acquire(blocking=False)                      # kilit serbest bırakıldı
    st.build_lock.release()


def test_concurrent_build_is_refused(tmp_path):
    cli = Cli(make_app(tmp_path))
    cli.setup()
    cli.store.build_lock.acquire()
    try:
        assert cli.post('/yonetim/api/yayinla', {}).status_code == 409
        assert cli.post('/yonetim/api/onizle', {}).status_code == 409
        assert cli.post('/yonetim/api/geri-al', {'id': cli.store.current_id()}).status_code == 409
    finally:
        cli.store.build_lock.release()


def test_published_files_are_world_readable_even_with_strict_umask(tmp_path):
    """Yayın dosyalarını başka bir kullanıcıyla çalışan nginx okur: umask 077 olsa da dizinler 755, dosyalar 644 olmalı."""
    old = os.umask(0o077)
    try:
        cli = Cli(make_app(tmp_path))
        cli.setup()
        r = cli.post('/yonetim/api/yayinla', {'note': 'izin testi'})
        assert r.status_code == 200, r.get_json()
        site = tmp_path / 'site'
        top = [site, site / 'releases']
        bad = []
        for d in top:
            if (os.stat(d).st_mode & 0o755) != 0o755:
                bad.append(('dir', str(d), oct(os.stat(d).st_mode)))
        rid = cli.store.current_id()
        for dp, dn, fn in os.walk(site / 'releases' / rid):
            if (os.stat(dp).st_mode & 0o777) != 0o755:
                bad.append(('dir', dp, oct(os.stat(dp).st_mode)))
            for f in fn:
                m = os.stat(os.path.join(dp, f)).st_mode & 0o777
                if m != 0o644:
                    bad.append(('file', os.path.join(dp, f), oct(m)))
        assert not bad, bad[:5]
        assert (site / 'releases' / rid / 'index.html').is_file()
        assert (site / 'releases' / rid / 'img').is_dir()
    finally:
        os.umask(old)


# ---------------------------------------------------------------- Traefik arkasında (üretim) davranışı
def test_origin_accepts_configured_public_url_even_without_proxy_headers(tmp_path):
    """Proxy başlıkları (X-Forwarded-*) eksik olsa bile kendi genel adresimizden gelen yazma isteği geçmeli."""
    app = make_app(tmp_path)
    c = app.test_client()                                        # istek adresi http://localhost
    r = c.post('/yonetim/api/oturum', headers={'Origin': 'https://cizgiyapisistemleri.com'})
    assert r.status_code == 405, r.get_json()                    # denetimi geçti, yöntem desteklenmiyor
    r = c.post('/yonetim/api/oturum', headers={'Origin': 'https://kotu.example'})
    assert r.status_code == 403
    r = c.post('/yonetim/api/oturum', headers={'Origin': 'https://cizgiyapisistemleri.com.kotu.example'})
    assert r.status_code == 403                                  # önek benzerliği yetmez
    r = c.post('/yonetim/api/oturum', headers={'Referer': 'https://cizgiyapisistemleri.com/yonetim/giris'})
    assert r.status_code == 405
    r = c.post('/yonetim/api/oturum')                            # kaynak bilgisi hiç yok
    assert r.status_code == 403


def test_post_works_behind_traefik_with_real_waitress(tmp_path):
    """Üretimde yaşanan hata: waitress X-Forwarded-* başlıklarını siliyordu; adres http görününce kurulum ve giriş dahil
    her POST «İstek kaynağı doğrulanamadı» ile reddediliyordu. Burada gerçek waitress + Traefik benzeri başlıklar denenir."""
    import http.client
    import threading
    from waitress import create_server
    import serve as serve_mod                                   # panel/serve.py

    app = make_app(tmp_path, SKIP_STARTUP=True)
    srv = create_server(app, host='127.0.0.1', port=0, **serve_mod.serve_options())
    threading.Thread(target=srv.run, daemon=True).start()
    port = int(srv.effective_port)
    proxy = {'Host': 'cizgiyapisistemleri.com', 'X-Forwarded-Proto': 'https', 'X-Forwarded-Host': 'cizgiyapisistemleri.com',
             'X-Forwarded-For': '203.0.113.7', 'Origin': 'https://cizgiyapisistemleri.com', 'X-Panel': '1',
             'Content-Type': 'application/json'}

    def call(method, path, body=None, **hdr):
        h = dict(proxy)
        h.update(hdr)
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
        c.request(method, path, body=json.dumps(body) if body is not None else None, headers=h)
        r = c.getresponse()
        txt = r.read().decode('utf-8')
        c.close()
        return r.status, txt

    try:
        assert call('POST', '/yonetim/api/oturum', {})[0] == 405                          # denetimi geçti
        st, txt = call('POST', '/yonetim/api/giris', {'username': 'yok', 'password': 'yanlis-parola-1'})
        assert st == 401 and 'hatalı' in json.loads(txt)['error']                         # uygulamanın kendi cevabı
        assert call('POST', '/yonetim/api/oturum', {}, Origin='https://kotu.example')[0] == 403
        last = open(tmp_path / 'data' / 'audit.log', encoding='utf-8').read().strip().splitlines()[-1]
        assert json.loads(last)['ip'] == '203.0.113.7'                                    # gerçek istemci IP'si (X-Forwarded-For)
        # proxy olmadan doğrudan erişim (geliştirme): kendi adresinden gelen istek de geçer
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
        c.request('POST', '/yonetim/api/oturum', body='{}', headers={'Origin': 'http://127.0.0.1:%d' % port,
                                                                      'Content-Type': 'application/json'})
        assert c.getresponse().status == 405
        c.close()
    finally:
        srv.close()


# ------------------------------------------------------------------------------------------------ profil kesiti bölümü
LANGS6 = ['tr', 'en', 'de', 'ru', 'ro', 'ar']
SEED_PIDS = [1, 2, 3, 4, 5]                                                                   # tohum projelerinin kimlikleri
KINDS = ['al', 'pa', 'ep', 'gl', 'iv', 'st', 'fo', 'fb', 'se']
NEW_UI = ['profile_h', 'profile_p', 'profile_3d', 'profile_2d', 'profile_k']


def strip_new_keys(tmp):
    """Önceki sürümle kurulmuş bir taslağı taklit eder: yeni alanları içerikten ve çeviri durumundan siler."""
    draft = tmp / 'data' / 'draft'
    for l in LANGS6:
        p = draft / 'content' / (l + '.json')
        d = json.load(open(p, encoding='utf-8'))
        for k in NEW_UI:
            d['UI'].pop(k)
        open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=1) + '\n')
    mp = draft / 'meta.json'
    m = json.load(open(mp, encoding='utf-8'))
    for thl in m['th'].values():
        for k in [k for k in thl if k.startswith('/UI/profile_')]:
            del thl[k]
    open(mp, 'w', encoding='utf-8').write(json.dumps(m, ensure_ascii=False, indent=1) + '\n')


def product_slugs():
    return sorted(json.load(open(os.path.join(ROOT, 'gen', 'static', 'kesit', 'manifest.json'), encoding='utf-8')))


def test_every_product_page_has_profile_section_in_every_language(env):
    cli, tmp = env
    cur = tmp / 'site' / 'current'
    slugs = product_slugs()
    assert len(slugs) == 18
    seed = {l: json.load(open(os.path.join(ROOT, 'seed', 'content', l + '.json'), encoding='utf-8')) for l in LANGS6}
    for l in LANGS6:
        ui = seed[l]['UI']
        for slug in slugs:
            f = ('' if l == 'tr' else l + '-') + 'urun-%s.html' % slug
            s = read(str(cur / f))
            assert s.count('class="rv prof"') == 1, f
            assert '<h2>%s</h2>' % ui['profile_h'] in s, f
            for v in ('3b', '2b'):
                assert 'kesit/%s-%s.svg?v=' % (slug, v) in s, f
                assert (cur / 'kesit' / ('%s-%s.svg' % (slug, v))).is_file()
            legend = re.findall(r'<i class="k-([a-z]{2})" aria-hidden="true"></i>([^<]+)</li>', s)
            assert legend and all(k in KINDS and txt == ui['profile_k'][k] for k, txt in legend), f
            assert re.search(r'<img src="kesit/[^"]+" alt="[^"]+ — [^"]+" width="800" height="600"', s), f
        # ürün olmayan sayfalarda bölüm yok
        assert 'class="rv prof"' not in read(str(cur / (('' if l == 'tr' else l + '-') + 'index.html')))


def test_drawings_are_text_free_original_svgs():
    d = os.path.join(ROOT, 'gen', 'static', 'kesit')
    names = sorted(f for f in os.listdir(d) if f.endswith('.svg'))
    assert len(names) == 36
    for f in names:
        s = open(os.path.join(d, f), encoding='utf-8').read()
        assert s.startswith('<svg') and '<text' not in s and 'href=' not in s and '<script' not in s.lower(), f
        assert len(s) < 200_000, f


def test_migration_publishes_when_nothing_was_pending(tmp_path):
    cli = Cli(make_app(tmp_path))
    st = cli.store
    strip_new_keys(tmp_path)
    st.publish('test', 'eski taslak')                                   # yayındaki sürüm = taslak (bekleyen değişiklik yok)
    before, n_before = st.current_id(), len(st.releases())
    assert st.draft_published()
    app2 = make_app(tmp_path)                                           # yeniden başlatma = yeni sürüm kodu
    st2 = app2.extensions['panel']['store']
    for l in LANGS6:
        ui = st2.doc(l)['UI']
        assert ui['profile_h'] and set(ui['profile_k']) == set(KINDS)
    assert st2.current_id() != before and len(st2.releases()) == n_before + 1
    top = st2.releases()[0]
    assert top['kind'] == 'guncelleme' and top['by'] == 'sistem' and top['current']
    assert st2.draft_published() and st2.summary()['dirty'] is False
    assert 'class="rv prof"' in read(str(tmp_path / 'site' / 'current' / 'urun-kis-bahcesi.html'))
    assert all(not any(p.startswith('/UI/profile_') for p in st2.stale_set(l)) for l in LANGS6[1:])
    assert st2.summary()['stale'] == {l: 0 for l in LANGS6[1:]}
    # tekrar başlatmada yeni yayın ya da değişiklik olmaz
    cur = st2.current_id()
    st3 = make_app(tmp_path).extensions['panel']['store']
    assert st3.current_id() == cur and len(st3.releases()) == n_before + 1 and st3.migrate() == 0


def test_migration_keeps_user_edits_and_does_not_publish_pending_work(tmp_path):
    cli = Cli(make_app(tmp_path))
    cli.setup()
    st = cli.store
    strip_new_keys(tmp_path)
    st.publish('test', 'eski taslak')
    live = st.current_id()
    r = cli.post('/yonetim/api/metin', {'items': [
        {'ptr': PTR_LEAD, 'lang': 'tr', 'value': 'Benim yazdığım giriş metni.'},
        {'ptr': '/UI/what_h', 'lang': 'en', 'value': 'My own heading'},
        {'ptr': '/UI/what_h', 'lang': 'tr', 'value': 'Nedir bu sistem?'}]})
    assert r.status_code == 200, r.get_json()
    tr_before = open(tmp_path / 'data' / 'draft' / 'content' / 'tr.json', encoding='utf-8').read()
    st2 = make_app(tmp_path).extensions['panel']['store']
    assert st2.current_id() == live and len(st2.releases()) == len(st.releases())     # bekleyen iş otomatik yayınlanmaz
    assert st2.summary()['dirty'] is True
    assert st2.text('tr', PTR_LEAD) == 'Benim yazdığım giriş metni.'
    assert st2.text('en', '/UI/what_h') == 'My own heading' and st2.text('tr', '/UI/what_h') == 'Nedir bu sistem?'
    assert st2.text('tr', '/UI/profile_h') == 'Profil kesiti' and st2.text('ar', '/UI/profile_k/al')
    # düzenlenmiş Türkçe dışında hiçbir şey değişmedi: yalnızca yeni anahtarlar eklendi
    tr_after = json.load(open(tmp_path / 'data' / 'draft' / 'content' / 'tr.json', encoding='utf-8'))
    tr_after['UI'] = {k: v for k, v in tr_after['UI'].items() if k not in NEW_UI}
    assert tr_after == json.loads(tr_before)
    # yeni alanların çevirileri güncel sayılır; düzenlenen alanın çevirisi (Türkçesi değiştiği için) bekler
    stale_en = st2.stale_set('en')
    assert not any(p.startswith('/UI/profile_') for p in stale_en) and PTR_LEAD in stale_en
    # panel yeni alanları bölümde gösterir ve kaydedebilir
    cli2 = Cli(make_app(tmp_path))
    cli2.login()
    sec = cli2.get('/yonetim/api/bolum/ui-urun').get_json()
    ptrs = [f['ptr'] for g in sec['groups'] for f in g['fields']]
    assert '/UI/profile_h' in ptrs and '/UI/profile_k/gl' in ptrs
    r = cli2.post('/yonetim/api/metin', {'items': [{'ptr': '/UI/profile_k/gl', 'lang': 'tr', 'value': 'Isıcam / cam'}]})
    assert r.status_code == 200 and cli2.store.text('tr', '/UI/profile_k/gl') == 'Isıcam / cam'


def test_generator_fills_missing_texts_from_seed_defaults(tmp_path):
    """Eski bir taslak (yeni alanlar yok) ya da geri alınan eski sürüm de derlenebilmeli."""
    import subprocess
    cdir = tmp_path / 'content'
    shutil.copytree(os.path.join(ROOT, 'seed', 'content'), cdir)
    for l in LANGS6:
        p = cdir / (l + '.json')
        d = json.load(open(p, encoding='utf-8'))
        for k in NEW_UI:
            d['UI'].pop(k)
        open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=1))
    env = {'PATH': os.environ.get('PATH', ''), 'CONTENT_DIR': str(cdir), 'OUT_DIR': str(tmp_path / 'out'), 'SITE_URL': 'https://x.test',
           'SETTINGS_FILE': os.path.join(ROOT, 'seed', 'settings.json'), 'IMG_DIR': os.path.join(ROOT, 'seed', 'img'), 'LC_ALL': 'C.UTF-8'}
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'gen', 'build.py')], env=env, cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-400:]
    s = read(str(tmp_path / 'out' / 'ar-urun-surme-cam.html'))
    assert 'class="rv prof"' in s and 'مقطع القطاع' in s


def test_validate_build_catches_missing_drawing(env):
    cli, tmp = env
    cur = os.path.realpath(str(tmp / 'site' / 'current'))
    bad = tmp / 'bozuk'
    shutil.rmtree(bad, ignore_errors=True)
    shutil.copytree(cur, bad)
    assert cli.store.validate_build(str(bad), public=True, project_ids=SEED_PIDS) == []
    os.unlink(bad / 'kesit' / 'panjur-2b.svg')
    probs = cli.store.validate_build(str(bad), public=True, project_ids=SEED_PIDS)
    assert probs and 'profil çizimi eksik (panjur-2b.svg)' in probs[0]


def test_rollback_to_release_without_new_fields_restores_them_in_draft(tmp_path):
    cli = Cli(make_app(tmp_path))
    cli.setup()
    st = cli.store
    strip_new_keys(tmp_path)
    old = st.publish('test', 'eski sürüm')['id']
    cli.post('/yonetim/api/metin', {'items': [{'ptr': PTR_LEAD, 'lang': 'tr', 'value': 'Başka bir giriş.'}]})
    st.publish('test', 'sonraki')
    # eski sürümün anlık görüntüsü yeni alanları taşımaz
    snap = json.load(open(tmp_path / 'data' / 'snapshots' / old / 'content' / 'tr.json', encoding='utf-8'))
    assert 'profile_h' not in snap['UI']
    assert cli.post('/yonetim/api/geri-al', {'id': old}).status_code == 200
    assert st.text('tr', PTR_LEAD) != 'Başka bir giriş.'
    assert st.text('tr', '/UI/profile_h') == 'Profil kesiti' and st.text('tr', '/UI/profile_k/se')
    r = cli.post('/yonetim/api/metin', {'items': [{'ptr': '/UI/profile_k/se', 'lang': 'tr', 'value': 'Mastik'}]})
    assert r.status_code == 200


def test_startup_survives_failing_migration(tmp_path, monkeypatch):
    """Taslak geçişi bir nedenle başarısız olsa bile panel açılır, site yayınlanır ve eksik metinler üretici tarafından tamamlanır."""
    import store as storemod

    def boom(self):
        raise RuntimeError('deneme')
    monkeypatch.setattr(storemod.Store, 'migrate', boom)
    app = make_app(tmp_path)
    st = app.extensions['panel']['store']
    assert st.current_id() and (tmp_path / 'site' / 'current' / 'index.html').is_file()
    # eski taslakla da (yeni alanlar yok) yeniden başlatılabilir ve yayın derlenebilir
    strip_new_keys(tmp_path)
    app2 = make_app(tmp_path)
    st2 = app2.extensions['panel']['store']
    assert st2.current_id() == st.current_id()
    assert st2.publish('test', 'geçişsiz')['pages'] == 216
    assert 'class="rv prof"' in read(str(tmp_path / 'site' / 'current' / 'urun-panjur.html'))


def test_seo_upgrade_only_untouched_defaults(tmp_path):
    """Varsayılanı değişen metin: dokunulmamışsa yükselir, sahibi değiştirmişse kalır; ikinci açılışta tekrar uygulanmaz."""
    import json, shutil
    from store import Store
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    st = Store(str(tmp_path / 'd'), str(tmp_path / 's'), root, 'https://example.test')
    st.ensure_seeded()
    f = os.path.join(st.cdir, 'tr.json')
    d = json.load(open(f, encoding='utf-8'))
    old_title = st.upgrades['/UI/home_title'][0]
    d['UI']['home_title'] = old_title
    d['PRODUCTS']['katlanir-cam']['nav'] = 'Benim adım'
    json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False)
    st._cache.clear()
    assert st.migrate() == 1
    assert st.text('tr', '/UI/home_title') == st.upgrades['/UI/home_title'][1]
    assert st.text('tr', '/PRODUCTS/katlanir-cam/nav') == 'Benim adım'
    assert st.migrate() == 0


EN_NAMES = ('Çizgi', 'ÇİZGİ', 'Yapı', 'Tekirdağ', 'Süleymanpaşa')     # marka ve yer adları özel isimdir: Türkçe harfleriyle kalır


def odd_letters(text):
    """İngilizce metinde bulunmaması gereken ASCII dışı harfler (özel isimler hariç)."""
    for n in EN_NAMES:
        text = text.replace(n, '')
    return sorted({c for c in text if ord(c) > 127 and unicodedata.category(c).startswith('L')})


def walk_strings(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk_strings(v, path + '/' + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk_strings(v, '%s/%d' % (path, i))
    elif isinstance(o, str):
        yield path, o


def test_english_seed_texts_use_plain_letters():
    """İngilizce metinde façade/café yerine facade/cafe yazılır (ç ve é İngilizce harf değil); yalnızca marka ve yer adları Türkçe harf taşır."""
    d = json.load(open(os.path.join(ROOT, 'seed', 'content', 'en.json'), encoding='utf-8'))
    bad = [(p, odd_letters(s)) for p, s in walk_strings(d) if odd_letters(s)]
    assert not bad, 'İngilizce metinde ASCII dışı harf var: %s (bir özel isimse EN_NAMES listesine ekleyin)' % bad[:5]
    fixes = json.load(open(os.path.join(ROOT, 'seed', 'text_fixes.json'), encoding='utf-8'))
    assert [f['lang'] for f in fixes] == ['en'] and len({f['id'] for f in fixes}) == len(fixes)


def test_text_fix_corrects_old_english_draft_once(tmp_path):
    """Eski sürümle kurulmuş taslakta İngilizce metinde façade/café kalmıştır: düzeltme bir kez uygulanır, yalnızca o sözcüklere dokunur,
    diğer dillere ve çeviri durumuna dokunmaz, bekleyen iş yoksa site kendiliğinden güncellenir; eski sürüme dönülürse yeniden uygulanır."""
    cli = Cli(make_app(tmp_path))
    st = cli.store
    draft = tmp_path / 'data' / 'draft'
    en_f, mp = draft / 'content' / 'en.json', draft / 'meta.json'
    fix_id = st.text_fixes[0]['id']
    assert json.loads(mp.read_text(encoding='utf-8'))['fixes'] == [fix_id]           # kurulumda uygulandı olarak işaretlenir
    # önceki sürümle kurulmuş taslağı taklit et: İngilizce metin eski yazımla, sahibin iki metni, düzeltme kaydı yok
    t = en_f.read_text(encoding='utf-8')
    assert 'facade' in t and 'Facade' in t and 'cafe' in t and 'Cafe' in t            # tohum yeni yazımla geliyor
    for new, old in (('Facade', 'Façade'), ('facade', 'façade'), ('Cafe', 'Café'), ('cafe', 'café')):
        t = t.replace(new, old)
    d = json.loads(t)
    d['UI']['what_h'] = 'My own heading'                                              # sahibin metni, eski sözcük yok
    d['HOME']['sub'] = 'Our own façade story'                                         # sahibin metni, eski sözcük var
    en_f.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    others = {l: (draft / 'content' / (l + '.json')).read_text(encoding='utf-8') for l in LANGS6 if l != 'en'}
    assert 'Café' in others['de']                                                     # Almancada Café doğru yazımdır, dokunulmamalı
    m = json.loads(mp.read_text(encoding='utf-8'))
    m.pop('fixes')
    mp.write_text(json.dumps(m, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    st._cache.clear()
    old_id = st.publish('test', 'eski taslak')['id']                                  # yayındaki sürüm = taslak (bekleyen değişiklik yok)
    assert 'Façade' in read(str(tmp_path / 'site' / 'current' / 'en-index.html'))
    n_before = len(st.releases())
    st2 = make_app(tmp_path).extensions['panel']['store']                             # yeniden başlatma = yeni sürüm kodu
    top = st2.releases()[0]
    assert len(st2.releases()) == n_before + 1 and top['kind'] == 'guncelleme' and top['by'] == 'sistem' and top['current']
    live = read(str(tmp_path / 'site' / 'current' / 'en-index.html'))
    assert 'Facade' in live and 'Façade' not in live and 'façade' not in live and 'Our own facade story' in live
    assert st2.text('en', '/UI/what_h') == 'My own heading' and st2.text('en', '/HOME/sub') == 'Our own facade story'
    assert not [p for p, s in walk_strings(json.loads(en_f.read_text(encoding='utf-8'))) if odd_letters(s)]
    assert {l: (draft / 'content' / (l + '.json')).read_text(encoding='utf-8') for l in others} == others   # diğer diller birebir aynı
    assert st2.summary()['dirty'] is False and st2.summary()['stale'] == {l: 0 for l in LANGS6[1:]}
    assert json.loads(mp.read_text(encoding='utf-8'))['fixes'] == [fix_id]
    # ikinci açılışta yeni yayın ya da değişiklik olmaz
    st3 = make_app(tmp_path).extensions['panel']['store']
    assert st3.current_id() == top['id'] and len(st3.releases()) == n_before + 1 and st3.migrate() == 0
    # düzeltmeden önceki sürüme dönülürse, taslağa o sürümün eski metni gelir ve düzeltme yeniden uygulanır
    st3.rollback(old_id, 'test')
    assert st3.text('en', '/HOME/sub') == 'Our own facade story' and st3.text('tr', '/UI/home_title')
    assert not [p for p, s in walk_strings(json.loads(en_f.read_text(encoding='utf-8'))) if odd_letters(s)]


def test_structured_data_valid(tmp_path):
    import json, re, subprocess
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = tmp_path / 'o'
    subprocess.run([sys.executable, os.path.join(root, 'gen', 'build.py')], check=True, stdout=subprocess.DEVNULL,
                   env=dict(os.environ, OUT_DIR=str(out), SITE_URL='https://example.test'))
    for f in out.glob('*.html'):
        m = re.findall(r'<script type="application/ld\+json">(.*?)</script>', f.read_text(encoding='utf-8'), re.S)
        if f.name.endswith('404.html'):
            assert not m
            continue
        assert len(m) == 1, f.name
        types = [n['@type'] for n in json.loads(m[0])['@graph']]
        assert ('BreadcrumbList' in types) == (not f.name.endswith('index.html')), f.name


# ------------------------------------------------------------------------------------------------ logo ve şablon güncellemesi
def forget_template(tmp):
    """Önceki sürümle yayınlanmış bir siteyi taklit eder: yayın kayıtlarındaki şablon parmak izini siler."""
    p = tmp / 'data' / 'releases.json'
    d = json.load(open(p, encoding='utf-8'))
    for r in d['items']:
        r.pop('tpl', None)
    open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=1) + '\n')


def test_logo_assets_are_valid_transparent_images():
    st = os.path.join(ROOT, 'gen', 'static')
    man = json.load(open(os.path.join(st, 'logo', 'manifest.json'), encoding='utf-8'))
    for key in ('yatay', 'tam'):
        im = Image.open(os.path.join(st, 'logo', man[key]['dosya']))
        assert im.mode == 'RGBA' and im.size == (man[key]['w'], man[key]['h']), key
        assert im.getchannel('A').getextrema()[0] == 0 and im.getpixel((0, 0))[3] == 0 and im.getpixel((im.width - 1, 0))[3] == 0, key    # zemin şeffaf
    assert Image.open(os.path.join(st, 'logo', 'favicon-48.png')).size == (48, 48)
    assert Image.open(os.path.join(st, 'logo', 'favicon-192.png')).size == (192, 192)
    ico = Image.open(os.path.join(st, 'favicon.ico'))
    assert sorted(ico.ico.sizes()) == [(16, 16), (32, 32), (48, 48)]
    at = Image.open(os.path.join(st, 'apple-touch-icon.png'))
    assert at.size == (180, 180) and at.mode == 'RGB'
    assert Image.open(os.path.join(ROOT, 'panel', 'static', 'favicon.png')).size == (96, 96)
    assert not os.path.exists(os.path.join(st, 'favicon.svg'))                      # eski simge kalmadı


def test_business_structured_data_has_square_opaque_logo(tmp_path):
    """Google işletme bilgisindeki «logo»: her dilin ana sayfasında aynı mutlak adres; dosya derlemede var, kare, en az 112 px, şeffaflık yok."""
    import subprocess
    out = tmp_path / 'o'
    subprocess.run([sys.executable, os.path.join(ROOT, 'gen', 'build.py')], check=True, stdout=subprocess.DEVNULL,
                   env=dict(os.environ, OUT_DIR=str(out), SITE_URL='https://example.test'))
    urls = set()
    for home in ('index.html', 'en-index.html', 'de-index.html', 'ru-index.html', 'ro-index.html', 'ar-index.html'):
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', (out / home).read_text(encoding='utf-8'), re.S)
        assert len(blocks) == 1, home
        biz = [n for n in json.loads(blocks[0])['@graph'] if n['@type'] == 'HomeAndConstructionBusiness']
        assert len(biz) == 1, home
        urls.add(biz[0]['logo'])
    assert len(urls) == 1                                                   # her dilde aynı logo
    url = urls.pop()
    assert url.startswith('https://example.test/logo/') and url.endswith('.png') and '?' not in url
    im = Image.open(out / 'logo' / url.rsplit('/', 1)[1])
    assert im.format == 'PNG' and im.mode == 'RGB'                          # alfa yok: koyu zeminde de aynı görünür
    assert im.width == im.height >= 112
    assert im.getpixel((0, 0)) == (255, 255, 255) and im.getpixel((im.width - 1, im.height - 1)) == (255, 255, 255)
    assert 'Disallow' not in (out / 'robots.txt').read_text(encoding='utf-8')      # logo adresi taranabilir


def test_every_page_uses_logo_images_and_icons_in_every_language(env):
    cli, tmp = env
    cur = tmp / 'site' / 'current'
    man = json.load(open(os.path.join(ROOT, 'gen', 'static', 'logo', 'manifest.json'), encoding='utf-8'))
    y, t = man['yatay'], man['tam']
    for l in LANGS6:
        pre = '' if l == 'tr' else l + '-'
        for page in ('index', 'urunler', 'urun-panjur', 'iletisim', '404'):
            s = read(str(cur / (pre + page + '.html')))
            assert re.search(r'<a class="logo" href="[^"]+" aria-label="Çizgi Yapı"><img src="logo/cizgi-yapi-yatay\.webp\?v=[0-9a-f]{8}" '
                             r'alt="Çizgi Yapı — Alüminyum Sistemleri" width="%d" height="%d"' % (y['w'], y['h']), s), pre + page
            assert re.search(r'<a class="logo logo-plate" href="[^"]+" aria-label="Çizgi Yapı"><img src="logo/cizgi-yapi-tam\.webp\?v=[0-9a-f]{8}" '
                             r'alt="[^"]+" width="%d" height="%d"' % (t['w'], t['h']), s), pre + page
            assert '<em style="font-style:normal">' not in s and 'favicon.svg' not in s, pre + page
            for needle in ('<link rel="icon" href="favicon.ico"', 'logo/favicon-48.png?v=', 'logo/favicon-192.png?v=',
                           '<link rel="apple-touch-icon" href="apple-touch-icon.png?v='):
                assert needle in s, (pre + page, needle)
    for f in ('logo/cizgi-yapi-yatay.webp', 'logo/cizgi-yapi-tam.webp', 'logo/favicon-48.png', 'logo/favicon-192.png',
              'favicon.ico', 'apple-touch-icon.png'):
        assert (cur / f).is_file() and (cur / f).stat().st_size > 500, f


def test_validate_build_catches_missing_logo_and_icons(env):
    cli, tmp = env
    cur = os.path.realpath(str(tmp / 'site' / 'current'))
    bad = tmp / 'logosuz'
    shutil.rmtree(bad, ignore_errors=True)
    shutil.copytree(cur, bad)
    assert cli.store.validate_build(str(bad), public=True, project_ids=SEED_PIDS) == []
    os.unlink(bad / 'logo' / 'cizgi-yapi-yatay.webp')
    probs = cli.store.validate_build(str(bad), public=True, project_ids=SEED_PIDS)
    assert probs and any('logo dosyası eksik (cizgi-yapi-yatay.webp)' in p for p in probs)
    shutil.copy(os.path.join(cur, 'logo', 'cizgi-yapi-yatay.webp'), bad / 'logo')
    os.unlink(bad / 'favicon.ico')
    assert any('favicon.ico eksik' in p for p in cli.store.validate_build(str(bad), public=True, project_ids=SEED_PIDS))


def test_panel_pages_use_the_new_icon(env):
    cli, _ = env
    r = cli.get('/yonetim/static/favicon.png')
    assert r.status_code == 200 and r.mimetype == 'image/png'
    assert cli.get('/yonetim/static/favicon.svg').status_code == 404
    for f in ('login.html', 'setup.html', 'index.html'):
        src = open(os.path.join(ROOT, 'panel', 'static', f), encoding='utf-8').read()
        assert 'favicon.png' in src and 'favicon.svg' not in src, f
    assert 'favicon.png' in cli.get('/yonetim/').get_data(as_text=True)               # oturum açık: panel ana sayfası


def test_template_fingerprint_follows_generator_inputs(tmp_path):
    import store as storemod
    (tmp_path / 'gen' / 'static').mkdir(parents=True)
    (tmp_path / 'gen' / '__pycache__').mkdir()
    (tmp_path / 'seed' / 'content').mkdir(parents=True)
    (tmp_path / 'gen' / 'build.py').write_text('x = 1\n')
    (tmp_path / 'gen' / 'static' / 'logo.webp').write_bytes(b'abc')
    (tmp_path / 'seed' / 'content' / 'tr.json').write_text('{}')
    (tmp_path / 'seed' / 'schema.json').write_text('{}')
    a = storemod.template_fingerprint(str(tmp_path))
    assert a == storemod.template_fingerprint(str(tmp_path)) and len(a) == 16
    (tmp_path / 'gen' / '__pycache__' / 'build.cpython-312.pyc').write_bytes('derleme önbelleği'.encode('utf-8'))
    assert storemod.template_fingerprint(str(tmp_path)) == a                       # önbellek dosyaları sayılmaz
    (tmp_path / 'gen' / 'static' / 'logo.webp').write_bytes(b'abd')
    assert storemod.template_fingerprint(str(tmp_path)) != a                       # statik dosya değişti
    b = storemod.template_fingerprint(str(tmp_path))
    (tmp_path / 'gen' / 'build.py').write_text('x = 2\n')
    assert storemod.template_fingerprint(str(tmp_path)) != b                       # üretici kodu değişti


def test_new_template_is_published_automatically_when_nothing_is_pending(tmp_path):
    import store as storemod
    cli = Cli(make_app(tmp_path))
    st = cli.store
    first = st.releases()[0]
    assert first['tpl'] == st.template_id()                                       # her yayın şablon parmak izini taşır
    forget_template(tmp_path)                                                     # canlıdaki site önceki sürümle derlenmişti
    n_before = len(st.releases())
    st2 = make_app(tmp_path).extensions['panel']['store']                         # yeniden başlatma = yeni sürüm kodu
    top = st2.releases()[0]
    assert len(st2.releases()) == n_before + 1 and st2.current_id() == top['id'] != first['id']
    assert top['kind'] == 'guncelleme' and top['by'] == 'sistem' and top['note'] == storemod.UPDATE_NOTE and top['tpl'] == st2.template_id()
    assert st2.summary()['dirty'] is False and 'logo/cizgi-yapi-yatay.webp' in read(str(tmp_path / 'site' / 'current' / 'index.html'))
    # tekrar başlatmada yeni yayın olmaz
    st3 = make_app(tmp_path).extensions['panel']['store']
    assert st3.current_id() == top['id'] and len(st3.releases()) == n_before + 1


def test_new_template_does_not_publish_pending_work_but_next_publish_uses_it(tmp_path):
    cli = Cli(make_app(tmp_path))
    cli.setup()
    st = cli.store
    r = cli.post('/yonetim/api/metin', {'items': [{'ptr': PTR_LEAD, 'lang': 'tr', 'value': 'Yayınlanmamış değişikliğim.'}]})
    assert r.status_code == 200, r.get_json()
    live = st.current_id()
    forget_template(tmp_path)
    st2 = make_app(tmp_path).extensions['panel']['store']
    assert st2.current_id() == live and len(st2.releases()) == len(st.releases())     # bekleyen iş otomatik yayınlanmaz
    assert st2.summary()['dirty'] is True and st2.text('tr', PTR_LEAD) == 'Yayınlanmamış değişikliğim.'
    rid = st2.publish('test', 'elle yayın')['id']                                    # kullanıcının "Yayınla"sı yeni şablonu uygular
    assert st2.releases()[0]['id'] == rid and st2.releases()[0]['tpl'] == st2.template_id()
    assert 'Yayınlanmamış değişikliğim.' in read(str(tmp_path / 'site' / 'current' / 'urun-kis-bahcesi.html'))


def test_new_template_does_not_undo_a_rollback(tmp_path):
    cli = Cli(make_app(tmp_path))
    cli.setup()
    st = cli.store
    old = st.current_id()
    cli.post('/yonetim/api/metin', {'items': [{'ptr': PTR_LEAD, 'lang': 'tr', 'value': 'Sonraki sürüm.'}]})
    st.publish('test', 'sonraki')
    assert cli.post('/yonetim/api/geri-al', {'id': old}).status_code == 200      # kullanıcı bilerek eski sürüme döndü
    forget_template(tmp_path)
    st2 = make_app(tmp_path).extensions['panel']['store']
    assert st2.current_id() == old and len(st2.releases()) == len(st.releases())     # yeniden başlatma geri almayı bozmaz


def test_form_offers_glass_balcony_and_folding_door_separately(tmp_path):
    """Cam balkon ile katlanır kapının fiyatı ayrıdır: formda iki seçenek; mesajda Türkçe adları her dilde yer alır."""
    from store import Store
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    st = Store(str(tmp_path / 'd'), str(tmp_path / 's'), root, 'https://example.test')
    st.startup()
    cur = os.path.join(str(tmp_path / 's'), 'current')
    for lang in ('tr', 'en', 'de', 'ro', 'ru', 'ar'):
        page = open(os.path.join(cur, ('' if lang == 'tr' else lang + '-') + 'iletisim.html'), encoding='utf-8').read()
        opts = re.findall(r'<option value="([^"]*)" data-slug="katlanir-cam">([^<]+)</option>', page)
        assert len(opts) == 2, lang
        for (val, name), tr in zip(opts, ('Cam Balkon', 'Katlanır Kapı')):
            assert val == (tr if lang == 'tr' else '%s (%s)' % (name, tr)), lang
        assert 'Cam Balkon ve Katlanır Kapı Sistemleri"' not in ''.join(v + '"' for v, _ in opts)


# ------------------------------------------------------------------------------------------------ projeler (panelden yönetilen)
PROJ_KEYS = ('meta', 'intro', 'note', 'open', 'photos', 'all', 'prev', 'next', 'hint', 'detail_meta')     # PROJECTS metin alanları
PUBLIC = 'https://cizgiyapisistemleri.com'


def seed_doc(lang):
    return json.load(open(os.path.join(ROOT, 'seed', 'content', lang + '.json'), encoding='utf-8'))


def seed_projects():
    return json.load(open(os.path.join(ROOT, 'seed', 'projects', 'projects.json'), encoding='utf-8'))


def page_name(lang, base):
    return ('' if lang == 'tr' else lang + '-') + base


def attrs(tag):
    return dict(re.findall(r'([\w-]+)="([^"]*)"', tag))


def jpeg_bytes(w, h, color):
    b = io.BytesIO()
    Image.new('RGB', (w, h), color).save(b, 'JPEG', quality=80)
    return b.getvalue()


def projects_of(cli):
    return cli.get('/yonetim/api/projeler').get_json()


def upload_photo(cli, pid, data, ct='application/octet-stream'):
    return cli.post('/yonetim/api/proje/%d/foto' % pid, data, headers={'Content-Type': ct})


def overview_links(html_):
    return re.findall(r'<a class="pjc-t" href="([^"]+)">', html_)


def test_seed_project_photos_are_clean_web_images():
    """Tohum projeler: her fotoğrafın tam boy (≤1600 px) ve küçük (≤720 px) JPEG'i var, boyutlar kayıtla tutarlı, üst veri yok, artık dosya yok."""
    d = os.path.join(ROOT, 'seed', 'projects')
    doc = seed_projects()
    assert [it['id'] for it in doc['items']] == [1, 2, 3, 4, 5] and doc['next_id'] == 6
    names = set()
    for it in doc['items']:
        assert set(it['title']) == set(LANGS6) and all(it['title'][l].strip() for l in LANGS6), it['id']
        assert it['photos']
        for ph in it['photos']:
            assert re.fullmatch(r'p%d-[0-9a-f]{8}' % it['id'], ph['f']), ph
            fp, tp = (os.path.join(d, 'img', ph['f'] + s) for s in ('.jpg', '-t.jpg'))
            full, thumb = Image.open(fp), Image.open(tp)
            assert full.format == thumb.format == 'JPEG' and full.mode == 'RGB' and not full.info.get('exif'), ph
            assert full.size == (ph['w'], ph['h']) and max(full.size) <= 1600 and max(thumb.size) <= 720, ph
            assert abs(thumb.size[0] / thumb.size[1] - ph['w'] / ph['h']) < 0.01, ph
            assert os.path.getsize(fp) < 700 * 1024 and os.path.getsize(tp) < 200 * 1024, ph
            names |= {ph['f'] + '.jpg', ph['f'] + '-t.jpg'}
    assert set(os.listdir(os.path.join(d, 'img'))) == names


def test_project_overview_and_detail_pages_in_every_language(tmp_path):
    """Genel bakış sayfası 6 dilde proje kartlarını, her proje kendi fotoğraf sayfasını verir: doğru başlık, fotoğraf sırası ve boyutları,
    büyütme şablonu, önceki/sonraki bağlantıları, site haritası ve «Temsili görsel» etiketi olmaması."""
    import html as H
    make_app(tmp_path)
    cur = tmp_path / 'site' / 'current'
    projs = seed_projects()['items']
    locs = re.findall(r'<loc>([^<]+)</loc>', read(str(cur / 'sitemap.xml')))
    assert len(locs) == 210
    for l in LANGS6:
        seed = seed_doc(l)
        P, UI = seed['PROJECTS'], seed['UI']
        ov = read(str(cur / page_name(l, 'projeler.html')))
        assert ov.count('<h1>') == 1 and '<h1>%s</h1>' % H.escape(P['h1']) in ov and '{{' not in ov, l
        assert re.search(r'<html lang="%s" dir="%s"' % (l, 'rtl' if l == 'ar' else 'ltr'), ov), l
        assert H.escape(P['intro']) in ov and H.escape(P['note']) in ov, l
        assert overview_links(ov) == [page_name(l, 'proje-%d.html' % n) for n in range(1, 6)], l
        titles = re.findall(r'<a class="pjc-t" href="[^"]+">([^<]*)</a>', ov)
        assert [H.unescape(t) for t in titles] == [it['title'][l] for it in projs], l
        assert ov.count('<article class="pjc ') == 5 and '<template id="lb-tpl">' not in ov and 'data-lb' not in ov, l
        covers = re.findall(r'<div class="pjc-ph"><img src="img/(p\d+-[0-9a-f]{8})-t\.jpg"', ov)
        assert covers == [it['photos'][0]['f'] for it in projs], l                          # kapak = ilk fotoğrafın küçüğü
        assert re.findall(r'class="pjc-cnt">%s: (\d+)<' % H.escape(P['photos']), ov) == [str(len(it['photos'])) for it in projs], l
        for n, it in enumerate(projs, 1):
            f = page_name(l, 'proje-%d.html' % n)
            s = read(str(cur / f))
            title = it['title'][l]
            assert s.count('<h1>') == 1 and '<h1>%s</h1>' % H.escape(title) in s and '{{' not in s, f
            assert re.search(r'<html lang="%s" dir="%s"' % (l, 'rtl' if l == 'ar' else 'ltr'), s), f
            assert H.escape(title) in re.search(r'<title>(.*?)</title>', s).group(1), f
            desc = H.unescape(re.search(r'<meta name="description" content="([^"]*)"', s).group(1))
            assert desc.startswith(title) and len(desc) <= 220 and '{{tel}}' not in desc, f
            assert '<link rel="canonical" href="%s/%s">' % (PUBLIC, f) in s and 'hreflang="x-default" href="%s/proje-%d.html"' % (PUBLIC, n) in s, f
            assert '%s/%s' % (PUBLIC, f) in locs, f
            anchors = re.findall(r'<a href="img/(p\d+-[0-9a-f]{8})\.jpg" data-lb data-w="(\d+)" data-h="(\d+)"><img ([^>]*)></a>', s)
            assert [a[0] for a in anchors] == [ph['f'] for ph in it['photos']], f
            for (name, w, h_, imgtag), k, ph in zip(anchors, range(1, 99), it['photos']):
                a = attrs('<img ' + imgtag + '>')
                assert (int(w), int(h_)) == (ph['w'], ph['h']) and a['src'] == 'img/%s-t.jpg' % name, (f, name)
                assert (int(a['width']), int(a['height'])) == Image.open(cur / 'img' / (name + '-t.jpg')).size, (f, name)
                assert Image.open(cur / 'img' / (name + '.jpg')).size == (ph['w'], ph['h']), (f, name)
                assert H.unescape(a['alt']) == '%s (%d/%d)' % (title, k, len(it['photos'])), (f, name)
            gal = re.search(r'<div class="pj-gal [^"]*" data-gal data-t="[^"]*">(.*?)</div>', s, re.S).group(1)
            assert gal.count('data-lb ') == len(it['photos']) and gal.count('fetchpriority="high"') == 1, f   # galeride yalnızca ilk görsel öncelikli
            assert gal.count('loading="lazy"') == max(0, len(it['photos']) - 3) and gal.index('fetchpriority="high"') < gal.index('</a>'), f              # öncelikli olan ilk bağlantının görseli
            assert re.search(r'class="pj-gal pj-(nf|n1|n2|n4)"', s), f
            assert ('rel="prev"' in s) == (n > 1) and ('rel="next"' in s) == (n < 5), f
            assert 'class="tag"' not in s and 'href="%s"' % page_name(l, 'projeler.html') in s, f
            tpl = re.search(r'<template id="lb-tpl">(.*?)</template>', s, re.S).group(1)
            for key in ('close', 'prev', 'next'):
                assert 'aria-label="%s"' % H.escape(UI[key]) in tpl, (f, key)
            assert tpl.count('<dialog class="lb"') == 1 and 'data-lb-t' in tpl and 'data-lb-c' in tpl, f
    assert '<template id="lb-tpl">' not in read(str(cur / 'index.html'))                      # büyütme şablonu yalnızca proje sayfalarında


def test_panel_image_list_has_no_project_slots(env):
    cli, tmp = env
    items = cli.get('/yonetim/api/gorseller').get_json()['items']
    heroes = [i for i in items if i['hero']]
    assert len(items) == 25 and heroes and items[:len(heroes)] == heroes
    assert not [i for i in items if i['name'].startswith(('proje-', 'p1-'))] and not any('photo' in i for i in items)
    assert not list((tmp / 'data' / 'draft' / 'img').glob('proje-*.jpg'))                    # eski sabit proje alanı dosyaları kalmadı


def test_project_texts_get_clear_panel_labels():
    import labels
    tr = seed_doc('tr')
    assert labels.describe('/PROJECTS/note', tr)[2:4] == ('Sayfalar', 'Sayfa metinleri')
    assert labels.describe('/PROJECTS/hint', tr)[2:] == ('Sayfalar', 'Proje sayfası ve kartlar', 'Proje sayfasında başlığın altındaki ipucu')
    assert labels.describe('/PROJECTS/open', tr)[4] == 'Kartın düğme yazısı (Projeyi incele)'
    assert labels.describe('/UI/close', tr)[2:] == ('Ortak metinler', 'Menü ve üst çubuk', 'Fotoğraf penceresi: kapat düğmesi')
    assert labels.soft_limit('/PROJECTS/meta') == 160
    with pytest.raises(KeyError):
        labels.describe('/PROJECTS/items/0', tr)                                              # proje adları artık metin alanı değil


def test_schema_pointers_exist_in_every_language_seed():
    """seed/schema.json (usage_scan çıktısı) güncel: her düzenlenebilir alan her dilin tohumunda var ve panelde etiketi var."""
    import labels
    from store import get_value
    sc = json.load(open(os.path.join(ROOT, 'seed', 'schema.json'), encoding='utf-8'))
    seeds = {l: seed_doc(l) for l in LANGS6}
    assert len(sc['editable']) == len(set(sc['editable']))
    for p in sc['editable']:
        for l in LANGS6:
            v = get_value(seeds[l], labels.tokens(p))
            assert isinstance(v, str) and (v.strip() or p in sc['optional']), (l, p)
        labels.describe(p, seeds['tr'])
        assert p in sc['shared'] or sc['pages'][p]['n'] >= 1, p                                  # ya ortak metin ya da en az bir sayfada kullanılır
    assert set(sc['pages']) | set(sc['shared']) == set(sc['editable'])
    assert all('/PROJECTS/' + k in sc['editable'] for k in PROJ_KEYS) and '/UI/close' in sc['editable']
    assert not [p for p in sc['editable'] if p.startswith('/PROJECTS/items')]
    assert sc['pages']['/PROJECTS/note']['n'] == 6 and 'projeler.html' in sc['pages']['/PROJECTS/note']['files']
    assert sc['pages']['/PROJECTS/hint']['n'] == 5 and sc['pages']['/PROJECTS/open']['files'] == ['projeler.html']


def test_every_upgrade_matches_the_seed_it_upgrades_to():
    """Varsayılan metin değiştirilirken yükseltme kaydı da eklenmelidir: «yeni» metin tohumdaki güncel metindir, «eski» ondan farklıdır."""
    import labels
    from store import get_value
    up = json.load(open(os.path.join(ROOT, 'seed', 'upgrades.json'), encoding='utf-8'))
    seeds = {l: seed_doc(l) for l in LANGS6}
    assert {'/ABOUT/paras/1', '/UI/footer_note', '/PROJECTS/intro'} <= set(up)
    for p, spec in up.items():
        per = {'tr': spec} if isinstance(spec, list) else spec
        for l, (old, new) in per.items():
            assert old != new and old.strip() and new.strip(), (p, l)
            assert get_value(seeds[l], labels.tokens(p)) == new, (p, l)


def test_validate_build_requires_every_project_page(tmp_path):
    st = make_app(tmp_path).extensions['panel']['store']
    out = tmp_path / 'chk'
    st.build_seed(str(out))
    ids = [1, 2, 3, 4, 5]
    assert st.validate_build(str(out), True, ids) == []
    assert st.validate_build(str(out), True, ids[:4])                                         # fazladan proje sayfası var
    assert st.validate_build(str(out), True, ids + [6])                                       # beklenen proje sayfası yok
    os.unlink(out / 'ru-proje-3.html')
    assert 'Sayfa listesi' in st.validate_build(str(out), True, ids)[0]


# ------------------------------------------------------------------------------------------------ proje yönetimi (panel arayüzü uç noktaları)
def test_project_api_needs_login_and_csrf(tmp_path):
    cli = Cli(make_app(tmp_path))
    cli.setup()
    anon = Cli(cli.app)
    f = seed_projects()['items'][0]['photos'][0]['f']
    for m, path in (('GET', 'projeler'), ('POST', 'projeler'), ('POST', 'projeler/sira'), ('POST', 'proje/1'), ('POST', 'proje/1/sil'),
                    ('POST', 'proje/1/foto'), ('POST', 'proje/1/foto/%s/sil' % f), ('POST', 'proje/1/foto-sira'), ('GET', 'proje-foto/' + f)):
        assert anon.api(m, path, {} if m == 'POST' else None).status_code == 401, path
    assert cli.get('/yonetim/api/proje-foto/' + f).status_code == 200
    good = cli.csrf
    cli.csrf = 'yanlis-anahtar'
    for path in ('projeler', 'projeler/sira', 'proje/1', 'proje/1/sil', 'proje/1/foto', 'proje/1/foto/%s/sil' % f, 'proje/1/foto-sira'):
        assert cli.post('/yonetim/api/' + path, {}).status_code == 403, path
    cli.csrf = good
    assert cli.get('/yonetim/api/proje/1/sil').status_code == 405                              # silme GET ile yapılamaz
    assert len(projects_of(cli)['items']) == 5


def test_panel_project_flow(tmp_path, monkeypatch):
    """Panelden proje ekle, başlık yaz, fotoğraf yükle/sırala/sil, projeleri sırala, yayınla; site ve dosyalar buna uyar."""
    import store as storemod
    cli = Cli(make_app(tmp_path))
    cli.setup()
    st = cli.store
    draft, cur = tmp_path / 'data' / 'draft', tmp_path / 'site' / 'current'
    v = projects_of(cli)
    assert [p['id'] for p in v['items']] == [1, 2, 3, 4, 5] and v['total_photos'] == 15
    assert v['limits'] == {'projects': 30, 'photos': 24, 'total': 200} and [l['code'] for l in v['langs']] == LANGS6
    assert v['items'][0]['title']['tr'] == 'Kapı, Pencere ve Cephe Sistemleri' and len(v['items'][0]['photos']) == 4
    # ---- ad doğrulama
    for t in ({}, {'tr': ''}, {'tr': 'a'}, {'tr': 'x' * 81}, {'tr': '<b>Proje</b>'}, {'tr': 'Proje {{tel}}'}, {'tr': 'Tamam', 'en': 'x' * 81},
              {'tr': 5}, {'tr': 'Tamam', 'de': ['liste']}, 'düz metin', None):
        r = cli.post('/yonetim/api/projeler', {'title': t})
        assert r.status_code in (400, 422), t
    assert len(projects_of(cli)['items']) == 5
    r = cli.post('/yonetim/api/projeler', {'title': {'tr': '  Yeni   Cephe  İşi ', 'en': 'New facade job'}})
    assert r.status_code == 200 and r.get_json()['id'] == 6
    p6 = projects_of(cli)['items'][-1]
    assert p6['title']['tr'] == 'Yeni Cephe İşi' and p6['title']['en'] == 'New facade job' and p6['title']['de'] == '' and p6['photos'] == []
    # ---- fotoğraf yükleme
    r = upload_photo(cli, 6, jpeg_bytes(1500, 1000, (200, 30, 30)))
    assert r.status_code == 200 and r.get_json()['warning'] is None and r.get_json()['count'] == 1
    ph1 = r.get_json()['photo']
    assert re.fullmatch(r'p6-[0-9a-f]{8}', ph1['f']) and (ph1['w'], ph1['h']) == (1500, 1000)
    full, thumb = Image.open(draft / 'img' / (ph1['f'] + '.jpg')), Image.open(draft / 'img' / (ph1['f'] + '-t.jpg'))
    assert full.size == (1500, 1000) and thumb.size == (720, 480) and 'exif' not in full.info and full.format == 'JPEG'
    ph2 = upload_photo(cli, 6, png_bytes(3000, 2000), 'image/png').get_json()['photo']                 # PNG → JPEG, uzun kenar 1600
    assert (ph2['w'], ph2['h']) == (1600, 1067) and Image.open(draft / 'img' / (ph2['f'] + '-t.jpg')).size == (720, 480)
    r = upload_photo(cli, 6, png_bytes(800, 600))
    assert r.status_code == 200 and r.get_json()['warning']                                           # düşük çözünürlük uyarısı
    ph3 = r.get_json()['photo']
    r = upload_photo(cli, 6, png_bytes(900, 1500, exif=True), 'image/jpeg')                           # EXIF dönüklüğü düzeltilir
    ph4 = r.get_json()['photo']
    assert (ph4['w'], ph4['h']) == (1500, 900) and 'exif' not in Image.open(draft / 'img' / (ph4['f'] + '.jpg')).info
    # ---- reddedilenler
    assert upload_photo(cli, 6, b'<?php echo 1; ?>').status_code == 400
    assert upload_photo(cli, 6, b'').status_code == 400
    assert upload_photo(cli, 6, png_bytes(200, 200)).status_code == 400                               # çok küçük
    assert upload_photo(cli, 6, b'x', 'text/html').status_code == 400
    assert upload_photo(cli, 99, png_bytes(800, 800)).status_code == 404
    assert upload_photo(cli, 6, b'x' * (13 * 1024 * 1024)).status_code == 413
    assert [x['f'] for x in projects_of(cli)['items'][-1]['photos']] == [ph1['f'], ph2['f'], ph3['f'], ph4['f']]
    # ---- fotoğraf dosyası
    f = cli.get('/yonetim/api/proje-foto/%s' % ph1['f'])
    assert f.status_code == 200 and f.mimetype == 'image/jpeg' and Image.open(io.BytesIO(f.data)).size == (1500, 1000)
    assert Image.open(io.BytesIO(cli.get('/yonetim/api/proje-foto/%s?t=1' % ph1['f']).data)).size == (720, 480)
    for bad in ('p6-zzzzzzzz', 'p6-00000000', 'proje-1-1', ph1['f'] + '.jpg', '..', 'p1-22cad329x'):
        assert cli.get('/yonetim/api/proje-foto/' + bad).status_code == 404, bad
    # ---- fotoğraf sırası (ilk = kapak)
    order = [ph3['f'], ph1['f'], ph4['f'], ph2['f']]
    assert cli.post('/yonetim/api/proje/6/foto-sira', {'order': order}).status_code == 200
    assert [x['f'] for x in projects_of(cli)['items'][-1]['photos']] == order
    for bad in ([ph1['f']], order + [order[0]], order[:3] + ['p6-00000000'], 'x', None, [1, 2, 3, 4]):
        assert cli.post('/yonetim/api/proje/6/foto-sira', {'order': bad}).status_code == 409, bad
    assert cli.post('/yonetim/api/proje/99/foto-sira', {'order': order}).status_code == 404
    # ---- proje sırası ve başlık
    assert cli.post('/yonetim/api/projeler/sira', {'order': [6, 1, 2, 3, 4, 5]}).status_code == 200
    assert [p['id'] for p in projects_of(cli)['items']] == [6, 1, 2, 3, 4, 5]
    for bad in ([1, 2, 3], [6, 1, 2, 3, 4, 4], ['6', 1, 2, 3, 4, 5], [6, 1, 2, 3, 4, 5, 7], True, None):
        assert cli.post('/yonetim/api/projeler/sira', {'order': bad}).status_code == 409, bad
    assert cli.post('/yonetim/api/proje/6', {'title': {'tr': 'Cephe Giydirme İşi', 'en': 'Facade job', 'ar': ''}}).status_code == 200
    assert cli.post('/yonetim/api/proje/6', {'title': {'tr': ''}}).status_code == 422
    assert cli.post('/yonetim/api/proje/99', {'title': {'tr': 'Yok'}}).status_code == 404
    assert projects_of(cli)['items'][0]['title']['tr'] == 'Cephe Giydirme İşi'
    assert cli.get('/yonetim/api/ozet').get_json()['dirty'] is True
    # ---- yayın
    r = cli.post('/yonetim/api/yayinla', {'note': 'yeni proje'})
    assert r.status_code == 200 and r.get_json()['pages'] == 222, r.get_json()                       # 216 + 6 dil
    assert cli.get('/yonetim/api/ozet').get_json()['dirty'] is False
    assert overview_links(read(str(cur / 'projeler.html'))) == ['proje-6.html'] + ['proje-%d.html' % i for i in range(1, 6)]
    s6 = read(str(cur / 'proje-6.html'))
    assert '<h1>Cephe Giydirme İşi</h1>' in s6 and re.findall(r'<a href="img/(p6-[0-9a-f]{8})\.jpg" data-lb', s6) == order
    assert '<h1>Facade job</h1>' in read(str(cur / 'en-proje-6.html'))
    assert '<h1>Cephe Giydirme İşi</h1>' in read(str(cur / 'de-proje-6.html'))                         # çevirisi boş dil: Türkçe ad
    assert '<h1>Cephe Giydirme İşi</h1>' in read(str(cur / 'ar-proje-6.html'))
    assert len(re.findall(r'<loc>', read(str(cur / 'sitemap.xml')))) == 216
    assert 'img/%s-t.jpg' % order[0] in read(str(cur / 'projeler.html'))                               # kapak = ilk fotoğraf
    for name in order:
        assert (cur / 'img' / (name + '.jpg')).is_file() and (cur / 'img' / (name + '-t.jpg')).is_file()
    rid1 = st.current_id()
    # ---- fotoğraf ve proje silme
    r = cli.post('/yonetim/api/proje/6/foto/%s/sil' % ph2['f'], {})
    assert r.status_code == 200 and r.get_json()['count'] == 3
    assert not (draft / 'img' / (ph2['f'] + '.jpg')).exists() and not (draft / 'img' / (ph2['f'] + '-t.jpg')).exists()
    assert (cur / 'img' / (ph2['f'] + '.jpg')).is_file()                                               # yayındaki sürüm kendi kopyasını taşır
    assert cli.post('/yonetim/api/proje/6/foto/%s/sil' % ph2['f'], {}).status_code == 404
    assert cli.get('/yonetim/api/proje-foto/%s' % ph2['f']).status_code == 404
    assert cli.post('/yonetim/api/proje/1/foto/%s/sil' % ph1['f'], {}).status_code == 404            # başka projenin fotoğrafı
    assert cli.post('/yonetim/api/proje/6/sil', {}).status_code == 200
    assert not list((draft / 'img').glob('p6-*')) and cli.post('/yonetim/api/proje/6/sil', {}).status_code == 404
    assert [p['id'] for p in projects_of(cli)['items']] == [1, 2, 3, 4, 5]
    # ---- fotoğrafsız proje sitede görünmez; kimlikler yeniden kullanılmaz
    r = cli.post('/yonetim/api/projeler', {'title': {'tr': 'Boş Proje'}})
    assert r.get_json()['id'] == 7
    r = cli.post('/yonetim/api/yayinla', {'note': 'fotoğrafsız proje'})
    assert r.status_code == 200 and r.get_json()['pages'] == 216
    assert not (cur / 'proje-6.html').exists() and not (cur / 'proje-7.html').exists() and 'Boş Proje' not in read(str(cur / 'projeler.html'))
    assert (tmp_path / 'site' / 'releases' / rid1 / 'proje-6.html').is_file()                         # eski yayın duruyor
    # ---- sınırlar
    monkeypatch.setattr(storemod, 'MAX_PROJECT_PHOTOS', 1)
    assert upload_photo(cli, 7, png_bytes(800, 800)).status_code == 200
    assert upload_photo(cli, 7, png_bytes(800, 800)).status_code == 409
    monkeypatch.setattr(storemod, 'MAX_PROJECTS', 6)
    assert cli.post('/yonetim/api/projeler', {'title': {'tr': 'Bir fazla'}}).status_code == 409
    monkeypatch.setattr(storemod, 'MAX_PROJECT_PHOTOS', 24)
    monkeypatch.setattr(storemod, 'MAX_TOTAL_PHOTOS', 16)
    assert upload_photo(cli, 7, png_bytes(800, 800)).status_code == 409
    acts = {x['a'] for x in cli.get('/yonetim/api/gunluk').get_json()['items']}
    assert {'proje-ekle', 'proje-başlık', 'proje-sil', 'proje-sıra', 'proje-foto', 'proje-foto-sil', 'proje-foto-sıra'} <= acts


def test_projects_follow_rollback_and_backup(tmp_path):
    cli = Cli(make_app(tmp_path))
    cli.setup()
    st = cli.store
    draft = tmp_path / 'data' / 'draft'
    rid_a = st.current_id()                                                                          # tohum yayını: 5 proje
    p1_files = [ph['f'] for ph in projects_of(cli)['items'][0]['photos']]
    assert cli.post('/yonetim/api/proje/1/sil', {}).status_code == 200
    assert not [f for f in p1_files if (draft / 'img' / (f + '.jpg')).exists()]
    pid = cli.post('/yonetim/api/projeler', {'title': {'tr': 'Sonradan eklenen'}}).get_json()['id']
    ph = upload_photo(cli, pid, jpeg_bytes(1200, 900, (5, 5, 90))).get_json()['photo']
    rid_b = cli.post('/yonetim/api/yayinla', {'note': 'B'}).get_json()['id']
    assert st.summary()['current']['pages'] == 216
    # yedek: proje listesi ve fotoğrafları da içerir
    z = zipfile.ZipFile(io.BytesIO(cli.get('/yonetim/api/yedek').data))
    names = z.namelist()
    assert 'projeler.json' in names and 'projeler/%s.jpg' % ph['f'] in names
    assert [it['id'] for it in json.loads(z.read('projeler.json'))['items']] == [2, 3, 4, 5, pid]
    # A sürümüne dönüş: silinen proje fotoğraflarıyla geri gelir, sonradan eklenen kalkar
    assert cli.post('/yonetim/api/geri-al', {'id': rid_a}).status_code == 200
    v = projects_of(cli)
    assert [p['id'] for p in v['items']] == [1, 2, 3, 4, 5] and v['total_photos'] == 15
    for p in v['items']:
        for x in p['photos']:
            assert (draft / 'img' / (x['f'] + '.jpg')).is_file() and (draft / 'img' / (x['f'] + '-t.jpg')).is_file()
    assert not (draft / 'img' / (ph['f'] + '.jpg')).exists()                                          # sonradan eklenen fotoğraf artığı süpürüldü
    assert st.summary()['dirty'] is False
    # B'ye dönüş
    assert cli.post('/yonetim/api/geri-al', {'id': rid_b}).status_code == 200
    assert [p['id'] for p in projects_of(cli)['items']] == [2, 3, 4, 5, pid] and (draft / 'img' / (ph['f'] + '.jpg')).is_file()


def test_orphan_project_files_are_swept_but_used_files_stay(tmp_path):
    st = make_app(tmp_path).extensions['panel']['store']
    img = tmp_path / 'data' / 'draft' / 'img'
    stray = [img / 'p9-deadbeef.jpg', img / 'p9-deadbeef-t.jpg']
    for p in stray:
        p.write_bytes(jpeg_bytes(500, 500, (1, 2, 3)))
    other = img / 'notaproject.jpg'
    other.write_bytes(b'x')
    st.migrate()
    assert not any(p.exists() for p in stray) and other.exists()
    used = [ph['f'] for it in st.projects_doc()['items'] for ph in it['photos']]
    assert len(used) == 15 and all((img / (f + '.jpg')).is_file() and (img / (f + '-t.jpg')).is_file() for f in used)


def pre_projects_state(tmp_path):
    """Proje özelliğinden önceki sürümle kurulmuş taslağı taklit eder: sabit proje-N-K fotoğrafları, sahibin değiştirdiği bir başlık ve bir
    fotoğraf, eski içerik alanları. O hâlin yayınını yapar ve (yayın kimliği, sahibin fotoğrafı) döndürür."""
    cli = Cli(make_app(tmp_path))
    st = cli.store
    draft = tmp_path / 'data' / 'draft'
    (draft / 'projects.json').unlink()
    for f in (draft / 'img').glob('p*-*.jpg'):
        f.unlink()
    for n in range(1, 6):
        for k in range(1, 5):
            (draft / 'img' / ('proje-%d-%d.jpg' % (n, k))).write_bytes(jpeg_bytes(900, 1200, (20 * n, 40 * k, 90)))
    custom = jpeg_bytes(1000, 1300, (0, 90, 0))
    (draft / 'img' / 'proje-2-1.jpg').write_bytes(custom)                                             # sahibin panelden yüklediği
    sp = draft / 'settings.json'
    s = json.load(open(sp, encoding='utf-8'))
    s['images']['versions']['proje-2-1'] = 'abcd1234'
    s['images']['real'] = sorted(set(s['images'].get('real') or []) | {'proje-3-1', 'kis-bahcesi'})
    open(sp, 'w', encoding='utf-8').write(json.dumps(s, ensure_ascii=False, indent=1) + '\n')
    up = json.load(open(os.path.join(ROOT, 'seed', 'upgrades.json'), encoding='utf-8'))['/PROJECTS/intro']
    for l in LANGS6:
        p = draft / 'content' / (l + '.json')
        d = json.load(open(p, encoding='utf-8'))
        for k in ('open', 'photos', 'all', 'prev', 'next', 'hint', 'detail_meta'):
            d['PROJECTS'].pop(k)
        d['PROJECTS']['intro'] = up[l][0]
        d['PROJECTS']['items'] = [x['title'][l] for x in seed_projects()['items']]
        if l == 'tr':
            d['PROJECTS']['items'][0] = 'Özel Başlık'                                                   # sahibin yazdığı
        open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=1) + '\n')
    mp = draft / 'meta.json'
    m = json.load(open(mp, encoding='utf-8'))
    for thl in m['th'].values():
        for k in [k for k in thl if re.match(r'^/PROJECTS/(open|photos|all|prev|next|hint|detail_meta)$', k)]:
            del thl[k]
    m['upgraded'] = [k for k in m['upgraded'] if k != '/PROJECTS/intro']
    open(mp, 'w', encoding='utf-8').write(json.dumps(m, ensure_ascii=False, indent=1) + '\n')
    st._cache.clear()
    old_id = st.publish('test', 'proje özelliği öncesi')['id']
    return old_id, custom


def test_existing_draft_moves_to_managed_projects_keeping_owner_edits(tmp_path):
    """Proje özelliğinden önceki taslak yeni sürümle: 5 proje taslağa alınır (sahibin yazdığı başlık ve yüklediği fotoğraf korunur), eski
    sabit alanlar temizlenir, bekleyen iş yoksa site kendiliğinden güncellenir; tekrar açılışta değişiklik olmaz; eski sürüme dönüş de çalışır."""
    old_id, custom = pre_projects_state(tmp_path)
    draft, cur = tmp_path / 'data' / 'draft', tmp_path / 'site' / 'current'
    st = make_app(tmp_path).extensions['panel']['store']                                              # yeni sürüm kodu ile açılış
    assert len(st.releases()) == 3                                                                    # tohum + öncesi + otomatik güncelleme
    top = st.releases()[0]
    assert top['kind'] == 'guncelleme' and top['by'] == 'sistem' and top['current'] and top['pages'] == 216
    doc = st.projects_doc()
    seed = seed_projects()['items']
    assert [it['id'] for it in doc['items']] == [1, 2, 3, 4, 5] and doc['next_id'] == 6
    assert doc['items'][0]['title']['tr'] == 'Özel Başlık' and doc['items'][0]['title']['en'] == seed[0]['title']['en']
    assert doc['items'][1]['title'] == seed[1]['title']
    assert [len(it['photos']) for it in doc['items']] == [4, 4, 3, 2, 3]                              # proje 2: 3 tohum + sahibin fotoğrafı sonda
    mine = doc['items'][1]['photos'][-1]
    assert re.fullmatch(r'p2-[0-9a-f]{8}', mine['f']) and (mine['w'], mine['h']) == (1000, 1300)
    assert Image.open(draft / 'img' / (mine['f'] + '.jpg')).size == (1000, 1300) and (draft / 'img' / (mine['f'] + '-t.jpg')).is_file()
    assert [ph['f'] for ph in doc['items'][1]['photos'][:3]] == [ph['f'] for ph in seed[1]['photos']]
    assert not list((draft / 'img').glob('proje-*.jpg'))                                              # eski sabit alanlar temizlendi
    im = st.settings()['images']
    assert not [k for k in list(im['versions']) + list(im['real']) if k.startswith('proje-')] and 'kis-bahcesi' in im['real']
    ov = read(str(cur / 'projeler.html'))
    assert overview_links(ov) == ['proje-%d.html' % i for i in range(1, 6)] and 'Özel Başlık' in ov
    assert read(str(cur / 'proje-2.html')).count('data-lb ') == 4 and read(str(cur / 'en-proje-1.html')).count('<h1>%s</h1>' % seed[0]['title']['en']) == 1
    for l in LANGS6:
        assert st.text(l, '/PROJECTS/intro') == seed_doc(l)['PROJECTS']['intro'] and st.text(l, '/PROJECTS/hint') == seed_doc(l)['PROJECTS']['hint']
    assert st.summary()['dirty'] is False and st.summary()['stale'] == {l: 0 for l in LANGS6[1:]}
    # ikinci açılış: yeni yayın ya da değişiklik yok
    st2 = make_app(tmp_path).extensions['panel']['store']
    assert st2.current_id() == top['id'] and len(st2.releases()) == 3 and st2.migrate() == 0
    # proje özelliği öncesi sürüme dönüş: projeler tohumdan (sahibin başlığı ve fotoğrafıyla) yeniden kurulur
    st2.rollback(old_id, 'test')
    doc = st2.projects_doc()
    assert doc['items'][0]['title']['tr'] == 'Özel Başlık' and [len(it['photos']) for it in doc['items']] == [4, 4, 3, 2, 3]
    assert not list((draft / 'img').glob('proje-*.jpg'))
    assert all((draft / 'img' / (ph['f'] + '.jpg')).is_file() for it in doc['items'] for ph in it['photos'])


def test_pre_projects_release_has_no_project_pages_and_still_validates(tmp_path):
    """Proje dosyası olmayan (özellikten önceki) taslakla yapılan yayın: proje sayfası yok, genel bakış boş, doğrulama geçer."""
    old_id, _ = pre_projects_state(tmp_path)
    rel = tmp_path / 'site' / 'releases' / old_id
    assert len([f for f in os.listdir(rel) if f.endswith('.html')]) == 186
    assert not [f for f in os.listdir(rel) if re.search(r'proje-\d+\.html$', f)]
    assert 'class="pjc' not in read(str(rel / 'projeler.html')) and '<h1>Projeler</h1>' in read(str(rel / 'projeler.html'))


def test_about_and_footer_upgrades_apply_per_language_only_to_untouched_texts(tmp_path):
    """Dile özel yükseltme: her dil kendi eski varsayılanıyla karşılaştırılır; sahibin değiştirdiği dile dokunulmaz, o dil «çeviri
    güncel değil» olarak işaretlenir; Türkçe yükselen dillerin çevirisi güncel sayılır; ikinci kez uygulanmaz."""
    import labels
    import store as storemod
    st = storemod.Store(str(tmp_path / 'd'), str(tmp_path / 's'), ROOT, 'https://example.test')
    st.ensure_seeded()
    mine = {'/ABOUT/paras/1': {'de': 'Unser eigener Absatz.', 'ro': 'Paragraful nostru.'}, '/UI/footer_note': {'ru': 'Наша заметка.'}}
    m = json.load(open(st.mfile, encoding='utf-8'))
    for p in mine:
        toks = labels.tokens(p)
        for l in LANGS6:
            f = os.path.join(st.cdir, l + '.json')
            d = json.load(open(f, encoding='utf-8'))
            storemod.set_value(d, toks, mine[p].get(l, st.upgrades[p][l][0]))                          # taslak: eski varsayılan ya da sahibin metni
            json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False)
            if l != 'tr':
                m['th'][l][p] = storemod.h12(st.upgrades[p]['tr'][0])                                  # çeviri, eski Türkçe metne göre güncel
    json.dump(m, open(st.mfile, 'w', encoding='utf-8'), ensure_ascii=False)
    st._cache.clear()
    assert st.migrate() == (6 - 2) + (6 - 1)
    for p in mine:
        for l in LANGS6:
            want = mine[p].get(l, st.upgrades[p][l][1])
            assert st.text(l, p) == want, (p, l)
        for l in LANGS6[1:]:
            assert (p in st.stale_set(l)) == (l in mine[p]), (p, l)                                    # yalnızca sahibin dokunduğu dil eskimiş görünür
    assert st.migrate() == 0
