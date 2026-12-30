# -*- coding: utf-8 -*-
"""Çizgi Yapı site üreticisi.

Kullanım:  python3 build.py            tüm dilleri üretir (out/ temizlenir)
           python3 build.py en --keep  yalnızca bir dili üretir, diğer dosyalara dokunmaz
Çıktı:     out/  (düz HTML dosyaları; Türkçe öneksiz, diğer diller en-, de-, ru-, ro-, ar- önekli)

Canlı yayın: SITE_URL=https://alanadi.com python3 build.py
           → mutlak canonical/hreflang/og adresleri, sitemap.xml ve robots.txt üretilir; noindex kalkar.
           SITE_URL verilmezse önizleme üretilir (noindex, göreli adresler).
           OUT_DIR=klasör verilirse çıktı out/ yerine o klasöre yazılır.
"""
import os, sys, html, shutil, hashlib, re, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
LANG = next((a for a in sys.argv[1:] if not a.startswith('--')), 'tr')
from langs import LANGS, BY, MIN_DIGITS, NAME_TR
import content
# İçerik, ayarlar ve görseller ortam değişkenleriyle başka klasörlerden de okunabilir (panel taslağı için)
CONTENT_DIR = os.environ.get('CONTENT_DIR') or os.path.join(ROOT, 'seed', 'content')
SETTINGS_FILE = os.environ.get('SETTINGS_FILE') or os.path.join(ROOT, 'seed', 'settings.json')
IMG_DIR = os.environ.get('IMG_DIR') or os.path.join(ROOT, 'seed', 'img')
# Projeler (panelde eklenir/silinir): proje listesi ve fotoğrafları. Fotoğraflar panel taslağında IMG_DIR içindedir;
# tohumla derlemede ayrı klasördedir (EXTRA_IMG_DIR) ve çıktıdaki img/ klasörüne birlikte kopyalanır.
PROJECTS_FILE = os.environ.get('PROJECTS_FILE') or os.path.join(ROOT, 'seed', 'projects', 'projects.json')
EXTRA_IMG_DIR = os.environ.get('EXTRA_IMG_DIR', '').strip()
DEFAULTS_DIR = os.path.join(ROOT, 'seed', 'content')        # taslakta olmayan yeni metin anahtarları buradan tamamlanır
SETTINGS = content.read_settings(SETTINGS_FILE)
C = content.load(LANG, CONTENT_DIR, SETTINGS, DEFAULTS_DIR)
TRC = content.load('tr', CONTENT_DIR, SETTINGS, DEFAULTS_DIR)
L = BY[LANG]
UI, PRODUCTS, GROUPS = C.UI, C.PRODUCTS, C.GROUPS
OUT = os.environ.get('OUT_DIR') or os.path.join(ROOT, 'out')
SITE_URL = os.environ.get('SITE_URL', '').strip().rstrip('/')     # boş: önizleme (noindex)
PREFIX = '' if LANG == 'tr' else LANG + '-'


def e(s):
    return html.escape(s, quote=True)


PHONE_TEL_E = e(C.PHONE_TEL)
MAPS_E = e(C.MAPS)
WA_LABEL_E = e(UI['wa_label'])


# ----------------------------------------------------------------- görsel ayarları
_IMG = SETTINGS['images']
_REAL = set(_IMG.get('real') or [])
_VERS = _IMG.get('versions') or {}


def is_sample(name):
    """Görsel 'Temsili görsel' etiketi taşır mı? (Gerçek fotoğraf işaretlenmişse ya da etiket tümden kapalıysa taşımaz.)"""
    return not (_IMG.get('hide_tags_all') or name in _REAL)


def img_url(name):
    """Görsel adresi; panelden değiştirilmiş görsellere önbellek kırıcı ?v= eklenir."""
    v = _VERS.get(name)
    return 'img/%s.jpg%s' % (name, '?v=' + v if v else '')


def tag_html(name):
    return '<span class="tag">%s</span>' % e(UI['sample_tag']) if is_sample(name) else ''


def sample_alt(name, label):
    """Alt metin (kaçışlanmış): temsili görselse sonuna '— temsili görsel' eklenir."""
    return e(label + ' — ' + UI['sample_tag'].lower()) if is_sample(name) else e(label)


def href(page):
    return PREFIX + page + '.html'


def pdir(slug):
    return href('urun-' + slug)


def gdir(slug):
    return href('rehber-' + slug)


def pre(s):
    return PREFIX + s


# ----------------------------------------------------------------- simgeler
_I = {
    'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
    'arrow-l': '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    'chev-d': '<path d="M6 9l6 6 6-6"/>',
    'chev-r': '<path d="M9 6l6 6-6 6"/>',
    'check': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    'plus': '<path d="M12 5v14M5 12h14"/>',
    'info': '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    'phone': '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
    'wa': '<path d="M12 3a9 9 0 0 0-7.7 13.6L3 21l4.6-1.2A9 9 0 1 0 12 3z"/><path d="M8.5 8.5c0 4 3 7 7 7l1-2-2.5-1-1 1c-1.5-.6-2.4-1.5-3-3l1-1-1-2.5z"/>',
    'pin': '<path d="M12 21s7-6.2 7-11.5a7 7 0 0 0-14 0C5 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    'search': '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l5 5"/>',
    'ruler': '<rect x="3" y="8" width="18" height="8" rx="1.5"/><path d="M7 8v3M11 8v4M15 8v3"/>',
    'key': '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M16 7l3 3M14 9l2 2"/>',
    'wrench': '<path d="M14.5 6.5a4 4 0 0 0-5 5L3.5 17.5a1.8 1.8 0 0 0 3 3l6-6a4 4 0 0 0 5-5l-2.5 2.5-2.5-.5-.5-2.5z"/>',
    'menu': '<path d="M3 7h18M3 12h18M3 17h18"/>',
    'x': '<path d="M6 6l12 12M18 6L6 18"/>',
    'doc': '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>',
    'palette': '<path d="M12 3a9 9 0 1 0 0 18c1.5 0 2-1 1.5-2s0-2 1.5-2h2a3 3 0 0 0 3-3A9 9 0 0 0 12 3z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10.5" cy="7.5" r="1"/><circle cx="15" cy="7.5" r="1"/>',
    'list': '<path d="M9 6h11M9 12h11M9 18h11M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2"/>',
    'print': '<path d="M7 9V3h10v6M7 17H4v-7h16v7h-3M7 14h10v7H7z"/>',
    'camera': '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
    'book': '<path d="M4 5h7a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H4zM20 5h-6M20 5v13h-6"/>',
    'globe': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3z"/>',
}


def ic(name, cls=''):
    if name in ('arrow', 'arrow-l', 'chev-r'):
        cls += ' dir'          # sağdan sola dillerde aynalanır
    return '<svg class="ico %s" viewBox="0 0 24 24" aria-hidden="true">%s</svg>' % (cls, _I[name])


# ----------------------------------------------------------------- yardımcılar
def ph():
    return '<span dir="ltr">%s</span>' % e(C.PHONE_DISPLAY)


OWNER_NOTE = '(Mesaj sitenin %s sürümünden gönderildi.)' % NAME_TR[LANG]


def sys_label(slug):
    t = PRODUCTS[slug]['title']
    return t if LANG == 'tr' else '%s (%s)' % (t, TRC.PRODUCTS[slug]['title'])


def wa_intro():
    # işletme sahibi Türkçe okur: Türkçe dışı sürümlerde mesajın altına Türkçe karşılığı eklenir
    return UI['wa_intro'] if LANG == 'tr' else UI['wa_intro'] + '\n' + TRC.UI['wa_intro'] + ' ' + OWNER_NOTE


def wa_text(slug=None):
    t = wa_intro()
    if slug:
        t += (' — ' if LANG == 'tr' else '\n') + sys_label(slug)
    return t


def wa_pair(key):
    return UI[key] if LANG == 'tr' else '%s / %s' % (UI[key], TRC.UI[key])


def wa_link(text=None):
    u = 'https://wa.me/' + C.WA_NUMBER
    if text:
        from urllib.parse import quote
        u += '?text=' + quote(text, safe='')
    return e(u)


def group_of(slug):
    return PRODUCTS[slug]['group']


def group_obj(key):
    return [g for g in GROUPS if g['key'] == key][0]


def card(slug, loading='lazy', extra_attr=''):
    p = PRODUCTS[slug]
    g = group_obj(p['group'])
    return (
        '<a class="pcard" href="%s" data-group="%s"%s>'
        '<div class="ph"><img src="%s" alt="%s" width="1200" height="900" loading="%s" decoding="async">'
        '%s</div>'
        '<div class="pb"><small>%s</small><h3>%s</h3><p>%s</p>'
        '<span class="more">%s %s</span></div></a>'
    ) % (pdir(slug), p['group'], extra_attr, e(img_url(slug)), sample_alt(slug, p['title']), loading,
         tag_html(slug), e(g['short']), e(p['title']), e(p['short']), e(UI['view_system']), ic('arrow'))


