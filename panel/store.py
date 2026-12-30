# -*- coding: utf-8 -*-
"""Panel veri katmanı: taslak içerik, çeviri durumu, görseller, ayarlar, derleme, yayın ve geri alma.

Düzen (DATA_DIR yalnızca panelin, SITE_DIR ise panel yazar / nginx okur):
  DATA_DIR/draft/{content/<dil>.json, settings.json, meta.json, img/*.jpg}   → düzenlenen taslak
  DATA_DIR/snapshots/<sürüm>/                                               → her yayının içerik kopyası (geri alma için)
  DATA_DIR/previews/<id>/                                                   → önizleme derlemeleri
  SITE_DIR/releases/<sürüm>/ ve SITE_DIR/current → releases/<sürüm>          → yayındaki site (göreli sembolik bağ, atomik)
"""
import os, re, io, sys, json, copy, time, shutil, hashlib, secrets, tempfile, threading, subprocess, zipfile, unicodedata
import datetime
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

import labels
import images as imgmod

LANGS = ['tr', 'en', 'de', 'ru', 'ro', 'ar']
LANG_NAMES = {'tr': 'Türkçe', 'en': 'English', 'de': 'Deutsch', 'ru': 'Русский', 'ro': 'Română', 'ar': 'العربية'}
TOKEN_TEL = '{{tel}}'
MAX_TEXT = 3000
KEEP_RELEASES = 15
KEEP_PREVIEWS = 3
MENU_ORDER = ['Sayfalar', 'Ürünler', 'Rehber yazıları', 'Ortak metinler']
RELEASE_RE = re.compile(r'^\d{8}-\d{6}-[0-9a-f]{4}$')
PREVIEW_RE = re.compile(r'^[0-9a-f]{10}$')
# Her yeni sürümde, yayınlanmamış değişiklik yoksa otomatik yapılan «Sistem» yayınının geçmişte görünen açıklaması
UPDATE_NOTE = 'Site yeni sürüme geçirildi (otomatik güncelleme)'
LEGACY_PROJECT_SLOT = re.compile(r'^proje-(\d+)-(\d+)$')  # eski sürümün sabit proje fotoğrafı alanları (yalnızca taşıma için)
PROJECT_PHOTO_RE = re.compile(r'^p(\d{1,6})-([0-9a-f]{8})$')   # panelden yönetilen proje fotoğrafı (dosya: <ad>.jpg ve <ad>-t.jpg)
PROJECT_FILE_RE = re.compile(r'^p\d{1,6}-[0-9a-f]{8}(-t)?\.jpg$')
MAX_PROJECTS = 30            # panelden eklenebilecek en çok proje
MAX_PROJECT_PHOTOS = 24      # bir projedeki en çok fotoğraf
MAX_TOTAL_PHOTOS = 200       # tüm projelerde toplam fotoğraf (her yayın bunların kopyasını taşır)


def _slot_order(x):
    """Görsel listesi sırası: önce ana sayfa kaydırıcısı, sonra ürünler."""
    if x['hero']:
        return (0, x['label'])
    return (1, x['label'])


MAPS_HOSTS = {'www.google.com', 'maps.google.com', 'google.com', 'www.google.com.tr', 'goo.gl', 'maps.app.goo.gl'}


class PanelError(Exception):
    def __init__(self, msg, status=400, **extra):
        super().__init__(msg)
        self.msg, self.status, self.extra = msg, status, extra


# ---------------------------------------------------------------------- yardımcılar
def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def h12(s):
    return hashlib.sha1(s.encode('utf-8')).hexdigest()[:12]


def log(*a):
    print('[panel]', *a, flush=True)


def template_fingerprint(app_root):
    """Site şablonunun parmak izi: üretici kodu + statik dosyalar (stil, logo, çizimler) + tohum metinler.
    Bir yayının kaydındaki parmak izi bugünküyle aynı değilse o yayın eski şablonla derlenmiştir (bkz. Store.startup)."""
    h = hashlib.sha256()
    for sub in ('gen', os.path.join('seed', 'content'), os.path.join('seed', 'schema.json')):
        base = os.path.join(app_root, sub)
        files = []
        if os.path.isfile(base):
            files = [base]
        else:
            for dp, dn, fn in os.walk(base):
                dn[:] = sorted(d for d in dn if d != '__pycache__')
                files += [os.path.join(dp, f) for f in sorted(fn) if not f.endswith('.pyc')]
        for fp in files:
            h.update(os.path.relpath(fp, app_root).replace(os.sep, '/').encode('utf-8') + b'\0')
            with open(fp, 'rb') as f:
                h.update(f.read())
            h.update(b'\0')
    return h.hexdigest()[:16]


def read_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def dump_json(o):
    return json.dumps(o, ensure_ascii=False, indent=1) + '\n'


def write_atomic(path, data, mode=None):
    if isinstance(data, str):
        data = data.encode('utf-8')
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix='.tmp-')
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if mode is not None:
            os.chmod(tmp, mode)
        else:
            os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def public_dir(path):
    """Dizini oluşturur ve herkesin okuyup içine girebileceği (755) yapar; site dizinini başka bir kullanıcıyla çalışan nginx okur."""
    os.makedirs(path, exist_ok=True)
    try:
        os.chmod(path, 0o755)
    except OSError:
        pass


def normalize_tree(path):
    """Yayına giren klasörde dizinler 755, dosyalar 644 olsun (umask ne olursa olsun)."""
    for dp, _dn, fn in os.walk(path):
        os.chmod(dp, 0o755)
        for f in fn:
            fp = os.path.join(dp, f)
            if not os.path.islink(fp):
                os.chmod(fp, 0o644)


def get_value(doc, toks):
    o = doc
    try:
        for t in toks:
            o = o[int(t)] if isinstance(o, list) else o[t]
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    return o


def set_value(doc, toks, val):
    o = doc
    for t in toks[:-1]:
        o = o[int(t)] if isinstance(o, list) else o[t]
    last = toks[-1]
    if isinstance(o, list):
        o[int(last)] = val
    else:
        o[last] = val


def add_missing(doc, seed, base, added):
    """Tohumda olup belgede bulunmayan SÖZLÜK anahtarlarını belgeye ekler (yerinde); var olan değerlere ve listelere dokunmaz.
    Eklenen her metin yaprağının işaretçisi (JSON pointer) `added` kümesine yazılır. Değişiklik olduysa True döner."""
    if not (isinstance(doc, dict) and isinstance(seed, dict)):
        return False
    changed = False
    for k, v in seed.items():
        if k not in doc:
            doc[k] = copy.deepcopy(v)
            leaf_ptrs(v, base + [k], added)
            changed = True
        elif add_missing(doc[k], v, base + [k], added):
            changed = True
    return changed


def leaf_ptrs(v, toks, out):
    if isinstance(v, dict):
        for k, x in v.items():
            leaf_ptrs(x, toks + [k], out)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            leaf_ptrs(x, toks + [i], out)
    elif isinstance(v, str):
        out.add(labels.make_ptr(toks))


def replace_in_strings(o, pairs):
    """Belgedeki (iç içe sözlük/liste) tüm metinlerde (eski, yeni) sözcük çiftlerini yerinde değiştirir; anahtarlara dokunmaz.
    Değişen metin sayısını döndürür."""
    n = 0
    for k, v in list(o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else ()):
        if isinstance(v, str):
            s = v
            for old, new in pairs:
                s = s.replace(old, new)
            if s != v:
                o[k] = s
                n += 1
        else:
            n += replace_in_strings(v, pairs)
    return n


def fold(s):
    """Arama için: büyük/küçük harf ve aksan duyarsız (ı/İ/i, ş/s, ğ/g ... aynı sayılır)."""
    s = unicodedata.normalize('NFKD', s.replace('ı', 'i'))
    return ''.join(c for c in s if not unicodedata.combining(c)).lower()


def new_release_id():
    return time.strftime('%Y%m%d-%H%M%S', time.gmtime()) + '-' + secrets.token_hex(2)


def parse_phone(raw):
    """Serbest biçimli telefonu (display, intl, tel, digits) üçlüsüne çevirir; geçersizse PanelError."""
    raw = (raw or '').strip() if isinstance(raw, str) else ''
    if not re.fullmatch(r'[0-9+()\s.-]{7,30}', raw):
        raise PanelError('Telefon yalnızca rakam, boşluk, +, (, ), - ve nokta içerebilir.')
    d = re.sub(r'\D', '', raw)
    if raw.startswith('+') or d.startswith('00'):
        intl = d[2:] if d.startswith('00') and not raw.startswith('+') else d
    elif d.startswith('0') and len(d) == 11:
        intl = '90' + d[1:]
    elif len(d) == 10 and d[0] in '2345':
        intl = '90' + d
    elif d.startswith('90') and len(d) == 12:
        intl = d
    else:
        raise PanelError('Telefonu 0541 264 35 50 gibi (11 haneli) ya da +90 ile uluslararası biçimde yazın.')
    if not 8 <= len(intl) <= 15:
        raise PanelError('Telefon numarasının hane sayısı geçersiz.')
    if intl.startswith('90') and len(intl) == 12:
        n = intl[2:]
        return ('0%s %s %s %s' % (n[:3], n[3:6], n[6:8], n[8:10]),
                '+90 %s %s %s %s' % (n[:3], n[3:6], n[6:8], n[8:10]), '+' + intl, intl)
    return '+' + intl, '+' + intl, '+' + intl, intl


