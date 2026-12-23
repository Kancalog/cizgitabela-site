# -*- coding: utf-8 -*-
"""Çizgi Yapı — Türkçe site içeriği (özgün metin).

Yalnızca firmanın onayladığı bilgiler kullanılır: ücretsiz keşif, ölçüye özel üretim,
anahtar teslim montaj, teknik destek, 4 adımlı süreç, adres ve telefon.
Hiçbir yıl, sertifika, referans, garanti süresi ya da proje uydurulmaz.
"""
from content_products import PRODUCTS

LANG = 'tr'
DIR = 'ltr'
OG_LOCALE = 'tr_TR'

PHONE_DISPLAY = '0541 264 35 50'
PHONE_TEL = '+905412643550'
WA_NUMBER = '905412643550'
ADDRESS = 'Hürriyet Mah. Fırtına Sokak No:1/A, Süleymanpaşa / Tekirdağ'
MAPS = 'https://www.google.com/maps/search/?api=1&query=H%C3%BCrriyet+Mah.+F%C4%B1rt%C4%B1na+Sokak+No%3A1%2FA+S%C3%BCleymanpa%C5%9Fa+Tekirda%C4%9F'

UI = dict(
    brand_a='ÇİZGİ', brand_b='YAPI',
    site_name='Çizgi Yapı',
    skip='İçeriğe geç',
    nav=dict(home='Ana Sayfa', about='Kurumsal', products='Ürünler', projects='Projeler', docs='Dökümanlar', guide='Rehber', contact='İletişim'),
    quote='Teklif Al',
    free_survey='Ücretsiz Keşif İste',
    call='Ara',
    menu='Menü',
    close='Kapat',
    all='Tümü',
    view_system='Sistemi İncele',
    explore_products='Ürünleri İncele',
    open_page='Aç',
    view_all_products='Tüm ürünleri gör',
    featured_kicker='Öne çıkan sistemler',
    prev='Önceki', next='Sonraki',
    slide='Slayt',
    sample_tag='Temsili görsel',
    sample_note='Sitedeki görseller temsilidir; gerçek uygulamalar mekâna ve ölçüye göre farklılık gösterir.',
    home_title='Çizgi Yapı | Teras, Balkon, Pergola, Kapı-Pencere ve Cephe Sistemleri | Tekirdağ',
    home_desc='Tekirdağ Süleymanpaşa’da kış bahçesi, cam balkon, pergola, kapı-pencere, giydirme cephe ve ofis bölme sistemleri. Ücretsiz keşif: 0541 264 35 50',
    products_kicker='Ürünler',
    products_h='Cam ve alüminyum sistemleri',
    products_sub='Teras ve balkondan cepheye, ofis bölmeden pergolaya: ihtiyacınıza göre sistemi birlikte seçiyoruz.',
    areas_kicker='Kullanım alanları',
    areas_h='Nerelerde çözüm sunuyoruz?',
    process_kicker='Süreç',
    process_h='Süreç nasıl işler?',
    faq_kicker='Sık sorulanlar',
    faq_h='Merak edilenler',
    faq_side_h='Aklınıza takılan başka bir şey mi var?',
    faq_side_p='Bizi arayın ya da WhatsApp’tan yazın; mekânınızı ve ihtiyacınızı birlikte konuşalım.',
    quote_kicker='Teklif',
    quote_h='Ücretsiz keşif ve teklif isteyin',
    quote_sub='Formu doldurun; mesajınız WhatsApp’ta hazır gelsin. Göndermeniz yeterli, size dönüş yapalım.',
    f_name='Ad Soyad', f_phone='Telefon', f_system='İlgilendiğiniz sistem', f_msg='Mesajınız', f_msg_ph='Mekânın türü, yaklaşık ölçü ya da sormak istedikleriniz',
    f_unsure='Emin değilim, yardımcı olun',
    f_send='WhatsApp ile Gönder',
    f_note='Gönder’e bastığınızda WhatsApp açılır; mesajı orada göndermeniz gerekir.',
    f_required='Lütfen ad ve telefon alanlarını doldurun.',
    wa_intro='Merhaba, Çizgi Yapı’dan teklif almak istiyorum.',
    wa_name='Ad Soyad', wa_phone='Telefon', wa_system='Sistem', wa_msg='Mesaj',
    guide_kicker='Rehber',
    guide_h='Doğru karar için kısa rehberler',
    read_more='Yazıyı oku',
    breadcrumb_home='Ana Sayfa',
    what_h='Nedir?',
    features_h='Öne çıkan özellikler',
    uses_h='Kullanım alanları',
    options_h='Seçenekler',
    notes_h='Dikkat edilecek noktalar',
    process_short_h='Nasıl ilerleriz?',
    faq_short_h='Bu sistem hakkında sorulanlar',
    related_h='Benzer sistemler',
    cta_h='Bu sistem için ücretsiz keşif isteyin',
    cta_h_generic='Ücretsiz keşif isteyin',
    cta_p='Mekânı yerinde görür, ölçü alır ve size uygun seçenekleri birlikte belirleriz.',
    cta_wa='WhatsApp’tan Yazın',
    group_label='Sistem grubu',
    sheet_note='Seçenekler kullanım yerine, bakıya ve seriye göre değişir; kesin seçim keşifte yapılır.',
    footer_blurb='Cam ve alüminyum sistemlerinde keşif, fiyatlandırma, üretim ve montaj. Süleymanpaşa / Tekirdağ.',
    footer_products='Ürünler', footer_company='Kurumsal', footer_contact='İletişim',
    footer_copy='© 2026 Çizgi Yapı',
    footer_note='Sitedeki görseller temsilidir.',
    wa_label='WhatsApp',
    address_label='Adres', phone_label='Telefon',
    open_map='Haritada aç',
    not_found_h='Sayfa bulunamadı',
    not_found_p='Aradığınız sayfa taşınmış ya da hiç olmamış olabilir.',
    back_home='Ana sayfaya dön',
    nav_label='Ana menü',
    crumb_label='Sayfa yolu',
    lang_label='Dil seçimi',
    glass_cols=('Cam türü', 'Özellik', 'Tipik kullanım'),
    contact_meta='Çizgi Yapı iletişim',
    f_phone_ph='05__ ___ __ __',
)