def sec_head(kick, h, sub=None, link=None):
    out = '<div class="sec-head rv"><div><span class="kick"><i></i>%s</span><h2>%s</h2>' % (e(kick), e(h))
    if sub:
        out += '<p>%s</p>' % e(sub)
    out += '</div>'
    if link:
        out += '<a class="link-arrow" href="%s">%s %s</a>' % (link[0], e(link[1]), ic('arrow'))
    return out + '</div>'


def steps(compact=False):
    out = '<ol class="steps%s">' % (' compact' if compact else '')
    for i, (t, d) in enumerate(C.PROCESS, 1):
        out += '<li class="step rv"><b>%02d</b><h3>%s</h3><p>%s</p></li>' % (i, e(t), e(d))
    return out + '</ol>'


def faq_list(items):
    out = '<div class="faq">'
    for q, a in items:
        out += ('<details class="faq-i rv"><summary><span>%s</span><span class="pl">%s</span></summary>'
                '<div class="ans"><p>%s</p></div></details>') % (e(q), ic('plus'), e(a))
    return out + '</div>'


# Tek ürün sayfasında anlatılan ama fiyatı ayrı olan ürünler formda ayrı seçenek olur (ilk seçenek, ürün sayfasından gelince seçili gelir).
# Türkçe adlar müşteri takip uygulamasındaki branş adlarıyla aynıdır; değiştirilirse orası da güncellenmeli.
FORM_SPLIT = {
    'katlanir-cam': [
        {'tr': 'Cam Balkon', 'en': 'Balcony Glazing', 'de': 'Balkonverglasung', 'ro': 'Închidere balcon din sticlă', 'ru': 'Остекление балкона', 'ar': 'زجاج الشرفات'},
        {'tr': 'Katlanır Kapı', 'en': 'Folding Doors', 'de': 'Falttüren', 'ro': 'Uși pliante', 'ru': 'Складные двери', 'ar': 'أبواب قابلة للطي'},
    ],
}


def form_options(slug):
    """Formdaki seçenekler: (görünen ad, WhatsApp mesajına yazılan ad)."""
    if slug not in FORM_SPLIT:
        return [(PRODUCTS[slug]['title'], sys_label(slug))]
    return [(x[LANG], x['tr'] if LANG == 'tr' else '%s (%s)' % (x[LANG], x['tr'])) for x in FORM_SPLIT[slug]]


def quote_form(fid='q'):
    opts = '<option value="">%s</option>' % e(UI['f_unsure'])
    for g in GROUPS:
        opts += '<optgroup label="%s">' % e(g['title'])
        for s in g['items']:
            for ad, etiket in form_options(s):
                opts += '<option value="%s" data-slug="%s">%s</option>' % (e(etiket), e(s), e(ad))
        opts += '</optgroup>'
    return (
        '<div class="formcard"><form data-wa data-num="%(num)s" data-min="%(mind)s" data-intro="%(intro)s" data-l-name="%(ln)s" '
        'data-l-phone="%(lp)s" data-l-system="%(ls)s" data-l-msg="%(lm)s" data-l-items="%(li)s" data-l-qty="%(lq)s" '
        'data-l-nosize="%(lz)s" data-l-place="%(lpl)s" data-l-unsure="%(lu)s" novalidate>'
        '<div class="row2">'
        '<div class="fld" data-fld="name"><label for="%(id)s-n">%(fn)s *</label><input id="%(id)s-n" name="fname" type="text" autocomplete="name" required>'
        '<span class="err">%(req)s</span></div>'
        '<div class="fld" data-fld="phone"><label for="%(id)s-p">%(fp)s *</label><input id="%(id)s-p" name="fphone" type="tel" autocomplete="tel" inputmode="tel" placeholder="%(phph)s" required>'
        '<span class="err">%(req)s</span></div></div>'
        '<div class="olculer" data-areas><fieldset class="olcu" data-area><legend>%(fi)s <span data-no>1</span></legend>'
        '<button class="olcu-x" type="button" data-del hidden>%(frm)s</button>'
        '<div class="fld"><label for="%(id)s-s">%(fs)s</label><select id="%(id)s-s" name="fsystem">%(opts)s</select></div>'
        '<div class="row3"><div class="fld"><label for="%(id)s-w">%(fw)s</label><input id="%(id)s-w" name="fwidth" type="text" inputmode="decimal" autocomplete="off" maxlength="8"></div>'
        '<div class="fld"><label for="%(id)s-h">%(fh)s</label><input id="%(id)s-h" name="fheight" type="text" inputmode="decimal" autocomplete="off" maxlength="8"></div>'
        '<div class="fld"><label for="%(id)s-q">%(fq)s</label><input id="%(id)s-q" name="fqty" type="text" inputmode="numeric" autocomplete="off" maxlength="3" value="1"></div></div>'
        '<p class="olcu-m2" data-m2 dir="ltr" aria-live="polite" hidden></p></fieldset></div>'
        '<button class="olcu-add" type="button" data-add>%(plus)s %(fa)s</button>'
        '<p class="fnote">%(hint)s</p>'
        '<div class="fld"><label for="%(id)s-l">%(fl)s</label><input id="%(id)s-l" name="fplace" type="text" autocomplete="address-level2" placeholder="%(flp)s"></div>'
        '<div class="fld"><label for="%(id)s-m">%(fm)s</label><textarea id="%(id)s-m" name="fmsg" placeholder="%(ph)s"></textarea></div>'
        '<button class="btn btn-wa" type="submit">%(wai)s %(send)s</button>'
        '<p class="fnote">%(note)s</p></form></div>'
    ) % dict(num=e(C.WA_NUMBER), mind=MIN_DIGITS.get(LANG, 7), phph=e(UI['f_phone_ph']), intro=e(wa_intro()).replace('\n', '&#10;'),
             ln=e(wa_pair('wa_name')), lp=e(wa_pair('wa_phone')), ls=e(wa_pair('wa_system')),
             lm=e(wa_pair('wa_msg')), id=fid, fn=e(UI['f_name']), fp=e(UI['f_phone']), fs=e(UI['f_system']), fm=e(UI['f_msg']),
             ph=e(UI['f_msg_ph']), opts=opts, send=e(UI['f_send']), note=e(UI['f_note']), req=e(UI['f_required']),
             wai=ic('wa'), plus=ic('plus'), li=e(wa_pair('wa_items')), lq=e(wa_pair('wa_qty')), lz=e(wa_pair('wa_nosize')),
             lpl=e(wa_pair('wa_place')), lu=e(wa_pair('f_unsure')), fi=e(UI['f_items']), frm=e(UI['f_remove']), fw=e(UI['f_width']),
             fh=e(UI['f_height']), fq=e(UI['f_qty']), fa=e(UI['f_add']), hint=e(UI['f_size_hint']), fl=e(UI['f_place']), flp=e(UI['f_place_ph']))


def contact_list():
    return (
        '<ul class="contact-list">'
        '<li><span class="ci">%s</span><div><small>%s</small><a href="tel:%s">%s</a></div></li>'
        '<li><span class="ci">%s</span><div><small>%s</small><a href="%s" target="_blank" rel="noopener">%s</a></div></li>'
        '<li><span class="ci">%s</span><div><small>%s</small><span class="v">%s</span><br><a href="%s" target="_blank" rel="noopener" style="font-size:14px;color:#e4a06a">%s</a></div></li>'
        '</ul>'
    ) % (ic('phone'), e(UI['phone_label']), PHONE_TEL_E, ph(),
         ic('wa'), WA_LABEL_E, wa_link(), ph(),
         ic('pin'), e(UI['address_label']), e(C.ADDRESS), MAPS_E, e(UI['open_map']))


# ----------------------------------------------------------------- sayfa kabuğu
# ----------------------------------------------------------------- profil kesit çizimleri (static/kesit/*.svg)
KESIT_DIR = os.path.join(HERE, 'static', 'kesit')


def _load_kesit():
    """slug → o üründe kullanılan malzeme türleri (renk açıklaması için); yoksa boş."""
    try:
        import json
        with open(os.path.join(KESIT_DIR, 'manifest.json'), encoding='utf-8') as f:
            man = json.load(f)
    except (OSError, ValueError):
        return {}
    out = {}
    for slug, m in man.items():
        vers = {}
        for v in ('3b', '2b'):
            fp = os.path.join(KESIT_DIR, '%s-%s.svg' % (slug, v))
            if not os.path.isfile(fp):
                vers = None
                break
            vers[v] = hashlib.md5(open(fp, 'rb').read()).hexdigest()[:8]
        if vers:
            out[slug] = {'kinds': m.get('kinds') or [], 'v': vers}
    return out


