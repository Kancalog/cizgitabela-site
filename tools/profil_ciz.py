#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Çizgi Yapı — ürün sayfaları için profil kesit çizimleri.

YALNIZCA GELİŞTİRME ARACIDIR (sunucuda çalışmaz, shapely gerektirir). Çıktılar depoya eklenir:
    gen/static/kesit/<ürün>-3b.svg   3B kesik görünüm (kesit yüzü önde, profil arkaya doğru uzar)
    gen/static/kesit/<ürün>-2b.svg   2B kesit çizimi
    gen/static/kesit/manifest.json   her çizimde kullanılan malzeme türleri (sayfadaki açıklama satırı için)

Çizimler TEMSİLİdir: genel alüminyum sistem mantığıyla çizilmiş özgün çizimlerdir; belirli bir üreticinin
seri/katalog çizimi değildir. Birimler milimetre; y ekseni aşağı doğru (SVG ile aynı).

Kullanım:
    python tools/profil_ciz.py              # hepsini üretir
    python tools/profil_ciz.py surme-cam    # yalnız birini üretir
    python tools/profil_ciz.py --sheet /tmp/sheet.png    # üretir + önizleme levhası (PNG, Pillow gerekir)
"""
import json, math, os, subprocess, sys

from shapely.geometry import box, Point, Polygon, MultiPolygon, LineString, GeometryCollection
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'gen', 'static', 'kesit')
CW, CH = 800, 600                      # tuval (piksel)

# ----------------------------------------------------------------- malzeme türleri
# öncelik: sonrakiler öncekini keser (örn. conta, alüminyumdaki yuvayı açar)
KINDS = ['cn', 'gl', 'iv', 'fo', 'fb', 'se', 'al', 'pa', 'st', 'ep']
#          ön dolgu   çizgi      yan yüz (3B)  saydamlık
COL = {
    'al': ('#e9edf2', '#222a33', '#aab5c0', 1.0),     # alüminyum profil
    'pa': ('#f58a3b', '#6d3208', '#ef7d26', 1.0),     # poliamid ısı bariyeri
    'ep': ('#2c3036', '#0c0e11', '#4b5159', 1.0),     # conta / fitil (EPDM)
    'gl': ('#c4e8f6', '#3a84a2', '#a4d6e8', 0.85),    # cam
    'iv': ('#f3e9a6', '#8d8230', '#e0d386', 1.0),     # lamine ara folyo
    'st': ('#98a2ad', '#222931', '#79838e', 1.0),     # çelik / paslanmaz parça
    'fo': ('#f7de93', '#9c7a2a', '#e8c872', 1.0),     # dolgu (poliüretan / kurutucu)
    'fb': ('#f6f1e6', '#7d725d', '#ddd4c0', 1.0),     # kumaş
    'se': ('#6f7a86', '#262d35', '#58626d', 1.0),     # mastik / dolgu
    'cn': ('#efede8', '#8e8b84', '#dad6ce', 1.0),     # zemin / duvar (bağlam)
}
LABEL_TR = {'al': 'Alüminyum profil', 'pa': 'Isı yalıtım bandı (poliamid)', 'ep': 'Conta (EPDM)', 'gl': 'Cam',
            'iv': 'Lamine folyo', 'st': 'Çelik / paslanmaz parça', 'fo': 'Poliüretan dolgu', 'fb': 'Kumaş',
            'se': 'Mastik', 'cn': 'Zemin'}
LEGEND_ORDER = ['al', 'pa', 'ep', 'gl', 'iv', 'st', 'fo', 'fb', 'se']       # açıklama satırı sırası


# ----------------------------------------------------------------- geometri yardımcıları
def R(x, y, w, h):
    return box(x, y, x + w, y + h)


def C(cx, cy, r, seg=10):
    return Point(cx, cy).buffer(r, quad_segs=seg)


def hollow(x, y, w, h, t):
    return R(x, y, w, h).difference(R(x + t, y + t, w - 2 * t, h - 2 * t))


def tube(cx, cy, ro, ri):
    return C(cx, cy, ro, 14).difference(C(cx, cy, ri, 14))


def rnd(g, r):
    """Dış (dışbükey) köşeleri yuvarlar."""
    return g.buffer(-r, join_style=1).buffer(r, join_style=1)


def fil(g, r):
    """İç (içbükey) köşeleri yuvarlar."""
    return g.buffer(r, join_style=1).buffer(-r, join_style=1)


def U(x, y, w, h, t, open_='up', tb=None):
    """U kanal. open_: açık yön. t: cidar, tb: taban kalınlığı."""
    tb = tb or t
    g = R(x, y, w, h)
    if open_ == 'up':
        return g.difference(R(x + t, y - 1, w - 2 * t, h - tb + 1))
    if open_ == 'down':
        return g.difference(R(x + t, y + tb, w - 2 * t, h - tb + 1))
    if open_ == 'left':
        return g.difference(R(x - 1, y + t, w - tb + 1, h - 2 * t))
    return g.difference(R(x + tb, y + t, w - tb + 1, h - 2 * t))        # right


def mv(g, dx, dy):
    return affinity.translate(g, dx, dy)


def rot(g, deg, origin=(0, 0)):
    return affinity.rotate(g, deg, origin=origin)


def mirx(g, x0=0.0):
    """x0 çizgisine göre yatay aynalama."""
    return affinity.scale(g, xfact=-1, yfact=1, origin=(x0, 0))


def swap(g):
    """x ile y'yi değiştirir (yatay kurulan bir parçayı düşeye çevirir)."""
    return affinity.affine_transform(g, [0, 1, 1, 0, 0, 0])


