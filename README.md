# Çizgi Yapı Müşteri Takibi

Müşteri talebi → ortağa fiyat listesi → gelen fiyat → müşteriye teklif. Adres: `https://musteri.cizgiyapisistemleri.com`

- `server.js`: Node.js 22 sunucusu (yerleşik SQLite; dış bağımlılık yok). Giriş yapısı Çizgi Stok ile aynıdır.
- `public/index.html`: arayüz. `branslar.js`: branşlar ve seçenekleri. `araclar.js`: mesaj okuma ve hesap. `sunucu.js`: giriş ve sunucu bağlantısı.
- `tests/test.py`: tarayıcıyla uçtan uca test.

Yetkiler: yönetici her şeyi yapar; kullanıcı (ör. ortak) kayıt ekler, düzenler, fiyat yazar ama silemez.
Müşteri verileri depoda değil, sunucudaki `/data` biriminde durur; her gün otomatik yedek alınır (son 14 gün).
Sunucuda Docker ile çalışır; her açılışta bu daldaki kodu indirir.
