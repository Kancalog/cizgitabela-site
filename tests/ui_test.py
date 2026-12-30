# -*- coding: utf-8 -*-
"""Gerçek tarayıcıyla (sistem Chrome) panel uçtan uca testi — yerel sunucuya karşı.
Kullanım: python3 tests/ui_test.py  (sunucu 127.0.0.1:8765'te, günlüğü /tmp/uitest/server.log)"""
import io, os, re, sys, json, time
from playwright.sync_api import sync_playwright, expect
from PIL import Image, ImageDraw

BASE = 'http://127.0.0.1:8765'
LOG = '/tmp/uitest/server.log'
SITE = '/tmp/uitest/site'
SHOT = '/tmp/uitest/shots'
PW = 'Deneme-Parolasi-2026!'
os.makedirs(SHOT, exist_ok=True)

tok = re.search(r'token=([A-Za-z0-9_-]+)', open(LOG, encoding='utf-8').read()).group(1)
# 3000x1200 geniş görsel; turuncu blok en sağda → 1200x900 alana sığdırırken odak noktası belirleyici olur
im = Image.new('RGB', (3000, 1200), (200, 200, 200))
d = ImageDraw.Draw(im)
d.rectangle((2400, 300, 2900, 900), fill=(220, 60, 20))
im.save('/tmp/uitest/up2.jpg', quality=92)
Image.new('RGB', (5200, 2000), (30, 90, 160)).save('/tmp/uitest/big.png')    # istemci tarafı küçültme yolu