KESIT = _load_kesit()

# ----------------------------------------------------------------- logo ve simgeler (static/logo/*, tools/logo_hazirla.py üretir)
LOGO_DIR = os.path.join(HERE, 'static', 'logo')
LOGO_ALT = 'Çizgi Yapı — Alüminyum Sistemleri'              # logodaki yazının kendisi (her dilde aynı)


def _md5_8(path):
    with open(path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def _load_logo():
    """Logo görselleri: adrese sürüm damgası (?v=), width/height ise dosyayı üreten araçtaki manifestten gelir.
    Dosyalar eksikse üretim açık bir hatayla durur (logosuz bir site yayınlanmasın)."""
    import json
    try:
        with open(os.path.join(LOGO_DIR, 'manifest.json'), encoding='utf-8') as f:
            man = json.load(f)
        out = {}
        for key in ('yatay', 'tam', 'kare'):
            m = man[key]
            fp = os.path.join(LOGO_DIR, m['dosya'])
            out[key] = {'dosya': m['dosya'], 'src': 'logo/%s?v=%s' % (m['dosya'], _md5_8(fp)), 'w': int(m['w']), 'h': int(m['h'])}
    except (OSError, ValueError, KeyError) as ex:
        raise RuntimeError('Logo dosyaları eksik ya da bozuk (gen/static/logo): %r' % (ex,))
    return out


LOGO = _load_logo()
ICON_V = {n: _md5_8(os.path.join(HERE, 'static', n)) for n in ('apple-touch-icon.png', 'logo/favicon-48.png', 'logo/favicon-192.png')}


def logo_img(key, eager=False):
    m = LOGO[key]
    return ('<img src="%s" alt="%s" width="%d" height="%d" decoding="async"%s>'
            % (m['src'], e(LOGO_ALT), m['w'], m['h'], ' fetchpriority="high"' if eager else ' loading="lazy"'))


CSS_V =hashlib.md5(open(os.path.join(HERE, 'static', 'site.css'), 'rb').read()).hexdigest()[:8]
JS_V = hashlib.md5(open(os.path.join(HERE, 'static', 'site.js'), 'rb').read()).hexdigest()[:8]


def lang_switch(base):
    items = ''.join(
        '<li><a href="%s" hreflang="%s" lang="%s"%s>%s</a></li>'
        % (x['prefix'] + base, x['code'], x['code'], ' aria-current="true"' if x['code'] == LANG else '', e(x['name']))
        for x in LANGS)
    return ('<details class="lang"><summary aria-label="%s">%s<b>%s</b>%s</summary><ul>%s</ul></details>'
            % (e(UI['lang_label']), ic('globe'), e(L['short']), ic('chev-d'), items))


def header(active, base='index.html'):
    n = UI['nav']

    def link(key, page):
        cur = ' aria-current="page"' if active == key else ''
        return '<a href="%s"%s>%s</a>' % (href(page), cur, e(n[key]))

    mega = '<div class="mega" aria-label="%s"><div class="wrap in2">' % e(n['products'])
    for g in GROUPS:
        mega += '<div><h3>%s</h3><ul>' % e(g['short'])
        for s in g['items']:
            mega += '<li><a href="%s">%s</a></li>' % (pdir(s), e(PRODUCTS[s]['nav']))
        mega += '</ul></div>'
    mega += ('<div class="promo"><b>%s</b><p>%s</p><a class="btn btn-acc btn-sm" href="%s">%s</a></div>'
             '</div></div>') % (e(UI['free_survey']), e(UI['cta_p']), href('iletisim'), e(UI['quote']))
    cur_p = ' aria-current="page"' if active == 'products' else ''
    nav = ('<nav class="nav" aria-label="%s">'
           '%s'
           '<div class="has-mega"><a href="%s"%s aria-haspopup="true">%s %s</a>%s</div>'
           '%s%s%s%s</nav>') % (
        e(UI['nav_label']), link('about', 'kurumsal'), href('urunler'), cur_p, e(n['products']), ic('chev-d'), mega,
        link('projects', 'projeler'), link('docs', 'dokumanlar'), link('guide', 'rehber'), link('contact', 'iletisim'))

    drawer = '<div class="drawer" id="drawer"><a href="%s">%s</a>' % (href('index'), e(n['home']))
    drawer += '<a href="%s">%s</a>' % (href('kurumsal'), e(n['about']))
    drawer += '<details><summary>%s %s</summary>' % (e(n['products']), ic('chev-d'))
    for g in GROUPS:
        drawer += '<h4>%s</h4>' % e(g['title'])
        for s in g['items']:
            drawer += '<a href="%s">%s</a>' % (pdir(s), e(PRODUCTS[s]['nav']))
    drawer += '</details>'
    for key, page in (('projects', 'projeler'), ('docs', 'dokumanlar'), ('guide', 'rehber'), ('contact', 'iletisim')):
        drawer += '<a href="%s">%s</a>' % (href(page), e(n[key]))
    drawer += '<a class="btn btn-acc" href="%s">%s</a>' % (href('iletisim'), e(UI['quote']))
    drawer += '<a class="btn btn-line" href="tel:%s">%s %s</a></div>' % (PHONE_TEL_E, ic('phone'), ph())

    return (
        '<a class="skip" href="#main">%s</a>'
        '<header class="hdr"><div class="wrap in">'
        '<a class="logo" href="%s" aria-label="%s">%s</a>'
        '%s'
        '<div class="hdr-cta"><a class="hdr-tel" href="tel:%s">%s%s</a><a class="btn btn-acc btn-sm" href="%s">%s</a></div>'
        '%s'
        '<button class="burger" type="button" aria-label="%s" aria-expanded="false" aria-controls="drawer">%s%s</button>'
        '</div></header>%s'
    ) % (e(UI['skip']), href('index'), e(UI['site_name']), logo_img('yatay', eager=True), nav,
         PHONE_TEL_E, ic('phone'), ph(), href('iletisim'), e(UI['quote']), lang_switch(base),
         e(UI['menu']), ic('menu', 'm'), ic('x', 'x'), drawer)


def footer():
    n = UI['nav']
    col_prod = '<ul>'
    for s in ['kis-bahcesi', 'katlanir-cam', 'bioklimatik-pergola', 'giyotin-cam', 'kapi-pencere', 'giydirme-cephe', 'ofis-bolme']:
        col_prod += '<li><a href="%s">%s</a></li>' % (pdir(s), e(PRODUCTS[s]['nav']))
    col_prod += '<li><a href="%s">%s →</a></li></ul>' % (href('urunler'), e(UI['view_all_products']))
    col_co = '<ul>'
    for key, page in (('about', 'kurumsal'), ('projects', 'projeler'), ('docs', 'dokumanlar'), ('guide', 'rehber'), ('contact', 'iletisim')):
        col_co += '<li><a href="%s">%s</a></li>' % (href(page), e(n[key]))
    col_co += '<li><a href="%s">%s</a></li></ul>' % (href('renk-kartelasi'), e(C.COLORS['h1']))
    return (
        '<footer class="ftr"><div class="wrap"><div class="cols">'
        '<div class="brand"><a class="logo logo-plate" href="%s" aria-label="%s">%s</a><p>%s</p></div>'
        '<div><h4>%s</h4>%s</div><div><h4>%s</h4>%s</div>'
        '<div><h4>%s</h4><a class="tel" href="tel:%s">%s</a><address>%s</address>'
        '<ul><li><a href="%s" target="_blank" rel="noopener">%s</a></li><li><a href="%s">%s</a></li></ul></div>'
        '</div><div class="bottom"><span>%s</span><span>%s</span></div></div></footer>'
        '<a class="wa-float" href="%s" target="_blank" rel="noopener" aria-label="WhatsApp">%s</a>'
    ) % (href('index'), e(UI['site_name']), logo_img('tam'), e(UI['footer_blurb']),
         e(UI['footer_products']), col_prod, e(UI['footer_company']), col_co,
         e(UI['footer_contact']), PHONE_TEL_E, ph(), e(C.ADDRESS),
         wa_link(), WA_LABEL_E, href('iletisim'), e(n['contact']),
         e(UI['footer_copy']), e(UI['footer_note']), wa_link(), ic('wa'))


def abs_url(fname):
    """Canlı adres (SITE_URL ile). Türkçe ana sayfa kök adrese gider."""
    return SITE_URL + '/' + ('' if fname == 'index.html' else fname)


_CRUMB = []                                             # son crumb() çağrısının öğeleri; shell() yapısal veriye çevirir


def business_ld():
    """İşletme bilgisi (schema.org). Yalnızca ayarlarda gerçekten bulunan bilgiler yazılır."""
    addr = {'@type': 'PostalAddress', 'streetAddress': SETTINGS['address'], 'addressCountry': 'TR'}
    m = re.fullmatch(r'(.+),\s*([^,/]+?)\s*/\s*([^,/]+)', SETTINGS['address'].strip())
    if m:
        addr.update(streetAddress=m[1], addressLocality=m[2], addressRegion=m[3])
    return {'@type': 'HomeAndConstructionBusiness', '@id': SITE_URL + '/#isletme', 'name': UI['site_name'],
            'alternateName': 'Çizgi Yapı Sistemleri', 'url': SITE_URL + '/', 'telephone': C.PHONE_TEL, 'address': addr,
            'hasMap': C.MAPS, 'image': '%s/%s' % (SITE_URL, img_url('hero-' + C.HERO_SLIDES[0])),
            'logo': '%s/logo/%s' % (SITE_URL, LOGO['kare']['dosya']),          # Google arama sonuçları / bilgi paneli: kare, beyaz zeminli, 600x600
            'areaServed': {'@type': 'AdministrativeArea', 'name': 'Tekirdağ'}}


def ld_script(fname, nodes):
    graph = list(nodes)
    if _CRUMB:
        graph.append({'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': label, 'item': abs_url(url or fname)}
            for i, (label, url) in enumerate(_CRUMB, 1)]})
    # girintili yazılır: yayın denetimi sayfada bitişik çift süslü parantez kabul etmez
    js = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, indent=0)
    return '<script type="application/ld+json">%s</script>\n' % js.replace('<', '\\u003c')


