# Çizgi Yapı — site + yönetim paneli

`cizgiyapisistemleri.com` sitesini (6 dil, 186 sayfa) üreten ve içeriği düzenlemeye yarayan yönetim paneli.
Panel adresi: `https://cizgiyapisistemleri.com/yonetim`

## Nasıl çalışır
- `seed/` — sitenin başlangıç içeriği (metinler JSON, görseller). Panel ilk açılışta bunu taslak olarak kopyalar.
- `gen/` — site üreticisi. Taslaktan 186 statik sayfa + `sitemap.xml` + `robots.txt` üretir.
- `gen/static/kesit/` — 18 ürün sayfasındaki «Profil kesiti» bölümünün çizimleri (ürün başına 3B kesik görünüm + 2B kesit, SVG, içinde yazı yoktur). Başlık, açıklama ve renk açıklaması metinleri panelden düzenlenir («Ortak metinler → Ürün sayfalarının ortak başlıkları»); çizimlerin kendisi panelden değiştirilemez. Hepsi `tools/profil_ciz.py` ile üretilen özgün, temsili çizimlerdir (belirli bir üreticinin kataloğundan alınmamıştır). Yeniden üretmek: `/tmp/venv/bin/python tools/profil_ciz.py [ürün…] [--sheet önizleme.png]` (yalnızca geliştirme aracı; `shapely`, `numpy`, `pillow` ister ve `requirements.txt` içinde **değildir**).
- `gen/static/logo/` ve `gen/static/favicon.ico`, `apple-touch-icon.png` — sitenin logosu ve sekme simgeleri. Hepsi, firmanın verdiği orijinal logo dosyasından (`tools/logo/kaynak/cizgi-yapi-logo.png`, yarı çözünürlüklü kayıpsız kopya) `tools/logo_hazirla.py` ile üretilir; logo yeniden çizilmez, yalnızca beyaz zemin şeffaflaştırılır ve boyutlandırılır (üst menüde amblem + yazı yatay düzende, alt bilgide tam logo beyaz bir plakada; panelde `panel/static/favicon.png`). Ana sayfaların Google işletme bilgisindeki (schema.org) `logo` alanı ise kare, beyaz zeminli ve şeffaflıksız `cizgi-yapi-logo-kare.png` dosyasını gösterir (Google en az 112×112 piksel ve beyaz zeminde iyi görünen bir logo ister). Yeni logo için: kaynak PNG'yi değiştirip `/tmp/venv_draw/bin/python tools/logo_hazirla.py [--onizleme önizleme.png]` çalıştırın (yalnızca geliştirme aracı; `numpy` ve `pillow` ister, `requirements.txt` içinde **değildir**). Üretici logo dosyaları eksik ya da bozuksa sayfa üretmeyi reddeder, doğrulama da yayını durdurur.
- `panel/` — Flask uygulaması (waitress ile çalışır). Giriş, metin/görsel düzenleme, önizleme, yayınlama, sürüm geçmişi, geri alma, yedek (ZIP).
- Yayınlanan site `/site/releases/<kimlik>/` altına yazılır, `/site/current` bağlantısı tek hamlede yeni sürüme çevrilir (yarım yayın olmaz, geri alma anında).
- Siteyi ziyaretçilere nginx verir (`/site/current`), panel yalnızca `/yonetim` yolunda çalışır.

## Sunucu kurulumu (Hostinger Docker Manager)
Proje adı: `cizgiyapi-yonetim`. İçerik: `deploy/docker-compose.inline.yml` (yorumsuz, 8192 karakter sınırına sığar).
Ortam değişkeni (`.env`): yalnızca `APP_REF=<bu depodaki commit kimliği, 40 karakter>`.

İki kap çalışır:
- `panel` (python:3.12-slim) — açılışta `APP_REF` commit'inin kodunu GitHub'dan indirir (önbelleğe alır), bağımlılıkları `/data/pylib` içine kurar, yetkisiz kullanıcıya (uid 10001) geçer, paneli başlatır. Kök dosya sistemi salt okunur.
- `web` (nginx:alpine) — `/site/current` klasörünü yayınlar. Panel sağlıklı olmadan başlamaz.

Veri sunucuda `/var/lib/cizgiyapi/data` (hesaplar, taslak, sürümler, günlük) ve `/var/lib/cizgiyapi/site` (yayınlanan sürümler) klasörlerindedir; proje silinse de kalır.

Traefik etiketleri: `/yonetim` → panel (öncelik 3000), site → nginx (öncelik 2000), `www` → ana adrese yönlendirme. Eski `cizgiyapi-canli` projesi dokunulmadan durur; yeni kaplar sağlıklı değilken Traefik onları dışarıda bıraktığı için eski site otomatik olarak devreye girer.

Bileşenleri yeniden üretmek: `python3 tools/make_compose.py` (`deploy/compose.tpl.yml` + `deploy/bootstrap.py` + `deploy/nginx.conf` → compose dosyaları).
Kurulum zincirini Docker olmadan denemek: `python3 tools/rehearse_deploy.py /opt/py312/bin/python3.12` (kök yetkisi ve herkesin okuyabildiği bir Python 3.12 gerekir).

