# Çizgi Yapı site kaynağı

Bu dal, `cizgiyapi-v2` dalında yayınlanan sitenin üretildiği kaynaktır. Site elle değil üreticiyle oluşturulur; metin değiştirmek ya da yeni dil eklemek için buradan çalışılır.

- `content_tr.py` — arayüz ve sayfa metinleri (Türkçe)
- `content_products.py` — 17 ürün sayfasının metinleri
- `build.py` — sayfaları üretir: `python3 build.py` → `out/` klasörü
- `static/` — CSS, JS, favicon
- `img/` — ürün görselleri (3B temsili görseller)
- `render/`, `render.py` — 3B görselleri yeniden üreten araç (three.js + Playwright)
- `shot.py` — ekran görüntüsü alma yardımcısı

Yayına almak için: `out/` içeriğini `cizgiyapi-v2` dalına kopyalayın ve sunucudaki önizleme projesini yeniden başlatın.