def shell(fname, title, desc, body, active=None, extra_head='', og_img=None, noindex=False, ld=(), og_size=None):
    global _CRUMB
    base = fname[len(PREFIX):]
    if SITE_URL:
        seo = ''
        if not noindex:                                # canlıda 404 sayfaları canonical/hreflang taşımaz
            name = og_img or 'hero-' + C.HERO_SLIDES[0]
            img = img_url(name)
            w, h = og_size or ((2000, 1000) if name.startswith('hero-') else (1200, 900))
            seo = '<link rel="canonical" href="%s">\n' % abs_url(fname)
            seo += ''.join('<link rel="alternate" hreflang="%s" href="%s">\n' % (x['code'], abs_url(x['prefix'] + base)) for x in LANGS)
            seo += '<link rel="alternate" hreflang="x-default" href="%s">\n' % abs_url(base)
            seo += ('<meta property="og:url" content="%s"><meta property="og:site_name" content="%s">\n'
                    '<meta property="og:image" content="%s/%s"><meta property="og:image:width" content="%d">'
                    '<meta property="og:image:height" content="%d"><meta name="twitter:card" content="summary_large_image">\n'
                    ) % (abs_url(fname), e(UI['site_name']), SITE_URL, e(img), w, h)
            seo += ld_script(fname, ld)
    else:                                              # önizleme: göreli adresler
        seo = ''.join('<link rel="alternate" hreflang="%s" href="%s%s">\n' % (x['code'], x['prefix'], base) for x in LANGS)
        seo += '<link rel="alternate" hreflang="x-default" href="%s">\n' % base
    _CRUMB = []
    robots = '<meta name="robots" content="noindex">\n' if (noindex or not SITE_URL) else ''
    fonts = ''
    if LANG == 'ar':
        fonts = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cairo:wght@500;600;700;800&amp;display=swap">\n'
    extra_head = fonts + seo + extra_head
    doc = (
        '<!doctype html>\n<html lang="%s" dir="%s">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        '%s<title>%s</title>\n<meta name="description" content="%s">\n'
        '<meta name="theme-color" content="#101214">\n'
        '<meta property="og:type" content="website"><meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:locale" content="%s">\n'
        '<link rel="icon" href="favicon.ico" sizes="16x16 32x32 48x48">\n'
        '<link rel="icon" type="image/png" sizes="48x48" href="logo/favicon-48.png?v=%s">\n'
        '<link rel="icon" type="image/png" sizes="192x192" href="logo/favicon-192.png?v=%s">\n'
        '<link rel="apple-touch-icon" href="apple-touch-icon.png?v=%s">\n'
        '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@500;600;700;800&amp;display=swap">\n'
        '<link rel="stylesheet" href="site.css?v=%s">\n%s'
        '<script>document.documentElement.className+=" js"</script>\n</head>\n<body>\n%s\n<main id="main">\n%s\n</main>\n%s\n'
        '<script src="site.js?v=%s" defer></script>\n</body>\n</html>\n'
    ) % (C.LANG, C.DIR, robots, e(title), e(desc), e(title), e(desc), C.OG_LOCALE,
         ICON_V['logo/favicon-48.png'], ICON_V['logo/favicon-192.png'], ICON_V['apple-touch-icon.png'],
         CSS_V, extra_head, header(active, base), body, footer(), JS_V)
    if C.DIR == 'rtl':
        doc = doc.replace(' →<', ' ←<')
    with open(os.path.join(OUT, fname), 'w', encoding='utf-8') as f:
        f.write(doc)


def crumb(items):
    global _CRUMB
    _CRUMB = items
    out = '<nav class="crumb" aria-label="%s">' % e(UI['crumb_label'])
    for i, (label, url) in enumerate(items):
        if i:
            out += ic('chev-r')
        if url:
            out += '<a href="%s">%s</a>' % (url, e(label))
        else:
            out += '<span aria-current="page">%s</span>' % e(label)
    return out + '</nav>'


def cta_band(title=None, text=None, system=None):
    msg = None
    if system:
        msg = wa_text(system)
    return (
        '<section class="sec"><div class="wrap"><div class="ctaband rv"><div><h2>%s</h2><p>%s</p></div>'
        '<div class="btns"><a class="btn btn-acc" href="%s" target="_blank" rel="noopener">%s %s</a>'
        '<a class="btn btn-ghost" href="tel:%s">%s %s</a></div></div></div></section>'
    ) % (e(title or (UI['cta_h'] if system else UI['cta_h_generic'])), e(text or UI['cta_p']), wa_link(msg), ic('wa'), e(UI['cta_wa']), PHONE_TEL_E,
         ic('phone'), ph())