def poly_n(cx, cy, r, n=8, rot_deg=22.5):
    """Düzgün çokgen (sekizgen mil vb.)."""
    return Polygon([(cx + r * math.cos(math.radians(rot_deg + i * 360 / n)), cy + r * math.sin(math.radians(rot_deg + i * 360 / n))) for i in range(n)])


def box_profile(x, y, w, h, t=2.0, r=1.2, hweb=None, vweb=None, ports=(), pr=3.2):
    """Gerçekçi kutu profil: yuvarlatılmış dış köşe, iç boşluk, isteğe bağlı iç gergi (hweb: üstten mesafe,
    vweb: soldan mesafe; sayı ya da liste) ve köşe vida kanalları (ports: 'tl','tr','bl','br')."""
    g = rnd(R(x, y, w, h), r).difference(rnd(R(x + t, y + t, w - 2 * t, h - 2 * t), 0.6))
    for hy in ([hweb] if isinstance(hweb, (int, float)) else (hweb or [])):
        g = g.union(R(x, y + hy, w, t * 0.9))
    for vx in ([vweb] if isinstance(vweb, (int, float)) else (vweb or [])):
        g = g.union(R(x + vx, y, t * 0.9, h))
    off = t + pr * 0.9
    pos = {'tl': (x + off, y + off), 'tr': (x + w - off, y + off), 'bl': (x + off, y + h - off), 'br': (x + w - off, y + h - off)}
    for p in ports:
        cx, cy = pos[p]
        g = g.union(tube(cx, cy, pr, pr * 0.52))
    return g


def gasket(x, y, w, h, hole=True):
    g = rnd(R(x, y, w, h), min(w, h) * 0.28)
    if hole and min(w, h) >= 3.0:
        g = g.difference(C(x + w / 2, y + h / 2, min(w, h) * 0.2, 6))
    return g


def wire(points, width):
    return LineString(points).buffer(width / 2, join_style=1, cap_style=1, quad_segs=4)


class Sec:
    """Bir kesit: (tür, geometri, uzama) parçaları. uzama: 3B'de parçanın boyunun oranı (tekerlek 0.12, vida 0)."""

    def __init__(self):
        self.parts = []

    def add(self, kind, geom, ext=1.0):
        if geom is not None and not geom.is_empty:
            self.parts.append((kind, geom, ext))
        return self

    def extend(self, items):
        for kind, geom, *e in items:
            self.add(kind, geom, e[0] if e else 1.0)
        return self


def polys(g):
    if g is None or g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    if isinstance(g, (MultiPolygon, GeometryCollection)):
        out = []
        for x in g.geoms:
            out += polys(x)
        return out
    return []


def lines(g):
    if g is None or g.is_empty:
        return []
    if isinstance(g, LineString):
        return [g]
    if hasattr(g, 'geoms'):
        out = []
        for x in g.geoms:
            out += lines(x)
        return out
    return []


def resolve(parts):
    """Örtüşmeleri öncelik sırasına göre çözer; her parça diğerlerinden ayrık olur."""
    groups = {}
    for k, g, e in parts:
        groups.setdefault((k, e), []).append(g)
    items = sorted(((KINDS.index(k), k, e, unary_union(gs)) for (k, e), gs in groups.items()), key=lambda t: (t[0], -t[2]))
    out = []
    for i, (_, k, e, g) in enumerate(items):
        higher = unary_union([x[3] for x in items[i + 1:]]) if i + 1 < len(items) else None
        g2 = g.difference(higher) if higher is not None and not higher.is_empty else g
        g2 = unary_union([p for p in polys(g2.buffer(0)) if p.area > 0.25])
        if not g2.is_empty:
            out.append((k, e, g2))
    return out


# ----------------------------------------------------------------- SVG üretimi
def fmt(v):
    s = '%.1f' % v
    return s[:-2] if s.endswith('.0') else s


def path_of(g, T):
    d = []
    for p in polys(g):
        for ring in [p.exterior] + list(p.interiors):
            pts = [T(x, y) for x, y in ring.coords[:-1]]
            d.append('M' + 'L'.join('%s %s' % (fmt(x), fmt(y)) for x, y in pts) + 'Z')
    return ''.join(d)


def mix(hexcol, f):
    """Rengi f çarpanıyla koyulaştırır/açar (f<1 koyu)."""
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    if f <= 1:
        r, g, b = (int(c * f) for c in (r, g, b))
    else:
        k = f - 1
        r, g, b = (int(c + (255 - c) * k) for c in (r, g, b))
    return '#%02x%02x%02x' % tuple(max(0, min(255, c)) for c in (r, g, b))


def fitter(minx, miny, maxx, maxy, margin=32):
    w, h = maxx - minx, maxy - miny
    s = min((CW - 2 * margin) / w, (CH - 2 * margin) / h)
    ox = (CW - w * s) / 2 - minx * s
    oy = (CH - h * s) / 2 - miny * s
    return s, (lambda x, y: (x * s + ox, y * s + oy))


HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">' % (CW, CH, CW, CH))
HATCH = ('<defs><pattern id="h" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         '<rect width="9" height="9" fill="%s"/><line x1="0" y1="0" x2="0" y2="9" stroke="#b5b1a8" stroke-width="1.1"/></pattern></defs>' % COL['cn'][0])


def stroke_w(g, s, base):
    """Küçük parçalarda çizgi inceltilir."""
    minx, miny, maxx, maxy = g.bounds
    m = min(maxx - minx, maxy - miny) * s
    return base if m > 14 else max(0.9, base * m / 14)


def render2d(sec):
    items = resolve(sec.parts)
    allg = unary_union([g for k, e, g in items])
    s, T = fitter(*allg.bounds)
    o = [HEAD, HATCH]
    for k, e, g in items:
        fill, line, _, op = COL[k]
        if k == 'cn':
            o.append('<path d="%s" fill="url(#h)" stroke="%s" stroke-width="1.4" fill-rule="evenodd"/>' % (path_of(g, T), line))
            continue
        o.append('<path d="%s" fill="%s"%s stroke="%s" stroke-width="%s" stroke-linejoin="round" fill-rule="evenodd"/>' % (
            path_of(g, T), fill, ' fill-opacity="%s"' % op if op < 1 else '', line, fmt(stroke_w(g, s, 2.3))))
    o.append('</svg>')
    return ''.join(o), [k for k, e, g in items if k != 'cn']



# ----------------------------------------------------------------- ortak alt montajlar
def igu(x0, x1, y0, t1=6, gap=16, t2=6, edge='right', sp_w=7, seal_w=5):
    """Yatay ısıcam: x0..x1 arası, üst yüzü y0. edge: kenarın yönü ('right'/'left'/None)."""
    p = [('gl', R(x0, y0, x1 - x0, t1)), ('gl', R(x0, y0 + t1 + gap, x1 - x0, t2))]
    yc = y0 + t1
    if edge == 'right':
        p += [('al', hollow(x1 - seal_w - sp_w, yc, sp_w, gap, 0.9)), ('se', R(x1 - seal_w, yc, seal_w, gap))]
    elif edge == 'left':
        p += [('al', hollow(x0 + seal_w, yc, sp_w, gap, 0.9)), ('se', R(x0, yc, seal_w, gap))]
    return p


def lam(x0, x1, y0, t=6, pvb=1.6):
    """Yatay lamine cam (iki cam + folyo)."""
    return [('gl', R(x0, y0, x1 - x0, t)), ('iv', R(x0, y0 + t, x1 - x0, pvb)), ('gl', R(x0, y0 + t + pvb, x1 - x0, t))]


PRODUCTS = {}          # slug → (başlık, kurucu fonksiyon)


def product(slug, title):
    def deco(fn):
        PRODUCTS[slug] = (title, fn)
        return fn
    return deco


LIGHT = (-0.45, -0.89)       # ışık yukarı-soldan


def unit(v):
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n)