# --- Ürün grupları -----------------------------------------------------------
GROUPS = [
    dict(key='teras', title='Teras ve Balkon Cam Sistemleri', short='Teras ve Balkon',
         intro='Balkon, teras ve bahçe girişlerini kapatan ya da açıp kapatılabilir hale getiren cam sistemleri.',
         items=['kis-bahcesi', 'katlanir-cam', 'surme-cam', 'cam-korkuluk', 'ruzgarlik']),
    dict(key='pergola', title='Pergola ve Çatı Sistemleri', short='Pergola ve Çatı',
         intro='Gölge, yağmur ve rüzgâr koruması sağlayan çatı çözümleri.',
         items=['bioklimatik-pergola', 'cam-tavan', 'acilir-kapanir-cam-cati', 'giyotin-cam', 'tenteli-sistemler']),
    dict(key='kapi', title='Kapı, Pencere ve Cephe', short='Kapı, Pencere, Cephe',
         intro='Binanın kabuğunu oluşturan doğrama, panjur ve cephe sistemleri.',
         items=['kapi-pencere', 'otomatik-kapi', 'panjur', 'giydirme-cephe', 'geleneksel-sistemler']),
    dict(key='ofis', title='Ofis Bölme ve Diğer', short='Ofis ve Diğer',
         intro='İç mekân bölmeleri, cam seçimi ve metal örgü paneller.',
         items=['ofis-bolme', 'cam-kombinasyonlari', 'mesh-panel']),
]

HOME = dict(
    h1='Teras, balkon ve cephe için cam ve alüminyum sistemleri',
    sub='Kış bahçesi, pergola, cam balkon, kapı-pencere ve cephe sistemlerinde ölçüye özel üretim ve anahtar teslim montaj. Önce ücretsiz keşif, sonra yazılı teklif.',
)

# Ana sayfa "öne çıkan sistemler" slaytları
HERO_SLIDES = ['kis-bahcesi', 'bioklimatik-pergola', 'katlanir-cam', 'giyotin-cam', 'giydirme-cephe']