# ----------------------------------------------------------------- sayfalar
def page_home():
    # kaydırıcı
    slides = ''
    for k, s in enumerate(C.HERO_SLIDES):
        p = PRODUCTS[s]
        slides += (
            '<div class="slide%s" role="group" aria-roledescription="slide" aria-label="%d / %d" data-name="%s" data-href="%s">'
            '<img src="%s" alt="%s" width="2000" height="1000"%s decoding="async"></div>'
        ) % (' is-active' if k == 0 else '', k + 1, len(C.HERO_SLIDES), e(p['title']), pdir(s), e(img_url('hero-' + s)),
             sample_alt('hero-' + s, p['title']), ' fetchpriority="high"' if k == 0 else ' loading="lazy"')
    first = PRODUCTS[C.HERO_SLIDES[0]]
    hero_tag = ('<span class="tag">%s</span>' % e(UI['sample_tag'])) if any(is_sample('hero-' + s) for s in C.HERO_SLIDES) else ''
    hero = (
        '<section class="hero is-play" data-slider aria-roledescription="carousel" aria-label="%s">'
        '<div class="slides">%s</div><div class="shade"></div>%s'
        '<div class="copy"><div class="wrap"><div class="in">'
        '<span class="kick"><i></i>%s</span>'
        '<h1>%s</h1><p class="sub">%s</p>'
        '<div class="btns"><a class="btn btn-acc" href="%s">%s %s</a><a class="btn btn-ghost" href="%s">%s</a></div>'
        '</div></div></div>'
        '<div class="hbar"><div class="wrap in"><div class="hcur"><div class="hcount"><b>01</b><span> / 05</span></div>'
        '<div class="hname"><small>%s</small><a href="%s"><span>%s</span>%s</a></div></div>'
        '<div class="hnav"><button type="button" data-dir="-1" aria-label="%s">%s</button>'
        '<button type="button" data-dir="1" aria-label="%s">%s</button></div>%s</div></div>'
        '<div class="hprog" aria-hidden="true"><i></i></div></section>'
    ) % (e(UI['featured_kicker']), slides, hero_tag,
         e('Çizgi Yapı · Tekirdağ'), e(C.HOME['h1']), e(C.HOME['sub']),
         href('iletisim'), e(UI['free_survey']), ic('arrow'), href('urunler'), e(UI['explore_products']),
         e(UI['featured_kicker']), pdir(C.HERO_SLIDES[0]), e(first['title']), ic('arrow'),
         e(UI['prev']), ic('arrow-l'), e(UI['next']), ic('arrow'),
         '<div class="hdots">' + ''.join('<button type="button" aria-label="%s %d"></button>' % (e(UI['slide']), k + 1) for k in range(len(C.HERO_SLIDES))) + '</div>')

    icons = ['search', 'ruler', 'key', 'wrench']
    values = '<section class="values"><div class="wrap"><ul>'
    for k, (t, d) in enumerate(C.VALUES):
        values += '<li class="rv"><span class="vi">%s</span><div><h3>%s</h3><p>%s</p></div></li>' % (ic(icons[k]), e(t), e(d))
    values += '</ul></div></section>'

    chips = '<div class="chips" data-filter="#home-grid" role="group" aria-label="%s">' % e(UI['group_label'])
    chips += '<button type="button" class="chip" data-group="all" aria-pressed="true">%s</button>' % e(UI['all'])
    for g in GROUPS:
        chips += '<button type="button" class="chip" data-group="%s" aria-pressed="false">%s</button>' % (g['key'], e(g['short']))
    chips += '</div>'
    grid = '<div class="pgrid" id="home-grid">'
    for g in GROUPS:
        for s in g['items']:
            grid += card(s)
    grid += '</div>'
    products = ('<section class="sec alt" id="urunler"><div class="wrap">%s%s%s</div></section>'
                % (sec_head(UI['products_kicker'], UI['products_h'], UI['products_sub'], (href('urunler'), UI['view_all_products'])), chips, grid))

    areas = '<section class="sec"><div class="wrap">%s<div class="areas c5">' % sec_head(UI['areas_kicker'], UI['areas_h'])
    for a in C.AREAS:
        links = ''.join('<li><a href="%s">%s</a></li>' % (pdir(s), e(PRODUCTS[s]['nav'])) for s in a['links'])
        areas += '<div class="area rv"><h3>%s</h3><p>%s</p><ul>%s</ul></div>' % (e(a['title']), e(a['text']), links)
    areas += '</div></div></section>'

    process = '<section class="sec alt"><div class="wrap">%s%s</div></section>' % (sec_head(UI['process_kicker'], UI['process_h']), steps())
    faq_side = (
        '<aside class="side rv"><div class="sidecard"><h3>%s</h3><p>%s</p>'
        '<a class="tel" href="tel:%s">%s%s</a>'
        '<a class="btn btn-acc" href="%s" target="_blank" rel="noopener">%s %s</a></div></aside>'
    ) % (e(UI['faq_side_h']), e(UI['faq_side_p']), PHONE_TEL_E, ic('phone'), ph(), wa_link(wa_text()), ic('wa'), WA_LABEL_E)
    faq = '<section class="sec" id="sss"><div class="wrap">%s<div class="faqwrap">%s%s</div></div></section>' % (sec_head(UI['faq_kicker'], UI['faq_h']), faq_list(C.FAQ), faq_side)

    quote = (
        '<section class="sec dark" id="teklif"><div class="wrap"><div class="quote">'
        '<div class="rv"><span class="kick"><i></i>%s</span><h2>%s</h2><p class="sub">%s</p>%s</div>'
        '<div class="rv">%s</div></div></div></section>'
    ) % (e(UI['quote_kicker']), e(UI['quote_h']), e(UI['quote_sub']), contact_list(), quote_form('hq'))

    guides = '<section class="sec alt"><div class="wrap">%s<div class="gcards">' % sec_head(UI['guide_kicker'], UI['guide_h'], None, (href('rehber'), C.GUIDE_INDEX['h1']))
    for g in C.GUIDES:
        guides += ('<a class="gcard rv" href="%s"><span class="meta">%s · %s</span><h3>%s</h3><p>%s</p><span class="more">%s %s</span></a>'
                   % (gdir(g['slug']), e(UI['guide_kicker']), e(g['read']), e(g['title']), e(g['summary']), e(UI['read_more']), ic('arrow')))
    guides += '</div></div></section>'

    shell(href('index'), UI['home_title'], UI['home_desc'], hero + values + products + areas + process + faq + quote + guides, 'home',
          ld=[business_ld(), {'@type': 'WebSite', '@id': SITE_URL + '/#site', 'name': UI['site_name'], 'url': SITE_URL + '/'}])


def page_products_index():
    chips = '<div class="chips" data-filter="#all-grid" role="group" aria-label="%s">' % e(UI['group_label'])
    chips += '<button type="button" class="chip" data-group="all" aria-pressed="true">%s</button>' % e(UI['all'])
    for g in GROUPS:
        chips += '<button type="button" class="chip" data-group="%s" aria-pressed="false">%s</button>' % (g['key'], e(g['short']))
    chips += '</div>'
    body = (
        '<section class="phead"><div class="wrap">%s<h1>%s</h1><p class="lead">%s</p></div></section>'
        '<section class="sec"><div class="wrap">%s<div class="pgrid" id="all-grid">'
    ) % (crumb([(UI['breadcrumb_home'], href('index')), (UI['nav']['products'], None)]), e(UI['products_h']), e(UI['products_sub']), chips)
    for g in GROUPS:
        for s in g['items']:
            body += card(s)
    body += '</div></div></section>' + cta_band()
    shell(href('urunler'), UI['nav']['products'] + ' | ' + UI['site_name'], UI['products_sub'], body, 'products')


def profile_section(slug, p):
    """Ürün sayfasındaki "Profil kesiti" bölümü: 3B kesik görünüm + 2B kesit çizimi + renk açıklaması.
    Çizimler tools/profil_ciz.py ile üretilen, metin içermeyen SVG'lerdir; yazılar (başlık, altyazı, açıklama) içerikten gelir."""
    k = KESIT.get(slug)
    if not k:
        return ''
    figs = ''.join(
        '<figure><img src="kesit/%s-%s.svg?v=%s" alt="%s" width="800" height="600" loading="lazy" decoding="async">'
        '<figcaption>%s</figcaption></figure>' % (slug, v, k['v'][v], e('%s — %s' % (p['title'], UI[key])), e(UI[key]))
        for v, key in (('3b', 'profile_3d'), ('2b', 'profile_2d')))
    legend = ''.join('<li><i class="k-%s" aria-hidden="true"></i>%s</li>' % (x, e(UI['profile_k'][x])) for x in k['kinds'])
    return ('<section class="rv prof"><h2>%s</h2><p class="profnote">%s</p>'
            '<div class="profcard"><div class="profgrid">%s</div><ul class="proflegend">%s</ul></div></section>') % (
        e(UI['profile_h']), e(UI['profile_p']), figs, legend)