problems = []
def check(cond, msg):
    print(('  OK   ' if cond else '  FAIL ') + msg)
    if not cond:
        problems.append(msg)

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 1366, 'height': 900}, locale='tr-TR', timezone_id='Europe/Istanbul')
    page = ctx.new_page()
    msgs = []
    page.on('console', lambda m: msgs.append((m.type, m.text)) if m.type in ('error', 'warning') else None)
    page.on('pageerror', lambda e: msgs.append(('pageerror', str(e))))
    page.on('dialog', lambda dlg: dlg.dismiss())

    # ---- 1) giriş sayfası kurulum gerektiriyor
    page.goto(BASE + '/yonetim/')
    page.wait_for_url(re.compile(r'/yonetim/giris$'))
    expect(page.locator('#setupMsg')).to_be_visible()
    check(True, 'oturumsuz /yonetim/ → giriş sayfasına yönlendi, "kurulum gerekli" uyarısı görünüyor')

    # ---- 2) kurulum (token adres çubuğundan silinmeli)
    page.goto(BASE + '/yonetim/kurulum?token=' + tok)
    for _ in range(60):
        if '?' not in page.url:
            break
        page.wait_for_timeout(100)
    check('token' not in page.url, 'kurulum anahtarı adres çubuğundan temizlendi')
    page.fill('#u', 'mustafa'); page.fill('#p', 'kisa'); page.fill('#p2', 'kisa'); page.click('#go')
    expect(page.locator('#err')).to_contain_text('en az 10')
    page.fill('#p', PW); page.fill('#p2', PW + 'x'); page.click('#go')
    expect(page.locator('#err')).to_contain_text('aynı değil')
    page.fill('#p2', PW); page.click('#go')
    page.wait_for_url(re.compile(r'/yonetim/$'), timeout=15000)
    page.wait_for_selector('#nav a')
    check(True, 'kurulum tamam, panele girildi')
    check('Her şey yayında' in page.locator('#stateChip').inner_text(), 'durum etiketi: "Her şey yayında"')
    page.wait_for_selector('#view .card')
    page.wait_for_timeout(300)
    page.screenshot(path=SHOT + '/01-ozet.png')

    # ---- 3) menü yapısı
    groups = [t.strip() for t in page.locator('#nav summary').all_text_contents()]
    check(groups == ['Sayfalar', 'Ürünler', 'Rehber yazıları', 'Ortak metinler'], 'menü grupları: %s' % groups)
    check(page.locator('#nav details a').count() == 36, 'menüde 36 bölüm bağlantısı')
    check(page.locator('#nav a', has_text='Projeler ve fotoğrafları').count() == 1, 'menüde «Projeler ve fotoğrafları» bağlantısı var')

    # ---- 4) metin düzenleme (Türkçe) + otomatik kayıt
    page.goto(BASE + '/yonetim/#/metin/urun-kis-bahcesi/tr')
    page.wait_for_selector('.fld textarea')
    check(page.locator('.fld').count() == 36, 'kış bahçesi bölümünde 36 alan (35 + «Sekme / Google başlığı»)')
    ta = page.locator('.fld[data-ptr="/PRODUCTS/kis-bahcesi/lead"] textarea')
    old = ta.input_value()
    ta.click(); ta.fill('Terasınızı yıl boyu kullanın: tarayıcı testi metni & “tırnak”.')
    page.locator('.fld[data-ptr="/PRODUCTS/kis-bahcesi/lead"] .st').wait_for()
    page.locator('body').click(position={'x': 5, 'y': 400})                     # blur → kaydet
    expect(page.locator('.fld[data-ptr="/PRODUCTS/kis-bahcesi/lead"] .st')).to_have_text('Kaydedildi ✓', timeout=8000)
    badge = page.locator('.fld[data-ptr="/PRODUCTS/kis-bahcesi/lead"] .meta a.badge')
    expect(badge).to_be_visible()
    check('EN DE RU RO AR' in badge.inner_text(), 'çeviri bekleyen rozeti: %s' % badge.inner_text())
    saved = json.load(open('/tmp/uitest/data/draft/content/tr.json', encoding='utf-8'))['PRODUCTS']['kis-bahcesi']['lead']
    check(saved.startswith('Terasınızı yıl boyu kullanın: tarayıcı testi'), 'Türkçe metin taslak dosyasına yazıldı')
    expect(page.locator('#stateChip')).to_contain_text('Yayınlanmamış', timeout=8000)
    check(True, 'durum etiketi "Yayınlanmamış değişiklik var" oldu')
    # boş Türkçe metin reddedilir
    t2 = page.locator('.fld[data-ptr="/PRODUCTS/kis-bahcesi/nav"] textarea')
    t2.fill(''); page.locator('body').click(position={'x': 5, 'y': 400})
    expect(page.locator('.fld[data-ptr="/PRODUCTS/kis-bahcesi/nav"] .err')).to_contain_text('boş bırakılamaz')
    check(True, 'boş Türkçe metin satır içi hata verdi (sunucuya gitmeden)')
    t2.fill('Kış Bahçesi'); page.locator('body').click(position={'x': 5, 'y': 400})
    page.screenshot(path=SHOT + '/02-metin-tr.png')

    # ---- 5) çeviri sekmesi: güncel değil rozeti + güncel say
    page.locator('.tabs a', has_text='English').click()
    page.wait_for_selector('.fld .ref')
    f = page.locator('.fld[data-ptr="/PRODUCTS/kis-bahcesi/lead"]')
    check('stale' in f.get_attribute('class'), 'EN sekmesinde değişen metin "güncel değil" işaretli')
    check('Terasınızı yıl boyu kullanın' in f.locator('.ref').inner_text(), 'Türkçe asıl metin referans olarak görünüyor')
    f.locator('textarea').fill('Use your terrace all year round: browser test text.')
    page.locator('body').click(position={'x': 5, 'y': 400})
    expect(f.locator('.st')).to_have_text('Kaydedildi ✓', timeout=8000)
    check('stale' not in f.get_attribute('class'), 'çeviri yazılınca "güncel değil" kalktı')
    # Almanca: metne dokunmadan güncel say
    page.locator('.tabs a', has_text='Deutsch').click()
    page.wait_for_selector('.fld .ref')
    fd = page.locator('.fld[data-ptr="/PRODUCTS/kis-bahcesi/lead"]')
    fd.get_by_role('button', name='Çeviri doğru, güncel say').click()
    expect(fd.get_by_role('button', name='Çeviri doğru, güncel say')).to_be_hidden(timeout=5000)
    check('stale' not in fd.get_attribute('class'), 'DE çevirisi "güncel say" ile güncel oldu')
    page.locator('#onlyStale').check()
    check(page.locator('.fld:visible').count() == 0, '"yalnızca güncel olmayanlar" süzgeci çalışıyor (hepsi güncel → 0)')
    # Arapça: yön
    page.locator('.tabs a', has_text='العربية').click()
    page.wait_for_selector('.fld textarea')
    check(page.locator('.fld textarea').first.get_attribute('dir') == 'rtl', 'Arapça alanlar sağdan sola')
    page.screenshot(path=SHOT + '/03-metin-ar.png')

    # ---- 6) arama
    page.fill('#q', 'kis bahcesi')
    page.wait_for_selector('#results a:not([hidden])')
    check(page.locator('#results a').count() > 3, 'arama sonuçları geldi (aksan duyarsız)')
    page.locator('#results a').first.click()
    page.wait_for_selector('.fld.hl', timeout=8000)
    check(True, 'arama sonucuna tıklayınca alan öne çıkarıldı')

    # ---- 7) görseller
    page.goto(BASE + '/yonetim/#/gorseller')
    page.wait_for_selector('.ic')
    check(page.locator('.ic').count() == 25, '25 görsel kartı (ürün ve ana sayfa; proje fotoğrafları artık «Projeler» bölümünde)')
    for i in range(page.locator('.ic').count()):                                  # tembel yükleme: sırayla görünür yap
        page.locator('.ic').nth(i).scroll_into_view_if_needed()
    ok_imgs = False
    for _ in range(100):
        if page.evaluate("() => [...document.querySelectorAll('.ic img')].every(i => i.complete && i.naturalWidth > 0)"):
            ok_imgs = True
            break
        page.wait_for_timeout(150)
    check(ok_imgs, 'tüm küçük resimler yüklendi (CSP img-src dahil)')
    page.evaluate("() => window.scrollTo(0, 0)")
    card = page.locator('.ic', has_text='Kış Bahçesi Sistemleri').filter(has_not_text='kaydırıcı').first
    card.locator('input[type=file]').set_input_files('/tmp/uitest/up2.jpg')
    page.wait_for_selector('.modal .crop canvas')
    page.screenshot(path=SHOT + '/04-kirpma.png')
    box = page.locator('.modal .src img').bounding_box()
    page.mouse.click(box['x'] + box['width'] * 0.85, box['y'] + box['height'] * 0.5)        # odak sağa
    page.wait_for_timeout(200)
    px = page.evaluate("(() => { const c = document.querySelector('.modal canvas'); const d = c.getContext('2d').getImageData(Math.round(c.width * 940 / 1200), Math.round(c.height * 0.5), 1, 1).data; return [d[0], d[1], d[2]]; })()")
    check(px[0] > 180 and px[1] < 120, 'kırpma önizlemesi odak bölgesini (turuncu blok) gösteriyor: %s' % px)
    page.get_by_role('button', name='Bu görseli kullan').click()
    expect(page.locator('.toast').first).to_contain_text('Görsel yüklendi', timeout=15000)
    page.wait_for_selector('.ic .badge.ok')
    check(page.locator('.ic .badge.ok').count() == 1, 'kartta "Sizin yüklediğiniz" rozeti')
    stt = json.load(open('/tmp/uitest/data/draft/settings.json', encoding='utf-8'))
    check('kis-bahcesi' in stt['images']['versions'], 'ayarlarda görsel sürümü kaydedildi')
    out = Image.open('/tmp/uitest/data/draft/img/kis-bahcesi.jpg')
    check(out.size == (1200, 900), 'taslak görsel alan boyutunda: %s' % (out.size,))
    r, g, b = out.getpixel((940, 450))
    check(r > 180 and g < 120, 'sunucu kırpması da odağı uyguladı (940,450): %s' % ((r, g, b),))
    r2, g2, b2 = out.getpixel((300, 450))
    check(abs(r2 - 200) < 12 and abs(g2 - 200) < 12, 'odak dışı bölge gri kaldı (300,450): %s' % ((r2, g2, b2),))
    # çok büyük görsel (5200 px): istemci küçültüp yükler
    card2 = page.locator('.ic', has_text='Cam Tavan Sistemleri').first
    card2.locator('input[type=file]').set_input_files('/tmp/uitest/big.png')
    page.wait_for_selector('.modal .crop canvas', timeout=20000)
    page.get_by_role('button', name='Bu görseli kullan').click()
    expect(page.locator('.toast').last).to_contain_text('Görsel yüklendi', timeout=20000)
    check(True, '5200 px görsel istemci tarafında küçültülüp yüklendi')
    # büyük/uygunsuz dosya: metin dosyası
    open('/tmp/uitest/not-image.jpg', 'w').write('merhaba')
    card.locator('input[type=file]').set_input_files('/tmp/uitest/not-image.jpg')
    expect(page.locator('.toast.bad').first).to_contain_text('görsel olarak açılamadı', timeout=8000)
    check(True, 'görsel olmayan dosya anlaşılır hata verdi')
    page.screenshot(path=SHOT + '/05-gorseller.png')

    # ---- 8) ayarlar
    page.goto(BASE + '/yonetim/#/ayarlar')
    page.wait_for_selector('#s_phone')
    page.fill('#s_phone', '123'); page.get_by_role('button', name='Kaydet').click()
    expect(page.locator('.fe:visible').first).to_contain_text('Telefon', timeout=5000)
    page.fill('#s_phone', '0532 111 22 33'); page.fill('#s_maps', 'https://evil.example/x')
    page.get_by_role('button', name='Kaydet').click()
    expect(page.locator('#s_maps ~ .fe, #s_maps + .help + .fe')).to_contain_text('Google Haritalar', timeout=5000)
    page.fill('#s_maps', 'https://maps.app.goo.gl/abc123')
    page.get_by_role('button', name='Kaydet').click()
    expect(page.locator('.toast.ok').last).to_contain_text('Kaydedildi', timeout=5000)
    check(json.load(open('/tmp/uitest/data/draft/settings.json'))['phone_tel'] == '+905321112233', 'telefon ayarı doğrulanıp kaydedildi')
    page.screenshot(path=SHOT + '/06-ayarlar.png')

    # ---- 9) önizleme (yeni sekme)
    with ctx.expect_page() as popup_info:
        page.click('#previewBtn')
    pv = popup_info.value
    pv.wait_for_url(re.compile(r'/yonetim/onizleme/[0-9a-f]{10}/'), timeout=20000)
    pv.wait_for_load_state('load')
    body = pv.content()
    check('ÖNİZLEME — bu sayfa henüz yayında değil' in body, 'önizleme sayfasında kırmızı uyarı bandı var')
    pv.goto(pv.url.rsplit('/', 1)[0] + '/urun-kis-bahcesi.html')
    check('tarayıcı testi metni' in pv.content(), 'önizlemede taslak metin görünüyor')
    check('0532 111 22 33' in pv.content(), 'önizlemede yeni telefon görünüyor')
    pv.screenshot(path=SHOT + '/07-onizleme.png')
    check('tarayıcı testi metni' not in open(SITE + '/current/urun-kis-bahcesi.html', encoding='utf-8').read(), 'yayındaki site henüz değişmedi')
    pv.close()

    # ---- 10) yayın
    page.click('#publishBtn')
    page.wait_for_selector('.modal textarea')
    page.fill('.modal textarea', 'tarayıcı testi yayını')
    page.get_by_role('button', name='Şimdi yayınla').click()
    expect(page.locator('.toast.ok').last).to_contain_text('Yayınlandı', timeout=30000)
    expect(page.locator('#stateChip')).to_contain_text('Her şey yayında', timeout=8000)
    live = open(SITE + '/current/urun-kis-bahcesi.html', encoding='utf-8').read()
    check('tarayıcı testi metni' in live and '0532 111 22 33' not in 'x', 'yayın sonrası canlı dosyada yeni metin var')
    check('Use your terrace all year round' in open(SITE + '/current/en-urun-kis-bahcesi.html', encoding='utf-8').read(), 'İngilizce çeviri de yayında')
    check('+90 532 111 22 33' in open(SITE + '/current/en-iletisim.html', encoding='utf-8').read(), 'yeni telefon uluslararası biçimde yayında')
    check('0541 264 35 50' not in live, 'eski telefon sayfada kalmadı')

    # ---- 11) yayın geçmişi ve geri alma
    page.goto(BASE + '/yonetim/#/yayin')
    page.wait_for_selector('table.t tbody tr')
    rows = page.locator('table.t tbody tr')
    check(rows.count() == 2, 'yayın geçmişinde 2 sürüm')
    check('Yayında' in rows.first.inner_text() and 'tarayıcı testi yayını' in rows.first.inner_text(), 'en üstte güncel sürüm ve notu')
    page.screenshot(path=SHOT + '/08-gecmis.png')
    rows.nth(1).get_by_role('button', name='Bu sürüme dön').click()
    page.get_by_role('button', name='Bu sürüme dön').last.click()
    expect(page.locator('.toast.ok').last).to_contain_text('Önceki sürüme dönüldü', timeout=15000)
    check('0541 264 35 50' in open(SITE + '/current/iletisim.html', encoding='utf-8').read(), 'geri alma sonrası eski telefon canlıda')
    check(json.load(open('/tmp/uitest/data/draft/settings.json'))['phone_display'] == '0541 264 35 50', 'taslak da geri alındı')

    # ---- 11b) projeler: panelden proje ekle, fotoğraf yükle, kapak yap, sil, yayınla; sitede gör
    pj1, pj2, pj3 = '/tmp/uitest/pj1.jpg', '/tmp/uitest/pj2.jpg', '/tmp/uitest/pj3.jpg'
    Image.new('RGB', (1800, 1200), (150, 60, 40)).save(pj1, quality=90)
    Image.new('RGB', (1000, 1500), (40, 110, 150)).save(pj2, quality=90)
    Image.new('RGB', (800, 600), (60, 140, 70)).save(pj3, quality=90)                 # düşük çözünürlük → uyarı
    page.goto(BASE + '/yonetim/#/projeler')
    page.wait_for_selector('.pj-row')
    check(page.locator('.pj-row').count() == 5, 'Projeler listesinde 5 proje')
    for i in range(page.locator('.pj-row').count()):
        page.locator('.pj-row').nth(i).scroll_into_view_if_needed()
    ok_cov = False
    for _ in range(100):
        if page.evaluate("() => [...document.querySelectorAll('.pj-row .pjc img')].every(i => i.complete && i.naturalWidth > 0)"):
            ok_cov = True
            break
        page.wait_for_timeout(150)
    check(ok_cov, 'proje kapak resimleri yüklendi (CSP img-src dahil)')
    check('5 / 30 proje · 15 / 200 fotoğraf' in page.locator('.pj-top .muted').inner_text(), 'sayaç: 5 / 30 proje · 15 / 200 fotoğraf')
    check(page.locator('.pj-row .badge.ok', has_text='Sitede görünür').count() == 5, 'fotoğrafı olan 5 proje «Sitede görünür» rozetli')
    page.screenshot(path=SHOT + '/11-projeler.png')
    page.get_by_role('button', name='＋ Yeni proje').click()
    page.wait_for_selector('#np_t')
    page.get_by_role('button', name='Oluştur').click()
    expect(page.locator('.modal .merr')).to_be_visible(timeout=5000)
    check('Türkçe' in page.locator('.modal .merr').inner_text(), 'boş proje adı modal içinde anlaşılır hata verdi: %s' % page.locator('.modal .merr').inner_text())
    page.fill('#np_t', 'Tarayıcı Testi Projesi')
    page.get_by_role('button', name='Oluştur').click()
    for _ in range(80):                                                                 # panelin CSP'si eval'e izin vermez: wait_for_function yerine yoklama
        if page.evaluate("() => location.hash") == '#/projeler/6':
            break
        page.wait_for_timeout(100)
    check(page.evaluate("() => location.hash") == '#/projeler/6', 'proje oluşturulunca düzenleme sayfasına geçildi (#/projeler/6)')
    page.wait_for_selector('#pt_tr')
    check(page.locator('#view h1').first.inner_text() == 'Tarayıcı Testi Projesi', 'yeni proje sayfası açıldı, başlık doğru')
    check([page.locator('#pt_' + c).count() for c in ('tr', 'en', 'de', 'ru', 'ro', 'ar')] == [1] * 6, 'proje adı alanları 6 dilde')
    check(page.locator('#pt_ar').get_attribute('dir') == 'rtl', 'Arapça ad alanı sağdan sola')
    check(page.locator('.pj-langs').get_attribute('open') is None and not page.locator('#pt_en').is_visible(), 'diğer dillerdeki adlar başta kapalı (yalnızca Türkçe ad görünür)')
    check('0 / 5 dolu' in page.locator('.pj-langs summary').inner_text(), 'özet satırı kaç dilde ad yazıldığını gösteriyor')
    page.locator('.pj-langs summary').click()
    page.fill('#pt_en', 'Browser Test Project')
    page.get_by_role('button', name='Adı kaydet').click()
    expect(page.locator('.toast.ok').last).to_contain_text('Kaydedildi', timeout=5000)
    pr = json.load(open('/tmp/uitest/data/draft/projects.json', encoding='utf-8'))
    p6 = [x for x in pr['items'] if x['id'] == 6][0]
    check(p6['title']['en'] == 'Browser Test Project' and p6['title']['tr'] == 'Tarayıcı Testi Projesi', 'proje adları taslak dosyasına yazıldı')
    page.fill('#pt_tr', ''); page.get_by_role('button', name='Adı kaydet').click()
    expect(page.locator('#pt_tr ~ .fe')).to_contain_text('Türkçe başlık', timeout=5000)
    check(True, 'boş Türkçe ad alanın altında hata gösterdi')
    page.fill('#pt_tr', 'Tarayıcı Testi Projesi'); page.get_by_role('button', name='Adı kaydet').click()
    expect(page.locator('.toast.ok').last).to_contain_text('Kaydedildi', timeout=5000)
    page.locator('#view input[type=file]').set_input_files([pj1, pj2, pj3])
    for _ in range(300):
        if page.locator('.pj-ph').count() == 3:
            break
        page.wait_for_timeout(150)
    check(page.locator('.pj-ph').count() == 3, '3 fotoğraf yüklendi ve kartlarda göründü')
    expect(page.locator('.toast.ok').last).to_contain_text('3 fotoğraf yüklendi', timeout=10000)
    check(page.locator('.toast.bad', has_text='pj3.jpg').count() == 1, 'düşük çözünürlüklü fotoğraf için uyarı gösterildi')
    for i in range(3):
        page.locator('.pj-ph').nth(i).scroll_into_view_if_needed()
    ok_ph = False
    for _ in range(100):
        if page.evaluate("() => [...document.querySelectorAll('.pj-ph img')].every(i => i.complete && i.naturalWidth > 0)"):
            ok_ph = True
            break
        page.wait_for_timeout(150)
    check(ok_ph, 'yüklenen fotoğrafların küçük resimleri görünüyor')
    t0 = page.locator('.pj-ph').nth(0).inner_text()
    check('Kapak' in t0 and '1600×1067' in t0, 'ilk fotoğraf «Kapak» ve 1600×1067 px (1800 px fotoğraf küçültüldü): %r' % t0.replace('\n', ' '))
    check('1000×1500' in page.locator('.pj-ph').nth(1).inner_text(), 'dikey fotoğraf boyutu korundu')
    src3 = page.locator('.pj-ph img').nth(2).get_attribute('src')
    page.locator('.pj-ph').nth(2).get_by_role('button', name='Kapak yap').click()
    expect(page.locator('.pj-ph img').nth(0)).to_have_attribute('src', src3, timeout=8000)
    check('Kapak' in page.locator('.pj-ph').nth(0).inner_text(), '«Kapak yap»: üçüncü fotoğraf başa geçti')
    f3 = src3.split('/')[-1].split('?')[0]
    pr = json.load(open('/tmp/uitest/data/draft/projects.json', encoding='utf-8'))
    p6 = [x for x in pr['items'] if x['id'] == 6][0]
    check(p6['photos'][0]['f'] == f3 and len(p6['photos']) == 3, 'yeni sıra taslak dosyasına yazıldı')
    page.locator('.pj-ph').nth(1).get_by_role('button', name='Sil').click()
    page.locator('.modal').get_by_role('button', name='Sil').click()
    expect(page.locator('.toast.ok').last).to_contain_text('Fotoğraf silindi', timeout=8000)
    check(page.locator('.pj-ph').count() == 2, 'fotoğraf silindi, 2 fotoğraf kaldı')
    check(len([f for f in os.listdir('/tmp/uitest/data/draft/img') if f.startswith('p6-') and not f.endswith('-t.jpg')]) == 2, 'silinen fotoğrafın dosyaları taslaktan kalktı')
    page.screenshot(path=SHOT + '/12-proje-duzenle.png')
    expect(page.locator('#stateChip')).to_contain_text('Yayınlanmamış', timeout=8000)
    check(True, 'proje değişiklikleri «Yayınlanmamış değişiklik var» olarak görünüyor')
    page.click('#publishBtn')
    page.wait_for_selector('.modal textarea')
    page.fill('.modal textarea', 'proje testi')
    page.get_by_role('button', name='Şimdi yayınla').click()
    expect(page.locator('.toast.ok').last).to_contain_text('Yayınlandı', timeout=30000)
    cur = SITE + '/current/'
    s6 = open(cur + 'proje-6.html', encoding='utf-8').read()
    check('<h1>Tarayıcı Testi Projesi</h1>' in s6 and s6.count('data-lb ') == 2, 'yeni proje kendi sayfasıyla yayında (2 fotoğraf)')
    check('<h1>Browser Test Project</h1>' in open(cur + 'en-proje-6.html', encoding='utf-8').read(), 'İngilizce proje sayfası, girilen İngilizce adla yayında')
    check('<h1>Tarayıcı Testi Projesi</h1>' in open(cur + 'de-proje-6.html', encoding='utf-8').read(), 'adı girilmeyen dilde Türkçe ad kullanıldı')
    ovh = open(cur + 'projeler.html', encoding='utf-8').read()
    check(ovh.count('class="pjc-t"') == 6 and ovh.index('proje-6.html') > ovh.index('proje-5.html'), 'genel bakışta 6 proje kartı, yenisi sonda')
    check(all(os.path.isfile(cur + 'img/' + x['f'] + e) for x in p6['photos'] if x['f'] != '' for e in ('.jpg', '-t.jpg') if os.path.isfile('/tmp/uitest/data/draft/img/' + x['f'] + '.jpg')), 'yayında fotoğraf dosyaları var')

    # yayındaki sitede büyütme penceresi (gerçek tarayıcı, dosyadan)
    lp = ctx.new_page()
    lerr = []
    lp.on('pageerror', lambda e: lerr.append(str(e)))
    lp.goto('file://' + cur + 'proje-6.html')
    lp.wait_for_selector('a[data-lb]')
    check(lp.locator('.pj-gal a[data-lb]').count() == 2, 'proje sayfasında 2 fotoğraf bağlantısı')
    lp.locator('.pj-gal a[data-lb]').first.click()
    lp.wait_for_selector('dialog.lb[open]')
    check(lp.locator('dialog.lb [data-lb-c]').inner_text() == '1 / 2' and lp.locator('dialog.lb [data-lb-t]').inner_text() == 'Tarayıcı Testi Projesi', 'büyütme penceresi açıldı: 1 / 2, başlık doğru')
    lp.wait_for_function("() => { const i = document.querySelector('dialog.lb img'); return i.complete && i.naturalWidth > 0; }")
    lb_src1 = lp.locator('dialog.lb img').get_attribute('src')
    lp.keyboard.press('ArrowRight')
    lp.wait_for_function("() => document.querySelector('dialog.lb [data-lb-c]').textContent === '2 / 2'")
    check(lp.locator('dialog.lb img').get_attribute('src') != lb_src1, 'sağ ok: sonraki fotoğraf')
    lp.keyboard.press('ArrowRight')
    check(lp.locator('dialog.lb [data-lb-c]').inner_text() == '1 / 2', 'son fotoğraftan sonra başa döner')
    lp.locator('dialog.lb [data-lb-n]').click()
    check(lp.locator('dialog.lb [data-lb-c]').inner_text() == '2 / 2', '«Sonraki» düğmesi çalışıyor')
    lp.screenshot(path=SHOT + '/13-buyutme.png')
    lp.keyboard.press('Escape')
    lp.wait_for_function("() => !document.querySelector('dialog.lb').open")
    unlocked = False
    for _ in range(30):                                                                 # «close» olayı görev kuyruğuyla gelir; kısa süre beklenir
        if lp.evaluate("() => !document.documentElement.classList.contains('lb-open')"):
            unlocked = True
            break
        lp.wait_for_timeout(100)
    check(unlocked, 'Esc ile kapandı, sayfa kaydırması geri geldi')
    lp.locator('.pj-gal a[data-lb]').first.click()
    lp.wait_for_selector('dialog.lb[open]')
    lp.locator('dialog.lb [data-lb-x]').click()
    lp.wait_for_function("() => !document.querySelector('dialog.lb').open")
    check(True, 'kapat düğmesi çalışıyor')
    lp.goto('file://' + cur + 'ar-proje-6.html')                                         # sağdan sola: sol ok «sonraki»
    lp.wait_for_selector('a[data-lb]')
    lp.locator('.pj-gal a[data-lb]').first.click()
    lp.wait_for_selector('dialog.lb[open]')
    lp.keyboard.press('ArrowLeft')
    lp.wait_for_function("() => document.querySelector('dialog.lb [data-lb-c]').textContent === '2 / 2'")
    check(True, 'Arapça sayfada sol ok sonraki fotoğrafa geçiyor')
    lp.keyboard.press('Escape')
    lp.goto('file://' + cur + 'projeler.html')
    lp.wait_for_selector('.pjc')
    check(lp.locator('.pjc').count() == 6, 'genel bakışta 6 proje kartı görünüyor')
    lp.locator('.pjc').first.click()                                                      # kartın herhangi bir yerine tıklamak yeter
    lp.wait_for_url(re.compile(r'proje-1\.html$'))
    check(lp.locator('.pj-hd h1').inner_text() != '', 'genel bakıştaki karta tıklayınca proje sayfası açılıyor')
    check(not lerr, 'yayındaki sayfalarda JS hatası yok: %s' % lerr[:3])
    lp.close()

    # projeyi sil (taslakta); yayındaki site yayınlanana kadar değişmez
    page.goto(BASE + '/yonetim/#/projeler')
    page.wait_for_selector('.pj-row')
    check(page.locator('.pj-row').count() == 6, 'listede 6 proje')
    page.locator('.pj-row', has_text='Tarayıcı Testi Projesi').get_by_role('button', name='Sil').click()
    page.locator('.modal').get_by_role('button', name='Projeyi sil').click()
    expect(page.locator('.toast.ok').last).to_contain_text('Proje silindi', timeout=8000)
    check(page.locator('.pj-row').count() == 5, 'proje silindi, 5 proje kaldı')
    check(not [f for f in os.listdir('/tmp/uitest/data/draft/img') if f.startswith('p6-')], 'silinen projenin fotoğraf dosyaları taslaktan kalktı')
    check(os.path.isfile(cur + 'proje-6.html'), 'yayındaki site, yeniden yayınlanana kadar aynı kalıyor')

    # ---- 12) hesap
    page.goto(BASE + '/yonetim/#/hesap')
    page.wait_for_selector('#pw0')
    page.fill('#pw0', PW); page.fill('#pw1', 'Yeni-Parola-9876!'); page.fill('#pw2', 'Yeni-Parola-9877!')
    page.get_by_role('button', name='Parolayı değiştir').click()
    expect(page.locator('#pwe')).to_contain_text('aynı değil')
    page.fill('#pw2', 'Yeni-Parola-9876!'); page.get_by_role('button', name='Parolayı değiştir').click()
    expect(page.locator('.toast.ok').last).to_contain_text('Parola değiştirildi', timeout=8000)
    page.get_by_role('button', name='Günlüğü göster').click()
    page.wait_for_selector('.card table.t tbody tr')
    txt = page.locator('.card table.t').last.inner_text()
    check('yayın' in txt and 'parola-değişti' in txt and PW not in txt, 'etkinlik günlüğü işlemleri gösteriyor, parola içermiyor')
    with page.expect_download() as dl:
        page.get_by_role('link', name='Yedeği indir (ZIP)').click()
    check(dl.value.suggested_filename.endswith('.zip'), 'yedek ZIP indirildi: %s' % dl.value.suggested_filename)

    # ---- 13) çıkış, yeniden giriş
    page.click('#logoutBtn')
    page.wait_for_url(re.compile(r'/giris$'), timeout=8000)
    page.fill('#u', 'mustafa'); page.fill('#p', 'yanlis-parola-1'); page.click('#go')
    expect(page.locator('#err')).to_contain_text('hatalı', timeout=8000)
    page.fill('#p', 'Yeni-Parola-9876!'); page.click('#go')
    page.wait_for_url(re.compile(r'/yonetim/$'), timeout=15000)
    check(True, 'çıkış ve yeni parolayla yeniden giriş')

    # ---- 14) mobil
    mctx = br.new_context(viewport={'width': 390, 'height': 800}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='tr-TR')
    m = mctx.new_page()
    m.goto(BASE + '/yonetim/giris'); m.fill('#u', 'mustafa'); m.fill('#p', 'Yeni-Parola-9876!'); m.click('#go')
    m.wait_for_url(re.compile(r'/yonetim/$'), timeout=15000); m.wait_for_selector('#nav a', state='attached')
    check(not m.locator('#side').is_visible() or m.evaluate("document.querySelector('#side').getBoundingClientRect().right <= 0"), 'mobilde menü kapalı başlar')
    m.click('#menuBtn')
    m.wait_for_timeout(350)
    check(m.evaluate("document.querySelector('#side').getBoundingClientRect().left >= 0"), 'menü düğmesiyle çekmece açıldı')
    check(m.locator('#previewBtn2').is_visible() and m.locator('#logoutBtn2').is_visible(), 'mobil çekmecede «Önizle» ve «Çıkış» düğmeleri görünüyor')
    check(m.locator('#stateChip .sm').is_visible() and not m.locator('#stateChip .lg').is_visible(), 'dar ekranda durum etiketi kısa metne geçti')
    m.screenshot(path=SHOT + '/09-mobil-menu.png')
    m.locator('#nav summary', has_text='Ürünler').click()
    m.locator('#nav a', has_text='Kış Bahçesi').first.click()
    m.wait_for_selector('.fld textarea')
    check(not m.evaluate("document.body.classList.contains('nav-open')"), 'bölüme gidince çekmece kapandı')
    m.wait_for_timeout(500)
    ow = m.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    check(ow, 'mobilde yatay taşma yok')
    m.screenshot(path=SHOT + '/10-mobil-metin.png')
    m.goto(BASE + '/yonetim/#/projeler'); m.wait_for_selector('.pj-row')
    m.wait_for_timeout(400)
    check(m.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), 'mobilde Projeler listesinde yatay taşma yok')
    m.screenshot(path=SHOT + '/11-mobil-projeler.png')
    m.goto(BASE + '/yonetim/#/projeler/1'); m.wait_for_selector('.pj-ph')
    m.wait_for_timeout(500)
    check(m.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), 'mobilde proje düzenleme ekranında yatay taşma yok')
    m.screenshot(path=SHOT + '/12-mobil-proje-duzenle.png')
    mp = mctx.new_page()
    mp.goto('file://' + SITE + '/current/proje-1.html')
    mp.wait_for_selector('.pj-gal a[data-lb]')
    mp.wait_for_timeout(500)
    check(mp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), 'mobilde proje sayfasında yatay taşma yok')
    mp.screenshot(path=SHOT + '/14-mobil-proje-sayfasi.png', full_page=True)
    mp.locator('.pj-gal a[data-lb]').first.tap()
    mp.wait_for_selector('dialog.lb[open]')
    mp.wait_for_function("() => { const i = document.querySelector('dialog.lb img'); return i.complete && i.naturalWidth > 0; }")
    bb = mp.locator('dialog.lb img').bounding_box()
    check(bb is not None and bb['x'] >= 0 and bb['x'] + bb['width'] <= 391 and bb['y'] >= 0, 'mobilde büyütülmüş fotoğraf ekrana sığıyor: %s' % bb)
    mp.screenshot(path=SHOT + '/15-mobil-buyutme.png')
    mp.close()
    mctx.close()

    # ---- konsol
    # testin bilerek yolladığı hatalı istekler (geçersiz telefon/harita, yanlış parola) tarayıcı konsoluna 4xx olarak düşer; onlar beklenir.
    expected = re.compile(r'^Failed to load resource: the server responded with a status of (400|401|409|422)\b')
    bad = [x for x in msgs if 'favicon' not in x[1] and not expected.match(x[1])]
    check(not bad, 'tarayıcı konsolunda beklenmeyen hata/uyarı yok (CSP ihlali, JS hatası dahil): %s' % bad[:5])
    check(len(msgs) - len(bad) <= 9, 'beklenen 4xx kaydı sayısı makul: %d' % (len(msgs) - len(bad)))
    br.close()

print('\nSONUÇ:', 'HEPSİ GEÇTİ' if not problems else '%d BAŞARISIZ: %s' % (len(problems), problems))
sys.exit(1 if problems else 0)
