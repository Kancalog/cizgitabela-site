# -*- coding: utf-8 -*-
"""Panelde metinlerin düzeni: hangi alan hangi bölümde, hangi Türkçe etiketle görünür.

Bölümler soldaki menüyü, her bölümün altındaki gruplar sayfadaki başlıkları oluşturur.
Etiketler yalnızca açıklayıcıdır; asıl metin Türkçe içeriğin kendisidir.
"""
import re

# ------------------------------------------------------------------ yardımcılar


def tokens(ptr):
    """'/PRODUCTS/kis-bahcesi/faq/0/1' → ['PRODUCTS','kis-bahcesi','faq','0','1'] (RFC 6901 kaçışları açılır)."""
    return [t.replace('~1', '/').replace('~0', '~') for t in ptr.split('/')[1:]]


def make_ptr(toks):
    return '/' + '/'.join(str(t).replace('~', '~0').replace('/', '~1') for t in toks)


def get(doc, toks):
    o = doc
    for t in toks:
        o = o[int(t)] if isinstance(o, list) else o[t]
    return o


# ------------------------------------------------------------------ ortak arayüz metinleri (UI)
# anahtar: (bölüm, açıklama)
UI_MAP = {
    # --- menü ve üst çubuk
    'nav/home': ('menu', 'Menü: Ana Sayfa'), 'nav/about': ('menu', 'Menü: Kurumsal'), 'nav/products': ('menu', 'Menü: Ürünler'),
    'nav/projects': ('menu', 'Menü: Projeler'), 'nav/docs': ('menu', 'Menü: Dökümanlar'), 'nav/guide': ('menu', 'Menü: Rehber'),
    'nav/contact': ('menu', 'Menü: İletişim'),
    'quote': ('menu', 'Üstteki turuncu düğme (teklif)'), 'free_survey': ('menu', 'Ücretsiz keşif düğmesi'),
    'menu': ('menu', 'Telefondaki menü düğmesinin adı'), 'skip': ('menu', 'Ekran okuyucular için "içeriğe geç" bağlantısı'),
    'nav_label': ('menu', 'Ana menünün erişilebilirlik adı'), 'lang_label': ('menu', 'Dil seçicinin erişilebilirlik adı'),
    'crumb_label': ('menu', 'Sayfa yolu (kırıntı) erişilebilirlik adı'), 'breadcrumb_home': ('menu', 'Sayfa yolunda "Ana Sayfa"'),
    'prev': ('menu', 'Kaydırıcı ve fotoğraf penceresi: önceki'), 'next': ('menu', 'Kaydırıcı ve fotoğraf penceresi: sonraki'),
    'close': ('menu', 'Fotoğraf penceresi: kapat düğmesi'), 'slide': ('menu', 'Kaydırıcı: "Slayt" sözcüğü'),
    'all': ('menu', 'Filtre: Tümü'), 'group_label': ('menu', 'Sistem grubu filtresinin erişilebilirlik adı'),
    # --- ana sayfa
    'home_title': ('ana', 'Ana sayfa sekme başlığı (Google\'da başlık olarak görünür)'),
    'home_desc': ('ana', 'Ana sayfa Google açıklaması'),
    'featured_kicker': ('ana', 'Kaydırıcı küçük başlığı'), 'explore_products': ('ana', 'Kaydırıcı düğmesi: ürünleri incele'),
    'products_kicker': ('ana', 'Ürünler bölümü küçük başlığı'), 'products_h': ('ana', 'Ürünler bölümü başlığı'),
    'products_sub': ('ana', 'Ürünler bölümü alt yazısı'), 'view_all_products': ('ana', '"Tüm ürünleri gör" bağlantısı'),
    'areas_kicker': ('ana', 'Kullanım alanları küçük başlığı'), 'areas_h': ('ana', 'Kullanım alanları başlığı'),
    'process_kicker': ('ana', 'Süreç küçük başlığı'), 'process_h': ('ana', 'Süreç başlığı'),
    'faq_kicker': ('ana', 'Sık sorulanlar küçük başlığı'), 'faq_h': ('ana', 'Sık sorulanlar başlığı'),
    'faq_side_h': ('ana', 'Sık sorulanlar yan kutusu başlığı'), 'faq_side_p': ('ana', 'Sık sorulanlar yan kutusu yazısı'),
    'quote_kicker': ('ana', 'Teklif bölümü küçük başlığı'), 'quote_h': ('ana', 'Teklif bölümü başlığı'),
    'quote_sub': ('ana', 'Teklif bölümü alt yazısı (iletişim sayfasında da görünür)'),
    'guide_kicker': ('ana', 'Rehber bölümü küçük başlığı'), 'guide_h': ('ana', 'Rehber bölümü başlığı'),
    'read_more': ('ana', 'Rehber kartında "Yazıyı oku"'),
    # --- teklif formu ve WhatsApp
    'f_name': ('form', 'Form: ad soyad etiketi'), 'f_phone': ('form', 'Form: telefon etiketi'),
    'f_system': ('form', 'Form: sistem seçimi etiketi'), 'f_msg': ('form', 'Form: mesaj etiketi'),
    'f_msg_ph': ('form', 'Form: mesaj kutusundaki silik örnek yazı'), 'f_unsure': ('form', 'Form: "emin değilim" seçeneği'),
    'f_send': ('form', 'Form: gönder düğmesi'), 'f_note': ('form', 'Form: düğmenin altındaki not'),
    'f_required': ('form', 'Form: eksik alan uyarısı'),
    'f_items': ('form', 'Form: alan başlığı (yanına sıra numarası eklenir)'), 'f_width': ('form', 'Form: en etiketi'),
    'f_height': ('form', 'Form: boy / yükseklik etiketi'), 'f_qty': ('form', 'Form: adet etiketi'),
    'f_add': ('form', 'Form: "Başka alan ekle" düğmesi'), 'f_remove': ('form', 'Form: alanı kaldır düğmesi'),
    'f_size_hint': ('form', 'Form: ölçülerin altındaki açıklama'), 'f_place': ('form', 'Form: montaj yeri etiketi'),
    'f_place_ph': ('form', 'Form: montaj yeri kutusundaki silik örnek yazı'),
    'wa_items': ('form', 'WhatsApp mesajı: alan listesinin başlığı'),
    'wa_nosize': ('form', 'WhatsApp mesajı: ölçü yazılmadığında çıkan ifade'), 'wa_place': ('form', 'WhatsApp mesajı: "Montaj yeri" satırı'),
    'wa_intro': ('form', 'WhatsApp mesajının ilk cümlesi'), 'wa_name': ('form', 'WhatsApp mesajı: "Ad Soyad" satırı'),
    'wa_phone': ('form', 'WhatsApp mesajı: "Telefon" satırı'), 'wa_system': ('form', 'WhatsApp mesajı: "Sistem" satırı'),
    'wa_msg': ('form', 'WhatsApp mesajı: "Mesaj" satırı'), 'cta_wa': ('form', 'Sayfa sonu bandı: WhatsApp düğmesi'),
    # --- ürün sayfalarının ortak başlıkları
    'view_system': ('urun', 'Kartlarda "Sistemi İncele"'), 'open_page': ('urun', 'Döküman kartlarında "Aç"'),
    'what_h': ('urun', 'Başlık: Nedir?'),
    'profile_h': ('urun', 'Başlık: Profil kesiti'), 'profile_p': ('urun', 'Profil kesiti: açıklama yazısı'),
    'profile_3d': ('urun', 'Profil kesiti: 3B çizim altyazısı'), 'profile_2d': ('urun', 'Profil kesiti: 2B çizim altyazısı'),
    'profile_k/al': ('urun', 'Profil kesiti renk açıklaması: alüminyum profil'),
    'profile_k/pa': ('urun', 'Profil kesiti renk açıklaması: ısı yalıtım bandı (poliamid)'),
    'profile_k/ep': ('urun', 'Profil kesiti renk açıklaması: conta (EPDM)'),
    'profile_k/gl': ('urun', 'Profil kesiti renk açıklaması: cam'),
    'profile_k/iv': ('urun', 'Profil kesiti renk açıklaması: lamine ara film'),
    'profile_k/st': ('urun', 'Profil kesiti renk açıklaması: çelik / paslanmaz parça'),
    'profile_k/fo': ('urun', 'Profil kesiti renk açıklaması: dolgu (poliüretan, kurutucu)'),
    'profile_k/fb': ('urun', 'Profil kesiti renk açıklaması: tente kumaşı'),
    'profile_k/se': ('urun', 'Profil kesiti renk açıklaması: mastik / yalıtım dolgusu'),
    'features_h': ('urun', 'Başlık: Öne çıkan özellikler'),
    'uses_h': ('urun', 'Başlık: Kullanım alanları'), 'options_h': ('urun', 'Başlık: Seçenekler'),
    'notes_h': ('urun', 'Başlık: Dikkat edilecek noktalar'), 'process_short_h': ('urun', 'Başlık: Nasıl ilerleriz?'),
    'faq_short_h': ('urun', 'Başlık: Bu sistem hakkında sorulanlar'), 'related_h': ('urun', 'Başlık: Benzer sistemler'),
    'cta_h': ('urun', 'Sayfa sonu bandı başlığı (ürün sayfaları)'), 'cta_h_generic': ('urun', 'Sayfa sonu bandı başlığı (diğer sayfalar)'),
    'cta_p': ('urun', 'Sayfa sonu bandı yazısı'), 'sheet_note': ('urun', 'Seçenekler tablosunun altındaki not'),
    'glass_cols/0': ('urun', 'Cam tablosu: 1. sütun başlığı'), 'glass_cols/1': ('urun', 'Cam tablosu: 2. sütun başlığı'),
    'glass_cols/2': ('urun', 'Cam tablosu: 3. sütun başlığı'),
    # --- alt bilgi
    'footer_blurb': ('alt', 'Alt bilgi: firma tanıtım yazısı'), 'footer_products': ('alt', 'Alt bilgi: Ürünler sütun başlığı'),
    'footer_company': ('alt', 'Alt bilgi: Kurumsal sütun başlığı'), 'footer_contact': ('alt', 'Alt bilgi: İletişim sütun başlığı'),
    'footer_copy': ('alt', 'Alt bilgi: telif satırı (yıl burada)'),
    'footer_note': ('alt', 'Alt bilgi: görsellerle ilgili not (boş bırakırsanız kalkar)'),
    'address_label': ('alt', 'Adres etiketi'), 'phone_label': ('alt', 'Telefon etiketi'), 'open_map': ('alt', '"Haritada aç" bağlantısı'),
    'contact_meta': ('alt', 'İletişim sayfası Google açıklamasının başı'),
    # --- görsel etiketi
    'sample_tag': ('gorsel', 'Görsel üzerindeki etiket ("Temsili görsel")'),
    # --- 404
    'not_found_h': ('hata', '404 sayfası başlığı'), 'not_found_p': ('hata', '404 sayfası yazısı'), 'back_home': ('hata', '404 sayfası düğmesi'),
}