def page_product(slug):
    p = PRODUCTS[slug]
    g = group_obj(p['group'])
    hero = (
        '<section class="phero"><div class="wrap">%s<div class="grid"><div>'
        '<a class="pgroup" href="%s#%s"><i></i>%s</a><h1>%s</h1><p class="lead">%s</p>'
        '<div class="btns"><a class="btn btn-acc" href="%s" target="_blank" rel="noopener">%s %s</a>'
        '<a class="btn btn-line" href="#sss">%s</a></div></div>'
        '<div class="figure"><img src="%s" alt="%s" width="1200" height="900" fetchpriority="high">%s</div>'
        '</div></div></section>'
    ) % (crumb([(UI['breadcrumb_home'], href('index')), (UI['nav']['products'], href('urunler')), (p['nav'], None)]),
         href('urunler'), g['key'], e(g['short']), e(p['title']), e(p['lead']),
         wa_link(wa_text(slug)), ic('wa'), e(UI['free_survey']), e(UI['faq_short_h']),
         e(img_url(slug)), sample_alt(slug, p['title']), tag_html(slug))

    main = '<section class="what rv"><h2>%s</h2>%s</section>' % (e(UI['what_h']), ''.join('<p>%s</p>' % e(x) for x in p['what']))
    if p.get('states'):
        figs = ''.join(
            '<figure class="st"><img src="%s" alt="%s" width="1200" height="900" loading="lazy">'
            '<figcaption>%s</figcaption>%s</figure>'
            % (e(img_url('%s-%s' % (slug, k))), e(p['title'] + ' — ' + lbl), e(lbl), tag_html('%s-%s' % (slug, k))) for k, lbl in p['states'])
        main += '<section class="rv"><h2>%s</h2><div class="states">%s</div></section>' % (e(p['states_h']), figs)
    if p.get('table'):
        t = '<section class="rv"><div class="tablewrap"><table class="opt"><thead><tr>%s</tr></thead><tbody>' % ''.join('<th>%s</th>' % e(x) for x in UI['glass_cols'])
        for a, b, c in p['table']:
            t += '<tr><th scope="row">%s</th><td>%s</td><td>%s</td></tr>' % (e(a), e(b), e(c))
        t += '</tbody></table></div></section>'
        main += t
    main += profile_section(slug, p)
    main += '<section class="rv"><h2>%s</h2><ul class="feat">%s</ul></section>' % (
        e(UI['features_h']), ''.join('<li>%s<span>%s</span></li>' % (ic('check'), e(x)) for x in p['features']))
    main += '<section class="rv"><h2>%s</h2><div class="usechips">%s</div></section>' % (
        e(UI['uses_h']), ''.join('<span class="useChip">%s</span>' % e(x) for x in p['uses']))
    main += '<section class="rv"><h2>%s</h2><div class="tablewrap"><table class="opt kv"><tbody>%s</tbody></table></div><p class="sheetnote">%s</p></section>' % (
        e(UI['options_h']), ''.join('<tr><th scope="row">%s</th><td>%s</td></tr>' % (e(a), e(b)) for a, b in p['options']), e(UI['sheet_note']))
    main += '<section class="callout rv"><h2>%s</h2><ul>%s</ul></section>' % (
        e(UI['notes_h']), ''.join('<li>%s<span>%s</span></li>' % (ic('info'), e(x)) for x in p['notes']))
    main += '<section class="rv"><h2>%s</h2>%s</section>' % (e(UI['process_short_h']), steps(True))
    main += '<section id="sss"><h2 class="rv">%s</h2>%s</section>' % (e(UI['faq_short_h']), faq_list(p['faq']))

    side = (
        '<aside class="side"><div class="sidecard"><h3>%s</h3><p>%s</p>'
        '<a class="tel" href="tel:%s">%s%s</a>'
        '<a class="btn btn-acc" href="%s" target="_blank" rel="noopener">%s %s</a>'
        '<a class="btn btn-ghost" href="%s">%s</a></div>'
        '<div class="sidelist"><h3>%s</h3><ul>%s</ul></div></aside>'
    ) % (e(UI['free_survey']), e(UI['cta_p']), PHONE_TEL_E, ic('phone'), ph(),
         wa_link(wa_text(slug)), ic('wa'), WA_LABEL_E, href('iletisim') + '?sistem=' + slug + '#teklif', e(UI['quote']),
         e(g['title']), ''.join('<li><a href="%s"%s>%s</a></li>' % (pdir(s), ' aria-current="page"' if s == slug else '', e(PRODUCTS[s]['nav'])) for s in g['items']))

    related = '<section class="sec alt"><div class="wrap">%s<div class="pgrid c3">%s</div></div></section>' % (
        sec_head(UI['products_kicker'], UI['related_h']), ''.join(card(s) for s in p['related']))
    body = hero + '<div class="wrap pbody"><div class="pmain">%s</div>%s</div>' % (main, side) + related + cta_band(system=slug)
    shell(pdir(slug), p['seo_title'] + ' | ' + UI['site_name'], p['meta'], body, 'products', og_img=slug,
          ld=[{'@type': 'Service', 'name': p['title'], 'description': p['meta'], 'url': abs_url(pdir(slug)),
               'image': '%s/%s' % (SITE_URL, img_url(slug)), 'areaServed': {'@type': 'AdministrativeArea', 'name': 'Tekirdağ'},
               'provider': business_ld()}])


def page_about():
    A = C.ABOUT
    prin = '<ul class="prin">' + ''.join(
        '<li class="rv"><b>%02d</b><h3>%s</h3><p>%s</p></li>' % (i, e(t), e(d)) for i, (t, d) in enumerate(A['principles'], 1)) + '</ul>'
    groups = '<div class="areas c4">' + ''.join(
        '<div class="area rv"><h3>%s</h3><p>%s</p><ul>%s</ul></div>' % (
            e(g['title']), e(g['intro']),
            ''.join('<li><a href="%s">%s</a></li>' % (pdir(s), e(PRODUCTS[s]['nav'])) for s in g['items'][:3])) for g in GROUPS) + '</div>'
    body = (
        '<section class="phead"><div class="wrap">%s<h1>%s</h1><p class="lead">%s</p></div></section>'
        '<section class="sec"><div class="wrap"><div class="two rv">%s</div></div></section>'
        '<section class="sec alt"><div class="wrap">%s%s</div></section>'
        '<section class="sec"><div class="wrap">%s%s</div></section>'
        '<section class="sec alt"><div class="wrap">%s%s</div></section>'
    ) % (crumb([(UI['breadcrumb_home'], href('index')), (A['h1'], None)]), e(A['h1']), e(A['lead']),
         ''.join('<p>%s</p>' % e(x) for x in A['paras']),
         sec_head(UI['process_kicker'], A['principles_h']), prin,
         sec_head(UI['areas_kicker'], A['areas_h'], A['areas_p']), groups,
         sec_head(UI['process_kicker'], UI['process_h']), steps()) + cta_band()
    shell(href('kurumsal'), A['title'], A['desc'], body, 'about')


def jpeg_size(path):
    """JPEG başlığından (genişlik, yükseklik); dosya okunamazsa ya da JPEG değilse None. (Pillow gerekmez.)"""
    try:
        with open(path, 'rb') as f:
            if f.read(2) != b'\xff\xd8':
                return None
            while True:
                b = f.read(1)
                while b and b != b'\xff':
                    b = f.read(1)
                while b == b'\xff':
                    b = f.read(1)
                if not b:
                    return None
                m = b[0]
                if m == 0x01 or 0xD0 <= m <= 0xD8:             # uzunluk taşımayan işaretler
                    continue
                n = int.from_bytes(f.read(2), 'big')
                if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):    # SOFn: duyarlık, yükseklik, genişlik
                    seg = f.read(5)
                    return int.from_bytes(seg[3:5], 'big'), int.from_bytes(seg[1:3], 'big')
                f.seek(n - 2, 1)
    except (OSError, IndexError):
        return None


# ----------------------------------------------------------------- projeler
THUMB_EDGE = 720                   # proje küçük görselinin uzun kenarı (panel/images.py FIT_THUMB ile aynı)


def _img_path(fname):
    for d in (IMG_DIR, EXTRA_IMG_DIR):
        if d and os.path.isfile(os.path.join(d, fname)):
            return os.path.join(d, fname)
    return None


def load_projects():
    """Yayınlanacak projeler (sıralı). Her proje: id, başlık (bu dildeki; boşsa Türkçesi), fotoğraflar [(ad, genişlik, yükseklik)].
    Dosyası bulunmayan fotoğraf atlanır; fotoğrafı kalmayan proje yayınlanmaz (panel ve doğrulama da aynı kuralı uygular)."""
    try:
        doc = content.read_json(PROJECTS_FILE)
    except (OSError, ValueError):
        return []
    out = []
    for it in doc.get('items') or []:
        titles = it.get('title') or {}
        title = (titles.get(LANG) or '').strip() or (titles.get('tr') or '').strip()
        photos = []
        for ph in it.get('photos') or []:
            f = ph.get('f', '')
            if not re.fullmatch(r'p\d+-[0-9a-f]{8}', f) or not _img_path(f + '.jpg') or not _img_path(f + '-t.jpg'):
                continue
            w, h = int(ph.get('w') or 0), int(ph.get('h') or 0)
            if w <= 0 or h <= 0:
                w, h = jpeg_size(_img_path(f + '.jpg')) or (1086, 1448)
            photos.append((f, w, h))
        if title and photos:
            out.append({'id': int(it['id']), 'title': title, 'photos': photos})
    return out


def thumb_size(w, h):
    k = min(1.0, THUMB_EDGE / max(w, h))
    return max(1, round(w * k)), max(1, round(h * k))


def proj_href(pid):
    return href('proje-%d' % pid)


def project_card(n, p):
    """Genel bakış kartı: kapak fotoğrafı, sıra numarası, başlık ve «Projeyi incele» düğmesi (tüm kart tıklanır)."""
    P = C.PROJECTS
    f, w, h = p['photos'][0]
    tw, th = thumb_size(w, h)
    return (
        '<article class="pjc rv"><div class="pjc-ph"><img src="%s" width="%d" height="%d" alt=""%s decoding="async"></div>'
        '<span class="pjc-n" aria-hidden="true">%02d</span><span class="pjc-cnt">%s: %d</span>'
        '<div class="pjc-bd"><h2><a class="pjc-t" href="%s">%s</a></h2>'
        '<span class="pjc-go" aria-hidden="true">%s %s</span></div></article>'
    ) % (e('img/%s-t.jpg' % f), tw, th, '' if n <= 3 else ' loading="lazy"', n, e(P['photos']), len(p['photos']),
         proj_href(p['id']), e(p['title']), e(P['open']), ic('arrow'))


