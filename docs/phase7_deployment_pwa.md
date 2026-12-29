# İşaretSes V2 — Faz 7: yüklenebilir PWA ve sınırlı akademik yayın

**Durum:** Ayrı geliştirme dalı; ana dal ve doğrulanmış 15 işaretli model değiştirilmedi. Yerel Flask + XAMPP/MariaDB (10.4.32) kurulumunda Ceyda ana uygulamanın açıldığını bildirdi. Fiziksel işaret doğruluğu, son tüm modül/rol kabulü ve mobil gerçek cihaz ölçümleri henüz tamamlanmadı.

## Teslim kapsamı ve erişim

Hocamız ve ekip arkadaşlarımızla sınırlı akademik demo. AUTSL kaynağı araştırma/akademik kullanım öngörür ve ticari kullanımı yasaklar: https://cvml.ankara.edu.tr/datasets/ . Koordinat sürümü: https://doi.org/10.5281/zenodo.6674324 . OpenHands kütüphanesinin lisansı veri setinin koşullarını değiştirmez: https://github.com/AI4Bharat/OpenHands . Harici sunucuya model ağırlığı aktarma/yayın hizmetinde kullanma hakkı ayrıca doğrulanmalıdır. Kurum/izin sahibi onayı olmadan ağırlıklar yüklenmez. Veri seti, yerel model paketi, .env, kullanıcı bilgileri ve yedekler GitHub'a veya sunucu imajına konmaz.

Bu aşamada gerçek bir hosting hesabı ya da sunucu bulunmamaktadır. Yayın URL'si üretilmedi. Kuruluş tarafından yönetilen Linux x86_64 sunucu, DNS + geçerli HTTPS, özel erişim, model dosyası aktarım izni ve kaynak/bütçe onayı gerekir. Yerel Windows bilgisayarının geliştirme sunucusu internete açılmaz, MySQL portu yönlendirilmez.

## 1. Yerel PWA / tek tıkla açma (Windows)

Mevcut çalışan ana dalı koruyarak dalı al:
```cmd
git status --short
git fetch origin
git switch -c feature/phase7-private-pwa --track origin/feature/phase7-private-pwa
```
Kaydedilmemiş dosya varsa silmeden önce incele. Dal önceden oluşturulduysa `git switch feature/phase7-private-pwa` ve `git pull --ff-only`.

XAMPP MySQL'i başlat. V2 paketini Downloads altında koru veya yerel .env'de MODEL_BUNDLE yolunu tanımla. Proje kökündeki **IsaretSes_Baslat.cmd** dosyasına çift tıkla. Betik mevcut .venv'yi, .env'yi, veritabanı bağlantı noktasını ve paket yolunu denetler. Sunucu hazır olduğunda tarayıcıyı açar; yalnız loopback'e bağlanır. XAMPP ve sunucu terminali açık kalır. Kapatmak için Ctrl+C; dosya açılmış olan başka bir sunucuyu kapatmaz.

http://127.0.0.1:5000/ adresinde Chrome/Edge yükleme simgesi ya da uygulama yükleme menüsü; destekleniyorsa altbilgide **Uygulamayı yükle**. Android/iOS için geçerli HTTPS adresi ve cihaz tarayıcısının yükleme menüsü gerekir. Manifest + 192/512 piksel ikonlar + service worker mevcut. PWA yerel sunucuyu kendiliğinden çalıştırmaz; yerelde önce başlatıcı çalışmalıdır. Bu APK veya native uygulama değildir.

Çevrimdışı durumda yalnız anonim, statik bağlantı uyarısı cache'e alınır; kamera, API isteği/yanıtı, hesap/CSRF bilgisi, giriş sayfası, koordinatlar ve tahminler service worker'da saklanmaz. Sunucu yoksa tahmin yapılamaz.

## 2. Yetkili sunucuya dağıtım hazırlığı (sunucu yöneticisi)

Aşağıdaki taslak **gerçek bir canlı dağıtım değildir**. Docker imajı, Linux paket çözümü ve gerçek MySQL/TF entegrasyonu, yetkili sunucuda ayrıca doğrulanır. Yerel ve üretim veritabanlarını paylaşmayın. Ders demosu için sentetik/test hesapları ve demo kayıtları kullanın; gerçek kişisel verileri aktarmayın.

- `deploy/requirements-deploy.txt`: x86_64 Linux Python 3.11 CPU TensorFlow; Windows'a özgü tensorflow-intel ve eğitim/masaüstü kamera bağımlılıkları yok.
- `deploy/Dockerfile`: model dahil olmayan, root olmayan gunicorn imajı. Tek worker / iki thread; var olan V2 modelinin bir örneği ve süreç içi limiter. Çoklu worker üretim ölçeklendirmesi kapsam dışı.
- `deploy/compose.yaml`: MySQL 8.4 özel Docker ağı, kalıcı volume, uygulama host portu yalnız 127.0.0.1:8000. Doğrudan internet erişimi yok.
- `deploy/wsgi.py`: APP_ENV=production, güçlü SECRET_KEY, açıkça tanımlanan host, model yol/şema/SHA-256 kontrolü, HTTPS ve dış demo erişim parolası. Yalnız bir güvenilir reverse proxy kabul edilir. Demo parolası ile Flask üye/yönetici parolaları birbirinden ayrıdır. Kurumdaki kimlik doğrulama ve ilave rate limit tercih edilir.
- `deploy/.env.example`: örnek değerler; gerçek dosya `deploy/.env.academic` yerel kalır.