## İşletim
- **İlk yönetici**: İlk açılışta kap günlüğüne tek kullanımlık bir kurulum bağlantısı yazılır (`…/yonetim/kurulum?token=…`, 7 gün geçerli). Bağlantıyı açan kişi kullanıcı adı ve parolayı (en az 10 karakter) kendisi seçer. Yönetici oluşunca bağlantı geçersiz olur.
- **Panel kodunu güncellemek**: bu depoda yeni commit atın, `APP_REF` değerini yeni commit kimliğiyle değiştirip projeyi güncelleyin. Veri korunur.
  Yeni sürümle gelen metin alanları (ör. «Profil kesiti» başlıkları) açılışta mevcut taslağa **eksik anahtarlar** olarak eklenir (`Store.migrate`); sizin düzenlediğiniz hiçbir metne dokunulmaz, yeni alanların çevirileri «güncel» sayılır. Taslakta yayınlanmamış değişiklik **yoksa** bu güncelleme siteye otomatik yayınlanır (yayın geçmişinde «Sistem» adıyla görünür); varsa yayın size bırakılır. Aynısı yeni metin alanı eklemeyen tasarım güncellemeleri (logo, stil, yerleşim) için de geçerlidir: her yayına üretici kodunun bir parmak izi (`tpl`) yazılır; en son yayın hâlâ güncel yayınsa ve parmak izi değiştiyse açılışta yeni tasarımla otomatik yayın yapılır. Geri alınmış bir sürüm bu yüzden geri çevrilmez; bekleyen taslak değişikliği varsa sonraki «Yayınla» yeni tasarımı da uygular. Üretici de eksik metinleri `seed/content` içinden tamamlar, böylece eski bir taslak ya da geri alınan eski sürüm de derlenir.
  Var olan metinlerde sözcük düzeltmesi gerekirse (ör. İngilizcede façade → facade, café → cafe) `seed/text_fixes.json` içine bir kayıt eklenir: açılışta ilgili dilin **tüm** metinlerinde yalnızca o sözcük biçimleri bir kez değiştirilir (cümlenin kalanına ve diğer dillere dokunulmaz, çeviri durumu bozulmaz). Uygulandı kaydı taslağın `meta.json` dosyasında tutulur; eski bir sürüme geri dönülürse düzeltme o içeriğe yeniden uygulanır. İngilizce metinlerde yalnızca marka ve yer adları (Çizgi Yapı, Tekirdağ, Süleymanpaşa) Türkçe harf taşıyabilir; bunu bir test denetler.
  Yeni sürümle gelen **görsel alanları** (`seed/img`, ör. Projeler sayfasının `proje-<proje>-<sıra>.jpg` fotoğrafları) aynı açılışta taslağa eksik dosya olarak kopyalanır (`Store._add_missing_images`); sahibin yüklediği görsellere dokunulmaz, eski sürüme dönüldüğünde de eksikler tamamlanır. Bir varsayılan metin değiştirilirse `seed/upgrades.json` içine kayıt eklenir: `[eski, yeni]` (yalnızca Türkçe) ya da `{"en": [eski, yeni], …}` (dil dil); yalnızca sahibin hiç dokunmadığı metinler, bir kez yükseltilir. Panelde hangi alanların düzenlenebildiğini söyleyen `seed/schema.json`, metinler ya da sayfalar değişince `python3 tools/usage_scan.py` ile yeniden üretilir.
- **Parola unutulursa**: `.env` içine `PANEL_RESET_ADMIN=1` ekleyip projeyi yeniden başlatın; yönetici hesabı silinir ve günlükte yeni kurulum bağlantısı çıkar. Yeni hesabı oluşturduktan sonra bu satırı **mutlaka kaldırın**. Site ve içerik etkilenmez.
- **Yedek**: panelde «Hesap ve yedek» sayfasından «Yedeği indir (ZIP)» + Hostinger VPS yedekleri. Veri klasörü: `/var/lib/cizgiyapi/data`.
- **Eski siteye dönmek**: `cizgiyapi-yonetim` projesini durdurun; `cizgiyapi-canli` (statik kopya) otomatik olarak yeniden yayın yapar.
- **Kaldırmak**: projeyi silin. İsterseniz `/var/lib/cizgiyapi` klasörünü de silin.

## Testler
- `pytest tests/test_panel.py` — arka uç (60 test; taslak geçişi, sözcük düzeltmesi, otomatik yayın koşulu, geri alma, her ürün sayfasında profil bölümü, logo/simge dosyaları, tasarım güncellemesinin otomatik yayını, 6 dilde proje fotoğraf galerisi, görsel alanlarının mevcut taslağa eklenmesi, dile özel varsayılan metin yükseltmeleri ve şema tutarlılığı dahil).
- `bash tests/run_ui.sh` — gerçek tarayıcıda (Playwright + Chrome) arayüz ve uçtan uca akış, ~60 kontrol.
- `tools/rehearse_deploy.py` — kurulum zinciri provası (yukarıda).

## Güvenlik notları
- Parolalar scrypt ile özetlenir; oturum çerezi `HttpOnly`/`Secure`/`SameSite`; CSRF belirteci + Origin denetimi; giriş denemeleri sınırlı; katı CSP.
- Panel Traefik arkasında çalışır: waitress `X-Forwarded-*` başlıklarını silmemelidir (`panel/serve.py → serve_options`), yoksa adres `http` görünür ve her yazma isteği «İstek kaynağı doğrulanamadı» ile reddedilir. Ayrıca kaynak denetimi `PUBLIC_URL` adresini de kabul eder. Bu davranış `test_post_works_behind_traefik_with_real_waitress` ve `tools/rehearse_deploy.py` ile korunur.
- Depoda parola/anahtar yoktur; gizli anahtar `/data/secret_key` içinde sunucuda üretilir.
- Depo herkese açıktır: panel kodunun gizli olmasına güvenilmez, koruma kimlik doğrulamasıdır.
