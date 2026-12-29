#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Çizgi Yapı logosundan site varlıklarını üretir.

YALNIZCA geliştirme aracıdır: sunucuda/çalışma zamanında KULLANILMAZ (numpy + Pillow gerekir).
Logo yeniden ÇİZİLMEZ; müşterinin verdiği görüntüden parçalar kesilip ölçeklenir.

Kaynak : tools/logo/kaynak/cizgi-yapi-logo.png   beyaz zeminli logo (müşterinin dosyasının yarı çözünürlüklü kopyası)
Çıktı  : gen/static/logo/cizgi-yapi-yatay.webp   üst menü: amblem solda, yazı sağda, şeffaf zemin
         gen/static/logo/cizgi-yapi-tam.webp     alt bilgi: amblem + yazı + «ALÜMİNYUM SİSTEMLERİ», şeffaf zemin
         gen/static/logo/cizgi-yapi-logo-kare.png  Google işletme bilgisi (schema.org «logo»): kare, beyaz zeminli, şeffaflık YOK
         gen/static/logo/favicon-48.png, favicon-192.png   sekme simgesi (beyaz yuvarlak plaka üzerinde amblem)
         gen/static/favicon.ico, gen/static/apple-touch-icon.png
         gen/static/logo/manifest.json           boyutlar (HTML'deki width/height buradan okunur)
         panel/static/favicon.png                yönetim paneli simgesi

Beyaz zemin «renkten şeffaflığa» çevrilir; beyaz üzerinde görüntü kaynakla BİREBİR aynıdır (araç bunu doğrular).

Çalıştırma: python tools/logo_hazirla.py [--onizleme /tmp/onizleme.png]
"""
import argparse
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, 'logo', 'kaynak', 'cizgi-yapi-logo.png')
STATIC = os.path.join(ROOT, 'gen', 'static')
OUT = os.path.join(STATIC, 'logo')
PANEL_STATIC = os.path.join(ROOT, 'panel', 'static')

# ---- ayarlar (görsel denemelerle seçildi) -------------------------------------------------------------------------
YATAY_H = 120            # üst menü görseli piksel yüksekliği (ekranda ~44 px; 2,7 kat ayrıntı)
YAZI_ORANI = 0.41        # yazı yüksekliği / amblem yüksekliği
YAZI_KAYMA = 4           # yazıyı (YATAY_H=120 için) aşağı iter; amblemin dalgasıyla hizalar
BOSLUK_ORANI = 0.17      # amblem ile yazı arası / amblem yüksekliği
TAM_GENISLIK = 640       # alt bilgi görseli piksel genişliği (ekranda ~232 px)
PLAKA_ORANI = 0.90       # simgede amblem genişliği / plaka genişliği
PLAKA_YARICAP = 0.22
KARE = 600               # Google logosu: kare tuval (en az 112x112 istenir)
KARE_ORANI = 0.80        # logo genişliği / tuval; yuvarlak kırpmada bile alt yazı taşmaz


def beyazi_seffaf_yap(rgb):
    """Beyaz zemini şeffaflığa çevirir (alpha = 1 - en koyu kanal). Beyaz üzerinde sonuç kaynağın aynısıdır."""
    a = np.asarray(rgb.convert('RGB'), dtype=np.float64) / 255.0
    alpha = 1.0 - a.min(axis=2)
    den = np.maximum(alpha, 1e-6)[..., None]
    fg = np.clip((a - (1.0 - alpha)[..., None]) / den, 0.0, 1.0)
    out = np.dstack([fg, alpha])
    out[alpha < 0.5 / 255] = 0
    return Image.fromarray(np.rint(out * 255).astype(np.uint8), 'RGBA')


def beyaz_uzerinde(rgba):
    bg = Image.new('RGBA', rgba.size, (255, 255, 255, 255))
    bg.alpha_composite(rgba)
    return bg.convert('RGB')


def bantlar(rgba, bosluk=20):
    """Satırlara göre ayrılmış bantlar (amblem, yazı, alt yazı)."""
    rows = (np.asarray(rgba.getchannel('A')) > 3).any(axis=1)
    out, s, gap, last = [], None, 0, 0
    for y, r in enumerate(rows):
        if r:
            if s is None:
                s = y
            last, gap = y, 0
        elif s is not None:
            gap += 1
            if gap >= bosluk:
                out.append((s, last))
                s = None
    if s is not None:
        out.append((s, last))
    return out


def bant_kes(rgba, b):
    sub = rgba.crop((0, b[0], rgba.width, b[1] + 1))
    xs = np.where((np.asarray(sub.getchannel('A')) > 3).any(axis=0))[0]
    return sub.crop((int(xs.min()), 0, int(xs.max()) + 1, sub.height))


def olcekle(im, w, h):
    return im.resize((w, h), Image.LANCZOS)          # RGBA'da Pillow önceden çarpılmış alfa ile ölçekler (halka yok)


def yatay_logo(amb, yazi):
    E = YATAY_H
    ew = round(E * amb.width / amb.height)
    yh = round(E * YAZI_ORANI)
    yw = round(yh * yazi.width / yazi.height)
    gap = round(E * BOSLUK_ORANI)
    c = Image.new('RGBA', (ew + gap + yw, E), (0, 0, 0, 0))
    c.alpha_composite(olcekle(amb, ew, E), (0, 0))
    c.alpha_composite(olcekle(yazi, yw, yh), (ew + gap, (E - yh) // 2 + YAZI_KAYMA))
    return c


def tam_logo(rgba):
    full = rgba.crop(rgba.getbbox())
    return olcekle(full, TAM_GENISLIK, round(TAM_GENISLIK * full.height / full.width))


def kare_logo(rgba):
    """Tam logo, beyaz kare tuvalin ortasında. Arama sonuçlarında hangi zemine konursa konsun aynı görünür (şeffaflık yok)."""
    full = rgba.crop(rgba.getbbox())
    w = round(KARE * KARE_ORANI)
    h = round(w * full.height / full.width)
    c = Image.new('RGBA', (KARE, KARE), (255, 255, 255, 255))
    c.alpha_composite(olcekle(full, w, h), ((KARE - w) // 2, (KARE - h) // 2))
    return c.convert('RGB')


def plaka(amb, boyut, tam_kare=False, oran=PLAKA_ORANI):
    """Beyaz plaka üzerinde ortalanmış amblem (4 kat örnekleyip küçültülür)."""
    ss = 4
    big = boyut * ss
    pl = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(pl)
    if tam_kare:
        d.rectangle([0, 0, big, big], fill=(255, 255, 255, 255))
    else:
        d.rounded_rectangle([0, 0, big - 1, big - 1], radius=int(big * PLAKA_YARICAP), fill=(255, 255, 255, 255))
    w = int(big * oran)
    h = round(w * amb.height / amb.width)
    pl.alpha_composite(amb.resize((w, h), Image.LANCZOS), ((big - w) // 2, (big - h) // 2))
    out = pl.resize((boyut, boyut), Image.LANCZOS)
    if boyut <= 64:
        out = out.filter(ImageFilter.UnsharpMask(radius=0.6, percent=70, threshold=0))
    return out


def kaydet_webp(im, yol):
    im.save(yol, 'WEBP', lossless=True, quality=100, method=6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--onizleme', help='kontrol için önizleme sayfası (PNG) yazar')
    args = ap.parse_args()

    rgb = Image.open(SRC).convert('RGB')
    rgba = beyazi_seffaf_yap(rgb)
    # doğrulama: beyaz zemin üzerinde kaynakla birebir aynı mı?
    fark = np.abs(np.asarray(beyaz_uzerinde(rgba), dtype=np.int16) - np.asarray(rgb, dtype=np.int16)).max()
    if fark > 1:
        sys.exit('Şeffaflaştırma kaynakla uyuşmuyor (en büyük fark %d).' % fark)
    b = bantlar(rgba)
    if len(b) != 3:
        sys.exit('Logoda 3 bant (amblem, yazı, alt yazı) bekleniyordu, %d bulundu.' % len(b))
    amb, yazi, _slogan = [bant_kes(rgba, x) for x in b]

    os.makedirs(OUT, exist_ok=True)
    yatay = yatay_logo(amb, yazi)
    tam = tam_logo(rgba)
    kaydet_webp(yatay, os.path.join(OUT, 'cizgi-yapi-yatay.webp'))
    kaydet_webp(tam, os.path.join(OUT, 'cizgi-yapi-tam.webp'))
    kare = kare_logo(rgba)
    kare.save(os.path.join(OUT, 'cizgi-yapi-logo-kare.png'), optimize=True)

    f48, f192 = plaka(amb, 48), plaka(amb, 192)
    f48.save(os.path.join(OUT, 'favicon-48.png'), optimize=True)
    f192.save(os.path.join(OUT, 'favicon-192.png'), optimize=True)
    plaka(amb, 180, tam_kare=True, oran=0.82).convert('RGB').save(os.path.join(STATIC, 'apple-touch-icon.png'), optimize=True)
    base = plaka(amb, 256)
    base.save(os.path.join(STATIC, 'favicon.ico'), sizes=[(16, 16), (32, 32), (48, 48)])
    plaka(amb, 96).save(os.path.join(PANEL_STATIC, 'favicon.png'), optimize=True)

    man = {
        'yatay': {'dosya': 'cizgi-yapi-yatay.webp', 'w': yatay.width, 'h': yatay.height},
        'tam': {'dosya': 'cizgi-yapi-tam.webp', 'w': tam.width, 'h': tam.height},
        'kare': {'dosya': 'cizgi-yapi-logo-kare.png', 'w': kare.width, 'h': kare.height},
    }
    with open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1)
        f.write('\n')
    for n in sorted(os.listdir(OUT)):
        print('%-26s %6.1f KB' % (n, os.path.getsize(os.path.join(OUT, n)) / 1024))
    for p in (os.path.join(STATIC, 'favicon.ico'), os.path.join(STATIC, 'apple-touch-icon.png'), os.path.join(PANEL_STATIC, 'favicon.png')):
        print('%-26s %6.1f KB' % (os.path.relpath(p, ROOT), os.path.getsize(p) / 1024))
    print('yatay %dx%d, tam %dx%d, kare %dx%d, kaynak farkı %d' % (yatay.width, yatay.height, tam.width, tam.height, kare.width, kare.height, fark))

    if args.onizleme:
        onizleme(args.onizleme, yatay, tam, amb)


def onizleme(yol, yatay, tam, amb):
    W, H = 1400, 980
    sheet = Image.new('RGB', (W, H), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    # 1) üst menü: ekran boyu (44 px) ve 2 kat
    y = 20
    for hh in (46, 92):
        im = olcekle(yatay, round(yatay.width * hh / yatay.height), hh)
        sheet.paste(im, (20, y), im)
        y += hh + 14
    # 2) alt bilgi: koyu zeminde beyaz plaka (232 px)
    dark = Image.new('RGB', (620, 330), (16, 18, 20))
    pl = Image.new('RGB', (232 + 40, 178 + 30), (255, 255, 255))
    t = olcekle(tam, 232, round(232 * tam.height / tam.width))
    pl.paste(t, (20, 15), t)
    dark.paste(pl, (30, 30))
    sheet.paste(dark, (760, 20))
    # 3) simgeler: açık ve koyu zeminde 16/32/48/96/192
    y0 = 360
    for bgc, x0 in (((255, 255, 255), 20), ((32, 33, 36), 460)):
        d.rectangle([x0 - 10, y0 - 10, x0 + 410, y0 + 260], fill=bgc)
        x = x0
        for s in (16, 32, 48, 96, 192):
            ic = plaka(amb, s)
            sheet.paste(ic, (x, y0), ic)
            x += s + 14
    # 4) kaynak ile karşılaştırma: beyaz zemin farkı yok; gri zeminde şeffaflık
    gri = Image.new('RGB', (600, 460), (232, 230, 226))
    t2 = olcekle(tam, 420, round(420 * tam.height / tam.width))
    gri.paste(t2, (90, 20), t2)
    sheet.paste(gri, (880, 360))
    sheet.paste(Image.new('RGB', (1, 1)), (0, 0))
    sheet.save(yol)
    print('önizleme:', yol)


if __name__ == '__main__':
    main()
