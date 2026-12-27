# -*- coding: utf-8 -*-
"""Çizgi Yapı — içerik yükleyici.

İçerik JSON belgelerindedir (her dil için aynı şekilli bir dosya: tr.json, en.json, ...).
Türkçe belge yapının kaynağıdır: bir dilde metin boşsa ya da yapı uyuşmuyorsa Türkçesi kullanılır,
böylece eksik bir çeviri siteyi bozmaz (yalnızca o metin Türkçe görünür).

Metinlerdeki {{tel}} yer tutucusu telefon numarasıyla değiştirilir
(Türkçede ayarlardaki "phone_display", diğer dillerde uluslararası "phone_intl").
"""
import json, os
from types import SimpleNamespace

from langs import BY, ADDRESS_SUFFIX

TEXT_NS = ['UI', 'HOME', 'HERO_SLIDES', 'HERO_SUB', 'VALUES', 'GROUPS', 'AREAS', 'PROCESS', 'FAQ', 'ABOUT', 'PROJECTS',
           'DOCS', 'COLORS', 'SURVEY', 'GUIDE_INDEX', 'GUIDES', 'PRODUCTS']
TOKEN_TEL = '{{tel}}'

DEFAULT_SETTINGS = {
    'phone_display': '', 'phone_intl': '', 'phone_tel': '', 'wa_number': '', 'address': '', 'maps': '',
    'images': {'hide_tags_all': False, 'real': [], 'versions': {}},
}


def read_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def read_settings(path):
    s = dict(DEFAULT_SETTINGS)
    s.update(read_json(path))
    img = dict(DEFAULT_SETTINGS['images'])
    img.update(s.get('images') or {})
    s['images'] = img
    return s


def fill_missing(doc, seed):
    """Taslakta hiç bulunmayan sözlük anahtarlarını (yeni sürümle gelen metinleri) tohumdan tamamlar.
    Taslakta var olan hiçbir değere dokunmaz; listeler olduğu gibi kalır. Böylece eski bir taslakla da
    yeni üretici çalışır (eksik anahtar KeyError vermez)."""
    if isinstance(doc, dict) and isinstance(seed, dict):
        out = dict(doc)
        for k, v in seed.items():
            out[k] = fill_missing(doc[k], v) if k in doc else v
        return out
    return doc


def merge(tr, doc, missing):
    """Türkçe yapıyı dolaşır; diğer dildeki karşılığı doluysa onu, değilse Türkçesini alır."""
    if isinstance(tr, str):
        if isinstance(doc, str) and doc.strip():
            return doc
        if missing is not None:
            missing.append(tr)
        return tr
    if isinstance(tr, dict):
        d = doc if isinstance(doc, dict) else {}
        return {k: merge(v, d.get(k), missing) for k, v in tr.items()}
    if isinstance(tr, list):
        d = doc if isinstance(doc, list) else []
        return [merge(v, d[i] if i < len(d) else None, missing) for i, v in enumerate(tr)]
    return tr


def subst(o, phone):
    if isinstance(o, str):
        return o.replace(TOKEN_TEL, phone) if TOKEN_TEL in o else o
    if isinstance(o, dict):
        return {k: subst(v, phone) for k, v in o.items()}
    if isinstance(o, list):
        return [subst(v, phone) for v in o]
    return o


def load(lang, content_dir, settings, defaults_dir=None):
    """Üreticinin kullandığı içerik nesnesi (öznitelikler: UI, PRODUCTS, ..., PHONE_TEL, ADDRESS ...).
    defaults_dir (tohum içerik) verilirse, content_dir'de bulunmayan anahtarlar oradan tamamlanır."""
    tr_doc = read_json(os.path.join(content_dir, 'tr.json'))
    doc = tr_doc if lang == 'tr' else read_json(os.path.join(content_dir, lang + '.json'))
    if defaults_dir and os.path.abspath(defaults_dir) != os.path.abspath(content_dir):
        tr_doc = fill_missing(tr_doc, read_json(os.path.join(defaults_dir, 'tr.json')))
        doc = tr_doc if lang == 'tr' else fill_missing(doc, read_json(os.path.join(defaults_dir, lang + '.json')))
    phone = settings['phone_display'] if lang == 'tr' else settings['phone_intl']
    missing = []
    ns = {}
    for name in TEXT_NS:
        ns[name] = subst(merge(tr_doc[name], doc.get(name), missing if lang != 'tr' else None), phone)
    L = BY[lang]
    ns.update(LANG=lang, DIR=L['dir'], OG_LOCALE=L['og'], WA_NUMBER=settings['wa_number'], PHONE_TEL=settings['phone_tel'],
              MAPS=settings['maps'], PHONE_DISPLAY=phone, ADDRESS=settings['address'] + ADDRESS_SUFFIX[lang], _MISSING=missing)
    return SimpleNamespace(**ns)
