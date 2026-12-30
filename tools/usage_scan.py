# -*- coding: utf-8 -*-
"""Hangi metinler gerçekten sayfalarda kullanılıyor? → seed/schema.json

Yöntem: her çevrilebilir metnin yerine benzersiz bir işaret (Q<dil>x<sıra>q) konur, site üretilir,
çıktıda hangi işaretlerin göründüğüne bakılır. Üreticide kullanılmayan (ölü) metinler panelde gösterilmez;
böylece sahibi etkisi olmayan bir alanı düzenleyip boşuna uğraşmaz.

Ayrıca her metnin hangi sayfalarda göründüğü kaydedilir (panelde "Nerede görünür?" için).
Çıktı biçimi:
  {"editable": ["/UI/skip", ...],      # düzenlenebilir yapraklar, veri sırasıyla
   "shared":   ["/UI/footer_copy"],    # tüm dillerde aynı olan, yine de düzenlenebilen alanlar
   "optional": ["/UI/footer_note"],    # boş bırakılabilen alanlar
   "pages":    {"/UI/skip": {"n": 186, "files": ["index.html", ...]}}}   # Türkçe sayfalar için
"""
import copy, json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'gen'))
from langs import CODES, LANGS         # noqa: E402
from content import TEXT_NS            # noqa: E402

# Çevrilmeyen (her dilde aynı kalan) değerler: marka adları, bağlantılar, dosya adları, renk kodları, teknik kimlikler.
KEEP_SET = {'ÇİZGİ', 'YAPI', 'Çizgi Yapı', '© 2026 Çizgi Yapı', 'WhatsApp', 'Çizgi Yapı · Tekirdağ'}
KEEP_RE = [re.compile(p) for p in (
    r'^[a-z0-9]+(?:[-_.][a-z0-9]+)*$',
    r'^#[0-9a-fA-F]{3,8}$',
    r'^RAL \d{4}$',
    r'^https?://',
    r'^[\w./-]+\.(?:html|jpg|png|svg|css|js)$',
)]


def translatable(s):
    """Metin çevrilecek bir cümle/söz mü? (Harf içermeyen, marka adı ya da teknik değer olanlar çevrilmez.)"""
    if s in KEEP_SET or not re.search(r'[^\W\d_]', s):
        return False
    return not any(r.match(s) for r in KEEP_RE)

SHARED_EXTRA = ['/UI/footer_copy']      # çevrilmez ama sahibi düzenleyebilsin (yıl değişimi gibi)
OPTIONAL = ['/UI/footer_note']          # boş bırakılırsa alt bilgideki not kalkar


def esc(k):
    return str(k).replace('~', '~0').replace('/', '~1')


def walk(o, path, out):
    if isinstance(o, str):
        out.append(('/' + '/'.join(esc(p) for p in path), path, o))
    elif isinstance(o, dict):
        for k, v in o.items():
            walk(v, path + [k], out)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, path + [i], out)


def setp(doc, path, val):
    for k in path[:-1]:
        doc = doc[k]
    doc[path[-1]] = val


def main():
    content = os.path.join(ROOT, 'seed', 'content')
    tr = json.load(open(os.path.join(content, 'tr.json'), encoding='utf-8'))
    leaves = []
    for name in TEXT_NS:
        walk(tr[name], [name], leaves)
    tmp = tempfile.mkdtemp(prefix='usage_')
    mdir, odir = os.path.join(tmp, 'content'), os.path.join(tmp, 'out')
    os.makedirs(mdir)
    idx_of = {}
    for lang in CODES:
        doc = json.load(open(os.path.join(content, lang + '.json'), encoding='utf-8'))
        for i, (ptr, path, val) in enumerate(leaves):
            idx_of[ptr] = i
            if translatable(val):
                setp(doc, path, 'Q%sx%dq' % (lang, i))
        json.dump(doc, open(os.path.join(mdir, lang + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    env = dict(os.environ, CONTENT_DIR=mdir, OUT_DIR=odir, SITE_URL='https://example.test',
               EXTRA_IMG_DIR=os.path.join(ROOT, 'seed', 'projects', 'img'))      # proje sayfaları (tohum projeler) de taransın
    subprocess.run([sys.executable, os.path.join(ROOT, 'gen', 'build.py')], env=env, check=True, stdout=subprocess.DEVNULL)

    pat = re.compile(r'q([a-z]{2})x(\d+)q', re.I)
    used_any, used_tr_pages = set(), {}
    prefixes = [x['prefix'] for x in LANGS if x['prefix']]
    for fn in sorted(os.listdir(odir)):
        if not fn.endswith('.html'):
            continue
        txt = open(os.path.join(odir, fn), encoding='utf-8').read()
        is_tr = not any(fn.startswith(p) for p in prefixes)
        for m in pat.finditer(txt):
            i = int(m.group(2))
            used_any.add(i)
            if is_tr and m.group(1).lower() == 'tr':
                used_tr_pages.setdefault(i, set()).add(fn)

    editable, pages = [], {}
    for i, (ptr, path, val) in enumerate(leaves):
        if translatable(val) and i in used_any:
            editable.append(ptr)
            files = sorted(used_tr_pages.get(i, []))
            pages[ptr] = {'n': len(files), 'files': files[:6]}
    shared = [p for p in SHARED_EXTRA if p in idx_of]
    for p in shared:
        if p not in editable:
            editable.append(p)
    # veri sırasını koru
    order = {ptr: i for i, (ptr, _, _) in enumerate(leaves)}
    editable.sort(key=lambda p: order[p])
    unused = [ptr for ptr, _, val in leaves if translatable(val) and order[ptr] not in used_any]
    schema = {'editable': editable, 'shared': shared, 'optional': OPTIONAL, 'pages': pages}
    with open(os.path.join(ROOT, 'seed', 'schema.json'), 'w', encoding='utf-8') as f:
        json.dump(schema, f, ensure_ascii=False, indent=1)
        f.write('\n')
    shutil.rmtree(tmp, ignore_errors=True)
    print('yaprak: %d | çevrilebilir: %d | düzenlenebilir (kullanılan): %d | kullanılmayan: %d' % (
        len(leaves), sum(1 for _, _, v in leaves if translatable(v)), len(editable), len(unused)))
    print('kullanılmayan örnekler:', unused[:12], '...' if len(unused) > 12 else '')


if __name__ == '__main__':
    main()