def render3d(sec, depth=0.34, ang=31):
    """Eğik (oblik) izdüşümle 3B kesik görünüm: kesit yüzü önde, profil sağ-yukarı doğru uzar.
    Yan yüzler ressam algoritmasıyla (derinlik anahtarına göre) çizilir; köşe ve uç çizgileri aynı sırada araya girer."""
    items = resolve(sec.parts)
    allg = unary_union([g for k, e, g in items])
    minx, miny, maxx, maxy = allg.bounds
    w, h = maxx - minx, maxy - miny
    E = depth * max(w, h * 1.1)
    c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    d = (E * c, -E * sn)
    du = (c, -sn)
    s, T = fitter(minx, miny + d[1], maxx + d[0], maxy, margin=30)
    L = unit(LIGHT)

    elems = []                                   # (anahtar, sıra, tür, veri)
    for i, (k, e, g) in enumerate(items):
        if e <= 0:
            continue
        others = unary_union([x[2] for j, x in enumerate(items) if j != i and x[1] > 0])
        near = others.buffer(0.05) if not others.is_empty else None
        dk = (d[0] * e, d[1] * e)
        for poly in polys(g.simplify(0.04, preserve_topology=True)):
            for ring in [poly.exterior] + list(poly.interiors):
                line = LineString(ring.coords)
                pieces = lines(line.difference(near)) if near is not None else [line]
                for seg in pieces:
                    pts = list(seg.coords)
                    edges = []
                    for a, b in zip(pts, pts[1:]):
                        ex, ey = b[0] - a[0], b[1] - a[1]
                        ln = math.hypot(ex, ey)
                        if ln < 0.05:
                            continue
                        n = (ey / ln, -ex / ln)
                        mid = ((a[0] + b[0]) / 2 + n[0] * 0.08, (a[1] + b[1]) / 2 + n[1] * 0.08)
                        if poly.contains(Point(mid)):
                            n = (-n[0], -n[1])
                        edges.append((a, b, n, n[0] * du[0] + n[1] * du[1] > 0.02))
                    for a, b, n, vis in edges:
                        if not vis:
                            continue
                        ndl = n[0] * L[0] + n[1] * L[1]
                        f = 0.80 + 0.17 * (ndl + 1)
                        key = ((a[0] + b[0]) / 2) * c - ((a[1] + b[1]) / 2) * sn
                        fill = mix(COL[k][2], f)
                        q = [T(*a), T(*b), T(b[0] + dk[0], b[1] + dk[1]), T(a[0] + dk[0], a[1] + dk[1])]
                        elems.append((key, 0, 'q', (k, fill, mix(fill, 0.9), q)))
                        elems.append((key, 1, 'l', (0.26, [T(a[0] + dk[0], a[1] + dk[1]), T(b[0] + dk[0], b[1] + dk[1])])))
                    closed = len(pts) > 3 and pts[0] == pts[-1]
                    m = len(edges)
                    for j in range(m if closed else m - 1):
                        e1, e2 = edges[j], edges[(j + 1) % m]
                        if not (e1[3] or e2[3]):
                            continue
                        dot = max(-1.0, min(1.0, e1[2][0] * e2[2][0] + e1[2][1] * e2[2][1]))
                        if math.degrees(math.acos(dot)) > 28:
                            v = e1[1]
                            key = v[0] * c - v[1] * sn
                            elems.append((key, 2, 'l', (0.42, [T(*v), T(v[0] + dk[0], v[1] + dk[1])])))
    elems.sort(key=lambda t: (round(t[0], 4), t[1]))

    o = [HEAD, HATCH]
    cur = None
    def flush():
        if cur is None:
            return
        if cur[0] == 'q':
            _, k, fill, line, ds = cur
            op = COL[k][3]
            o.append('<path d="%s" fill="%s" stroke="%s" stroke-width=".6" stroke-linejoin="round"%s/>' % (
                ''.join(ds), fill, line, ' fill-opacity="%s" stroke-opacity="%s"' % (op, op) if op < 1 else ''))
        else:
            _, op, ds = cur
            o.append('<path d="%s" fill="none" stroke="#1d242b" stroke-opacity="%s" stroke-width="1" stroke-linecap="round"/>' % (''.join(ds), op))
    for key, order, typ, data in elems:
        if typ == 'q':
            k, fill, line, q = data
            dstr = 'M' + 'L'.join('%s %s' % (fmt(x), fmt(y)) for x, y in q) + 'Z'
            if cur and cur[0] == 'q' and cur[1] == k and cur[2] == fill:
                cur[4].append(dstr)
            else:
                flush()
                cur = ('q', k, fill, line, [dstr])
        else:
            op, q = data
            dstr = 'M%s %sL%s %s' % (fmt(q[0][0]), fmt(q[0][1]), fmt(q[1][0]), fmt(q[1][1]))
            if cur and cur[0] == 'l' and cur[1] == op:
                cur[2].append(dstr)
            else:
                flush()
                cur = ('l', op, [dstr])
    flush()
    # kesit yüzü (önde)
    for k, e, g in items:
        fill, line, _, op = COL[k]
        if k == 'cn':
            o.append('<path d="%s" fill="url(#h)" stroke="%s" stroke-width="1.4" fill-rule="evenodd"/>' % (path_of(g, T), line))
            continue
        o.append('<path d="%s" fill="%s"%s stroke="%s" stroke-width="%s" stroke-linejoin="round" fill-rule="evenodd"/>' % (
            path_of(g, T), fill, ' fill-opacity="%s"' % op if op < 1 else '', line, fmt(stroke_w(g, s, 2.0))))
    o.append('</svg>')
    return ''.join(o), [k for k, e, g in items if k != 'cn']


# ----------------------------------------------------------------- ek yardımcılar
def ell(cx, cy, rx, ry, rot_deg=0.0):
    g = affinity.scale(Point(0, 0).buffer(1, quad_segs=24), rx, ry)
    if rot_deg:
        g = affinity.rotate(g, rot_deg, origin=(0, 0))
    return affinity.translate(g, cx, cy)


def rpt(x, y, deg, origin):
    """Bir noktayı shapely'nin döndürme yönüyle döndürür."""
    t = math.radians(deg)
    ox, oy = origin
    return (ox + (x - ox) * math.cos(t) - (y - oy) * math.sin(t), oy + (x - ox) * math.sin(t) + (y - oy) * math.cos(t))


def igu3(x0, x1, y0, t=4, gap=12, edge='left', sp_w=7, seal_w=5):
    """Yatay üçlü ısıcam (3 cam, 2 aralık)."""
    p = [('gl', R(x0, y0 + i * (t + gap), x1 - x0, t)) for i in range(3)]
    for i in range(2):
        yc = y0 + t + i * (t + gap)
        if edge == 'left':
            p += [('al', hollow(x0 + seal_w, yc, sp_w, gap, 0.9)), ('se', R(x0, yc, seal_w, gap))]
        else:
            p += [('al', hollow(x1 - seal_w - sp_w, yc, sp_w, gap, 0.9)), ('se', R(x1 - seal_w, yc, seal_w, gap))]
    return p


def mapped(sec, fn):
    out = Sec()
    for k, g, e in sec.parts:
        out.add(k, fn(g), e)
    return out


def both(s, items, mirror_x0=0.0):
    """Parça listesini hem olduğu gibi hem x0 eksenine göre aynalanmış olarak ekler."""
    for kind, g, *e in items:
        s.add(kind, g, e[0] if e else 1.0)
        s.add(kind, mirx(g, mirror_x0), e[0] if e else 1.0)


def top_cap(s, half=26, y_plate=-1.0, h_plate=4.5, cap_h=13.2, ext_screw=(-1, 50)):
    """Baskı plakası + kapak (çıta) + vida."""
    s.add('al', rnd(R(-half, y_plate, 2 * half, h_plate), 1.0))
    top = y_plate - cap_h
    cap = rnd(R(-half, top, 2 * half, cap_h + 0.2), 2.0).difference(R(-half + 2.6, top + 2.6, 2 * half - 5.2, cap_h - 2.4))
    for sx in (-1, 1):
        cap = cap.union(Polygon([(sx * (half - 2.6), y_plate - 2.0), (sx * (half - 5.6), y_plate + 0.1), (sx * (half - 2.6), y_plate + 1.6)]))
    s.add('al', cap)
    s.add('st', R(-1.7, ext_screw[0], 3.4, ext_screw[1] - ext_screw[0]), 0.08)