def lightbox_template():
    """Fotoğraf büyütme penceresi şablonu (site.js kopyalayıp <dialog> olarak açar; JS yoksa bağlantılar görseli doğrudan açar)."""
    return (
        '<template id="lb-tpl"><dialog class="lb" aria-label="">'
        '<button type="button" class="lb-b lb-x" data-lb-x aria-label="%s">%s</button>'
        '<button type="button" class="lb-b lb-p" data-lb-p aria-label="%s">%s</button>'
        '<button type="button" class="lb-b lb-n" data-lb-n aria-label="%s">%s</button>'
        '<figure><img alt=""><figcaption><b data-lb-t></b><span data-lb-c></span></figcaption></figure></dialog></template>'
    ) % (e(UI['close']), ic('x'), e(UI['prev']), ic('arrow-l'), e(UI['next']), ic('arrow'))


def page_projects():
    """Projeler: her projeye ayrı giriş kartı (genel bakış). Fotoğraflar her projenin kendi sayfasındadır."""
    P = C.PROJECTS
    plist = load_projects()
    cards = ''.join(project_card(n, p) for n, p in enumerate(plist, 1))
    grid = '<section class="sec pjc-sec"><div class="wrap"><div class="pjc-grid">%s</div></div></section>' % cards if cards else ''
    body = (
        '<section class="phead"><div class="wrap">%s<h1>%s</h1><p class="lead">%s</p></div></section>%s'
        '<section class="sec pj-end"><div class="wrap"><p class="pnote">%s</p></div></section>'
    ) % (crumb([(UI['breadcrumb_home'], href('index')), (P['h1'], None)]), e(P['h1']), e(P['intro']), grid, e(P['note']))
    body += cta_band()
    cover = plist[0]['photos'][0][0] if plist else None
    shell(href('projeler'), P['title'], P['meta'], body, 'projects', og_img=cover, og_size=plist[0]['photos'][0][1:] if plist else None)


def project_nav(k, plist):
    """Önceki / tüm projeler / sonraki bağlantıları."""
    P = C.PROJECTS
    prev = ('<a class="pj-pn" rel="prev" href="%s"><span class="k">%s %s</span><b>%s</b></a>'
            % (proj_href(plist[k - 1]['id']), ic('arrow-l'), e(P['prev']), e(plist[k - 1]['title']))) if k > 0 else '<span></span>'
    nxt = ('<a class="pj-pn nx" rel="next" href="%s"><span class="k">%s %s</span><b>%s</b></a>'
           % (proj_href(plist[k + 1]['id']), e(P['next']), ic('arrow'), e(plist[k + 1]['title']))) if k + 1 < len(plist) else '<span></span>'
    return ('<nav class="pj-nav" aria-label="%s">%s<a class="btn btn-line" href="%s">%s</a>%s</nav>'
            % (e(P['h1']), prev, href('projeler'), e(P['all']), nxt))


def page_project(k, plist):
    """Tek projenin fotoğraf sayfası: numara + başlık, fotoğraf mozaiği (tıklayınca büyür), önceki/sonraki proje."""
    P = C.PROJECTS
    p = plist[k]
    n = len(p['photos'])
    links = []
    for j, (f, w, h) in enumerate(p['photos'], 1):
        tw, th = thumb_size(w, h)
        links.append(
            '<a href="%s" data-lb data-w="%d" data-h="%d"><img src="%s" width="%d" height="%d" alt="%s"%s decoding="async"></a>' % (
                e('img/%s.jpg' % f), w, h, e('img/%s-t.jpg' % f), tw, th, e('%s (%d/%d)' % (p['title'], j, n)),
                ' fetchpriority="high"' if j == 1 else ('' if j <= 3 else ' loading="lazy"')))
    layout = 'pj-' + {1: 'n1', 2: 'n2', 4: 'n4'}.get(n, 'nf')
    body = (
        '<section class="phead"><div class="wrap">%s<div class="pj-hd"><span class="pj-n" aria-hidden="true">%02d</span><h1>%s</h1></div>'
        '<p class="lead">%s</p></div></section>'
        '<section class="sec pj-sec"><div class="wrap"><div class="pj-gal %s" data-gal data-t="%s">%s</div>%s</div></section>'
        '<section class="sec pj-end"><div class="wrap"><p class="pnote">%s</p></div></section>'
    ) % (crumb([(UI['breadcrumb_home'], href('index')), (P['h1'], href('projeler')), (p['title'], None)]), k + 1, e(p['title']),
         e(P['hint']), layout, e(p['title']), ''.join(links), project_nav(k, plist) if len(plist) > 1 else '', e(P['note']))
    body += cta_band() + lightbox_template()
    shell(proj_href(p['id']), p['title'] + ' | ' + UI['site_name'], p['title'] + ' — ' + P['detail_meta'], body, 'projects',
          og_img=p['photos'][0][0], og_size=p['photos'][0][1:])


def build_projects():
    plist = load_projects()
    page_projects()
    for k in range(len(plist)):
        page_project(k, plist)


def page_docs():
    D = C.DOCS
    icons = ['palette', 'list', 'book']
    cards = '<div class="dcards">' + ''.join(
        '<a class="dcard rv" href="%s"><span class="di">%s</span><h3>%s</h3><p>%s</p><span class="more">%s %s</span></a>' % (
            href(u.replace('.html', '')), ic(icons[i]), e(t), e(d), e(UI['open_page']), ic('arrow'))
        for i, (u, t, d) in enumerate(D['cards'])) + '</div>'
    body = (
        '<section class="phead"><div class="wrap">%s<h1>%s</h1><p class="lead">%s</p></div></section>'
        '<section class="sec"><div class="wrap">%s<div class="soon rv"><h3>%s</h3><p>%s</p></div></div></section>'
    ) % (crumb([(UI['breadcrumb_home'], href('index')), (D['h1'], None)]), e(D['h1']), e(D['lead']), cards, e(D['soon_h']), e(D['soon_p'])) + cta_band()
    shell(href('dokumanlar'), D['title'], D['desc'], body, 'docs')


def page_colors():
    K = C.COLORS
    sw = '<div class="swatches">' + ''.join(
        '<div class="sw rv"><i style="background:%s"></i><div><b>%s</b><span>%s</span></div></div>' % (h, e(code), e(name)) for code, name, h in K['swatches']) + '</div>'
    body = (
        '<section class="phead"><div class="wrap">%s<h1>%s</h1><p class="lead">%s</p></div></section>'
        '<section class="sec"><div class="wrap">%s<div class="notebox rv">%s</div></div></section>'
    ) % (crumb([(UI['breadcrumb_home'], href('index')), (C.DOCS['h1'], href('dokumanlar')), (K['h1'], None)]), e(K['h1']), e(K['lead']), sw, e(K['note'])) + cta_band()
    shell(href('renk-kartelasi'), K['title'], K['desc'], body, 'docs')


def page_survey():
    S = C.SURVEY
    lists = '<div class="checklist">' + ''.join(
        '<section class="cl"><h2>%s</h2><ul>%s</ul></section>' % (e(t), ''.join('<li>%s</li>' % e(x) for x in items)) for t, items in S['sections'])
    lists += '<section class="cl"><h2>%s</h2><div class="lines"><i></i><i></i><i></i><i></i></div></section></div>' % e(S['notes_h'])
    body = (
        '<section class="phead"><div class="wrap">%s<h1>%s</h1><p class="lead">%s</p>'
        '<div class="printbar"><button class="btn btn-ink" type="button" data-print>%s %s</button>'
        '<a class="btn btn-line" href="%s" target="_blank" rel="noopener">%s %s</a></div></div></section>'
        '<section class="sec"><div class="wrap">%s<p class="fnote" style="margin-top:22px">%s</p></div></section>'
    ) % (crumb([(UI['breadcrumb_home'], href('index')), (C.DOCS['h1'], href('dokumanlar')), (S['h1'], None)]), e(S['h1']), e(S['lead']),
         ic('print'), e(S['print_btn']), wa_link(), ic('wa'), WA_LABEL_E, lists, e(S['contact'])) + cta_band()
    shell(href('kesif-listesi'), S['title'], S['desc'], body, 'docs')