UI_SECTIONS = {
    'menu': 'Menü ve üst çubuk', 'ana': 'Ana sayfa (ortak başlıklar)', 'form': 'Teklif formu ve WhatsApp mesajı',
    'urun': 'Ürün sayfalarının ortak başlıkları', 'alt': 'Alt bilgi (sayfa sonu)', 'gorsel': 'Görsel etiketi', 'hata': 'Hata sayfası (404)',
}

# alan adı → etiket (ürünler ve sayfalar için)
KEY = {
    'title': 'Sekme / Google başlığı', 'desc': 'Google açıklaması', 'h1': 'Sayfa başlığı', 'lead': 'Giriş yazısı',
    'nav': 'Menüdeki kısa ad', 'short': 'Kısa tanım (kartlarda)', 'meta': 'Google açıklaması', 'intro': 'Giriş yazısı',
    'text': 'Açıklama', 'sub': 'Alt yazı', 'summary': 'Özet', 'read': 'Okuma süresi', 'states_h': 'Görsel bölümü başlığı',
    'principles_h': 'Bölüm başlığı: nasıl çalışırız', 'areas_h': 'Bölüm başlığı: çalışma alanları', 'areas_p': 'Bölüm yazısı: çalışma alanları',
    'empty_h': 'Boş durum başlığı', 'empty_p': 'Boş durum yazısı', 'help_h': 'Bölüm başlığı: bu arada ne yapabilirsiniz',
    'soon_h': 'Yakında kutusu başlığı', 'soon_p': 'Yakında kutusu yazısı', 'note': 'Not', 'notes_h': 'Not başlığı',
    'print_btn': 'Yazdır düğmesi', 'contact': 'İletişim cümlesi',
}
LIST_NOUN = {
    'what': 'Paragraf', 'features': 'Özellik', 'uses': 'Kullanım alanı', 'notes': 'Not', 'paras': 'Paragraf',
    'faq': 'Soru–cevap', 'options': 'Seçenek', 'table': 'Tablo satırı', 'states': 'Görsel', 'principles': 'İlke', 'help_items': 'Madde',
    'swatches': 'Renk', 'cards': 'Kart', 'sections': 'Bölüm',
}
PAIR = {  # liste elemanı çift ise sütun adları
    'faq': ('Soru', 'Cevap'), 'options': ('Ad', 'Değer'), 'principles': ('Başlık', 'Açıklama'), 'help_items': ('Başlık', 'Açıklama'),
    'swatches': ('Kod', 'Ad', 'Renk'), 'cards': ('Adres', 'Başlık', 'Açıklama'), 'states': ('Anahtar', 'Altyazı'),
}
TOP_PAIR = {'VALUES': ('Başlık', 'Açıklama'), 'PROCESS': ('Başlık', 'Açıklama'), 'FAQ': ('Soru', 'Cevap')}

