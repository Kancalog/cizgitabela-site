# -*- coding: utf-8 -*-
"""Çeviri motoru.

Türkçe içerik (content_tr.py + content_products.py) tek kaynaktır. Çevrilecek her metne
i18n/source_tr.tsv içinde sabit bir numara verilir (yalnızca eklenir, numara değişmez).
Her dilin çevirisi i18n/<dil>/*.tsv dosyalarında "numara<TAB>çeviri" satırlarıdır.
namespace(dil) Türkçe yapıyı birebir kopyalar ve her metni çevirisiyle değiştirir; böylece
sayfa yapısı tüm dillerde aynı kalır. Çevirisi olmayan metin Türkçe kalır ve raporlanır.

Komutlar:
  python3 i18n.py sync            yeni/değişen Türkçe metinleri kayıt defterine ekler, yeni olanları listeler
  python3 i18n.py show A B        A..B numaralı kaynak metinleri yazdırır
  python3 i18n.py check [dil]     çevirisi eksik / fazla / bozuk olanları raporlar
"""
import os, re, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'i18n')
SRC = os.path.join(D, 'source_tr.tsv')
sys.path.insert(0, HERE)

TEXT_NS = ['UI', 'HOME', 'HERO_SLIDES', 'HERO_SUB', 'VALUES', 'GROUPS', 'AREAS', 'PROCESS', 'FAQ', 'ABOUT', 'PROJECTS',
           'DOCS', 'COLORS', 'SURVEY', 'GUIDE_INDEX', 'GUIDES', 'PRODUCTS']

# çevrilmeden aynen kalan metinler
KEEP_SET = {'ÇİZGİ', 'YAPI', 'Çizgi Yapı', '© 2026 Çizgi Yapı', 'WhatsApp', 'Çizgi Yapı · Tekirdağ'}
KEEP_RE = [re.compile(p) for p in (
    r'^[a-z0-9]+(?:[-_.][a-z0-9]+)*$',            # anahtar, adres (slug), simge adı
    r'^#[0-9a-fA-F]{3,8}$',                       # renk kodu
    r'^RAL \d{4}$',
    r'^https?://',
    r'^[\w./-]+\.(?:html|jpg|png|svg|css|js)$',
)]


def translatable(s):
    if s in KEEP_SET:
        return False
    if not re.search(r'[^\W\d_]', s):             # harf içermiyor (sayı, simge, yer tutucu)
        return False
    return not any(r.match(s) for r in KEEP_RE)


def esc(s):
    return s.replace('\\', '\\\\').replace('\n', '\\n').replace('\t', '\\t')


