# -*- coding: utf-8 -*-
"""Eski yapıdan (legacy/: content_*.py + i18n/*.tsv) başlangıç içeriğini JSON'a çıkarır.

Çıktı:
  seed/content/<dil>.json   6 dil için aynı şekilli belgeler (her yaprak son metindir)
  seed/settings.json        telefon, WhatsApp, adres, harita, görsel ayarları

Telefon numarası metinlerin içinde {{tel}} yer tutucusuna çevrilir (Türkçede 0541 264 35 50,
diğer dillerde +90 541 264 35 50); üretici bunu ayarlardaki numarayla geri koyar.
Bu betik yalnızca bir kez, geçişte çalıştırılır; sonrasında doğruluk kaynağı JSON dosyalarıdır.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGACY = os.path.join(ROOT, 'legacy')
sys.path.insert(0, LEGACY)
import i18n                      # noqa: E402
from i18n import TEXT_NS, walk   # noqa: E402
from langs import CODES, PHONE_INTL  # noqa: E402
import content_tr as TR          # noqa: E402

PHONE_TR = TR.PHONE_DISPLAY


def plain(o):
    """tuple → list (JSON'da ayrım yok; üretici ikisini de aynı açar)."""
    if isinstance(o, dict):
        return {k: plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [plain(v) for v in o]
    return o


def main():
    out_dir = os.path.join(ROOT, 'seed', 'content')
    os.makedirs(out_dir, exist_ok=True)
    counts = {}
    for lang in CODES:
        ns = i18n.namespace(lang, report=False)
        needle = PHONE_TR if lang == 'tr' else PHONE_INTL
        n = [0]

        def tok(s):
            if needle in s:
                n[0] += s.count(needle)
                return s.replace(needle, '{{tel}}')
            return s
        doc = {name: plain(walk(ns[name], tok)) for name in TEXT_NS}
        with open(os.path.join(out_dir, lang + '.json'), 'w', encoding='utf-8') as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
            f.write('\n')
        counts[lang] = n[0]
        miss = ns.get('_MISSING') if lang != 'tr' else []
        print(lang, 'telefon yer tutucusu:', n[0], '| eksik çeviri:', len(miss or []))
    assert len(set(counts.values())) == 1, counts

    settings = {
        'phone_display': TR.PHONE_DISPLAY,
        'phone_intl': PHONE_INTL,
        'phone_tel': TR.PHONE_TEL,
        'wa_number': TR.WA_NUMBER,
        'address': TR.ADDRESS,
        'maps': TR.MAPS,
        'images': {'hide_tags_all': False, 'real': [], 'versions': {}},
    }
    with open(os.path.join(ROOT, 'seed', 'settings.json'), 'w', encoding='utf-8') as f:
        json.dump(settings, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('tamam')


if __name__ == '__main__':
    main()