# --- Ana sayfa --------------------------------------------------------------
HERO_SUB = {
    'kis-bahcesi': 'Terasınızı yılın her günü kullanabileceğiniz aydınlık bir odaya dönüştürün.',
    'bioklimatik-pergola': 'Güneşi, gölgeyi ve havalandırmayı tek kumandayla ayarlayın.',
    'katlanir-cam': 'Açıkken tüm manzara sizin, kapalıyken rüzgâr ve yağmur dışarıda.',
    'giyotin-cam': 'Restoran ve terasları rüzgârdan korurken manzarayı açık tutan motorlu cam paneller.',
    'giydirme-cephe': 'Geniş cam yüzeylerle ışık dolu, modern bina cepheleri.',
}

VALUES = [
    ('Ücretsiz Keşif', 'Yerinde ölçü alır, ihtiyacınıza uygun sistemi birlikte seçeriz.'),
    ('Ölçüye Özel Üretim', 'Her yapı farklıdır; sistemi mekâna göre hazırlarız.'),
    ('Anahtar Teslim Montaj', 'Ölçüden teslime kadar süreci tek ekip yürütür.'),
    ('Teknik Destek', 'Montaj sonrası da ulaşabileceğiniz bir ekip.'),
]

AREAS = [
    dict(title='Konut ve Villa', text='Teras, balkon ve bahçe girişlerini yıl boyu kullanılabilir hale getirin.',
         links=['kis-bahcesi', 'katlanir-cam', 'kapi-pencere']),
    dict(title='Kafe ve Restoran', text='Dış alanı rüzgârdan ve yağmurdan koruyup kullanım sezonunu uzatın.',
         links=['giyotin-cam', 'bioklimatik-pergola', 'acilir-kapanir-cam-cati', 'ruzgarlik']),
    dict(title='Otel ve Tesisler', text='Teras, havuz başı ve ortak alanlar için dayanıklı cam ve çatı çözümleri.',
         links=['cam-tavan', 'acilir-kapanir-cam-cati', 'cam-korkuluk', 'tenteli-sistemler']),
    dict(title='Ofis ve İşyeri', text='Işığı koruyan bölmeler, otomatik girişler ve modern cepheler.',
         links=['ofis-bolme', 'otomatik-kapi', 'giydirme-cephe']),
    dict(title='Mağaza ve Vitrin', text='Vitrin, giriş ve iç mekân bölümleri için sade ve ekonomik doğrama.',
         links=['geleneksel-sistemler', 'otomatik-kapi', 'cam-kombinasyonlari']),
]

PROCESS = [
    ('Ücretsiz Keşif', 'Mekânı yerinde görür, ölçü alır ve ihtiyacınızı dinleriz.'),
    ('Fiyatlandırma', 'Seçilen sisteme göre kalem kalem, yazılı teklif hazırlarız.'),
    ('Üretim', 'Sistemi ölçülere göre hazırlarız.'),
    ('Montaj', 'Kurulumu yapar, teslim eder ve sonrasında da yanınızda oluruz.'),
]