def check_maps(url):
    if not isinstance(url, str) or not url.strip():
        raise PanelError('Harita bağlantısı boş olamaz.')
    url = url.strip()
    if len(url) > 800 or re.search(r'[\s"\'<>\\]', url):
        raise PanelError('Harita bağlantısı geçersiz (boşluk ya da özel karakter içeriyor).')
    u = urlsplit(url)
    ok_host = u.hostname in MAPS_HOSTS
    ok_path = (u.hostname in ('goo.gl', 'maps.app.goo.gl')) or u.path.startswith('/maps') or u.hostname == 'maps.google.com'
    if u.scheme != 'https' or not ok_host or not ok_path:
        raise PanelError('Harita bağlantısı bir Google Haritalar adresi (https://www.google.com/maps/… ya da https://maps.app.goo.gl/…) olmalı.')
    return url


# ---------------------------------------------------------------------- ana sınıf
class Store:
    def __init__(self, data_dir, site_dir, app_root, public_url):
        self.data, self.site, self.root = data_dir, site_dir, app_root
        self.public_url = public_url.rstrip('/')
        self.seed = os.path.join(app_root, 'seed')
        self.draft = os.path.join(data_dir, 'draft')
        self.cdir = os.path.join(self.draft, 'content')
        self.sfile = os.path.join(self.draft, 'settings.json')
        self.mfile = os.path.join(self.draft, 'meta.json')
        self.imgdir = os.path.join(self.draft, 'img')
        self.pfile = os.path.join(self.draft, 'projects.json')
        self.relfile = os.path.join(data_dir, 'releases.json')
        self.lock = threading.RLock()
        self.build_lock = threading.Lock()
        self.schema = read_json(os.path.join(self.seed, 'schema.json'))
        self.expected = read_json(os.path.join(self.seed, 'expected.json'))
        self.editable = self.schema['editable']
        self.editable_set = set(self.editable)
        self.shared = set(self.schema.get('shared') or [])
        up = os.path.join(self.seed, 'upgrades.json')
        self.upgrades = read_json(up) if os.path.isfile(up) else {}
        fx = os.path.join(self.seed, 'text_fixes.json')
        self.text_fixes = read_json(fx) if os.path.isfile(fx) else []
        self.optional = set(self.schema.get('optional') or [])
        self.pages = self.schema.get('pages') or {}
        seed_img = os.path.join(self.seed, 'img')
        self.slots = sorted(f[:-4] for f in os.listdir(seed_img) if f.endswith('.jpg'))
        self.slot_size = {}
        from PIL import Image
        for n in self.slots:
            with Image.open(os.path.join(seed_img, n + '.jpg')) as im:
                self.slot_size[n] = im.size
        self._cache = {}
        self._index_cache = None
        self.audit = lambda *a, **k: None          # app.py bağlar
        self._tpl = None

    def template_id(self):
        if self._tpl is None:
            self._tpl = template_fingerprint(self.root)
        return self._tpl

    # ------------------------------------------------------------------ kurulum / tohum
    def ensure_seeded(self):
        with self.lock:
            if os.path.isfile(self.sfile) and os.path.isdir(self.cdir) and os.path.isfile(self.mfile):
                return False
            tmp = self.draft + '.new'
            shutil.rmtree(tmp, ignore_errors=True)
            shutil.rmtree(self.draft, ignore_errors=True)
            os.makedirs(tmp)
            shutil.copytree(os.path.join(self.seed, 'content'), os.path.join(tmp, 'content'))
            shutil.copy(os.path.join(self.seed, 'settings.json'), os.path.join(tmp, 'settings.json'))
            shutil.copytree(os.path.join(self.seed, 'img'), os.path.join(tmp, 'img'))
            sproj = os.path.join(self.seed, 'projects')                        # projeler: tohum projeler ve fotoğrafları taslağa gelir
            shutil.copy(os.path.join(sproj, 'projects.json'), os.path.join(tmp, 'projects.json'))
            for fn in sorted(os.listdir(os.path.join(sproj, 'img'))):
                shutil.copy(os.path.join(sproj, 'img', fn), os.path.join(tmp, 'img', fn))
            tr = read_json(os.path.join(tmp, 'content', 'tr.json'))
            th = {l: {p: h12(get_value(tr, labels.tokens(p))) for p in self.editable} for l in LANGS[1:]}
            write_atomic(os.path.join(tmp, 'meta.json'), dump_json({'th': th, 'rev': 0, 'seeded': now_iso()}))
            os.replace(tmp, self.draft)
            self._cache.clear()
            log('taslak içerik tohumdan oluşturuldu')
            return True

    def migrate(self):
        """Yeni sürümle gelen metin alanlarını MEVCUT taslağa ekler; kullanıcının düzenlemelerine dokunmaz.
        1) Tohumda olup taslakta olmayan sözlük anahtarları (ör. yeni bir başlık) tohumdan kopyalanır.
        2) Çeviri durumunda (meta.th) kaydı bulunmayan alanlar, çevirisi doluysa 'güncel' sayılır (tohum çevirileri zaten
           Türkçesiyle birlikte gelir; ilk kurulumda da böyle yapılır). Kullanıcı bir çeviriyi boşaltmışsa kaydı '' olarak
           durur ve dokunulmaz. İşlem tekrar çalıştırılabilir: yapılacak bir şey yoksa hiçbir dosyayı yazmaz.
        Eklenen alan sayısını döndürür."""
        with self.lock:
            added_n, docs, th_new = 0, {}, False
            added_n += self._add_missing_images()
            added_n += self._migrate_projects()
            meta = copy.deepcopy(self.meta())
            th = meta.setdefault('th', {})
            for l in LANGS:
                path = os.path.join(self.cdir, l + '.json')
                doc = copy.deepcopy(self.doc(l))
                added = set()
                if add_missing(doc, read_json(os.path.join(self.seed, 'content', l + '.json')), [], added):
                    docs[l] = doc
                    added_n += len(added)
            # 3) Varsayılanı değişen metinler: yalnızca sahibi hiç dokunmamışsa (hâlâ eski varsayılan) ve bir kez yükseltilir.
            #    Kayıt iki biçimde olabilir: [eski, yeni] (yalnızca Türkçe; çeviriler geçerliliğini korur) ya da
            #    {dil: [eski, yeni], ...} (her dil kendi eski metniyle karşılaştırılır; sahibin değiştirdiği dile dokunulmaz).
            done = meta.setdefault('upgraded', [])
            for p, spec in self.upgrades.items():
                if p in done:
                    continue
                done.append(p)
                th_new = True
                only_tr = isinstance(spec, list)
                per = {'tr': spec} if only_tr else spec
                toks = labels.tokens(p)
                changed = set()
                for lang, (old, new) in per.items():
                    doc = docs.get(lang) or copy.deepcopy(self.doc(lang))
                    if get_value(doc, toks) != old:
                        continue
                    set_value(doc, toks, new)
                    docs[lang] = doc
                    changed.add(lang)
                    added_n += 1
                if 'tr' in changed:
                    old_tr, new_tr = per['tr']
                    for l in LANGS[1:]:                  # çeviriler geçerliliğini korur
                        if th.get(l, {}).get(p) == h12(old_tr) and (only_tr or l in changed):
                            th[l][p] = h12(new_tr)
            # 4) Sözcük düzeltmeleri (seed/text_fixes.json, ör. İngilizce metinde façade → facade): her düzeltme bir kez, ilgili dilin
            #    TÜM metinlerinde yalnızca belirtilen sözcük biçimlerini değiştirir; cümlenin geri kalanına dokunmaz, çeviri durumu
            #    (meta.th) değişmez. Uygulandı kaydı meta.json'dadır; yayın anlık görüntüsüyle birlikte saklandığı için eski bir
            #    sürüme geri dönüldüğünde (rollback → migrate) düzeltme o içeriğe yeniden uygulanır.
            fixed = meta.setdefault('fixes', [])
            for fx in self.text_fixes:
                if fx['id'] in fixed:
                    continue
                fixed.append(fx['id'])
                th_new = True
                doc = docs.get(fx['lang']) or copy.deepcopy(self.doc(fx['lang']))
                n = replace_in_strings(doc, fx['replace'])
                if n:
                    docs[fx['lang']] = doc
                    added_n += n
            for l, d in docs.items():
                write_atomic(os.path.join(self.cdir, l + '.json'), dump_json(d))
            if docs:
                self._index_cache = None
            tr = docs.get('tr') or self.doc('tr')
            for l in LANGS[1:]:
                cur = docs.get(l) or self.doc(l)
                thl = th.setdefault(l, {})
                for p in self.editable:
                    if p in thl:
                        continue
                    v = get_value(cur, labels.tokens(p))
                    if isinstance(v, str) and v.strip():
                        thl[p] = h12(get_value(tr, labels.tokens(p)) or '')
                        th_new = True
            if docs or th_new:
                meta['rev'] = int(meta.get('rev', 0)) + 1
                write_atomic(self.mfile, dump_json(meta))
                log('taslak yeni sürümün metinleriyle tamamlandı (%d alan)' % added_n)
            self._sweep_project_files()
            return added_n

    def _add_missing_images(self):
        """Yeni sürümle gelen görsel alanlarının (seed/img) tohum görselini taslağa kopyalar (ör. proje fotoğrafları).
        Var olan görsellere (sahibin yüklediklerine dahil) dokunmaz; eski bir sürüme dönüldüğünde de eksikler tamamlanır."""
        n = 0
        os.makedirs(self.imgdir, exist_ok=True)
        for name in self.slots:
            dst = os.path.join(self.imgdir, name + '.jpg')
            if not os.path.isfile(dst):
                shutil.copy(os.path.join(self.seed, 'img', name + '.jpg'), os.path.join(self.imgdir, '.tmp-' + name))
                os.replace(os.path.join(self.imgdir, '.tmp-' + name), dst)
                n += 1
        if n:
            log('taslağa %d yeni görsel eklendi' % n)
        return n

    # ------------------------------------------------------------------ projeler (panelden eklenir / silinir)
    def projects_doc(self):
        """Taslaktaki proje listesi: {'next_id': n, 'items': [{'id', 'title': {dil: metin}, 'photos': [{'f', 'w', 'h'}]}]}.
        Dosya henüz yoksa (ilk açılıştan önce) boş liste döner. Dönen nesne önbellektedir; değiştirmeden önce kopyalanmalıdır."""
        try:
            return self._read_cached(self.pfile)
        except (OSError, ValueError):
            return {'next_id': 1, 'items': []}

    def _save_projects(self, doc):
        write_atomic(self.pfile, dump_json(doc))

    def _write_img(self, name, data):
        write_atomic(os.path.join(self.imgdir, name), data)

    def _copy_into_draft(self, src, name):
        dst = os.path.join(self.imgdir, name)
        if os.path.isfile(dst):
            return False
        tmp = os.path.join(self.imgdir, '.tmp-' + name)
        shutil.copy(src, tmp)
        os.replace(tmp, dst)
        return True

    def _migrate_projects(self):
        """Projeler panelden yönetilir (draft/projects.json). Dosya yoksa (ilk kez yeni sürüme geçiş ya da eski sürüme dönüşten sonra)
        tohum projelerle oluşturulur: başlıklar, taslakta (eski «Proje başlıkları» alanında) sahibinin yazdığı varsa o, yoksa tohumdan;
        eski sürümde sahibin panelden değiştirdiği sabit proje fotoğrafları da ilgili projenin sonuna eklenir. Sonra eski sabit
        alanlar (proje-N-K) temizlenir. Tekrar çalıştırılabilir. Oluşturulan proje + fotoğraf sayısını döndürür."""
        n = 0
        os.makedirs(self.imgdir, exist_ok=True)
        if not os.path.isfile(self.pfile):
            seed_doc = read_json(os.path.join(self.seed, 'projects', 'projects.json'))
            simg = os.path.join(self.seed, 'projects', 'img')
            legacy = {}
            for l in LANGS:
                try:
                    legacy[l] = (self.doc(l).get('PROJECTS') or {}).get('items')
                except (OSError, ValueError):
                    legacy[l] = None
            doc = {'next_id': int(seed_doc['next_id']), 'items': []}
            for i, it in enumerate(seed_doc['items']):
                title = {}
                for l in LANGS:
                    cur = legacy[l]
                    v = cur[i].strip() if isinstance(cur, list) and i < len(cur) and isinstance(cur[i], str) else ''
                    title[l] = v or (it['title'].get(l) or '')
                photos = []
                for ph in it['photos']:
                    for suf in ('.jpg', '-t.jpg'):
                        self._copy_into_draft(os.path.join(simg, ph['f'] + suf), ph['f'] + suf)
                    photos.append({'f': ph['f'], 'w': int(ph['w']), 'h': int(ph['h'])})
                    n += 1
                doc['items'].append({'id': int(it['id']), 'title': title, 'photos': photos})
                n += 1
            # eski sürümde sahibinin panelden yüklediği sabit proje fotoğrafları (proje-N-K) kaybolmasın
            vers = ((self.settings().get('images') or {}).get('versions')) or {}
            custom = sorted((int(m.group(1)), int(m.group(2)), nm) for nm in vers for m in [LEGACY_PROJECT_SLOT.match(nm)] if m)
            for pn, _k, nm in custom:
                proj = next((x for x in doc['items'] if x['id'] == pn), None)
                src = os.path.join(self.imgdir, nm + '.jpg')
                if proj is None or not os.path.isfile(src) or len(proj['photos']) >= MAX_PROJECT_PHOTOS:
                    continue
                try:
                    with open(src, 'rb') as fh:
                        full, thumb, (w, h), _src, _warn = imgmod.process_fit(fh.read())
                except Exception as ex:                       # tek bir bozuk dosya geçişi durdurmasın
                    log('eski proje fotoğrafı taşınamadı:', nm, repr(ex))
                    continue
                f = 'p%d-%s' % (pn, secrets.token_hex(4))
                self._write_img(f + '.jpg', full)
                self._write_img(f + '-t.jpg', thumb)
                proj['photos'].append({'f': f, 'w': w, 'h': h})
                n += 1
            self._save_projects(doc)
            self._cache.pop(self.pfile, None)
            log('projeler tohumdan oluşturuldu (%d kayıt)' % n)
        self._drop_legacy_project_slots()
        return n

    def _drop_legacy_project_slots(self):
        """Eski sürümün sabit proje görsel alanlarını (proje-N-K) taslaktan ve ayarlardan kaldırır."""
        try:
            for fn in os.listdir(self.imgdir):
                m = LEGACY_PROJECT_SLOT.match(fn[:-4]) if fn.endswith('.jpg') else None
                if m:
                    os.unlink(os.path.join(self.imgdir, fn))
        except OSError:
            pass
        s = self.settings()
        im = s.get('images') or {}
        vers, real = im.get('versions') or {}, im.get('real') or []
        if any(LEGACY_PROJECT_SLOT.match(k) for k in vers) or any(LEGACY_PROJECT_SLOT.match(k) for k in real):
            s = copy.deepcopy(s)
            im = s['images']
            im['versions'] = {k: v for k, v in vers.items() if not LEGACY_PROJECT_SLOT.match(k)}
            im['real'] = [k for k in real if not LEGACY_PROJECT_SLOT.match(k)]
            write_atomic(self.sfile, dump_json(s))

    def _prune_missing_project_photos(self):
        try:
            doc = copy.deepcopy(self._read_cached(self.pfile))
        except (OSError, ValueError):
            return
        changed = False
        for it in doc.get('items') or []:
            keep = [ph for ph in it.get('photos') or []
                    if os.path.isfile(os.path.join(self.imgdir, ph['f'] + '.jpg')) and os.path.isfile(os.path.join(self.imgdir, ph['f'] + '-t.jpg'))]
            if len(keep) != len(it.get('photos') or []):
                it['photos'] = keep
                changed = True
        if changed:
            self._save_projects(doc)

    def _sweep_project_files(self):
        """Hiçbir projenin kullanmadığı proje fotoğrafı dosyalarını (yarım kalmış yükleme, geri alma artığı) siler."""
        try:
            doc = self._read_cached(self.pfile)
        except (OSError, ValueError):
            return
        keep = set()
        for it in doc.get('items') or []:
            for ph in it.get('photos') or []:
                keep.add(ph['f'] + '.jpg')
                keep.add(ph['f'] + '-t.jpg')
        try:
            names = os.listdir(self.imgdir)
        except OSError:
            return
        for fn in names:
            if PROJECT_FILE_RE.match(fn) and fn not in keep:
                try:
                    os.unlink(os.path.join(self.imgdir, fn))
                except OSError:
                    pass

    # ------------------------------------------------------------------ proje yönetimi (panel)
    @staticmethod
    def _pid(pid):
        try:
            return int(pid)
        except (TypeError, ValueError):
            raise PanelError('Proje bulunamadı.', 404)

    @staticmethod
    def _find_project(doc, pid):
        for it in doc.get('items') or []:
            if it['id'] == pid:
                return it
        raise PanelError('Proje bulunamadı.', 404)

    @staticmethod
    def _clean_titles(titles):
        if not isinstance(titles, dict):
            raise PanelError('Geçersiz istek.')
        out, errors = {}, {}
        for l in LANGS:
            v = titles.get(l)
            if v is None:
                v = ''
            if not isinstance(v, str):
                errors[l] = 'Geçersiz başlık.'
                continue
            v = re.sub(r'\s+', ' ', v.strip())
            if re.search(r'[<>{}\x00-\x1f\x7f]', v):
                errors[l] = 'Başlık <, >, { } karakterlerini içermemeli.'
            elif l == 'tr' and not 2 <= len(v) <= 80:
                errors[l] = 'Türkçe başlık 2–80 karakter olmalı.'
            elif v and not 2 <= len(v) <= 80:
                errors[l] = 'Başlık 2–80 karakter olmalı (boş bırakırsanız Türkçe başlık gösterilir).'
            out[l] = v
        if errors:
            raise PanelError('Başlık kaydedilemedi.', 422, fields=errors)
        return out

    def projects_view(self):
        doc = self.projects_doc()
        items = []
        for it in doc.get('items') or []:
            items.append({'id': it['id'], 'title': {l: ((it.get('title') or {}).get(l) or '') for l in LANGS},
                          'photos': [{'f': ph['f'], 'w': ph['w'], 'h': ph['h']} for ph in it.get('photos') or []]})
        return {'items': items, 'langs': [{'code': l, 'name': LANG_NAMES[l]} for l in LANGS],
                'limits': {'projects': MAX_PROJECTS, 'photos': MAX_PROJECT_PHOTOS, 'total': MAX_TOTAL_PHOTOS},
                'total_photos': sum(len(i['photos']) for i in items)}

    def project_create(self, titles, who, ip=''):
        titles = self._clean_titles(titles)
        with self.lock:
            doc = copy.deepcopy(self.projects_doc())
            doc.setdefault('items', [])
            if len(doc['items']) >= MAX_PROJECTS:
                raise PanelError('En fazla %d proje eklenebilir.' % MAX_PROJECTS, 409)
            pid = max(int(doc.get('next_id') or 1), max([it['id'] for it in doc['items']] or [0]) + 1)
            doc['next_id'] = pid + 1
            doc['items'].append({'id': pid, 'title': titles, 'photos': []})
            self._save_projects(doc)
        self.audit(who, 'proje-ekle', '%d %s' % (pid, titles['tr'][:60]), ip)
        return {'id': pid}

    def project_update(self, pid, titles, who, ip=''):
        pid = self._pid(pid)
        titles = self._clean_titles(titles)
        with self.lock:
            doc = copy.deepcopy(self.projects_doc())
            self._find_project(doc, pid)['title'] = titles
            self._save_projects(doc)
        self.audit(who, 'proje-başlık', '%d %s' % (pid, titles['tr'][:60]), ip)

    def _remove_photo_files(self, photos):
        for ph in photos:
            for suf in ('.jpg', '-t.jpg'):
                try:
                    os.unlink(os.path.join(self.imgdir, ph['f'] + suf))
                except OSError:
                    pass

    def project_delete(self, pid, who, ip=''):
        pid = self._pid(pid)
        with self.lock:
            doc = copy.deepcopy(self.projects_doc())
            proj = self._find_project(doc, pid)
            doc['items'] = [it for it in doc['items'] if it['id'] != pid]
            self._save_projects(doc)
            self._remove_photo_files(proj.get('photos') or [])      # yayınlanmış sürümler kendi kopyasını taşır
        self.audit(who, 'proje-sil', '%d %s (%d fotoğraf)' % (pid, ((proj.get('title') or {}).get('tr') or '')[:60], len(proj.get('photos') or [])), ip)

    def projects_reorder(self, order, who, ip=''):
        with self.lock:
            doc = copy.deepcopy(self.projects_doc())
            ids = [it['id'] for it in doc['items']]
            if (not isinstance(order, list) or not all(isinstance(i, int) and not isinstance(i, bool) for i in order)
                    or sorted(order) != sorted(ids) or len(set(order)) != len(order)):
                raise PanelError('Sıralama geçersiz; sayfayı yenileyip tekrar deneyin.', 409)
            by = {it['id']: it for it in doc['items']}
            doc['items'] = [by[i] for i in order]
            self._save_projects(doc)
        self.audit(who, 'proje-sıra', ','.join(str(i) for i in order), ip)

    def photo_add(self, pid, data, who, ip=''):
        pid = self._pid(pid)
        try:
            full, thumb, (w, h), src, warn = imgmod.process_fit(data)
        except imgmod.ImageError as e:
            raise PanelError(e.msg, e.status)
        with self.lock:
            doc = copy.deepcopy(self.projects_doc())
            proj = self._find_project(doc, pid)
            if len(proj['photos']) >= MAX_PROJECT_PHOTOS:
                raise PanelError('Bir projeye en fazla %d fotoğraf eklenebilir.' % MAX_PROJECT_PHOTOS, 409)
            if sum(len(it['photos']) for it in doc['items']) >= MAX_TOTAL_PHOTOS:
                raise PanelError('Toplam fotoğraf sınırına (%d) ulaşıldı; kullanmadığınız fotoğrafları silin.' % MAX_TOTAL_PHOTOS, 409)
            f = 'p%d-%s' % (pid, secrets.token_hex(4))
            try:
                self._write_img(f + '.jpg', full)
                self._write_img(f + '-t.jpg', thumb)
                proj['photos'].append({'f': f, 'w': w, 'h': h})
                self._save_projects(doc)
            except BaseException:
                self._remove_photo_files([{'f': f}])
                raise
            n = len(proj['photos'])
        self.audit(who, 'proje-foto', '%d %s (%dx%d → %dx%d)' % (pid, f, src[0], src[1], w, h), ip)
        return {'photo': {'f': f, 'w': w, 'h': h}, 'warning': warn, 'count': n}

    def photo_delete(self, pid, f, who, ip=''):
        pid = self._pid(pid)
        with self.lock:
            doc = copy.deepcopy(self.projects_doc())
            proj = self._find_project(doc, pid)
            gone = [ph for ph in proj['photos'] if ph['f'] == f]
            if not gone:
                raise PanelError('Fotoğraf bulunamadı.', 404)
            proj['photos'] = [ph for ph in proj['photos'] if ph['f'] != f]
            self._save_projects(doc)
            self._remove_photo_files(gone)
        self.audit(who, 'proje-foto-sil', '%d %s' % (pid, f), ip)
        return {'count': len(proj['photos'])}

    def photos_reorder(self, pid, order, who, ip=''):
        """Fotoğraf sırası; ilk fotoğraf projenin kapağıdır."""
        pid = self._pid(pid)
        with self.lock:
            doc = copy.deepcopy(self.projects_doc())
            proj = self._find_project(doc, pid)
            fs = [ph['f'] for ph in proj['photos']]
            if not isinstance(order, list) or not all(isinstance(x, str) for x in order) or sorted(order) != sorted(fs) or len(set(order)) != len(order):
                raise PanelError('Sıralama geçersiz; sayfayı yenileyip tekrar deneyin.', 409)
            by = {ph['f']: ph for ph in proj['photos']}
            proj['photos'] = [by[x] for x in order]
            self._save_projects(doc)
        self.audit(who, 'proje-foto-sıra', '%d' % pid, ip)

    def photo_path(self, f, thumb=False):
        if not isinstance(f, str) or not PROJECT_PHOTO_RE.match(f):
            raise PanelError('Fotoğraf bulunamadı.', 404)
        if not any(ph['f'] == f for it in self.projects_doc().get('items') or [] for ph in it.get('photos') or []):
            raise PanelError('Fotoğraf bulunamadı.', 404)
        p = os.path.join(self.imgdir, f + ('-t' if thumb else '') + '.jpg')
        if not os.path.isfile(p):
            raise PanelError('Fotoğraf bulunamadı.', 404)
        return p

    def draft_published(self):
        """Taslak, şu an yayındaki sürümle birebir aynı mı (yayınlanmamış değişiklik yok mu)?"""
        cur = self.current_id()
        rec = next((r for r in self._rel_list() if r['id'] == cur), None)
        return rec is not None and rec.get('hash') == self.draft_hash()

    # ------------------------------------------------------------------ belge okuma (değişiklik izlemeli önbellek)
    def _read_cached(self, path):
        st = os.stat(path)
        key = (st.st_mtime_ns, st.st_size)
        c = self._cache.get(path)
        if c and c[0] == key:
            return c[1]
        doc = read_json(path)
        self._cache[path] = (key, doc)
        return doc

    def doc(self, lang):
        return self._read_cached(os.path.join(self.cdir, lang + '.json'))

    def meta(self):
        return self._read_cached(self.mfile)

    def settings(self):
        return self._read_cached(self.sfile)

    def text(self, lang, ptr):
        v = get_value(self.doc(lang), labels.tokens(ptr))
        return v if isinstance(v, str) else ''

    # ------------------------------------------------------------------ dizin: bölümler
    def index(self):
        tr = self.doc('tr')
        c = self._index_cache
        if c and c[0] is tr:
            return c[1]
        secs = {}
        for p in self.editable:
            sid, st, menu, grp, lab = labels.describe(p, tr)
            s = secs.setdefault(sid, {'id': sid, 'title': st, 'menu': menu, 'groups': {}})
            s['groups'].setdefault(grp, []).append((p, lab))
        self._index_cache = (tr, secs)
        return secs

    def stale_set(self, lang):
        """Türkçesi değiştiği halde çevirisi onaylanmamış (ya da boş) alanlar."""
        th = (self.meta().get('th') or {}).get(lang, {})
        out = set()
        for p in self.editable:
            if p in self.shared:
                continue
            if th.get(p) != h12(self.text('tr', p)) or not self.text(lang, p).strip():
                out.add(p)
        return out

    def menu(self):
        idx = self.index()
        stale = {l: self.stale_set(l) for l in LANGS[1:]}
        menus = {}
        for sid, s in idx.items():
            ptrs = [p for g in s['groups'].values() for p, _ in g]
            item = {'id': sid, 'title': s['title'], 'count': len(ptrs),
                    'stale': {l: sum(1 for p in ptrs if p in stale[l]) for l in LANGS[1:]}}
            menus.setdefault(s['menu'], []).append(item)
        return [{'title': m, 'items': menus[m]} for m in MENU_ORDER if m in menus], \
               {l: len(stale[l]) for l in LANGS[1:]}

    def section(self, sid, lang):
        if lang not in LANGS:
            raise PanelError('Geçersiz dil.')
        s = self.index().get(sid)
        if not s:
            raise PanelError('Bölüm bulunamadı.', 404)
        th = (self.meta().get('th') or {})
        groups, stale_n = [], 0
        for gtitle, items in s['groups'].items():
            fields = []
            for p, lab in items:
                trt = self.text('tr', p)
                f = {'ptr': p, 'label': lab, 'long': len(trt) > 90}
                pg = self.pages.get(p)
                if pg:
                    f['where'] = pg.get('n')
                if p in self.optional:
                    f['optional'] = True
                if lang == 'tr':
                    f['v'] = trt
                    f['soft'] = labels.soft_limit(p)
                    if p in self.shared:
                        f['shared'] = True
                    else:
                        f['stale_langs'] = [l for l in LANGS[1:] if th.get(l, {}).get(p) != h12(trt) or not self.text(l, p).strip()]
                else:
                    if p in self.shared:
                        continue
                    v = self.text(lang, p)
                    f['tr'] = trt
                    f['v'] = v
                    f['soft'] = labels.soft_limit(p)
                    f['empty'] = not v.strip()
                    f['stale'] = th.get(lang, {}).get(p) != h12(trt) or f['empty']
                    stale_n += 1 if f['stale'] else 0
                fields.append(f)
            if fields:
                groups.append({'title': gtitle, 'fields': fields})
        return {'id': sid, 'title': s['title'], 'menu': s['menu'], 'lang': lang, 'groups': groups, 'stale': stale_n}

    # ------------------------------------------------------------------ metin kaydı
    def _clean_text(self, ptr, lang, val):
        if ptr not in self.editable_set:
            raise PanelError('Bu alan düzenlenemez.')
        if lang not in LANGS:
            raise PanelError('Geçersiz dil.')
        if not isinstance(val, str):
            raise PanelError('Metin geçersiz.')
        v = re.sub(r'[\x00-\x1f\x7f]+', ' ', val)
        v = re.sub(r' {2,}', ' ', v).strip()
        if len(v) > MAX_TEXT:
            raise PanelError('Metin çok uzun (en fazla %d karakter).' % MAX_TEXT)
        if '<' in v or '>' in v:
            raise PanelError('"<" ve ">" işaretleri kullanılamaz.')
        if '{' in v.replace(TOKEN_TEL, '') or '}' in v.replace(TOKEN_TEL, ''):
            raise PanelError('Süslü parantez kullanılamaz ({{tel}} yer tutucusu dışında).')
        if not v and lang == 'tr' and ptr not in self.optional:
            raise PanelError('Türkçe metin boş bırakılamaz.')
        return v

    def save_texts(self, items, who, ip=''):
        if not isinstance(items, list) or not items or len(items) > 200:
            raise PanelError('Geçersiz istek.')
        clean, errors, warnings = [], [], []
        for it in items:
            if not isinstance(it, dict):
                raise PanelError('Geçersiz istek.')
            ptr, lang = it.get('ptr'), it.get('lang')
            try:
                v = self._clean_text(ptr, lang, it.get('value'))
                clean.append((ptr, lang, v))
                sl = labels.soft_limit(ptr)
                if sl and len(v) > sl:
                    warnings.append({'ptr': ptr, 'lang': lang, 'warning': 'Önerilen uzunluk %d karakter; arama sonuçlarında kısaltılabilir.' % sl})
                if lang != 'tr' and v and TOKEN_TEL in self.text('tr', ptr) and TOKEN_TEL not in v:
                    warnings.append({'ptr': ptr, 'lang': lang, 'warning': 'Türkçe metinde telefon yer tutucusu {{tel}} var; çeviride de bulunmalı.'})
            except PanelError as e:
                errors.append({'ptr': ptr, 'lang': lang, 'error': e.msg})
        if errors:
            raise PanelError('Bazı metinler kaydedilemedi.', 422, fields=errors)
        with self.lock:
            docs = {}
            meta = copy.deepcopy(self.meta())
            th = meta.setdefault('th', {})
            for ptr, lang, v in clean:
                targets = list(LANGS) if (ptr in self.shared or (ptr in self.optional and lang == 'tr' and not v)) else [lang]
                for l in targets:
                    d = docs.get(l)
                    if d is None:
                        d = docs[l] = copy.deepcopy(self.doc(l))
                    try:
                        set_value(d, labels.tokens(ptr), v)
                    except (KeyError, IndexError, TypeError, ValueError):
                        raise PanelError('İçerik yapısı beklenenden farklı; kayıt yapılamadı.', 500)
            trdoc = docs.get('tr') or self.doc('tr')
            for ptr, lang, v in clean:
                targets = list(LANGS) if (ptr in self.shared or (ptr in self.optional and lang == 'tr' and not v)) else [lang]
                for l in targets:
                    if l == 'tr':
                        continue
                    cur = get_value(docs.get(l) or self.doc(l), labels.tokens(ptr)) or ''
                    th.setdefault(l, {})[ptr] = h12(get_value(trdoc, labels.tokens(ptr)) or '') if cur.strip() else ''
            for l, d in docs.items():
                write_atomic(os.path.join(self.cdir, l + '.json'), dump_json(d))
            meta['rev'] = int(meta.get('rev', 0)) + 1
            write_atomic(self.mfile, dump_json(meta))
        self.audit(who, 'metin', ', '.join('%s:%s' % (l, p) for p, l, _ in clean[:6]) + (' …' if len(clean) > 6 else ''), ip)
        th = self.meta().get('th') or {}
        results = []
        for ptr, lang, v in clean:
            trh = h12(self.text('tr', ptr))
            if ptr in self.shared:
                results.append({'ptr': ptr, 'lang': lang, 'stale_langs': []})
            elif lang == 'tr':
                results.append({'ptr': ptr, 'lang': lang, 'stale_langs': [l for l in LANGS[1:] if th.get(l, {}).get(ptr) != trh or not self.text(l, ptr).strip()]})
            else:
                results.append({'ptr': ptr, 'lang': lang, 'stale': th.get(lang, {}).get(ptr) != trh or not v})
        return {'saved': len(clean), 'warnings': warnings, 'results': results}

    def mark_current(self, lang, ptrs=None, section=None, who='', ip=''):
        """Çeviriyi metne dokunmadan 'güncel' sayar (Türkçe metin değişse de çeviri doğruysa)."""
        if lang not in LANGS[1:]:
            raise PanelError('Geçersiz dil.')
        if section:
            s = self.index().get(section)
            if not s:
                raise PanelError('Bölüm bulunamadı.', 404)
            ptrs = [p for g in s['groups'].values() for p, _ in g]
        if not isinstance(ptrs, list) or not ptrs:
            raise PanelError('Geçersiz istek.')
        with self.lock:
            meta = copy.deepcopy(self.meta())
            th = meta.setdefault('th', {}).setdefault(lang, {})
            n = 0
            for p in ptrs:
                if p in self.editable_set and p not in self.shared and self.text(lang, p).strip():
                    th[p] = h12(self.text('tr', p))
                    n += 1
            write_atomic(self.mfile, dump_json(meta))
        self.audit(who, 'çeviri-onay', '%s: %d alan' % (lang, n), ip)
        return {'marked': n}

    def search(self, q, limit=60):
        qf = fold(q or '')
        if len(qf) < 2:
            return []
        idx = self.index()
        owner = {}
        for sid, s in idx.items():
            for g, items in s['groups'].items():
                for p, lab in items:
                    owner[p] = (sid, s['title'], g, lab)
        hits = []
        for p in self.editable:
            for l in LANGS:
                t = self.text(l, p)
                i = fold(t).find(qf) if t else -1
                if i < 0:
                    continue
                if p in self.shared and l != 'tr':
                    continue
                sid, st, g, lab = owner[p]
                a = max(0, i - 40)
                hits.append({'ptr': p, 'lang': l, 'section': sid, 'section_title': st, 'label': lab,
                             'snippet': ('…' if a else '') + t[a:i + len(qf) + 60] + ('…' if i + len(qf) + 60 < len(t) else '')})
                if len(hits) >= limit:
                    return hits
        return hits

    # ------------------------------------------------------------------ ayarlar
    def settings_view(self):
        s = self.settings()
        return {'phone': s['phone_display'], 'wa_number': s['wa_number'], 'address': s['address'], 'maps': s['maps'],
                'phone_intl': s['phone_intl']}

    def save_settings(self, d, who, ip=''):
        if not isinstance(d, dict):
            raise PanelError('Geçersiz istek.')
        errors = {}
        out = {}
        try:
            disp, intl, tel, digits = parse_phone(d.get('phone'))
            out.update(phone_display=disp, phone_intl=intl, phone_tel=tel)
        except PanelError as e:
            errors['phone'] = e.msg
            digits = None
        wa = (d.get('wa_number') or '')
        wa = re.sub(r'\D', '', wa) if isinstance(wa, str) else ''
        if not wa and digits:
            wa = digits
        if not re.fullmatch(r'[0-9]{8,15}', wa or ''):
            errors['wa_number'] = 'WhatsApp numarası ülke koduyla, yalnızca rakam olmalı (örn. 905412643550).'
        else:
            out['wa_number'] = wa
        addr = d.get('address')
        if not isinstance(addr, str) or not 5 <= len(addr.strip()) <= 200 or re.search(r'[<>{}\x00-\x1f]', addr):
            errors['address'] = 'Adres 5–200 karakter olmalı ve <, >, { } içermemeli.'
        else:
            out['address'] = re.sub(r' {2,}', ' ', addr.strip())
        try:
            out['maps'] = check_maps(d.get('maps'))
        except PanelError as e:
            errors['maps'] = e.msg
        if errors:
            raise PanelError('Ayarlar kaydedilemedi.', 422, fields=errors)
        with self.lock:
            s = copy.deepcopy(self.settings())
            s.update(out)
            write_atomic(self.sfile, dump_json(s))
        self.audit(who, 'ayarlar', ', '.join(sorted(out)), ip)
        return self.settings_view()

    # ------------------------------------------------------------------ görseller
    def _slot_label(self, name, tr):
        prods = tr.get('PRODUCTS', {})

        def title(slug):
            p = prods.get(slug)
            return p['title'] if p else slug
        if name.startswith('hero-'):
            return 'Ana sayfa kaydırıcısı — ' + title(name[5:]), 'Ana sayfanın üstündeki büyük görsel'
        for suf, lab in (('-acik', 'açık konum'), ('-kapali', 'kapalı konum')):
            if name.endswith(suf):
                return title(name[:-len(suf)]) + ' — ' + lab, 'Ürün sayfasındaki durum görseli'
        return title(name), 'Ürün kartı ve ürün sayfası görseli'

    def image_list(self):
        s = self.settings()
        im = s.get('images') or {}
        tr = self.doc('tr')
        vers, real = im.get('versions') or {}, set(im.get('real') or [])
        out = []
        for n in self.slots:
            lab, hint = self._slot_label(n, tr)
            w, h = self.slot_size[n]
            out.append({'name': n, 'label': lab, 'hint': hint, 'w': w, 'h': h, 'custom': n in vers,
                        'real': n in real, 'v': vers.get(n) or 'o', 'hero': n.startswith('hero-')})
        out.sort(key=lambda x: _slot_order(x))
        return {'items': out, 'hide_all': bool(im.get('hide_tags_all'))}

    def _check_slot(self, name):
        if name not in self.slot_size:
            raise PanelError('Görsel alanı bulunamadı.', 404)

    def set_image(self, name, data, fx, fy, who, ip=''):
        self._check_slot(name)
        try:
            jpeg, warn, src = imgmod.process(data, self.slot_size[name], fx, fy)
        except imgmod.ImageError as e:
            raise PanelError(e.msg, e.status)
        with self.lock:
            write_atomic(os.path.join(self.imgdir, name + '.jpg'), jpeg)
            s = copy.deepcopy(self.settings())
            s['images'].setdefault('versions', {})[name] = imgmod.version_of(jpeg)
            write_atomic(self.sfile, dump_json(s))
        self.audit(who, 'görsel', '%s (%dx%d → %dx%d)' % (name, src[0], src[1], *self.slot_size[name]), ip)
        return {'warning': warn, 'v': s['images']['versions'][name]}

    def reset_image(self, name, who, ip=''):
        self._check_slot(name)
        with self.lock:
            shutil.copy(os.path.join(self.seed, 'img', name + '.jpg'), os.path.join(self.imgdir, '.tmp-' + name))
            os.replace(os.path.join(self.imgdir, '.tmp-' + name), os.path.join(self.imgdir, name + '.jpg'))
            s = copy.deepcopy(self.settings())
            s['images'].get('versions', {}).pop(name, None)
            write_atomic(self.sfile, dump_json(s))
        self.audit(who, 'görsel-sıfırla', name, ip)

    def set_image_flags(self, name=None, real=None, hide_all=None, who='', ip=''):
        with self.lock:
            s = copy.deepcopy(self.settings())
            im = s['images']
            if name is not None:
                self._check_slot(name)
                cur = set(im.get('real') or [])
                (cur.add if real else cur.discard)(name)
                im['real'] = sorted(cur)
            if hide_all is not None:
                im['hide_tags_all'] = bool(hide_all)
            write_atomic(self.sfile, dump_json(s))
        self.audit(who, 'görsel-etiket', '%s real=%s hide_all=%s' % (name, real, hide_all), ip)

    def image_path(self, name):
        self._check_slot(name)
        return os.path.join(self.imgdir, name + '.jpg')

    def thumb_path(self, name, w):
        """Küçük önizleme (liste ekranı için); sürüm değişince eskisi silinir."""
        self._check_slot(name)
        ver = ((self.settings().get('images') or {}).get('versions') or {}).get(name) or 'o'
        d = os.path.join(self.data, 'thumbs')
        os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, '%s-%s-%d.jpg' % (name, ver, w))
        if not os.path.isfile(dst):
            from PIL import Image
            with Image.open(os.path.join(self.imgdir, name + '.jpg')) as im:
                im = im.convert('RGB')
                im = im.resize((w, max(1, round(im.height * w / im.width))), Image.LANCZOS)
                buf = io.BytesIO()
                im.save(buf, 'JPEG', quality=80, optimize=True)
            write_atomic(dst, buf.getvalue())
            rx = re.compile(r'^%s-([0-9a-f]{8}|o)-\d+\.jpg$' % re.escape(name))
            for f in os.listdir(d):
                m = rx.match(f)
                if m and m.group(1) != ver:
                    try:
                        os.unlink(os.path.join(d, f))
                    except OSError:
                        pass
        return dst

    # ------------------------------------------------------------------ taslak özeti
    def draft_hash(self):
        h = hashlib.sha1()
        for l in LANGS:
            with open(os.path.join(self.cdir, l + '.json'), 'rb') as f:
                h.update(f.read())
        with open(self.sfile, 'rb') as f:
            h.update(f.read())
        if os.path.isfile(self.pfile):               # dosya yokken özet, proje özelliğinden önceki yayınlarınkiyle aynıdır
            h.update(b'\0projeler\0')
            with open(self.pfile, 'rb') as f:
                h.update(f.read())
        return h.hexdigest()[:16]

    # ------------------------------------------------------------------ derleme
    def _snapshot_draft(self, dst):
        os.makedirs(dst)
        shutil.copytree(self.cdir, os.path.join(dst, 'content'))
        shutil.copy(self.sfile, os.path.join(dst, 'settings.json'))
        if os.path.isfile(self.pfile):
            shutil.copy(self.pfile, os.path.join(dst, 'projects.json'))

    def _run_build(self, snap, out, site_url):
        env = {'PATH': os.environ.get('PATH', '/usr/local/bin:/usr/bin:/bin'), 'CONTENT_DIR': os.path.join(snap, 'content'),
               'SETTINGS_FILE': os.path.join(snap, 'settings.json'), 'IMG_DIR': self.imgdir, 'OUT_DIR': out,
               'SITE_URL': site_url, 'PYTHONIOENCODING': 'utf-8', 'LC_ALL': 'C.UTF-8', 'PYTHONHASHSEED': '0',
               'PROJECTS_FILE': os.path.join(snap, 'projects.json')}          # yoksa proje sayfası üretilmez
        self._exec_build(env)

    def _exec_build(self, env):
        r = subprocess.run([sys.executable, '-I', os.path.join(self.root, 'gen', 'build.py')], env=env, cwd=self.root,
                           capture_output=True, text=True, timeout=240)
        if r.returncode != 0:
            tail = (r.stderr or r.stdout or '').strip().splitlines()[-6:]
            log('derleme hatası:', ' | '.join(tail))
            raise PanelError('Site derlenemedi; yayın yapılmadı. Ayrıntı günlüğe yazıldı.', 500, detail=tail[-1:] if tail else [])

    def build_seed(self, out):
        """Tohum içerikle derleme (açılış öz sınaması ve ilk yayın için)."""
        env = {'PATH': os.environ.get('PATH', '/usr/local/bin:/usr/bin:/bin'),
               'CONTENT_DIR': os.path.join(self.seed, 'content'), 'SETTINGS_FILE': os.path.join(self.seed, 'settings.json'),
               'IMG_DIR': os.path.join(self.seed, 'img'), 'OUT_DIR': out, 'SITE_URL': self.public_url,
               'PROJECTS_FILE': os.path.join(self.seed, 'projects', 'projects.json'),
               'EXTRA_IMG_DIR': os.path.join(self.seed, 'projects', 'img'),
               'PYTHONIOENCODING': 'utf-8', 'LC_ALL': 'C.UTF-8', 'PYTHONHASHSEED': '0'}
        self._exec_build(env)

    @staticmethod
    def _project_ids(doc):
        """Yayınlanacak (Türkçe başlığı ve en az bir fotoğrafı olan) projelerin kimlikleri; üretici de aynı kuralı uygular."""
        ids = []
        for it in (doc or {}).get('items') or []:
            if it.get('photos') and ((it.get('title') or {}).get('tr') or '').strip():
                ids.append(int(it['id']))
        return ids

    def _snapshot_project_ids(self, snap):
        try:
            return self._project_ids(read_json(os.path.join(snap, 'projects.json')))
        except (OSError, ValueError):
            return []

    def expected_pages(self, project_ids):
        px = ['' if l == 'tr' else l + '-' for l in LANGS]
        return sorted(list(self.expected['pages']) + ['%sproje-%d.html' % (p, i) for p in px for i in project_ids])

    def validate_build(self, out, public=True, project_ids=()):
        problems = []
        try:
            files = sorted(f for f in os.listdir(out) if f.endswith('.html'))
        except OSError:
            return ['Derleme klasörü okunamadı.']
        exp = self.expected_pages(project_ids)
        if files != exp:
            miss, extra = sorted(set(exp) - set(files)), sorted(set(files) - set(exp))
            problems.append('Sayfa listesi beklenenden farklı (eksik: %s; fazla: %s).' % (miss[:3], extra[:3]))
        img_ok = set(os.listdir(os.path.join(out, 'img'))) if os.path.isdir(os.path.join(out, 'img')) else set()
        kes_ok = set(os.listdir(os.path.join(out, 'kesit'))) if os.path.isdir(os.path.join(out, 'kesit')) else set()
        logo_ok = set(os.listdir(os.path.join(out, 'logo'))) if os.path.isdir(os.path.join(out, 'logo')) else set()
        for need in ('favicon.ico', 'apple-touch-icon.png'):
            if not os.path.isfile(os.path.join(out, need)):
                problems.append('%s eksik (sekme simgesi).' % need)
        for f in files:
            try:
                with open(os.path.join(out, f), encoding='utf-8') as fh:
                    s = fh.read()
            except (OSError, UnicodeDecodeError):
                problems.append('%s okunamadı.' % f)
                continue
            if not s.startswith('<!doctype html>') or not s.rstrip().endswith('</html>'):
                problems.append('%s: HTML yapısı eksik.' % f)
            if '{{' in s or '}}' in s:
                problems.append('%s: doldurulmamış yer tutucu var.' % f)
            if not re.search(r'<title>[^<]+</title>', s):
                problems.append('%s: sayfa başlığı boş.' % f)
            if not f.endswith('404.html') and len(re.findall(r'<h1[\s>]', s)) != 1:
                problems.append('%s: tam olarak bir ana başlık (h1) olmalı.' % f)
            for m in set(re.findall(r'img/([a-z0-9-]+\.jpg)', s)):
                if m not in img_ok:
                    problems.append('%s: görsel eksik (%s).' % (f, m))
            for m in set(re.findall(r'kesit/([a-z0-9-]+\.svg)', s)):
                if m not in kes_ok:
                    problems.append('%s: profil çizimi eksik (%s).' % (f, m))
            for m in set(re.findall(r'logo/([a-z0-9-]+\.(?:webp|png))', s)):
                if m not in logo_ok:
                    problems.append('%s: logo dosyası eksik (%s).' % (f, m))
            if len(problems) > 12:
                break
        if public and not problems:
            try:
                root = ET.parse(os.path.join(out, 'sitemap.xml')).getroot()
                locs = [e.text for e in root.iter() if e.tag.endswith('}loc')]
                if len(locs) != self.expected['sitemap_urls'] + len(LANGS) * len(project_ids) or not all(u.startswith(self.public_url + '/') for u in locs):
                    problems.append('sitemap.xml beklenenden farklı (%d adres).' % len(locs))
                with open(os.path.join(out, 'robots.txt'), encoding='utf-8') as fh:
                    if 'Sitemap: %s/sitemap.xml' % self.public_url not in fh.read():
                        problems.append('robots.txt sitemap satırı eksik.')
            except (OSError, ET.ParseError):
                problems.append('sitemap.xml ya da robots.txt okunamadı.')
        return problems

    # ------------------------------------------------------------------ sürümler
    def _rel_list(self):
        try:
            return read_json(self.relfile).get('items', [])
        except (OSError, ValueError):
            return []

    def _rel_save(self, items):
        write_atomic(self.relfile, dump_json({'items': items}), 0o600)

    def current_id(self):
        try:
            t = os.readlink(os.path.join(self.site, 'current'))
        except OSError:
            return None
        rid = os.path.basename(t.rstrip('/'))
        return rid if RELEASE_RE.match(rid) and os.path.isdir(os.path.join(self.site, 'releases', rid)) else None

    def _switch_current(self, rid):
        tmp = os.path.join(self.site, '.current-' + secrets.token_hex(4))
        os.symlink(os.path.join('releases', rid), tmp)
        os.replace(tmp, os.path.join(self.site, 'current'))

    def releases(self):
        cur = self.current_id()
        items = []
        for r in self._rel_list():
            if os.path.isdir(os.path.join(self.site, 'releases', r['id'])):
                items.append(dict(r, current=(r['id'] == cur)))
        return items

    def summary(self):
        cur = self.current_id()
        rec = next((r for r in self._rel_list() if r['id'] == cur), None)
        _, stale = self.menu()
        return {'current': rec, 'dirty': (rec is None) or rec.get('hash') != self.draft_hash(), 'stale': stale,
                'public_url': self.public_url, 'live': cur is not None, 'rev': self.meta().get('rev', 0)}

    def publish(self, who, note='', kind='yayin', ip=''):
        if not self.build_lock.acquire(blocking=False):
            raise PanelError('Başka bir derleme sürüyor; birkaç saniye sonra tekrar deneyin.', 409)
        snap = tempfile.mkdtemp(prefix='snap-', dir=self.data)
        out = None
        try:
            rid = new_release_id()
            public_dir(os.path.join(self.site, 'releases'))
            with self.lock:
                shutil.rmtree(snap)
                self._snapshot_draft(snap)
                dh = self.draft_hash()
                shutil.copy(self.mfile, os.path.join(snap, 'meta.json'))
            out = os.path.join(self.site, 'releases', '.build-' + rid)
            self._run_build(snap, out, self.public_url)
            problems = self.validate_build(out, public=True, project_ids=self._snapshot_project_ids(snap))
            if problems:
                log('yayın doğrulaması başarısız:', problems[:5])
                raise PanelError('Derleme doğrulaması başarısız; yayın yapılmadı.', 500, problems=problems[:8])
            final = os.path.join(self.site, 'releases', rid)
            normalize_tree(out)
            os.replace(out, final)
            out = None
            os.makedirs(os.path.join(self.data, 'snapshots'), exist_ok=True)
            shutil.move(snap, os.path.join(self.data, 'snapshots', rid))
            snap = None
            self._switch_current(rid)
            items = self._rel_list()
            pages = len([f for f in os.listdir(final) if f.endswith('.html')])
            items.insert(0, {'id': rid, 'at': now_iso(), 'by': who, 'note': (note or '')[:200], 'kind': kind, 'hash': dh, 'pages': pages,
                         'tpl': self.template_id()})
            self._rel_save(items)
            self._prune()
            self.audit(who, 'yayın' if kind != 'baslangic' else 'ilk-yayın', '%s %s' % (rid, (note or '')[:80]), ip)
            log('yayınlandı', rid, '%d sayfa' % pages)
            return {'id': rid, 'pages': pages}
        finally:
            if out:
                shutil.rmtree(out, ignore_errors=True)
            if snap:
                shutil.rmtree(snap, ignore_errors=True)
            self.build_lock.release()

    def _prune(self):
        items = self._rel_list()
        cur = self.current_id()
        keep, drop = [], []
        for i, r in enumerate(items):
            (keep if (i < KEEP_RELEASES or r['id'] == cur) else drop).append(r)
        for r in drop:
            shutil.rmtree(os.path.join(self.site, 'releases', r['id']), ignore_errors=True)
            shutil.rmtree(os.path.join(self.data, 'snapshots', r['id']), ignore_errors=True)
        if drop:
            self._rel_save(keep)

    def rollback(self, rid, who, ip=''):
        if not isinstance(rid, str) or not RELEASE_RE.match(rid):
            raise PanelError('Geçersiz sürüm.')
        rec = next((r for r in self._rel_list() if r['id'] == rid), None)
        rdir = os.path.join(self.site, 'releases', rid)
        sdir = os.path.join(self.data, 'snapshots', rid)
        if not rec or not os.path.isdir(rdir) or not os.path.isdir(sdir):
            raise PanelError('Bu sürüm bulunamadı (eski sürümler otomatik silinir).', 404)
        if not self.build_lock.acquire(blocking=False):
            raise PanelError('Başka bir derleme sürüyor; birkaç saniye sonra tekrar deneyin.', 409)
        try:
            with self.lock:
                # 1) taslağı o sürümün içeriğine döndür
                tmpimg = os.path.join(self.draft, 'img.restore')
                shutil.rmtree(tmpimg, ignore_errors=True)
                shutil.copytree(os.path.join(rdir, 'img'), tmpimg)
                for l in LANGS:
                    write_atomic(os.path.join(self.cdir, l + '.json'), open(os.path.join(sdir, 'content', l + '.json'), 'rb').read())
                write_atomic(self.sfile, open(os.path.join(sdir, 'settings.json'), 'rb').read())
                if os.path.isfile(os.path.join(sdir, 'projects.json')):
                    write_atomic(self.pfile, open(os.path.join(sdir, 'projects.json'), 'rb').read())
                elif os.path.isfile(self.pfile):          # proje özelliğinden önceki sürüm: taslak projeleri geçişle yeniden kurulur
                    os.unlink(self.pfile)
                if os.path.isfile(os.path.join(sdir, 'meta.json')):
                    m = read_json(os.path.join(sdir, 'meta.json'))
                    m['rev'] = int(self.meta().get('rev', 0)) + 1
                    write_atomic(self.mfile, dump_json(m))
                old = os.path.join(self.draft, 'img.old')
                shutil.rmtree(old, ignore_errors=True)
                os.replace(self.imgdir, old)
                os.replace(tmpimg, self.imgdir)
                shutil.rmtree(old, ignore_errors=True)
                self._cache.clear()
                self._prune_missing_project_photos()     # o sürümün yayınında bulunmayan fotoğraf kayıtları (nadir) ayıklanır
                self.migrate()                  # eski sürümde bulunmayan yeni alanlar taslağa tekrar eklenir (düzenleme bozulmasın)
            # 2) yayını o sürüme çevir (yeniden derleme gerekmez)
            self._switch_current(rid)
            self.audit(who, 'geri-al', rid, ip)
            log('geri alındı', rid)
            return {'id': rid}
        finally:
            self.build_lock.release()

    # ------------------------------------------------------------------ önizleme
    def make_preview(self, who, ip=''):
        if not self.build_lock.acquire(blocking=False):
            raise PanelError('Başka bir derleme sürüyor; birkaç saniye sonra tekrar deneyin.', 409)
        snap = tempfile.mkdtemp(prefix='snap-', dir=self.data)
        try:
            pid = secrets.token_hex(5)
            with self.lock:
                shutil.rmtree(snap)
                self._snapshot_draft(snap)
            out = os.path.join(self.data, 'previews', pid)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            self._run_build(snap, out, '')
            problems = self.validate_build(out, public=False, project_ids=self._snapshot_project_ids(snap))
            if problems:
                shutil.rmtree(out, ignore_errors=True)
                raise PanelError('Önizleme derlemesinde sorun var.', 500, problems=problems[:8])
            self._prune_previews()
            self.audit(who, 'önizleme', pid, ip)
            return {'id': pid}
        finally:
            shutil.rmtree(snap, ignore_errors=True)
            self.build_lock.release()

    def _prune_previews(self):
        base = os.path.join(self.data, 'previews')
        try:
            dirs = sorted((os.path.getmtime(os.path.join(base, d)), d) for d in os.listdir(base) if PREVIEW_RE.match(d))
        except OSError:
            return
        for _, d in dirs[:-KEEP_PREVIEWS]:
            shutil.rmtree(os.path.join(base, d), ignore_errors=True)

    def preview_dir(self, pid):
        if not isinstance(pid, str) or not PREVIEW_RE.match(pid):
            return None
        d = os.path.join(self.data, 'previews', pid)
        return d if os.path.isdir(d) else None

    # ------------------------------------------------------------------ yedek
    def backup_zip(self):
        buf = io.BytesIO()
        s = self.settings()
        vers = (s.get('images') or {}).get('versions') or {}
        with self.lock, zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
            for l in LANGS:
                z.write(os.path.join(self.cdir, l + '.json'), 'icerik/%s.json' % l)
            z.write(self.sfile, 'ayarlar.json')
            z.write(self.mfile, 'ceviri-durumu.json')
            if os.path.isfile(self.pfile):
                z.write(self.pfile, 'projeler.json')
                for it in self.projects_doc().get('items') or []:
                    for ph in it.get('photos') or []:
                        pp = os.path.join(self.imgdir, ph['f'] + '.jpg')
                        if os.path.isfile(pp):
                            z.write(pp, 'projeler/%s.jpg' % ph['f'])
            for n in sorted(vers):
                p = os.path.join(self.imgdir, n + '.jpg')
                if os.path.isfile(p):
                    z.write(p, 'gorseller/%s.jpg' % n)
            z.writestr('BENI-OKU.txt', 'Çizgi Yapı site paneli yedeği\nOluşturulma: %s\n\n'
                       'icerik/ : her dil için metin dosyaları (tr.json asıl metindir)\n'
                       'ayarlar.json : telefon, adres, harita ve görsel ayarları\n'
                       'gorseller/ : panelden yüklediğiniz görseller (yüklemediyseniz klasör boştur)\n'
                       'projeler.json ve projeler/ : proje listesi (başlıklar, fotoğraf sırası) ve proje fotoğrafları\n' % now_iso())
        return buf.getvalue()

    # ------------------------------------------------------------------ açılış
    def cleanup_tmp(self):
        for base in (os.path.join(self.site, 'releases'), self.data):
            try:
                for n in os.listdir(base):
                    if n.startswith(('.build-', 'snap-')) and os.path.isdir(os.path.join(base, n)):
                        shutil.rmtree(os.path.join(base, n), ignore_errors=True)
            except OSError:
                pass
        try:
            for n in os.listdir(self.site):
                if n.startswith('.current-'):
                    os.unlink(os.path.join(self.site, n))
        except OSError:
            pass
        shutil.rmtree(os.path.join(self.draft, 'img.restore'), ignore_errors=True)
        shutil.rmtree(os.path.join(self.draft, 'img.old'), ignore_errors=True)

    def selftest(self):
        """Tohum içerikle siteyi derleyip doğrular; üretici ve içerik uyumunu her açılışta kanıtlar."""
        out = tempfile.mkdtemp(prefix='snap-selftest-', dir=self.data)
        try:
            shutil.rmtree(out)
            t0 = time.time()
            self.build_seed(out)
            seed_ids = self._project_ids(read_json(os.path.join(self.seed, 'projects', 'projects.json')))
            problems = self.validate_build(out, public=True, project_ids=seed_ids)
            n = len([f for f in os.listdir(out) if f.endswith('.html')])
            if problems:
                log('SELFTEST FAIL', problems[:5])
                return False
            log('SELFTEST OK pages=%d (%.1f sn)' % (n, time.time() - t0))
            return True
        except Exception as e:                           # açılışı asla düşürmesin
            log('SELFTEST FAIL', repr(e))
            return False
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def startup(self):
        public_dir(self.site)
        public_dir(os.path.join(self.site, 'releases'))
        self.cleanup_tmp()
        self.ensure_seeded()
        clean = self.current_id() is not None and self.draft_published()     # geçişten ÖNCE ölçülür
        try:
            added = self.migrate()
        except Exception as e:                           # açılışı asla düşürmesin; üretici eksik metinleri tohumdan tamamlar
            log('TASLAK GEÇİŞİ BAŞARISIZ (açılış sürüyor):', repr(e))
            added = 0
        ok = self.selftest()
        # Yayındaki site ESKİ şablonla mı derlenmiş? Geri alma yapılmışsa (yayındaki sürüm en yenisi değilse) dokunulmaz.
        newest = next(iter(self._rel_list()), None)
        tpl_old = bool(newest) and self.current_id() == newest['id'] and newest.get('tpl') != self.template_id()
        if self.current_id() is None:
            try:
                self.publish('sistem', 'İlk kurulum (başlangıç içeriği)', kind='baslangic')
            except PanelError as e:
                log('İLK YAYIN BAŞARISIZ:', e.msg, e.extra)
        elif (added or tpl_old) and clean and ok:
            # Yeni sürümle yeni metin alanları ya da yeni şablon (logo, stil, çizim...) geldi ve yayınlanmamış değişiklik yok:
            # site güncel kalsın diye yalnızca bu durumda otomatik yayınlanır. Bekleyen değişiklik varsa kullanıcının "Yayınla"sına
            # bırakılır (o yayın da yeni şablonla derlenir).
            try:
                self.publish('sistem', UPDATE_NOTE, kind='guncelleme')
            except PanelError as e:
                log('OTOMATİK YAYIN BAŞARISIZ:', e.msg, e.extra)
        elif tpl_old and ok:
            log('site şablonu yeni sürümle güncellendi; yayınlanmamış değişiklik olduğundan otomatik yayın yapılmadı '
                '(bir sonraki "Yayınla" yeni şablonu uygular)')
        return ok
