"""Uçtan uca test: geçici veriyle sunucuyu başlatır, tarayıcıda iki kullanıcıyla dener."""
import base64, json, os, subprocess, tempfile, time, urllib.request, urllib.error
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = tempfile.mkdtemp(); U = 'http://127.0.0.1:3457'
ESKI = [{"id": "eskikayit1", "sira": 1, "acildi": 1798563068382, "asama": 1798563411397, "durum": "ortakta", "ad": "Eski Kayıt", "tel": "", "yer": "", "kdv": "haric", "pesin": "50", "termin": "7", "kod": {"k|Düz cam": "A"},
         "kalemler": [{"id": "k", "brans": "Cam Balkon ve Katlanır Kapı", "camRenk": ["Düz cam"], "fiyat": {"Düz cam": 78000}, "notu": "", "renk": "", "sec": {"Sistem": "Çerçevesiz cam balkon"}, "olculer": [{"en": "500", "boy": "200", "yuk": "", "adet": "1"}]}]}]
def bekle(g, js):   # wait_for_function eval kullandığı için güvenlik kuralına takılır
    for _ in range(60):
        if g.evaluate(js): return
        time.sleep(.1)
    raise AssertionError(js)
def baslat():
    p = subprocess.Popen(['node', '--disable-warning=ExperimentalWarning', 'server.js'], cwd=ROOT, env={**os.environ, 'DATA_DIR': D, 'PORT': '3457', 'SETUP_CODE': 'KOD123', 'INSECURE_COOKIE': '1', 'ILK_KAYITLAR': base64.b64encode(json.dumps({'musteri': ESKI, 'ayar': {'oad': 'Eski Ortak', 'otel': '0532', 'pesin': '50', 'termin': '7', 'kdv': ''}}).encode()).decode()})
    time.sleep(1.5); return p
def istek(m, y, b=None, h=None):
    r = urllib.request.Request(U + y, method=m, data=json.dumps(b).encode() if b is not None else None, headers={'x-cizgi': '1', **(h or {})})
    try: return urllib.request.urlopen(r).status
    except urllib.error.HTTPError as e: return e.code