FAQ = [
    ('Keşif ücretli mi?',
     'Hayır, keşif ücretsizdir. Mekânı yerinde görür, ölçü alır ve seçenekleri anlatırız; sonrasında teklifi yazılı olarak hazırlarız.'),
    ('Fiyat nasıl belirlenir?',
     'Fiyat; sistemin türüne, ölçüsüne, profil serisine, cam tipine ve aksesuarlara göre değişir. Bu yüzden hazır bir fiyat listesi yerine keşif sonrası kalem kalem teklif veriyoruz.'),
    ('Teslim süresi ne kadar?',
     'Sistemler ölçüye özel hazırlandığı için süre; sistemin türüne, ölçüsüne ve işin yoğunluğuna göre değişir. Tahmini takvimi teklif aşamasında yazılı olarak paylaşırız.'),
    ('Balkon ya da teras kapatmak için izin gerekir mi?',
     'Bu, binanın durumuna göre değişir. Apartman ve sitelerde yönetim ya da kat malikleri kararı, bazı uygulamalarda belediye ve imar kuralları devreye girebilir. Keşifte durumu birlikte değerlendirir, atılması gereken adımları anlatırız. Bu bilgi hukuki danışmanlık yerine geçmez.'),
    ('Anahtar teslim hizmet veriyor musunuz?',
     'Evet. Keşif, fiyatlandırma, üretim ve montajı tek ekip olarak yürütüyoruz; böylece her aşamada tek muhatabınız oluyor.'),
    ('Garanti veriyor musunuz?',
     'Garanti koşulları sisteme ve malzemeye göre değişir ve teklifte ya da sözleşmede yazılı olarak belirtilir. Geçerli olan, yazılı olandır.'),
    ('Hangi sistemi seçmem gerektiğine nasıl karar veririm?',
     'Kullanım amacına bakmak yeterli: dört mevsim kullanım için kış bahçesi, rüzgâr ve yağmurdan korunmak için cam balkon ya da giyotin cam, gölge için pergola, yazın açık kışın kapalı kullanılacak geniş bir alan için açılır kapanır cam çatı. Karar veremezseniz fotoğraf ve ölçü üzerinden birlikte karar veririz. Kısa rehberlerimize de göz atabilirsiniz.'),
    ('Hangi bölgelere hizmet veriyorsunuz?',
     'Merkezimiz Süleymanpaşa / Tekirdağ’dadır. Tekirdağ ve çevresindeki işler için bizi arayın; farklı bir bölge için telefonda konuşup nasıl ilerleyeceğimize birlikte karar verelim.'),
    ('Kaçış yolu ve yangın yönetmeliği şartları dikkate alınıyor mu?',
     'Kaçış yolu üzerindeki kapılarda, bölmelerde ve cephe sistemlerinde yangın yönetmeliği şartları ayrıca değerlendirilir. Ticari projelerde bu şartlar, proje aşamasında ilgili mühendislikle netleştirilir.'),
]

# --- Kurumsal ----------------------------------------------------------------
ABOUT = dict(
    title='Kurumsal | Çizgi Yapı',
    desc='Çizgi Yapı; Süleymanpaşa / Tekirdağ merkezli, cam ve alüminyum sistemlerinde keşif, fiyatlandırma, üretim ve montaj hizmeti veren yeni kurulan bir firmadır.',
    h1='Kurumsal',
    lead='Çizgi Yapı; teras, balkon, cephe ve ofis alanları için cam ve alüminyum sistemlerinde keşif, fiyatlandırma, üretim ve montaj hizmeti veren, Süleymanpaşa / Tekirdağ merkezli yeni kurulan bir firmadır.',
    paras=[
        'Bir mekânı doğru kapatmak, yalnızca cam takmak değildir. Bakı, rüzgâr, kar, taşıyıcı yapı, kullanım amacı ve bütçe birlikte düşünülmeli; sonra bunlara uyan sistem seçilmelidir. Bu yüzden her işe yerinde keşifle başlıyoruz.',
        'Yeni kurulan bir firma olarak ilk projelerimizi özenle tamamlayıp bu sitede yayınlayacağız. O zamana kadar yaptığımız tek şey, söylediklerimizi yazılı hale getirmek: ne yapacağımızı, hangi malzemeyi kullanacağımızı ve ne zaman teslim edeceğimizi teklifte açıkça belirtiyoruz.',
    ],
    principles_h='Nasıl çalışırız?',
    principles=[
        ('Önce dinleriz', 'Satmak istediğimiz sistemi değil, mekânın ve kullanım amacınızın gerektirdiği sistemi öneririz.'),
        ('Açık teklif', 'Teklifi kalem kalem, yazılı hazırlarız; neyin dahil olduğu baştan görünür.'),
        ('Tek ekip', 'Keşiften montaja kadar süreci tek ekip yürütür; arayacağınız kişi hep aynıdır.'),
        ('Sonrası da bizde', 'Montaj bittiğinde işimiz bitmez; teknik destek için ulaşabileceğiniz bir ekip olarak kalırız.'),
    ],
    areas_h='Çalışma alanlarımız',
    areas_p='Teras ve balkon cam sistemleri, pergola ve çatı çözümleri, kapı-pencere ve cephe sistemleri ile ofis bölmeleri.',
)

