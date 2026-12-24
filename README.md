# Çizgi Yapı site kaynağı

Bu dal, `cizgiyapi-v2` dalında yayınlanan sitenin üretildiği kaynaktır. Site elle değil üreticiyle oluşturulur; metin değiştirmek ya da yeni dil eklemek için buradan çalışılır.

Site 6 dillidir: Türkçe, İngilizce, Almanca, Rusça, Romence, Arapça (sağdan sola). 18 ürün sayfası ve 31 sayfa her dilde üretilir (toplam 186 sayfa).

## Dosyalar

- `content_tr.py` — arayüz ve sayfa metinleri (Türkçe, **tek kaynak**)
- `content_products.py` — 18 ürün sayfasının metinleri (Türkçe)
- `build.py` — sayfaları üretir: `python3 build.py` (tüm diller) ya da `python3 build.py en` (tek dil) → `out/` klasörü
- `langs.py` — dil kayıt defteri (kod, dosya öneki, yön, kısa ad)
- `i18n.py` — çeviri altyapısı ve denetimi
- `i18n/source_tr.tsv` — çevrilecek her Türkçe metnin kimlikli listesi (kimlikler sabittir, yalnızca sona eklenir)
- `i18n/<dil>/NN.tsv` — çeviriler: her satır `KİMLİK<TAB>çeviri`
- `content_<dil>.py` — dil için ince sarmalayıcı
- `static/` — CSS, JS, favicon
- `img/` — ürün görselleri (3B temsili görseller)
- `render/`, `render.py` — 3B görselleri yeniden üreten araç (three.js + Playwright)
- `shot.py` — ekran görüntüsü alma yardımcısı

## Çeviri iş akışı

1. Türkçe metni `content_tr.py` ya da `content_products.py` içinde değiştirin.
2. `python3 i18n.py sync` — yeni ya da değişen metinleri `source_tr.tsv` dosyasına yeni kimlikle ekler.
3. `python3 i18n.py show A B` — kimlik aralığındaki Türkçe metinleri gösterir; çevirileri `i18n/<dil>/` altındaki dosyalara yazın.
4. `python3 i18n.py check` — eksik çeviri, kayıtta olmayan kimlik, rakam/telefon tutarsızlığı ve şüpheli satırları denetler. Eksik çeviri varsa site Türkçe metne düşer ve uyarı verir.

Yeni dil eklemek için `langs.py` içine kayıt, `content_<dil>.py` dosyası ve `i18n/<dil>/` çevirileri yeterlidir.

Not: çeviriler Claude tarafından yazılmıştır. Yayından önce her dili ana dili o olan biri okumalıdır (özellikle Arapça, Rusça ve Romence).

## Yayına alma

Önizleme: `out/` içeriğini `cizgiyapi-v2` dalına kopyalayın ve sunucudaki önizleme projesini yeniden başlatın (sayfalar `noindex` taşır).

Canlı alan adı: `SITE_URL=https://alanadi.com OUT_DIR=out_prod python3 build.py` mutlak canonical/hreflang/og adreslerini, `sitemap.xml` ve `robots.txt` dosyalarını üretir ve `noindex` koymaz. Çıktıyı `cizgiyapi-canli` dalına kopyalayın ve sunucudaki canlı projeyi yeniden başlatın. Alan adı değişirse yalnızca `SITE_URL` değişir.
