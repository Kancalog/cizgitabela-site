import sys, os, subprocess, time
from playwright.sync_api import sync_playwright
# kullanım: shot.py <sayfa> <genişlik> <yükseklik> <etiket> [tam=1] [kaydır px]
page, vw, vh, tag = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
full = len(sys.argv) > 5 and sys.argv[5] == '1'
with sync_playwright() as pw:
    b = pw.chromium.launch()
    g = b.new_page(viewport={'width': vw, 'height': vh}, device_scale_factor=1)
    def route(r):
        u = r.request.url
        if u.startswith('http://127.0.0.1') or u.startswith('file:'): return r.continue_()
        r.abort()
    g.route('**/*', route)
    errs = []
    g.on('pageerror', lambda e: errs.append(str(e)))
    g.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' and 'ERR_FAILED' not in m.text else None)
    g.goto('http://127.0.0.1:8777/' + page)
    g.wait_for_timeout(900)
    if full:
        # tüm .rv öğelerini göster, tembel görselleri yükle (ekran görüntüsü için)
        g.evaluate("document.querySelectorAll('.rv').forEach(e=>e.classList.add('vis'))")
        H = g.evaluate("document.documentElement.scrollHeight")
        y = 0
        while y < H:
            g.evaluate(f"window.scrollTo(0,{y})"); g.wait_for_timeout(90); y += max(300, vh // 2)
        g.evaluate("window.scrollTo(0,0)")
        g.wait_for_function("[...document.images].every(i=>i.complete)", timeout=15000)
        g.wait_for_timeout(500)
    g.screenshot(path=f'/tmp/y_{tag}.png', full_page=full)
    ow = g.evaluate("document.documentElement.scrollWidth")
    print('scrollWidth', ow, 'vw', vw, 'errs', errs[:5])
    b.close()