# --- Projeler ----------------------------------------------------------------
PROJECTS = dict(
    title='Projeler | Çizgi Yapı',
    desc='Çizgi Yapı projeleri: tamamlanan işler tamamlandıkça bu sayfada yayınlanacak.',
    h1='Projeler',
    lead='Yeni kurulan bir firma olarak ilk projelerimizi tamamladıkça burada yayınlayacağız.',
    empty_h='Proje fotoğrafları yakında',
    empty_p='Bu sayfa, yalnızca gerçekten tamamladığımız işlerin fotoğraflarıyla dolacak. Sitedeki ürün görselleri temsilidir ve proje olarak sunulmaz.',
    help_h='Bu arada ne yapabilirsiniz?',
    help_items=[
        ('Sistemleri inceleyin', 'Ürün sayfalarında her sistemin ne işe yaradığını, hangi seçeneklerle geldiğini ve nelere dikkat edilmesi gerektiğini bulabilirsiniz.'),
        ('Ücretsiz keşif isteyin', 'Mekânınızı yerinde görür, size uygun sistemi birlikte seçeriz.'),
        ('Rehberleri okuyun', 'Cam balkon mu kış bahçesi mi, ısıcam nedir, pergola seçerken nelere dikkat edilir? Kısa yazılarla yanıtladık.'),
    ],
)

# --- Dökümanlar ---------------------------------------------------------------
DOCS = dict(
    title='Dökümanlar | Çizgi Yapı',
    desc='Renk kartelası, keşif öncesi kontrol listesi ve rehber yazıları.',
    h1='Dökümanlar',
    lead='Karar sürecinizde işinize yarayacak sayfalar.',
    cards=[
        ('renk-kartelasi.html', 'Renk Kartelası', 'Alüminyum profillerde sık tercih edilen RAL renklerinden bir seçki. Ekran renkleri yaklaşıktır.'),
        ('kesif-listesi.html', 'Keşif Öncesi Kontrol Listesi', 'Keşfe hazırlanırken toplamanız gereken bilgiler. Yazdırılabilir.'),
        ('rehber.html', 'Rehber Yazıları', 'Cam balkon, ısıcam ve pergola seçimi üzerine kısa yazılar.'),
    ],
    soon_h='Katalog ve belgeler',
    soon_p='Tedarikçilerimizin teknik katalogları ve ürün belgeleri hazır olduğunda burada yayınlanacak. Şimdiden bir belgeye ihtiyacınız varsa bize yazın, ilgili belgeyi birlikte netleştirelim.',
)

# --- Renk kartelası ---------------------------------------------------------
COLORS = dict(
    title='Renk Kartelası | Çizgi Yapı',
    desc='Alüminyum doğramada sık tercih edilen RAL renklerinden bir seçki.',
    h1='Renk Kartelası',
    lead='Alüminyum profiller statik toz boya ile renklendirilir. Aşağıda sık tercih edilen RAL renklerinden bir seçki var.',
    note='Ekran renkleri yaklaşıktır; cihazınıza ve ekran ayarlarınıza göre farklı görünebilir. Kesin seçim için fiziksel numune isteyin. Uygulanabilir renkler seriye ve tedarikçiye göre değişebilir.',
    swatches=[
        ('RAL 9016', 'Trafik Beyazı', '#F1F0EA'),
        ('RAL 9010', 'Saf Beyaz', '#F1ECE1'),
        ('RAL 1013', 'İnci Beyazı', '#EAE6CA'),
        ('RAL 7035', 'Açık Gri', '#C5C7C4'),
        ('RAL 9006', 'Beyaz Alüminyum', '#A5A8A6'),
        ('RAL 9007', 'Gri Alüminyum', '#8F8F8C'),
        ('RAL 7039', 'Kuvars Gri', '#6C6960'),
        ('RAL 7022', 'Umbra Gri', '#4C4A44'),
        ('RAL 7016', 'Antrasit Gri', '#293133'),
        ('RAL 7021', 'Siyah Gri', '#23282B'),
        ('RAL 9005', 'Simsiyah', '#0E0E10'),
        ('RAL 8003', 'Kil Kahve', '#7E4B26'),
        ('RAL 8014', 'Sepya Kahve', '#49392D'),
        ('RAL 8017', 'Çikolata Kahve', '#45322E'),
        ('RAL 6005', 'Yosun Yeşili', '#2F4538'),
        ('RAL 5010', 'Gentiyan Mavisi', '#0E518D'),
    ],
)

