# -*- coding: utf-8 -*-
"""Çizgi Yapı — dil kayıt defteri (sıra: dil seçicide görünen sıra)."""

LANGS = [
    dict(code='tr', prefix='',    name='Türkçe',  short='TR', dir='ltr', og='tr_TR'),
    dict(code='en', prefix='en-', name='English', short='EN', dir='ltr', og='en_US'),
    dict(code='de', prefix='de-', name='Deutsch', short='DE', dir='ltr', og='de_DE'),
    dict(code='ru', prefix='ru-', name='Русский', short='RU', dir='ltr', og='ru_RU'),
    dict(code='ro', prefix='ro-', name='Română',  short='RO', dir='ltr', og='ro_RO'),
    dict(code='ar', prefix='ar-', name='العربية', short='AR', dir='rtl', og='ar_AR'),
]
# İşletme sahibi (Türkçe okur) için dil adları: WhatsApp mesajının altındaki Türkçe nota yazılır
NAME_TR = {'tr': 'Türkçe', 'en': 'İngilizce', 'de': 'Almanca', 'ru': 'Rusça', 'ro': 'Romence', 'ar': 'Arapça'}
BY = {l['code']: l for l in LANGS}
CODES = [l['code'] for l in LANGS]

# Dile göre değişen sabitler (çevrilen metinlerin dışında kalanlar)
PHONE_INTL = '+90 541 264 35 50'
ADDRESS_SUFFIX = {'tr': '', 'en': ', Türkiye', 'de': ', Türkiye', 'ro': ', Türkiye', 'ru': ', Турция', 'ar': '، تركيا'}
PHONE_PLACEHOLDER = {'tr': '05__ ___ __ __'}  # diğer diller: uluslararası biçim
PHONE_PLACEHOLDER_INTL = '+__ ___ ___ __ __'
MIN_DIGITS = {'tr': 10}                       # diğer diller: 7