# =================================================================== ÜRÜNLER
@product('giydirme-cephe', 'Giydirme cephe — baskı çıtalı düşey taşıyıcı')
def p_giydirme():
    s = Sec()
    for kind, g in igu(9, 95, 8, 6, 16, 6, edge='left'):
        s.add(kind, g); s.add(kind, mirx(g))
    for y in (3.5, 36):
        g = gasket(9, y, 17, 4.5)
        s.add('ep', g); s.add('ep', mirx(g))
    top_cap(s, 26, ext_screw=(-1, 51))
    s.add('pa', R(-6.5, 3.5, 13, 32.5))                                          # ısı yalıtım bandı
    body = box_profile(-26, 40.5, 52, 84, 2.3, r=1.6, hweb=[40.0])
    body = body.union(R(-7, 36, 14, 5)).union(tube(0, 47.5, 5.2, 2.7)).union(R(-5.2, 40.5, 10.4, 4))
    s.add('al', body)
    return s


@product('kapi-pencere', 'Isı yalıtımlı kapı-pencere — kasa, kanat ve ısıcam')
def p_kapi_pencere():
    s = Sec()
    # kasa
    s.add('al', box_profile(-62, 0, 56, 26, 2.0, r=1.2, vweb=[22], ports=('bl',), pr=2.8))
    s.add('al', box_profile(-62, 62, 56, 30, 2.0, r=1.2, vweb=[22], ports=('tl',), pr=2.8))
    s.add('pa', R(-59, 23.8, 3.4, 40.4)); s.add('pa', R(-12.4, 23.8, 3.4, 40.4))
    # kanat
    s.add('al', box_profile(6, 0, 62, 26, 2.0, r=1.2, vweb=[30], ports=('tr',), pr=2.8))
    s.add('al', box_profile(6, 62, 62, 30, 2.0, r=1.2, vweb=[30], ports=('br',), pr=2.8))
    s.add('pa', R(9, 23.8, 3.4, 40.4)); s.add('pa', R(22, 23.8, 3.4, 40.4))
    # ısıcam ve contalar
    for kind, g in igu(30, 118, 30, 6, 16, 6, edge='left'):
        s.add(kind, g)
    s.add('ep', R(34, 26, 24, 4)); s.add('ep', R(34, 58, 24, 4))
    # kasa-kanat orta contaları
    s.add('ep', rnd(R(-6, 10, 12, 6), 1.2)); s.add('ep', rnd(R(-6, 74, 12, 6), 1.2))
    return s


@product('surme-cam', 'Sürme cam — alt ray, kanat çıtası ve makara')
def p_surme():
    s = Sec()
    s.add('al', fil(R(-62, 52, 124, 4).union(R(-62, 34, 3, 20)).union(R(59, 34, 3, 20)), 1.0))
    s.add('al', R(-14, 47, 28, 5))                                              # ray taşıyıcı blok
    s.add('st', R(-12, 45, 24, 2))                                              # paslanmaz ray
    rail = box_profile(-20, 0, 40, 28, 2.0, r=1.4, ports=('bl', 'br'), pr=2.6).difference(R(-6.5, -1, 13, 20))
    s.add('al', rail)
    s.add('gl', R(-5, -52, 10, 72))
    s.add('ep', R(-6.5, 0, 1.5, 20)); s.add('ep', R(5, 0, 1.5, 20))
    s.add('st', R(-3.5, 28, 7, 6), 0.1)                                         # makara braketi
    s.add('ep', tube(0, 38, 7, 4.6), 0.1)                                       # makara lastiği
    s.add('st', C(0, 38, 4.6), 0.1)
    # fırça contalar (kanat altı iki yan)
    s.add('ep', R(-24, 24, 4, 3)); s.add('ep', R(20, 24, 4, 3))
    return s


@product('katlanir-cam', 'Katlanır cam — iki panel arasındaki menteşe')
def p_katlanir():
    s = Sec()
    fa = box_profile(-36, -17, 32, 34, 2.0, r=1.5, ports=('tl', 'bl'), pr=2.6).difference(R(-37, -6.5, 22, 13))
    parts = [('al', fa),
             ('gl', R(-66, -5, 50, 10)),
             ('ep', R(-36, -6.5, 20, 1.5)), ('ep', R(-36, 5, 20, 1.5))]
    both(s, parts, 8.0)
    s.add('al', R(-4, -3, 4.5, 6))                                               # sol panelin menteşe kolu
    s.add('al', tube(8, 0, 9, 4.3))                                              # menteşe kovanı
    s.add('st', C(8, 0, 4.3))                                                    # mil
    s.add('ep', R(17, -6, 3, 12))
    return s


