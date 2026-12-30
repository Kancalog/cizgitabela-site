"""Reklam formu testi: müşteri doldurur, talep girişli uygulamaya düşer."""
import json, os, re, subprocess, tempfile, time, urllib.request, urllib.error
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); U = 'http://127.0.0.1:3459'; log = open('/tmp/form.log', 'w+')
p = subprocess.Popen(['node', '--disable-warning=ExperimentalWarning', '-r', './tests/sahte_push.js', 'server.js'], cwd=ROOT, stdout=log, stderr=log, env={**os.environ, 'DATA_DIR': tempfile.mkdtemp(), 'PORT': '3459', 'SETUP_CODE': 'K1', 'INSECURE_COOKIE': '1'}); time.sleep(1.5)
def yolla(b, ip='9.9.9.9', h=None):
    r = urllib.request.Request(U + '/teklif/gonder', method='POST', data=json.dumps(b).encode(), headers=h or {'x-cizgi': '1', 'x-forwarded-for': ip})
    try: x = urllib.request.urlopen(r); return x.status, json.load(x)
    except urllib.error.HTTPError as e: return e.code, json.load(e)
try:
    with sync_playwright() as w:
        b = w.chromium.launch(); er = []
        def sayfa(g=390):
            s = b.new_context(viewport={'width': g, 'height': 844}).new_page(); s.fb = []; s.route('**://connect.facebook.net/**', lambda r: (s.fb.append(r.request.url), r.fulfill(body='', content_type='text/javascript'))); s.on('pageerror', lambda e: er.append(str(e))); s.on('console', lambda m: 'Content Security' in m.text and er.append(m.text)); return s
        a = sayfa(1100); a.goto(U + '/#kurulum-K1'); a.fill('#g-ad', 'M'); a.fill('#g-kul', 'mus'); a.fill('#g-par', '12345678'); a.fill('#g-par2', '12345678'); a.click('#d-giris .ana'); a.wait_for_selector('#hesap:visible')
        r = a.evaluate("""async()=>{const f=(m,b)=>fetch('/api/push',{method:m,headers:{'x-cizgi':'1'},body:b&&JSON.stringify(b)}).then(async r=>[r.status,await r.json()]);return[await f('GET'),await f('POST',{endpoint:'https://fcm.googleapis.com/fcm/send/abc'}),await f('POST',{endpoint:'http://127.0.0.1/x'}),await f('POST',{endpoint:'https://kotu.example/x'})]}""")
        assert len(r[0][1]['anahtar']) == 87 and r[1][1] == {'gitti': 1} and r[2][0] == 400 and r[3][0] == 400, r
        f = sayfa(); f.goto(U + '/teklif?utm_source=facebook&utm_campaign=Cam+balkon'); f.wait_for_timeout(700); f.screenshot(path='/tmp/f1.png'); assert f.fb == [] and f.evaluate('typeof fbq') == 'undefined'; f.click('[data-izin=evet]'); f.wait_for_timeout(200); assert len(f.fb) == 1 and f.locator('#izin').is_hidden()
        assert f.evaluate("[...document.images].every(i=>i.complete&&i.naturalWidth)") and f.locator('#urun button').count() == 8
        f.click('#hepsi'); assert f.locator('#urun button').count() == 19; f.click('[data-u=cam-balkon]'); f.click('#ileri'); assert 'En ve yüksekliği' in f.inner_text('#h2')
        f.fill('#en0', '5'); f.fill('#boy0', '2,5'); f.click('#oekle'); f.fill('#en1', '150'); f.screenshot(path='/tmp/f2.png', full_page=True)
        c = lambda v: f.click(f'#soru [data-v="{v}"]'); f.click('#ileri'); f.wait_for_selector('#a5:visible'); assert f.locator('#soru [data-v="4 raylı"]').count() == 0
        for v in ['Sürgülü (sürme)', '4 raylı', 'L', 'Isıcam', '4+12+4', 'Kilit', 'Sineklik', 'Düz cam', 'Renkli cam', '7016 Antrasit Gri']: c(v)
        assert f.locator('.rl [data-v]').count() == 6; f.click('#renkler'); assert f.locator('.rl [data-v]').count() == 16; c('9005 Simsiyah'); c('7016 Antrasit Gri'); f.screenshot(path='/tmp/f7.png')
        f.screenshot(path='/tmp/f6.png', full_page=True); assert f.evaluate('document.documentElement.scrollWidth') == 390
        c('Temperli'); assert f.locator('#soru [data-v="4+12+4"]').count() == 0; c('Isıcam'); c('4+12+4'); f.go_back(); f.wait_for_selector('#a2:visible'); assert f.input_value('#en0') == '5'; f.reload(); f.wait_for_selector('#a2:visible'); assert f.input_value('#en1') == '150'; f.click('#ileri'); assert f.locator('#soru [aria-pressed=true]').count() == 10; f.click('#ileri5')
        f.click('#yolla'); assert 'Adınızı' in f.inner_text('#h3'); f.fill('#ad', 'Ayşe <img src=x onerror=alert(1)>'); f.fill('#tel', '0532'); f.click('#yolla'); assert 'eksiksiz' in f.inner_text('#h3')
        f.fill('#tel', '0532 111 22 33'); f.fill('#yer', 'Çorlu'); f.fill('#notu', '3. kat'); f.screenshot(path='/tmp/f3.png', full_page=True); f.click('#yolla'); f.wait_for_selector('#a4:visible'); f.screenshot(path='/tmp/f4.png'); O = f.evaluate('JSON.stringify(fbq.queue.map(a=>[...a]))'); assert O.count('Lead') == 1 and 'PageView' in O and '0532' not in O and 'Ay' not in O, O
        assert 'Talep no 1: Cam Balkon, 500 × 250 cm, 150 × 250 cm' in f.inner_text('#ozet'), f.inner_text('#ozet'); assert f.evaluate('document.documentElement.scrollWidth') == 390
        g = sayfa(); g.goto(U + '/teklif?urun=kis-bahcesi'); g.wait_for_selector('#a2:visible'); g.click('[data-izin=hayir]'); assert 'Derinlik' in g.inner_text('#olcu'); assert g.locator('#yuk0').count() == 1; g.click('#bilmem'); g.click('#ileri'); g.click('#ileri5'); g.fill('#ad', 'Can'); g.fill('#tel', '05320000000'); g.click('#yolla'); g.wait_for_selector('#a4:visible')
        g.goto(U + '/teklif'); g.click('#emin'); g.click('#bilmem'); g.click('#ileri'); g.fill('#ad', 'Deniz'); g.fill('#tel', '05320000001'); g.click('#yolla'); g.wait_for_selector('#a4:visible')
        assert g.fb == [] and g.evaluate('typeof fbq') == 'undefined'
        a.reload(); a.wait_for_selector('.m'); t = a.inner_text('#liste'); a.screenshot(path='/tmp/f5.png')
        for x in ('Formdan geldi: Facebook, Cam balkon', 'Ayşe <img', 'Sürgülü (sürme), 4 raylı, Balkon şekli: L, Isıcam, 4+12+4 cam, Kilit, Sineklik, RAL 7016 Antrasit Gri', 'Sorulacak: Eşik, Toplanma', 'Sorulacak: Cam, Cam rengi, Profil rengi', '15 m²' if False else '16,25 m²', '1A Düz cam', '1B Renkli cam', 'Ölçü eksik', 'Ürün belli değil'): assert x in t, (x, t)
        a.click('#ortak'); assert a.locator('#o-sec input:checked').count() == 1 and '05321112233' not in a.inner_text('#o-mesaj'); a.click('#d-ortak [data-kapat]')
        e = sayfa(); e.goto(U + '/teklif'); e.click('[data-izin=hayir]'); U_ = json.loads(re.search(r'const U=(\[\[.*?\]\]);', open(os.path.join(ROOT, 'teklif', 'index.html')).read())[1]); assert sorted(x[1] for x in U_) == sorted(e.evaluate('Object.keys(BR)'))
        for slug, brans, *_ in U_:
            e.evaluate('sessionStorage.clear()'); e.goto(U + '/teklif?urun=' + slug); e.click('#bilmem'); e.click('#ileri'); e.wait_for_selector('#a5:visible')
            assert e.evaluate("bas({brans:'"+brans+"',sec:{}}).map(g=>g[0]).every(g=>document.querySelector(`#soru [data-g='${g}']`))"), slug
            for k in range(e.locator('#soru button').count()):
                if k < e.locator('#soru button').count(): e.locator('#soru button').nth(k).click()
            assert e.evaluate('document.documentElement.scrollWidth') == 390, slug
        assert not er, er
    s = yolla({'id': 'sectestsectest1', 'brans': 'Cam Balkon', 'ad': 'Sec Test', 'tel': '05321112233', 'olculer': [{'en': 300, 'boy': 200}], 'sec': {'Açılım': 'Sürgüsüz (katlanır)', 'Ray': '4 raylı', 'Cam': '<b>', 'Ek': ['Kilit', 'Kilit', 'x', 5], '__proto__': 'x'}, 'camRenk': ['Füme', 'zz'], 'renk': 'zz'}, ip='7.7.7.7'); assert s[0] == 200
    T = {'id': 'abcdefabcdef1', 'brans': '__proto__', 'ad': 'Zed Zed', 'tel': '05321112233', 'olculer': [{'en': 1e9, 'boy': 'x'}], 'sec': {'constructor': 'x'}, 'camRenk': 'x'}
    assert yolla(T, h={'x-forwarded-for': '1.1.1.1'})[0] == 403
    s = yolla(T); assert s[0] == 200 and yolla(T) == s                      # tekrar gönderim ikinci kayıt açmaz
    assert yolla({**T, 'id': 'abcdefabcdef2', 'site': 'http://spam'}) == (200, {'sira': 0})
    k = [yolla({**T, 'id': f'abcdefabcde{i}zz'})[0] for i in range(8)]; assert k == [200] * 5 + [429] * 3, k
    time.sleep(.5); log.seek(0); L = log.read(); assert L.count('PUSH fcm.googleapis.com true https://fcm.googleapis.com true') == 11, L
    print('FORM TAMAM')
finally: p.terminate()