def render_blocks(blocks):
    out = ''
    for b in blocks:
        kind = b[0]
        if kind == 'p':
            out += '<p>%s</p>' % e(b[1])
        elif kind == 'h2':
            out += '<h2>%s</h2>' % e(b[1])
        elif kind == 'ul':
            out += '<ul>%s</ul>' % ''.join('<li>%s</li>' % e(x) for x in b[1])
        elif kind == 'table':
            rows = b[1]
            out += '<div class="tablewrap"><table class="opt"><thead><tr>%s</tr></thead><tbody>' % ''.join('<th>%s</th>' % e(x) for x in rows[0])
            for r in rows[1:]:
                out += '<tr><th scope="row">%s</th>%s</tr>' % (e(r[0]), ''.join('<td>%s</td>' % e(x) for x in r[1:]))
            out += '</tbody></table></div>'
    return out


def page_guide_index():
    G = C.GUIDE_INDEX
    cards = '<div class="gcards">' + ''.join(
        '<a class="gcard rv" href="%s"><span class="meta">%s · %s</span><h3>%s</h3><p>%s</p><span class="more">%s %s</span></a>' % (
            gdir(g['slug']), e(UI['guide_kicker']), e(g['read']), e(g['title']), e(g['summary']), e(UI['read_more']), ic('arrow'))
        for g in C.GUIDES) + '</div>'
    body = (
        '<section class="phead"><div class="wrap">%s<h1>%s</h1><p class="lead">%s</p></div></section>'
        '<section class="sec"><div class="wrap">%s</div></section>'
    ) % (crumb([(UI['breadcrumb_home'], href('index')), (G['h1'], None)]), e(G['h1']), e(G['lead']), cards) + cta_band()
    shell(href('rehber'), G['title'], G['desc'], body, 'guide')


def page_guide(g):
    rel = '<section class="sec alt"><div class="wrap">%s<div class="pgrid c3">%s</div></div></section>' % (
        sec_head(UI['products_kicker'], UI['related_h']), ''.join(card(s) for s in g['related']))
    body = (
        '<section class="phead"><div class="wrap">%s<h1>%s</h1><div class="ameta"><span>%s</span><span>%s</span></div></div></section>'
        '<article class="article wrap">%s</article>%s'
    ) % (crumb([(UI['breadcrumb_home'], href('index')), (C.GUIDE_INDEX['h1'], href('rehber')), (g['title'], None)]),
         e(g['title']), e(UI['guide_kicker']), e(g['read']), render_blocks(g['blocks']), rel) + cta_band()
    shell(gdir(g['slug']), g['title'] + ' | ' + UI['site_name'], g['desc'], body, 'guide',
          ld=[{'@type': 'Article', 'headline': g['title'], 'description': g['desc'], 'inLanguage': LANG, 'url': abs_url(gdir(g['slug'])),
               'author': {'@type': 'Organization', 'name': UI['site_name'], 'url': SITE_URL + '/'}}])


def page_contact():
    body = (
        '<section class="phead"><div class="wrap">%s<h1>%s</h1><p class="lead">%s</p></div></section>'
        '<section class="sec" id="teklif"><div class="wrap"><div class="cgrid"><div class="cinfo rv">'
        '<div class="box"><span class="ci">%s</span><div><small>%s</small><a href="tel:%s">%s</a></div></div>'
        '<div class="box"><span class="ci">%s</span><div><small>%s</small><a href="%s" target="_blank" rel="noopener">%s %s</a></div></div>'
        '<div class="box"><span class="ci">%s</span><div><small>%s</small><span class="v">%s</span>'
        '<a class="sub" href="%s" target="_blank" rel="noopener" style="color:var(--acc-d);font-size:14.5px;font-weight:700">%s →</a></div></div>'
        '</div><div class="rv">%s</div></div></div></section>'
    ) % (crumb([(UI['breadcrumb_home'], href('index')), (UI['nav']['contact'], None)]), e(UI['nav']['contact']), e(UI['quote_sub']),
         ic('phone'), e(UI['phone_label']), PHONE_TEL_E, ph(),
         ic('wa'), WA_LABEL_E, wa_link(), WA_LABEL_E, ph(),
         ic('pin'), e(UI['address_label']), e(C.ADDRESS), MAPS_E, e(UI['open_map']),
         quote_form('cq'))
    shell(href('iletisim'), UI['nav']['contact'] + ' | ' + UI['site_name'],
          '%s: %s · %s' % (UI['contact_meta'], C.PHONE_DISPLAY, C.ADDRESS), body, 'contact', ld=[business_ld()])


def page_404():
    body = ('<section class="nf"><div class="wrap"><h1>%s</h1><p>%s</p><a class="btn btn-ink" href="%s">%s</a></div></section>'
            % (e(UI['not_found_h']), e(UI['not_found_p']), href('index'), e(UI['back_home'])))
    shell('404.html' if LANG == 'tr' else PREFIX + '404.html', UI['not_found_h'] + ' | ' + UI['site_name'], UI['not_found_p'], body, noindex=True)


# ----------------------------------------------------------------- yazdır
def copy_static():
    os.makedirs(OUT, exist_ok=True)
    for fn in os.listdir(OUT):
        if fn.endswith('.html') or fn in ('sitemap.xml', 'robots.txt'):
            os.remove(os.path.join(OUT, fn))
    for f in ('site.css', 'site.js', 'favicon.ico', 'apple-touch-icon.png'):
        shutil.copy(os.path.join(HERE, 'static', f), OUT)
    ldst = os.path.join(OUT, 'logo')
    shutil.rmtree(ldst, ignore_errors=True)
    os.makedirs(ldst)
    for f in sorted(os.listdir(LOGO_DIR)):
        if f.endswith(('.webp', '.png')):
            shutil.copy(os.path.join(LOGO_DIR, f), ldst)
    kdst = os.path.join(OUT, 'kesit')
    shutil.rmtree(kdst, ignore_errors=True)
    if os.path.isdir(KESIT_DIR):
        os.makedirs(kdst)
        for f in sorted(os.listdir(KESIT_DIR)):
            if f.endswith('.svg'):
                shutil.copy(os.path.join(KESIT_DIR, f), kdst)
    imgs = IMG_DIR
    dst = os.path.join(OUT, 'img')
    if os.path.isdir(imgs):
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(imgs, dst)
    if EXTRA_IMG_DIR and os.path.isdir(EXTRA_IMG_DIR):
        os.makedirs(dst, exist_ok=True)
        for f in sorted(os.listdir(EXTRA_IMG_DIR)):
            if f.endswith('.jpg'):
                shutil.copy(os.path.join(EXTRA_IMG_DIR, f), dst)


def build_lang():
    page_home(); page_products_index()
    for s in PRODUCTS:
        page_product(s)
    page_about(); build_projects(); page_docs(); page_colors(); page_survey()
    page_guide_index()
    for g in C.GUIDES:
        page_guide(g)
    page_contact(); page_404()
    miss = getattr(C, '_MISSING', [])
    if miss:
        print('UYARI [%s]: %d metin çevrilmemiş' % (LANG, len(miss)))


def write_sitemap():
    """sitemap.xml (tüm diller, hreflang karşılıklarıyla) ve robots.txt. 404 sayfaları dışarıda kalır."""
    prefixes = [x['prefix'] for x in LANGS if x['prefix']]
    bases = sorted(f for f in os.listdir(OUT)
                   if f.endswith('.html') and f != '404.html' and not any(f.startswith(p) for p in prefixes))
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for base in bases:
        alts = ''.join('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (x['code'], html.escape(abs_url(x['prefix'] + base)))
                       for x in LANGS)
        alts += '<xhtml:link rel="alternate" hreflang="x-default" href="%s"/>' % html.escape(abs_url(base))
        for x in LANGS:
            lines.append('<url><loc>%s</loc>%s</url>' % (html.escape(abs_url(x['prefix'] + base)), alts))
    lines.append('</urlset>')
    with open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    with open(os.path.join(OUT, 'robots.txt'), 'w', encoding='utf-8') as f:
        f.write('User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n' % SITE_URL)


def main():
    explicit = any(not a.startswith('--') for a in sys.argv[1:])
    if not explicit:                                   # tüm diller
        import subprocess
        copy_static()
        for l in LANGS:
            subprocess.run([sys.executable, os.path.abspath(__file__), l['code'], '--keep'], check=True)
        if SITE_URL:
            write_sitemap()
        print('toplam', len([f for f in os.listdir(OUT) if f.endswith('.html')]), 'sayfa,', len(LANGS), 'dil')
        return
    if '--keep' not in sys.argv:
        copy_static()
    build_lang()
    print('ok', LANG, len([f for f in os.listdir(OUT) if f.startswith(PREFIX) and f.endswith('.html') and (PREFIX or not any(f.startswith(x['prefix']) for x in LANGS if x['prefix']))]), 'sayfa')


if __name__ == '__main__':
    main()