# --- Keşif listesi -----------------------------------------------------------
SURVEY = dict(
    title='Keşif Öncesi Kontrol Listesi | Çizgi Yapı',
    desc='Ücretsiz keşfe hazırlanırken toplamanız gereken bilgiler.',
    h1='Keşif Öncesi Kontrol Listesi',
    lead='Keşfi hızlandırmak için aşağıdakileri hazırlayın. Hepsi şart değil; elinizde olanlar yeterli.',
    sections=[
        ('Mekân hakkında', [
            'Kullanılacak yer: balkon, teras, bahçe girişi, işyeri, cephe…',
            'Bina türü: müstakil, apartman, site, ticari bina',
            'Kat ve bakı (güneşin hangi yönden geldiği)',
            'Mevcut zemin ve duvar durumu',
        ]),
        ('Ölçü ve fotoğraf', [
            'Genişlik, yükseklik ve derinlik için kabaca ölçü',
            'Mekânın farklı açılardan fotoğrafları',
            'Varsa mimari proje ya da plan',
        ]),
        ('Beklentiniz', [
            'Kullanım amacı: gölge, rüzgâr koruması, dört mevsim kullanım, güvenlik, görünüm',
            'Tercih ettiğiniz renk ve görünüm',
            'Kabaca bütçe aralığı ve istenen zamanlama',
        ]),
        ('Altyapı ve izin', [
            'Elektrik noktaları (motor, aydınlatma, sensör gerekiyorsa)',
            'Apartman ya da sitede yönetim kararı gerekip gerekmediği',
            'Belediye ya da imar açısından bilinen bir kısıt',
        ]),
    ],
    notes_h='Notlarınız',
    contact='Hazır olduğunuzda 0541 264 35 50 numarasını arayın ya da WhatsApp’tan yazın.',
    print_btn='Yazdır',
)

# --- Rehber ------------------------------------------------------------------
GUIDE_INDEX = dict(
    title='Rehber | Çizgi Yapı',
    desc='Cam balkon mu kış bahçesi mi, ısıcam nedir, pergola seçerken nelere dikkat edilir? Kısa rehber yazıları.',
    h1='Rehber',
    lead='Doğru sistemi seçmeye yardımcı olacak kısa yazılar.',
)

