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
    check(page.locator('.ic').count() == 45, '45 görsel kartı (25 ürün/ana sayfa + 20 proje fotoğrafı)')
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
    mctx.close()

    # ---- konsol
    # testin bilerek yolladığı hatalı istekler (geçersiz telefon/harita, yanlış parola) tarayıcı konsoluna 4xx olarak düşer; onlar beklenir.
    expected = re.compile(r'^Failed to load resource: the server responded with a status of (400|401|409|422)\b')
    bad = [x for x in msgs if 'favicon' not in x[1] and not expected.match(x[1])]
    check(not bad, 'tarayıcı konsolunda beklenmeyen hata/uyarı yok (CSP ihlali, JS hatası dahil): %s' % bad[:5])
    check(len(msgs) - len(bad) <= 6, 'beklenen 4xx kaydı sayısı makul: %d' % (len(msgs) - len(bad)))
    br.close()

print('\nSONUÇ:', 'HEPSİ GEÇTİ' if not problems else '%d BAŞARISIZ: %s' % (len(problems), problems))
sys.exit(1 if problems else 0)