@product('giyotin-cam', 'Giyotin cam — düşey kılavuz ve kanat')
def p_giyotin():
    s = Sec()
    col = box_profile(-64, -50, 62, 100, 2.4, r=1.8, hweb=[32, 66]).difference(R(-5, -19, 8, 38))
    s.add('al', col)
    s.add('ep', R(-14, -21.5, 12, 2.5)); s.add('ep', R(-14, 19, 12, 2.5))      # fırça tutucular
    s.add('ep', R(-9, -19, 7, 1.6)); s.add('ep', R(-9, 17.4, 7, 1.6))          # fırça telleri
    s.add('st', C(-36, -33, 8)); s.add('st', C(-36, 34, 8))                    # karşı ağırlık çubukları
    st = box_profile(-26, -15, 40, 30, 2.0, r=1.4, ports=('tl', 'bl'), pr=2.6).difference(R(11, -6.5, 4, 13))
    s.add('al', st)
    s.add('gl', R(4, -5, 62, 10))
    s.add('ep', R(2, -6.5, 10, 1.5)); s.add('ep', R(2, 5, 10, 1.5))
    return s


@product('cam-korkuluk', 'Cam korkuluk — zemine bağlı taban profili')
def p_korkuluk():
    s = Sec()
    s.add('cn', R(-90, 46, 180, 36))
    for x in (-36, 12):
        s.add('al', box_profile(x, -10, 24, 42, 2.4, r=1.8))
    s.add('al', box_profile(-36, 30, 72, 16, 2.4, r=1.8, vweb=[34]))
    s.add('ep', R(-12, -2, 3.25, 30)); s.add('ep', R(8.75, -2, 3.25, 30))
    s.add('ep', R(-8.75, 28, 17.5, 2))
    for kind, g in lam(-84, 28, -8.75, 8, 1.5):
        s.add(kind, swap(g))
    s.add('st', R(-2.5, 38, 5, 40), 0.08)                                       # ankraj
    s.add('st', R(-8, 33.5, 16, 4), 0.08)
    return s


@product('cam-tavan', 'Cam tavan — su tahliyeli taşıyıcı kiriş')
def p_tavan():
    s = Sec()
    for kind, g in igu(9, 95, 8, 6, 16, 6, edge='left'):
        s.add(kind, g); s.add(kind, mirx(g))
    for y in (3.5, 36):
        g = gasket(9, y, 20, 4.5)
        s.add('ep', g); s.add('ep', mirx(g))
    top_cap(s, 28, ext_screw=(-1, 56))
    s.add('pa', R(-6.5, 3.5, 13, 32.5))
    body = box_profile(-30, 50, 60, 100, 2.4, r=1.6, hweb=[44])
    body = body.union(R(-30, 40.5, 10, 10)).union(R(20, 40.5, 10, 10))          # omuzlar (cam yatağı)
    body = body.union(R(-7, 36, 14, 14)).union(tube(0, 56, 5.2, 2.7))
    s.add('al', fil(body, 0.8))
    return s


@product('acilir-kapanir-cam-cati', 'Açılır-kapanır cam çatı — ray kanalı, oluk ve kanat')
def p_acilir():
    s = Sec()
    beam = box_profile(0, 31, 62, 72, 2.4, r=1.6, hweb=[34])
    chan = U(2, 12, 58, 20, 2.4, 'up', tb=3.0)
    s.add('al', fil(beam.union(chan), 0.8))
    s.add('al', U(-30, 44, 32, 16, 2.2, 'up', tb=2.6))                          # su oluğu
    s.add('ep', tube(31, 22, 7, 4.6), 0.1); s.add('st', C(31, 22, 4.6), 0.1)    # tekerlek
    s.add('st', R(29.5, 6, 3, 16), 0.1)
    frame = box_profile(8, -40, 46, 46, 2.2, r=1.6, ports=('tr', 'br'), pr=2.6).difference(R(7, -28.5, 6, 31))
    s.add('al', frame)
    for kind, g in igu(-62, 36, -27, 6, 16, 6, edge='right'):
        s.add(kind, g)
    s.add('ep', R(10, -30, 18, 3)); s.add('ep', R(10, 1, 18, 3))
    return s


@product('bioklimatik-pergola', 'Bioklimatik pergola — lüver kanat ve oluklu kiriş')
def p_pergola():
    s = Sec()
    s.add('al', box_profile(-46, 22, 92, 74, 2.6, r=2.0, hweb=[30, 52], ports=('bl', 'br')))
    s.add('al', U(-46, 6, 92, 16, 2.4, 'up', tb=3.0))                           # oluk
    rot_deg, org = -9, (0, -26)
    blade = ell(0, -26, 64, 12, rot_deg).difference(ell(0, -26, 61.4, 9.4, rot_deg))
    web = affinity.rotate(R(-1.2, -37, 2.4, 22), rot_deg, origin=org)
    s.add('al', blade.union(web))
    for sx in (-1, 1):
        tx, ty = rpt(sx * 64, -26, rot_deg, org)
        s.add('ep', tube(tx - sx * 2.0, ty, 3.8, 1.6))                          # kenar contası
    s.add('al', R(-5, -26, 10, 33))                                              # mafsal desteği
    s.add('al', tube(0, -26, 7.5, 3.0))
    s.add('st', C(0, -26, 3.0))
    return s


@product('kis-bahcesi', 'Kış bahçesi — ısı yalıtımlı kolon ve üçlü cam')
def p_kis():
    s = Sec()
    for kind, g in igu3(9, 90, 0, 4, 12, 'left'):
        s.add(kind, g); s.add(kind, mirx(g))
    for y in (-4.5, 36):
        g = gasket(9, y, 17, 4.5)
        s.add('ep', g); s.add('ep', mirx(g))
    top_cap(s, 25, y_plate=-9, ext_screw=(-9, 54))
    outer = box_profile(-30, 40.5, 60, 22, 2.2, r=1.4).union(R(-4, 42.7, 8, 6)).union(tube(0, 52.5, 5.2, 2.7))
    s.add('al', outer)
    s.add('al', box_profile(-30, 68.5, 60, 52, 2.2, r=1.6, hweb=[24], ports=('tl', 'tr'), pr=2.8))
    s.add('pa', R(-26.5, 60.5, 3.5, 10.2)); s.add('pa', R(23, 60.5, 3.5, 10.2))
    return s