def unesc(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == '\\' and i + 1 < len(s):
            n = s[i + 1]
            if n == 'u' and re.match(r'[0-9a-fA-F]{4}$', s[i + 2:i + 6]):
                out.append(chr(int(s[i + 2:i + 6], 16))); i += 6
            else:
                out.append({'n': '\n', 't': '\t', '\\': '\\'}.get(n, n)); i += 2
        else:
            out.append(c); i += 1
    return ''.join(out)


def walk(o, fn):
    """Yapıyı koruyarak tüm metinleri fn ile dönüştürür (dict/list/tuple)."""
    if isinstance(o, str):
        return fn(o)
    if isinstance(o, dict):
        return {k: walk(v, fn) for k, v in o.items()}
    if isinstance(o, list):
        return [walk(v, fn) for v in o]
    if isinstance(o, tuple):
        return tuple(walk(v, fn) for v in o)
    return o


def tr_module():
    import content_tr
    return content_tr


def collect():
    """Türkçe yapıdaki çevrilebilir benzersiz metinler, ilk görünme sırasıyla."""
    TR = tr_module()
    seen, order = set(), []

    def see(s):
        if translatable(s) and s not in seen:
            seen.add(s); order.append(s)
        return s
    for name in TEXT_NS:
        walk(getattr(TR, name), see)
    return order


def load_registry():
    reg = {}
    if os.path.exists(SRC):
        for line in open(SRC, encoding='utf-8'):
            line = line.rstrip('\n')
            if not line or line.startswith('#'):
                continue
            i, _, t = line.partition('\t')
            reg[i] = unesc(t)
    return reg


def sync():
    os.makedirs(D, exist_ok=True)
    reg = load_registry()
    have = {t: i for i, t in reg.items()}
    nxt = max([int(i) for i in reg] + [0]) + 1
    new = []
    for s in collect():
        if s not in have:
            i = '%04d' % nxt; nxt += 1
            reg[i] = s; have[s] = i; new.append(i)
    with open(SRC, 'w', encoding='utf-8') as f:
        for i in sorted(reg):
            f.write('%s\t%s\n' % (i, esc(reg[i])))
    return new, reg


def load_lang(lang):
    out = {}
    for fn in sorted(glob.glob(os.path.join(D, lang, '*.tsv'))):
        for ln, line in enumerate(open(fn, encoding='utf-8'), 1):
            line = line.rstrip('\n')
            if not line or line.startswith('#'):
                continue
            m = re.match(r'^(\d{4})\s+(.+)$', line)
            if not m:
                print('UYARI: satır biçimi bozuk', fn, ln, line[:60]); continue
            out[m.group(1)] = unesc(m.group(2).strip())
    return out


def namespace(lang, report=True):
    from langs import BY, ADDRESS_SUFFIX, PHONE_INTL, PHONE_PLACEHOLDER_INTL
    TR = tr_module()
    reg = load_registry()
    by_text = {t: i for i, t in reg.items()}
    tm = load_lang(lang)
    missing = []

    def tx(s):
        if not translatable(s):
            return s
        i = by_text.get(s)
        if i is None or i not in tm or not tm[i].strip():
            missing.append(s); return s
        return tm[i]
    ns = {name: walk(getattr(TR, name), tx) for name in TEXT_NS}
    L = BY[lang]
    ns.update(LANG=lang, DIR=L['dir'], OG_LOCALE=L['og'], WA_NUMBER=TR.WA_NUMBER, PHONE_TEL=TR.PHONE_TEL, MAPS=TR.MAPS,
              PHONE_DISPLAY=TR.PHONE_DISPLAY if lang == 'tr' else PHONE_INTL,
              ADDRESS=TR.ADDRESS + ADDRESS_SUFFIX[lang])
    if lang != 'tr':
        ns['UI']['f_phone_ph'] = PHONE_PLACEHOLDER_INTL
    if report and missing:
        print('UYARI [%s]: %d metnin çevirisi yok (Türkçe kalacak): %s' % (lang, len(missing), ' | '.join(m[:40] for m in missing[:4])))
    ns['_MISSING'] = missing
    return ns


def check(lang):
    reg = load_registry()
    tm = load_lang(lang)
    cur = {t for t in collect()}
    by_text = {t: i for i, t in reg.items()}
    need = [by_text[t] for t in cur if t in by_text]
    lack = sorted(i for i in need if i not in tm or not tm[i].strip())
    extra = sorted(i for i in tm if i not in reg)
    bad = []
    for i in need:
        if i in tm and tm[i].strip():
            src, dst = reg[i], tm[i]
            # sayı dizileri (telefon, ölçü, yıl) ve marka adı korunmalı
            nums = lambda x: sorted(re.findall(r'\d+', x))
            src_n = src.replace('0541 264 35 50', '+90 541 264 35 50')
            if nums(src_n) != nums(dst):
                bad.append((i, 'sayılar farklı', src[:50], dst[:50]))
            if 'Çizgi Yapı' in src and 'Çizgi Yapı' not in dst and 'ÇİZGİ' not in dst:
                bad.append((i, 'marka adı yok', src[:50], dst[:50]))
    print('[%s] gerekli %d | çevrilmiş %d | eksik %d | kayıtta olmayan numara %d | şüpheli %d' % (lang, len(need), len(need) - len(lack), len(lack), len(extra), len(bad)))
    if lack:
        print('  eksik numaralar:', ' '.join(lack[:60]), '...' if len(lack) > 60 else '')
    if extra:
        print('  kayıtta olmayan:', ' '.join(extra[:30]))
    for b in bad[:25]:
        print('  ŞÜPHELİ', b)
    return lack, extra, bad


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'sync'
    if cmd == 'sync':
        new, reg = sync()
        print('kayıt: %d metin, yeni: %d' % (len(reg), len(new)))
    elif cmd == 'show':
        reg = load_registry()
        a, b = int(sys.argv[2]), int(sys.argv[3])
        for k in sorted(reg):
            if a <= int(k) <= b:
                print('%s\t%s' % (k, esc(reg[k])))
    elif cmd == 'check':
        from langs import CODES
        for l in ([sys.argv[2]] if len(sys.argv) > 2 else [c for c in CODES if c != 'tr']):
            check(l)
