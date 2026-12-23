import sys, os, time, io
from playwright.sync_api import sync_playwright
from PIL import Image, ImageFilter
import numpy as np

HERE = '/home/claude/yapi2'
OUTD = HERE + '/img'
os.makedirs(OUTD, exist_ok=True)

def post(png_bytes, w, h, out, quality=86):
    im = Image.open(io.BytesIO(png_bytes)).convert('RGB')
    if im.size != (w, h):
        im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255.0
    # hafif kontrast eğrisi + vinyet + ince tane
    a = np.clip(a, 0, 1)
    a = a + 0.06 * (a - 0.5) * (1 - np.abs(2 * a - 1))        # yumuşak S eğrisi
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a *= (1 - 0.16 * np.clip(r - .45, 0, 1) ** 1.6)[..., None]
    rng = np.random.default_rng(7)
    a += rng.normal(0, 0.006, a.shape).astype(np.float32)
    a = np.clip(a, 0, 1)
    Image.fromarray((a * 255 + .5).astype(np.uint8)).save(out, quality=quality, optimize=True, progressive=True, subsampling=0)

def run(slug, view='card', dsf=2, tag=None, wait=60000):
    w, h = (2000, 1000) if view == 'hero' else (1200, 900)
    out = f'{OUTD}/{"hero-" if view == "hero" else ""}{slug}.jpg' if tag is None else tag
    t0 = time.time()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        g = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=dsf)
        errs = []
        g.on('pageerror', lambda e: errs.append(str(e)))
        g.on('console', lambda m: errs.append('c:' + m.text) if m.type in ('error', 'warning') else None)
        g.goto(f'http://127.0.0.1:8778/render.html?scene={slug}&view={view}&w={w}&h={h}')
        g.wait_for_function('window.__done', timeout=wait)
        done = g.evaluate('window.__done'); err = g.evaluate('window.__err||""')
        if done is not True:
            print('HATA', slug, done, err[:600], errs[:3]); b.close(); return False
        png = g.locator('#c').screenshot(type='png')
        b.close()
    post(png, w, h, out)
    print('ok', slug, view, f'{time.time()-t0:.1f}s', os.path.getsize(out) // 1024, 'KB', errs[:2])
    return True

if __name__ == '__main__':
    slugs = sys.argv[1].split(',')
    views = (sys.argv[2] if len(sys.argv) > 2 else 'card').split(',')
    dsf = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    tag = sys.argv[4] if len(sys.argv) > 4 else None
    for s in slugs:
        for v in views:
            run(s, v, dsf, tag)