@product('ruzgarlik', 'Rüzgârlık — zemine gömülü kanal ve temperli cam')
def p_ruzgarlik():
    s = Sec()
    s.add('cn', R(-90, 0, 180, 70).difference(R(-11, -1, 22, 55)))
    s.add('al', fil(U(-11, 0, 22, 54, 3.0, 'up', tb=4.0), 0.8))
    s.add('al', R(-24, -2.5, 16, 2.5)); s.add('al', R(8, -2.5, 16, 2.5))
    s.add('gl', R(-5, -92, 10, 138))
    s.add('ep', R(-5, 46, 10, 4))
    s.add('ep', R(-8, 4, 3, 42)); s.add('ep', R(5, 4, 3, 42))
    return s


@product('tenteli-sistemler', 'Tenteli sistemler — kaset, boru ve kumaş')
def p_tenteli():
    s = Sec()
    s.add('cn', R(-118, -80, 34, 160))
    outer = rnd(R(-84, -72, 170, 144), 30)
    inner = rnd(R(-80.4, -68.4, 162.8, 136.8), 27)
    s.add('al', outer.difference(inner).difference(R(0, 56, 70, 20)))
    s.add('al', tube(-6, 0, 34, 30))
    s.add('fb', C(-6, 0, 52).difference(C(-6, 0, 34)))
    s.add('fb', R(46, 0, 3, 100))
    s.add('st', C(-6, 0, 22)); s.add('al', tube(-6, 0, 9, 4))
    s.add('al', box_profile(33, 96, 29, 20, 2.0, r=1.6))
    s.add('ep', R(-1, 66, 4, 8)); s.add('ep', R(65, 66, 4, 8))
    return s


@product('panjur', 'Panjur — poliüretan dolgulu lamel dizisi')
def p_panjur():
    s = Sec()
    h, w, pitch = 34.0, 9.6, 37.0
    for i in range(3):
        y0 = i * pitch
        body = rnd(R(0, y0, w, h), 2.0)
        cav = rnd(R(1.0, y0 + 1.0, w - 2.0, h - 2.0), 1.2)
        shell = body.difference(cav).union(R(w * 0.55, y0 - 2.4, 3.2, 2.6)).union(R(1.0, y0 + h - 0.2, 3.4, 2.6))
        s.add('al', shell)
        s.add('fo', cav)
    yb = 3 * pitch
    s.add('al', R(2.0, yb - 3, 5.6, 6))
    s.add('al', box_profile(-14, yb + 2, 37.6, 26, 2.0, r=1.6, hweb=[12]))
    s.add('ep', tube(4.8, yb + 33.5, 3.6, 1.6)); s.add('ep', R(3.8, yb + 28, 2.0, 2.4))
    return mapped(s, swap)


@product('otomatik-kapi', 'Otomatik kapı — kasa kutusu, ray ve kanat')
def p_otomatik():
    s = Sec()
    hd = box_profile(-72, 0, 144, 96, 2.4, r=2.0, hweb=[52]).difference(R(-8, 93, 24, 6))
    s.add('al', hd)
    s.add('st', R(-26, 40, 24, 4))                                               # ray
    s.add('ep', tube(-14, 31, 9, 6.2), 0.1); s.add('st', C(-14, 31, 6.2), 0.1)
    s.add('st', R(-14, 28, 17, 6), 0.1)
    s.add('st', R(0, 28, 6, 72), 0.1)                                            # askı plakası
    s.add('ep', R(-18, 93.5, 10, 2.5)); s.add('ep', R(14, 93.5, 10, 2.5))        # fırça
    leaf = box_profile(-24, 98, 54, 38, 2.0, r=1.5, ports=('bl', 'br'), pr=2.6).difference(R(-3.5, 133, 13, 5))
    s.add('al', leaf)
    s.add('gl', R(-2, 108, 10, 70))
    s.add('ep', R(-3.5, 112, 1.5, 24)); s.add('ep', R(8, 112, 1.5, 24))
    return s


@product('geleneksel-sistemler', 'Geleneksel sistemler — ısı bariyersiz kasa ve kanat')
def p_geleneksel():
    s = Sec()
    s.add('al', box_profile(-56, 0, 56, 48, 1.8, r=1.2, vweb=[26], hweb=[22], ports=('tl', 'bl'), pr=2.8))
    s.add('al', box_profile(8, 6, 52, 38, 1.8, r=1.2, vweb=[24], ports=('tr', 'br'), pr=2.6).difference(R(57, 12.5, 5, 9)))
    s.add('gl', R(36, 14, 100, 6))
    s.add('ep', R(44, 12.5, 16, 1.5)); s.add('ep', R(44, 20, 16, 1.5))
    s.add('ep', rnd(R(0, 21, 8, 5), 1.2))
    return s