# Projeler sayfasının metinleri (projelerin kendisi — ad ve fotoğraflar — panelde «Projeler ve fotoğrafları» bölümünden yönetilir)
PROJECTS_KEY = {
    'note': ('Sayfa metinleri', 'Kartların altındaki not (genel bakış sayfası) ve fotoğrafların altındaki not (proje sayfaları)'),
    'open': ('Proje sayfası ve kartlar', 'Kartın düğme yazısı (Projeyi incele)'),
    'photos': ('Proje sayfası ve kartlar', 'Kartta fotoğraf sayısının yanındaki sözcük (Fotoğraf)'),
    'hint': ('Proje sayfası ve kartlar', 'Proje sayfasında başlığın altındaki ipucu'),
    'all': ('Proje sayfası ve kartlar', 'Proje sayfasında «Tüm projeler» düğmesi'),
    'prev': ('Proje sayfası ve kartlar', 'Proje sayfasında önceki proje bağlantısı'),
    'next': ('Proje sayfası ve kartlar', 'Proje sayfasında sonraki proje bağlantısı'),
    'detail_meta': ('Proje sayfası ve kartlar', 'Proje sayfalarının Google açıklamasının devamı (proje adından sonra gelir)'),
}

PAGE_SECTIONS = [  # (bölüm kimliği, başlık, kaynak ad alanı)
    ('kurumsal', 'Kurumsal sayfası', 'ABOUT'), ('projeler', 'Projeler sayfası', 'PROJECTS'),
    ('dokumanlar', 'Dökümanlar sayfası', 'DOCS'), ('renk', 'Renk kartelası sayfası', 'COLORS'),
    ('kesif', 'Keşif listesi sayfası', 'SURVEY'), ('rehber', 'Rehber ana sayfası', 'GUIDE_INDEX'),
]