p = baslat()
try:
    assert istek('GET', '/api/state') == 401 and istek('GET', '/api/yedek') == 401 and istek('PUT', '/api/musteri/abcd', {}) == 401
    assert istek('POST', '/api/setup', {'code': 'yanlis', 'username': 'abc', 'password': '12345678'}) == 403
    assert istek('POST', '/api/login', {}, {'x-cizgi': '0'}) == 403
    assert istek('GET', '/server.js') == 401 and istek('GET', '/../server.js') == 401
    with sync_playwright() as pw:
        b = pw.chromium.launch(); er = []
        def sayfa(w=1200):
            g = b.new_context(viewport={'width': w, 'height': 844}, accept_downloads=True).new_page()
            g.on('pageerror', lambda e: er.append(str(e))); g.on('console', lambda m: 'Content Security' in m.text and er.append(m.text)); return g
        a = sayfa(390); a.goto(U + '/#kurulum-KOD123'); a.wait_for_selector('#g-kod'); assert a.input_value('#g-kod') == 'KOD123'
        a.fill('#g-ad', 'Yönetici'); a.fill('#g-kul', 'Mustafa'); a.fill('#g-par', 'deneme123'); a.fill('#g-par2', 'deneme124'); a.click('#d-giris .ana'); assert 'aynı değil' in a.inner_text('#d-giris')
        a.screenshot(path='/tmp/m1.png'); a.fill('#g-par2', 'deneme123'); a.click('#d-giris .ana'); a.wait_for_selector('.m'); assert 'kurulum' not in a.url
        assert 'Eski Kayıt' in a.inner_text('#liste') and 'Cam Balkon\n' in a.inner_text('#liste')
        ch = lambda g, v: g.click(f'#form button[data-v="{v}"]')
        a.click('#yeni'); a.fill('#f-ad', 'Ali <b>Bey</b>'); a.fill('#f-tel', '05330000000'); ch(a, 'Cam Balkon'); a.keyboard.type('400'); a.fill('#o0-boy', '250'); ch(a, 'Sürgülü (sürme)'); a.reload(); a.wait_for_selector('#d-form[open]')
        assert a.input_value('#f-ad') == 'Ali <b>Bey</b>' and a.input_value('#o0-en') == '400'
        a.click('#f-ok'); a.wait_for_selector('#d-kayit[open]'); a.wait_for_selector('#k-pdf:enabled'); a.screenshot(path='/tmp/m4.png')
        with a.expect_download() as d: a.click('#k-pdf')
        assert d.value.suggested_filename == 'Talep 2 Ali b Bey b.pdf', d.value.suggested_filename
        d.value.save_as('/tmp/t1.pdf'); a.click('#k-ortak'); a.wait_for_selector('#d-ortak[open]')
        assert a.locator('#o-sec input:checked').count() == 1 and '2. Ali' in a.inner_text('#o-mesaj') and '1. Eski' not in a.inner_text('#o-mesaj'); a.click('#d-ortak [data-kapat]')
        bekle(a, "document.querySelectorAll('.m').length==2"); assert '2. Ali <b>Bey</b>' in a.inner_text('#liste')
        a.click('#hesap'); i = a.locator('#d-hesap input'); i.nth(1).fill('Ortak'); i.nth(2).fill('ortak'); i.nth(3).fill('ortak1234'); a.click('text=Kullanıcı ekle'); a.wait_for_selector('text=Ortak (ortak)'); a.screenshot(path='/tmp/m2.png'); a.click('#d-hesap .ana')
        o = sayfa(); o.goto(U); o.fill('#g-kul', 'ortak'); o.fill('#g-par', 'yanlis111'); o.click('#d-giris .ana'); o.wait_for_selector('text=hatalı'); o.fill('#g-par', 'ortak1234'); o.click('#d-giris .ana'); o.wait_for_selector('.m')
        assert o.locator('[data-sil]:visible').count() == 0
        # yönetici formu açıkken ortak fiyat yazar: yöneticinin eski hali fiyatı ezemez
        a.locator('.m', has_text='Ali').locator('[data-duz]').click()
        f = o.locator('.m', has_text='Ali').locator('[data-p]'); f.fill('65.000'); f.press('Tab'); bekle(o, "[...document.querySelectorAll('.m')].some(m=>m.textContent.includes('Ali')&&m.querySelector('select').value=='geldi')")
        a.fill('#f-yer', 'Çorlu'); a.click('#f-ok'); a.wait_for_selector('text=başka biri değiştirdi'); a.click('#d-form [data-kapat]'); a.wait_for_timeout(500); assert a.locator('.m', has_text='Ali').locator('[data-p]').input_value() == '65.000'
        a.locator('.m', has_text='Ali').locator('[data-mus]').click(); a.select_option('#m-kdv', 'haric'); a.fill('#m-pesin', '40'); a.fill('#m-termin', '9'); a.press('#m-termin', 'Tab'); a.wait_for_timeout(600)
        assert '65.000 TL' in a.inner_text('#m-mesaj') and a.get_attribute('#m-wa', 'href').startswith('https://wa.me/905330000000'); a.click('#d-must [data-kapat]')
        a.locator('.m', has_text='Ali').locator('[data-pdf]').click(); a.wait_for_selector('#k-pdf:enabled')
        a.evaluate("()=>{navigator.canShare=()=>true;navigator.share=async o=>{window.__p=o.files[0].name+o.files[0].type}}"); a.click('#d-kayit [data-kapat]'); a.locator('.m', has_text='Ali').locator('[data-pdf]').click(); a.wait_for_selector('#k-pay:enabled'); a.click('#k-pay'); assert a.evaluate('window.__p').endswith('.pdfapplication/pdf')
        with a.expect_download() as d: a.click('#k-pdf')
        d.value.save_as('/tmp/t2.pdf'); a.click('#d-kayit [data-kapat]')
        a.click('#ortak'); a.wait_for_timeout(300); assert a.input_value('#o-ad') == 'Eski Ortak'; a.fill('#o-ad', 'Veli'); a.wait_for_timeout(1200)
        if a.locator('#o-sec input').count(): a.locator('#o-sec input').first.check()
        with a.expect_download() as d: a.click('#o-pdf')
        d.value.save_as('/tmp/m.pdf'); assert open('/tmp/m.pdf', 'rb').read(4) == b'%PDF'; a.click('#d-ortak [data-kapat]')
        a.locator('.m', has_text='Eski').locator('[data-sil]').click(); a.locator('.m', has_text='Eski').locator('[data-sil]').click(); bekle(a, "document.querySelectorAll('.m').length==1"); a.click('text=Geri al'); bekle(a, "document.querySelectorAll('.m').length==2")
        a.locator('.m', has_text='Eski').locator('[data-sil]').click(); a.locator('.m', has_text='Eski').locator('[data-sil]').click(); bekle(a, "document.querySelectorAll('.m').length==1")
        ck = '; '.join(f"{c['name']}={c['value']}" for c in o.context.cookies())
        assert istek('DELETE', '/api/musteri/eskikayit1', None, {'cookie': ck}) == 403 and istek('GET', '/api/users', None, {'cookie': ck}) == 403 and istek('GET', '/api/yedek', None, {'cookie': ck}) == 403
        p.terminate(); p.wait(); p = baslat(); a.reload(); a.wait_for_selector('.m'); a.wait_for_timeout(500)
        t = a.inner_text('#liste'); assert 'Ali' in t and 'Eski' not in t, t   # veri kalıcı, silinen kayıt geri gelmez
        s = a.evaluate("fetch('/api/state').then(r=>r.json())"); k = s['musteri'][0]; assert (k['pesin'], k['termin'], k['kdv']) == ('40', '9', 'haric') and s['ayar']['oad'] == 'Veli'
        a.wait_for_timeout(500); a.screenshot(path='/tmp/m3.png'); assert a.evaluate('document.documentElement.scrollWidth') == 390
        a.click('#hesap'); a.click('text=Çıkış yap'); a.wait_for_selector('#g-kul')
        assert not [e for e in er if 'fonts' not in e], er
    for _ in range(12): c = istek('POST', '/api/login', {'username': 'x', 'password': 'y'})
    assert c == 429
    print('TAMAM')
finally: p.terminate()