@product('ofis-bolme', 'Ofis bölme — orta taşıyıcı ve iki cam')
def p_ofis():
    s = Sec()
    post = box_profile(-28, -24, 56, 48, 2.0, r=1.6, ports=('tl', 'tr', 'bl', 'br'), pr=3.0)
    post = post.difference(R(-29, -6.5, 14, 13)).difference(R(15, -6.5, 14, 13))
    s.add('al', post)
    s.add('al', rnd(R(-22, -28.5, 44, 4), 1.2)); s.add('al', rnd(R(-22, 24.5, 44, 4), 1.2))   # klips çıtalar
    parts = [('gl', R(-70, -5, 56, 10)), ('ep', R(-28, -6.5, 14, 1.5)), ('ep', R(-28, 5, 14, 1.5))]
    both(s, parts, 0.0)
    return s


@product('cam-kombinasyonlari', 'Cam kombinasyonları — ısıcam, lamine ve tek cam kenarı')
def p_cam_komb():
    s = Sec()
    # yalıtım camı kenarı
    s.add('gl', R(0, -70, 6, 70)); s.add('gl', R(22, -70, 6, 70))
    s.add('al', hollow(7.3, -14, 13.4, 9, 0.9)); s.add('fo', R(8.2, -13.1, 11.6, 7.2))
    s.add('se', R(6, -14, 1.3, 9)); s.add('se', R(20.7, -14, 1.3, 9)); s.add('se', R(6, -5, 16, 5))
    # lamine cam kenarı
    for kind, g in lam(-70, 0, 46, 4, 1.5):
        s.add(kind, swap(g))
    # tek cam (temperli) kenarı
    s.add('gl', R(72, -70, 10, 70))
    return s


@product('mesh-panel', 'Mesh panel — alüminyum çerçeve ve tel örgü')
def p_mesh():
    s = Sec()
    s.add('al', box_profile(-44, -22, 44, 44, 2.0, r=1.5, vweb=[20], ports=('tr', 'br'), pr=3.0).difference(R(-3, -3.2, 5, 6.4)))
    s.add('ep', R(-2, -5.2, 4, 2)); s.add('ep', R(-2, 3.2, 4, 2))
    A, period, x0 = 1.4, 14.0, 4.0
    pts = [(x0 + i * 0.5, A * math.sin(2 * math.pi * (x0 + i * 0.5 - x0) / period)) for i in range(0, 181)]
    s.add('st', wire(pts, 2.8), 0.03)
    k = 0
    while True:
        x = x0 + period / 4 + k * period / 2
        if x > pts[-1][0]:
            break
        y = -A if k % 2 == 0 else A
        s.add('st', C(x, y, 1.4, 8), 1.0)
        k += 1
    return s


def build_all(only=None):
    os.makedirs(OUT, exist_ok=True)
    man = {}
    for slug, (title, fn) in PRODUCTS.items():
        if only and slug not in only:
            continue
        sec = fn()
        s3, k3 = render3d(sec)
        s2, k2 = render2d(sec)
        with open(os.path.join(OUT, slug + '-3b.svg'), 'w', encoding='utf-8') as f:
            f.write(s3)
        with open(os.path.join(OUT, slug + '-2b.svg'), 'w', encoding='utf-8') as f:
            f.write(s2)
        kinds = [k for k in LEGEND_ORDER if k in k2]
        man[slug] = {'kinds': kinds, 'title': title}
        print('%-26s 3b %5.1f KB  2b %5.1f KB  %s' % (slug, len(s3) / 1024, len(s2) / 1024, ','.join(kinds)))
    mf = os.path.join(OUT, 'manifest.json')
    old = {}
    if only and os.path.isfile(mf):
        with open(mf, encoding='utf-8') as f:
            old = json.load(f)
    old.update(man)
    with open(mf, 'w', encoding='utf-8') as f:
        json.dump(dict(sorted(old.items())), f, ensure_ascii=False, indent=1)
    return man


def sheet(path, slugs=None, per=3):
    """Önizleme levhası (PNG): her ürün için 3B + 2B yan yana. rsvg-convert ve Pillow gerekir."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 17)
    tmp = '/tmp/kesit-png'
    os.makedirs(tmp, exist_ok=True)
    rows = []
    for slug, (title, fn) in PRODUCTS.items():
        if slugs and slug not in slugs:
            continue
        pair = []
        for v in ('3b', '2b'):
            png = os.path.join(tmp, '%s-%s.png' % (slug, v))
            subprocess.run(['rsvg-convert', '-w', '520', '-b', 'white', '-o', png, os.path.join(OUT, '%s-%s.svg' % (slug, v))], check=True)
            pair.append(Image.open(png).convert('RGB'))
        rows.append((title, pair))
    tw, th, pad, hd = 520, 390, 12, 30
    outs = []
    for n in range(0, len(rows), per):
        chunk = rows[n:n + per]
        img = Image.new('RGB', (2 * tw + 3 * pad, len(chunk) * (th + hd) + pad), (245, 243, 239))
        dr = ImageDraw.Draw(img)
        for i, (title, pair) in enumerate(chunk):
            y = pad + i * (th + hd)
            dr.text((pad, y + 4), title, fill=(16, 18, 20), font=font)
            for j, im in enumerate(pair):
                img.paste(im, (pad + j * (tw + pad), y + hd - 4))
        p = path.replace('.png', '-%d.png' % (n // per + 1))
        img.save(p)
        outs.append(p)
    return outs


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    sheet_to = None
    if '--sheet' in sys.argv:
        i = sys.argv.index('--sheet')
        sheet_to = sys.argv[i + 1]
        args = [a for a in args if a != sheet_to]
    build_all(set(args) or None)
    if sheet_to:
        print('levha:', sheet(sheet_to, set(args) or None))