def describe(ptr, tr):
    """(bölüm_id, bölüm_başlığı, menü_grubu, grup_başlığı, etiket) döndürür. tr: Türkçe belge."""
    t = tokens(ptr)
    ns = t[0]
    # ------------------------------------------------------------ UI
    if ns == 'UI':
        key = '/'.join(t[1:])
        sec, lab = UI_MAP[key]
        return ('ui-' + sec, UI_SECTIONS[sec], 'Ortak metinler', UI_SECTIONS[sec], lab)
    # ------------------------------------------------------------ ana sayfa
    if ns == 'HOME':
        return ('ana-sayfa', 'Ana sayfa', 'Sayfalar', 'Üst bölüm (kaydırıcı)', {'h1': 'Ana başlık', 'sub': 'Ana başlığın altındaki yazı'}[t[1]])
    if ns in ('VALUES', 'PROCESS', 'FAQ'):
        grp = {'VALUES': 'Dört değer kutusu', 'PROCESS': 'Süreç adımları', 'FAQ': 'Sık sorulanlar (ana sayfa)'}[ns]
        n = int(t[1]) + 1
        word = {'VALUES': 'Kutu', 'PROCESS': 'Adım', 'FAQ': 'Soru'}[ns]
        a, b = TOP_PAIR[ns]
        lab = '%s %d — %s' % (word, n, (a, b)[int(t[2])]) if ns != 'FAQ' else '%s %d: %s' % (word, n, (a, b)[int(t[2])])
        return ('ana-sayfa', 'Ana sayfa', 'Sayfalar', grp, lab)
    if ns == 'AREAS':
        n = int(t[1]) + 1
        return ('ana-sayfa', 'Ana sayfa', 'Sayfalar', 'Kullanım alanları kartları',
                'Kart %d — %s' % (n, {'title': 'başlık', 'text': 'açıklama'}[t[2]]))
    # ------------------------------------------------------------ gruplar
    if ns == 'GROUPS':
        g = tr['GROUPS'][int(t[1])]
        return ('gruplar', 'Ürün grupları', 'Ortak metinler', g['title'],
                {'title': 'Grup başlığı', 'short': 'Kısa ad (filtre ve menü)', 'intro': 'Grup açıklaması'}[t[2]])
    # ------------------------------------------------------------ ürünler
    if ns == 'PRODUCTS':
        slug = t[1]
        p = tr['PRODUCTS'][slug]
        sid, stitle = 'urun-' + slug, p['title']
        rest = t[2:]
        f = rest[0]
        if f in ('title', 'nav', 'short', 'lead', 'meta', 'seo_title'):
            lab = {'title': 'Ürün adı (sayfa başlığı)', 'nav': 'Menüdeki kısa ad', 'short': 'Kısa tanım (kartlarda)',
                   'lead': 'Giriş yazısı (sayfanın üstü)', 'meta': 'Google açıklaması', 'seo_title': 'Sekme / Google başlığı'}[f]
            return (sid, stitle, 'Ürünler', 'Başlıklar ve özet', lab)
        if f == 'states_h':
            return (sid, stitle, 'Ürünler', 'Durum görselleri', 'Görsel bölümü başlığı')
        if f == 'states':
            return (sid, stitle, 'Ürünler', 'Durum görselleri', 'Görsel %d altyazısı' % (int(rest[1]) + 1))
        n = int(rest[1]) + 1
        if f == 'what':
            return (sid, stitle, 'Ürünler', 'Nedir? paragrafları', 'Paragraf %d' % n)
        if f == 'table':
            return (sid, stitle, 'Ürünler', 'Cam türleri tablosu', 'Satır %d — sütun %d' % (n, int(rest[2]) + 1))
        if f == 'features':
            return (sid, stitle, 'Ürünler', 'Öne çıkan özellikler', 'Özellik %d' % n)
        if f == 'uses':
            return (sid, stitle, 'Ürünler', 'Kullanım alanları', 'Kullanım alanı %d' % n)
        if f == 'options':
            return (sid, stitle, 'Ürünler', 'Seçenekler tablosu', 'Satır %d — %s' % (n, ('ad', 'değer')[int(rest[2])]))
        if f == 'notes':
            return (sid, stitle, 'Ürünler', 'Dikkat edilecek noktalar', 'Not %d' % n)
        if f == 'faq':
            return (sid, stitle, 'Ürünler', 'Sık sorulanlar', '%s %d' % (('Soru', 'Cevap')[int(rest[2])], n))
        raise KeyError(ptr)
    # ------------------------------------------------------------ rehber yazıları
    if ns == 'GUIDES':
        i = int(t[1])
        g = tr['GUIDES'][i]
        sid, stitle = 'rehber-%d' % (i + 1), g['title']
        f = t[2]
        if f in ('title', 'desc', 'summary', 'read'):
            return (sid, stitle, 'Rehber yazıları', 'Başlık ve özet',
                    {'title': 'Yazı başlığı', 'desc': 'Google açıklaması', 'summary': 'Kart özeti', 'read': 'Okuma süresi'}[f])
        if f == 'blocks':
            b = int(t[3])
            kind = g['blocks'][b][0]
            if kind == 'p':
                return (sid, stitle, 'Rehber yazıları', 'Yazının metni', 'Paragraf (blok %d)' % (b + 1))
            if kind == 'h2':
                return (sid, stitle, 'Rehber yazıları', 'Yazının metni', 'Ara başlık (blok %d)' % (b + 1))
            if kind == 'ul':
                return (sid, stitle, 'Rehber yazıları', 'Yazının metni', 'Liste maddesi %d (blok %d)' % (int(t[5]) + 1, b + 1))
            if kind == 'table':
                return (sid, stitle, 'Rehber yazıları', 'Yazının metni', 'Tablo, satır %d sütun %d (blok %d)' % (int(t[5]) + 1, int(t[6]) + 1, b + 1))
        raise KeyError(ptr)
    # ------------------------------------------------------------ tek sayfalık bölümler
    for sid, stitle, name in PAGE_SECTIONS:
        if ns != name:
            continue
        f = t[1]
        if len(t) == 2:
            if name == 'PROJECTS' and f in PROJECTS_KEY:
                return (sid, stitle, 'Sayfalar', PROJECTS_KEY[f][0], PROJECTS_KEY[f][1])
            return (sid, stitle, 'Sayfalar', 'Sayfa metinleri', KEY.get(f, f))
        n = int(t[2]) + 1
        if name == 'DOCS' and f == 'cards':
            return (sid, stitle, 'Sayfalar', 'Kartlar', 'Kart %d — %s' % (n, {1: 'başlık', 2: 'açıklama'}[int(t[3])]))
        if name == 'COLORS' and f == 'swatches':
            return (sid, stitle, 'Sayfalar', 'Renk adları', 'Renk %d adı' % n)
        if name == 'SURVEY' and f == 'sections':
            if len(t) == 4:
                return (sid, stitle, 'Sayfalar', 'Kontrol listesi', 'Bölüm %d başlığı' % n)
            return (sid, stitle, 'Sayfalar', 'Kontrol listesi', 'Bölüm %d — madde %d' % (n, int(t[4]) + 1))
        if f in ('paras',):
            return (sid, stitle, 'Sayfalar', 'Sayfa metinleri', 'Paragraf %d' % n)
        if f in ('principles', 'help_items'):
            return (sid, stitle, 'Sayfalar', {'principles': 'İlkeler', 'help_items': 'Bu arada ne yapabilirsiniz'}[f],
                    '%s %d — %s' % ('İlke' if f == 'principles' else 'Madde', n, ('başlık', 'açıklama')[int(t[3])]))
        break
    raise KeyError(ptr)


# ------------------------------------------------------------------ sınırlar ve ipuçları
def soft_limit(ptr):
    """Arama motorlarında kesilmemesi için önerilen uzunluk (aşılırsa yalnızca uyarı verilir)."""
    t = tokens(ptr)
    last = t[-1]
    if last in ('meta', 'desc') or ptr in ('/UI/home_desc',):
        return 160
    if (last == 'title' and t[0] in ('ABOUT', 'PROJECTS', 'DOCS', 'COLORS', 'SURVEY', 'GUIDE_INDEX')) or ptr in ('/UI/home_title',):
        return 70
    if last == 'seo_title':                       # sonuna « | Çizgi Yapı» eklenir
        return 55
    return 0


def kind_of(ptr, text):
    return 'uzun' if len(text) > 110 else 'kisa'