GUIDES = [
    dict(
        slug='cam-balkon-mu-kis-bahcesi-mi',
        title='Cam balkon mu, kış bahçesi mi? Nasıl karar verilir?',
        desc='Cam balkon ve kış bahçesi arasındaki farklar, hangisinin kime uygun olduğu ve karar verirken sorulması gereken sorular.',
        summary='İkisi de açık alanı camla kapatır ama çözdükleri sorun aynı değildir.',
        read='4 dk',
        blocks=[
            ('p', 'Cam balkon da kış bahçesi de açık bir alanı camla kapatır. Ancak biri alanı rüzgârdan ve yağmurdan korumak için, diğeri o alanı yıl boyu kullanılan bir odaya dönüştürmek için tasarlanır. Doğru karar için önce neyi çözmek istediğinizi netleştirmek gerekir.'),
            ('h2', 'Temel fark nedir?'),
            ('p', 'Cam balkon; çoğunlukla çerçevesiz ya da ince profilli, temperli cam panellerden oluşur ve genellikle ısı yalıtımı sağlamaz. Rüzgârı, yağmuru, tozu ve dış gürültüyü keser; yaz aylarında panelleri açarak balkonu yine açık kullanabilirsiniz.'),
            ('p', 'Kış bahçesi ise ısı yalıtımlı profil ve ısıcamla yapılır; çatısı da camdır. Yalıtımlı olduğu için kışın da kullanılabilir; yeterli ısıtma ve havalandırmayla bir oturma odası ya da yemek köşesi gibi çalışır.'),
            ('h2', 'Hangisi size uygun?'),
            ('ul', [
                'Sadece rüzgâr, yağmur ve toza karşı korunmak istiyorsanız: cam balkon (katlanır ya da sürme).',
                'Alanı yıl boyu oda gibi kullanmak istiyorsanız: yalıtımlı kış bahçesi.',
                'Gölge ve açık hava hissi öncelikliyse: pergola ya da cam tavan.',
                'Restoran ya da kafe terasının sezonunu uzatmak istiyorsanız: giyotin cam ya da rüzgârlık.',
            ]),
            ('h2', 'Karar verirken sorulacaklar'),
            ('ul', [
                'Alanın bakısı ne? Güneye ve batıya bakan geniş camlar yazın ısınabilir; güneş kontrollü cam ve havalandırma gerekir.',
                'Zemin ve taşıyıcı yapı sistemi taşır mı? Özellikle çatılı sistemlerde bu keşifte kontrol edilir.',
                'Bina ya da sitede yönetim kararı, belediye ya da imar kuralları gerekiyor mu?',
                'Bütçeniz ve beklentiniz örtüşüyor mu? Yalıtımlı sistemler daha kapsamlıdır; beklentiniz sadece korunmaksa daha sade bir çözüm yeterli olabilir.',
            ]),
            ('h2', 'Sık yapılan hatalar'),
            ('ul', [
                'Yalıtımsız bir sistemden dört mevsim konfor beklemek.',
                'Kapalı alana yeterli havalandırma planlamamak.',
                'Ölçü almadan hazır ürün seçmek; her yapı farklıdır.',
            ]),
            ('p', 'Kararsız kaldıysanız fotoğraf ve kabaca ölçü yeterli: keşifte birlikte değerlendirip size uygun sistemi önerelim.'),
        ],
        related=['kis-bahcesi', 'katlanir-cam', 'surme-cam'],
    ),
    dict(
        slug='isicam-nedir',
        title='Isıcam nedir? Çift cam neden önemli?',
        desc='Isıcamın yapısı, nasıl yalıttığı, low-e ve güneş kontrollü kaplamalar ile hangi sistemlerde gerekli olduğu.',
        summary='Isıcam; iki cam arasında kapalı bir boşluk bırakılarak yapılan, ısı kaybını azaltan cam birimidir.',
        read='4 dk',
        blocks=[
            ('p', 'Isıcam, iki (bazen üç) cam tabakasının, aralarında kapalı bir boşluk bırakılarak birleştirilmesiyle oluşan cam birimidir. Boşluk hava ya da argon gibi bir gazla doldurulur; kenarlar ise ara çıta ve sızdırmaz macunla kapatılır.'),
            ('h2', 'Nasıl yalıtır?'),
            ('p', 'İki cam arasındaki kapalı boşluk, ısının bir camdan diğerine geçişini yavaşlatır. Tek camda ısı doğrudan geçerken ısıcamda bu boşluk bir tampon görevi görür. Böylece kışın içerideki ısı daha az kaybolur, yazın dışarıdaki ısı daha az içeri girer.'),
            ('h2', 'Low-e ve güneş kontrollü kaplama'),
            ('ul', [
                'Isı kontrollü (low-e) kaplama: camın üzerine uygulanan çok ince bir katmandır; ısının cam yüzeyinden dışarıya doğru ışınmasını azaltır.',
                'Güneş kontrollü kaplama: güneşten gelen ısının içeri girmesini sınırlar. Güneşe bakan geniş cam yüzeylerde yaz konforu için tercih edilir.',
            ]),
            ('h2', 'Kalınlık gösterimi'),
            ('p', 'Isıcam ölçüleri “4+16+4” gibi yazılır: 4 mm cam, 16 mm boşluk ve tekrar 4 mm cam anlamına gelir. Cam kalınlıkları ve boşluk, uygulamaya, ölçüye ve beklenen performansa göre seçilir.'),
            ('h2', 'Yoğuşma konusunda ne değişir?'),
            ('p', 'Isıcamın iç yüzeyi tek cama göre daha sıcak kalır. Bu, cam üzerinde yoğuşma (buğulanma) riskini azaltır; ancak havalandırma ve ortamın nem durumu yine de etkilidir.'),
            ('h2', 'Hangi sistemde gerekli?'),
            ('ul', [
                'Kış bahçesi, pencere ve kapı gibi ısı yalıtımının beklendiği sistemlerde: gerekli.',
                'Cephe ve cam tavanda: ısı kontrolü ve konfor için sıkça tercih edilir.',
                'Cam balkon, rüzgârlık gibi açık alan uygulamalarında: genellikle gerekmez; temperli cam yeterli olur.',
            ]),
            ('p', 'Isıcam yalnızca camdan ibaret değildir: profil ve montaj kalitesi de sonucu belirler. Bu yüzden cam ve profili birlikte seçmek gerekir.'),
        ],
        related=['kapi-pencere', 'kis-bahcesi', 'cam-kombinasyonlari'],
    ),
    dict(
        slug='pergola-secerken-7-soru',
        title='Pergola seçerken kendinize sormanız gereken 7 soru',
        desc='Bioklimatik pergola, tenteli sistem ve cam tavan arasında seçim yaparken sorulması gereken sorular.',
        summary='Doğru pergolayı seçmek için önce kullanım amacınızı ve yerel koşulları netleştirin.',
        read='3 dk',
        blocks=[
            ('p', 'Pergola seçimi çoğu zaman “hangisi daha güzel” sorusuyla başlar ama doğru seçim kullanım amacına ve yerel koşullara bağlıdır. Aşağıdaki yedi soru kararı kolaylaştırır.'),
            ('h2', '1. Pergolayı ne için istiyorum?'),
            ('p', 'Sadece gölge mi, yoksa yağmurdan da korunmak mı istiyorsunuz? Gölge için tenteli sistem yeterli olabilir; yağmurda da kullanmak istiyorsanız sert çatılı bir sistem gerekir.'),
            ('h2', '2. Yağmurda kullanacak mıyım?'),
            ('p', 'Tente kumaşı hafif yağmura karşı koruma sağlar ama sürekli yağmur için tasarlanmamıştır. Açılıp kapanan alüminyum lamelli bioklimatik pergola ya da cam tavan, yağmurda daha güvenli bir çözümdür.'),
            ('h2', '3. Bölgenin rüzgâr ve kar koşulları nasıl?'),
            ('p', 'Rüzgâr ve kar yükü; kolon, çatı ve bağlantı detaylarını doğrudan etkiler. Bu hesaplar proje aşamasında yapılmalı, sistem buna göre seçilmelidir.'),
            ('h2', '4. Duvara bitişik mi, bağımsız mı olacak?'),
            ('p', 'Duvara bitişik yapı daha az kolon gerektirir; bağımsız yapı ise bahçe ya da avlu gibi açık alanlara uygundur. Duvarın taşıma durumu keşifte kontrol edilir.'),
            ('h2', '5. Elektrik ve aydınlatma gerekecek mi?'),
            ('p', 'Motor, sensör, LED aydınlatma ve ısıtıcı gibi eklentiler için elektrik hattı gerekir. Noktaları montajdan önce belirlemek daha düzgün bir sonuç verir.'),
            ('h2', '6. Yanlarını kapatmak isteyecek miyim?'),
            ('p', 'Rüzgâr ve soğuk için yanlara giyotin cam, zip perde ya da sabit cam eklenebilir. Bu ihtiyacı baştan düşünmek, taşıyıcı sistemin doğru seçilmesini sağlar.'),
            ('h2', '7. İzin ve bakım konusunu düşündüm mü?'),
            ('p', 'Apartman ya da sitede yönetim kararı, belediye ve imar kuralları gerekebilir. Bakım tarafında ise motorlu sistemlerde periyodik kontrol, tenteli sistemlerde kumaş temizliği önemlidir.'),
            ('h2', 'Kısa karşılaştırma'),
            ('table', [
                ('Sistem', 'Güçlü yanı', 'Dikkat edilecek nokta'),
                ('Bioklimatik pergola', 'Lamel açısıyla gölge ve yağmur koruması', 'Elektrik ve kolon bağlantısı gerekir'),
                ('Tenteli sistem', 'Hafif yapı, hızlı montaj', 'Sürekli yağmur ve kar için uygun değil'),
                ('Cam tavan', 'Gün ışığı ve tam çatı koruması', 'Güneş kontrolü ve havalandırma planlanmalı'),
                ('Açılır kapanır cam çatı', 'Aynı alanı hem açık hem kapalı kullanmak; geniş ve yüksek hacim', 'Ray altyapısı ve özel statik proje gerektirir'),
            ]),
        ],
        related=['bioklimatik-pergola', 'tenteli-sistemler', 'cam-tavan'],
    ),
]