Yetkili sunucu yöneticisi modelin ağ üzerinde kullanılabileceğini doğrular, izinli V2 ZIP'i sunucuda erişimi kısıtlı konuma koyar. İmaj içinde model yoktur. Model SHA-256: `ecfe7192f9f2a6b1c50e05704a0bc6ea5e58b7ee725e4377bee12fd1b1313733` (ZIP içindeki .keras). Ana dalı veya V3'ü değiştirmeyin.

Ayrı veritabanı, güçlü ve birbirinden farklı gizli değerler, gerçek onaylı DNS adı ve model yolu sağlandıktan sonra sunucu yöneticisi `deploy/.env.example` dosyasından `deploy/.env.academic` oluşturur. Parolalar burada veya GitHub'da paylaşılmaz. ACADEMIC_DEPLOYMENT_APPROVED yalnız izin/kurum koşulları karşılanınca `yes` olur. Sunucuya ait gizli dosyalar izinleriyle korunmalıdır. Örnek kayıtlar gerçek TİD öğretim içeriği değildir.

Kurulum (sadece yetkili sunucuda, proje kökünde):
```sh
docker compose --env-file deploy/.env.academic -f deploy/compose.yaml config --quiet
docker compose --env-file deploy/.env.academic -f deploy/compose.yaml build app
docker compose --env-file deploy/.env.academic -f deploy/compose.yaml up -d db
docker compose --env-file deploy/.env.academic -f deploy/compose.yaml run --rm app python -m flask --app run db upgrade
```
İlk defa boş, ders demosuna ayrılmış veritabanına demo kayıtları istenirse **sunucu dinlemiyorken** yalnız CLI için geçici development ayarı kullanılır; bu demo verileri gerçek etkinlik/eğitim değildir:
```sh
docker compose --env-file deploy/.env.academic -f deploy/compose.yaml run --rm -e APP_ENV=development app python -m flask --app run seed-demo
docker compose --env-file deploy/.env.academic -f deploy/compose.yaml run --rm app python -m flask --app run create-admin
docker compose --env-file deploy/.env.academic -f deploy/compose.yaml up -d app
```
Reverse proxy: geçerli TLS sertifikası, 443 HTTPS, HTTP→HTTPS; / → http://127.0.0.1:8000. Proxy gerçek host'u iletmeli, X-Forwarded-For / X-Forwarded-Proto başlıklarını tek güvenilir proxy olarak kendisi yazmalı ve kullanıcıdan gelenleri temizlemeli. Doğrudan 8000/3306 internetten erişilmez, sunucuyu yalnız yetkili yönetici yönetir. Auth saldırılarına karşı proxy tarafında rate-limit, ağ/kurum erişim kontrolü; loglarda parola, yetkilendirme başlığı veya koordinat/payload saklanmamalıdır. Uygulama yalnız HTTPS ve doğru demo parolasıyla yanıt verir. İçerik erişim bilgileri hocaya/ekibe özel kanaldan iletilir; kullanıcılar uygulama içinde ayrı hesaplarını kullanırlar. Ayrı sağlık kontrolü public yapılmaz; kabul testleri HTTPS ve demo erişimi ile yapılır.

## 3. Kabul listesi (henüz tamamlanmadı)

- [ ] Yetkili sunucu + model aktarımı/yayın izni doğrulandı; maliyet ve erişim onayı.
- [ ] Linux imajı başarıyla derlendi, TensorFlow/Keras V2 paketinden gerçek model yüklemeyi başardı ve 15 sınıf doğrulandı.
- [ ] Masaüstü yerel ve HTTPS sunucu, oturum/CSRF, MySQL ve rol işlemleri; model status gerçek, metin ve ses.
- [ ] Parolasız veya yanlış parola ile 401; HTTP'de uygulamaya geçiş yok; doğrudan app/DB portları kapalı.
- [ ] Tarayıcı yükleme, cihaz/kamera/klavye testleri, çevrimdışı uyarı ve kullanıcı/API cache kontrolü.
- [ ] Erişim sadece öğretim elemanı ve ekip; sentetik/demo hesaplar; gerçek katılımcı verisi yok.
- [ ] Tüm test sonuçları gerçek olarak kaydedildi, V2 ana sürümüne yalnız ekip onayıyla merge.

Önceki doğruluk %88,71, Macro F1 0,8896 çevrimdışı deneydir; canlı sunucu doğruluğu veya performansı değildir. 30 sınıflı deney kapsam dışıdır. Kullanım süreleri veya hosting hizmetleri doğrulanmadan garanti verilmez.

### Geliştirme ortamındaki gerçek kontroller

29.12.2026: `python -m unittest deploy.test_gate -v` (4/4), `node --test deploy/test_pwa_worker.cjs` (5/5), Python/JS sözdizimi, ikon boyutları, Compose özel port/read-only model bağlantısı ve orijinal V2 paket SHA kontrolü başarılı. Gerçek tarayıcı fixture testi başlatılamadı: bu ortamda Chromium yürütülebilir dosyası eksik. Docker, Flask ve TensorFlow runtime bu çalışma ortamında mevcut değil; imaj derlemesi, gerçek sunucu ve gerçek mobil PWA kurulumu doğrulanmış sayılmaz.

Mevcut Windows sanal ortamında test:
```cmd
python -m unittest deploy.test_gate deploy.test_pwa_routes -v
node --test deploy/test_pwa_worker.cjs
```
Bunlar DB'yi silmez. İsteğe bağlı olarak Playwright ve uyumlu Chromium kurulu ayrı bir geliştirme ortamında `node deploy/pwa_browser_smoke.cjs` gerçek tarayıcı ile minimal fixture üzerinden çalıştırılır (tam Flask testinin yerine geçmez). Canlı siteyi tarayıcıda açıp yükleme ve bağlantı kaybı kontrolü ayrıca yapılır.
