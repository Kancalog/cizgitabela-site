# -*- coding: utf-8 -*-
"""Panel sunucu testleri (Flask test istemcisi; gerçek üretici ile gerçek derleme yapılır)."""
import io, os, re, sys, json, time, zipfile, shutil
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
    assert s['live'] and s['dirty'] is False and s['current']['pages'] == 186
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
    assert sum(i['count'] for m in j['menu'] for i in m['items']) == 972
    s = cli.get('/yonetim/api/bolum/urun-kis-bahcesi').get_json()
    flds = [f for g in s['groups'] for f in g['fields']]
    assert len(flds) == 35 and flds[0]['ptr'] == PTR_TITLE and flds[0]['v'].startswith('Kış Bahçesi')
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
    assert j['pages'] == 186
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
    assert n_pages == 186 and n_new >= 180                                   # 404 sayfaları da altbilgide telefon taşır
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
    assert len(lst['items']) == 25 and all(not i['custom'] for i in lst['items'])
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
    assert sorted(f for f in os.listdir(tmp / 'site' / 'current') if f.endswith('.html')) == cli.store.expected['pages']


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
    st.validate_build = lambda out, public=True: ['sahte sorun']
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
