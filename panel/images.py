# -*- coding: utf-8 -*-
"""Görsel yükleme: içerik doğrulanır (uzantıya güvenilmez), yönü düzeltilir, sRGB'ye çevrilir,
alanın boyutuna odak noktasına göre kırpılır, üst veriler (EXIF/GPS) atılarak JPEG olarak yeniden kodlanır."""
import io, hashlib, warnings

from PIL import Image, ImageOps, ImageCms, UnidentifiedImageError

MAX_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 40_000_000
MIN_SIDE = 400
ALLOWED = {'JPEG', 'PNG', 'WEBP'}
Image.MAX_IMAGE_PIXELS = MAX_PIXELS

_SRGB = None


def _srgb():
    global _SRGB
    if _SRGB is None:
        _SRGB = ImageCms.createProfile('sRGB')
    return _SRGB


class ImageError(Exception):
    def __init__(self, msg, status=400):
        super().__init__(msg)
        self.msg, self.status = msg, status


def process(data, size, fx=0.5, fy=0.5, quality=85):
    """data: yüklenen baytlar; size: (genişlik, yükseklik) hedef; fx, fy: 0..1 odak noktası.
    Döner: (jpeg_baytları, uyarı_veya_None, (kaynak_genişlik, kaynak_yükseklik))."""
    if not data:
        raise ImageError('Dosya boş.')
    if len(data) > MAX_BYTES:
        raise ImageError('Dosya çok büyük (en fazla 12 MB).', 413)
    try:
        fx = min(1.0, max(0.0, float(fx)))
        fy = min(1.0, max(0.0, float(fy)))
    except (TypeError, ValueError):
        fx = fy = 0.5
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            im = Image.open(io.BytesIO(data))
            fmt = im.format
            if fmt not in ALLOWED:
                raise ImageError('Yalnızca JPG, PNG veya WebP görsel yüklenebilir.')
            if getattr(im, 'n_frames', 1) > 1 and fmt != 'WEBP':
                im.seek(0)
            im.load()
    except ImageError:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ImageError('Dosya geçerli bir görsel değil ya da çok büyük.')
    except (OSError, ValueError, SyntaxError, EOFError):
        raise ImageError('Görsel dosyası okunamadı (bozuk olabilir).')

    # yön (EXIF) ve renk profili
    im = ImageOps.exif_transpose(im)
    icc = im.info.get('icc_profile')
    if im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info):
        rgba = im.convert('RGBA')
        bg = Image.new('RGB', rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        im = bg
    elif im.mode != 'RGB':
        if im.mode in ('CMYK', 'YCCK') and icc:
            try:
                im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), _srgb(), outputMode='RGB')
                icc = None
            except Exception:
                im = im.convert('RGB')
        else:
            im = im.convert('RGB')
    if icc:
        try:
            im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), _srgb(), outputMode='RGB')
        except Exception:
            pass                                        # profil okunamadıysa olduğu gibi sRGB varsayılır

    sw, sh = im.size
    if min(sw, sh) < MIN_SIDE:
        raise ImageError('Görsel çok küçük (en az %d piksel kenar uzunluğu gerekir).' % MIN_SIDE)
    W, H = size
    warn = None
    if sw < W * 0.75 or sh < H * 0.75:
        warn = 'Görsel önerilen boyuttan küçük (%d×%d); büyük ekranlarda bulanık görünebilir.' % (W, H)

    # alanı kaplayacak şekilde ölçekle, odak noktasına göre kırp
    scale = max(W / sw, H / sh)
    nw, nh = max(W, round(sw * scale)), max(H, round(sh * scale))
    im = im.resize((nw, nh), Image.LANCZOS)
    left = min(max(0, round(fx * nw - W / 2)), nw - W)
    top = min(max(0, round(fy * nh - H / 2)), nh - H)
    im = im.crop((left, top, left + W, top + H))

    out = io.BytesIO()
    im.save(out, 'JPEG', quality=quality, optimize=True, progressive=True, subsampling='4:2:0')
    return out.getvalue(), warn, (sw, sh)


def version_of(jpeg_bytes):
    return hashlib.sha1(jpeg_bytes).hexdigest()[:8]
