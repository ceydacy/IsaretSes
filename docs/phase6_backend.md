# Faz 6 - Backend Güvenlik, Performans ve Yedekleme

Tarih: 26.12.2026. Ortam: Windows 11, Python 3.11.9, MySQL 8.4.9, tek bilgisayar.

Yapay zekâ ölçümleri ayrı belgededir: [ai/docs/phase6_system_testing.md](../ai/docs/phase6_system_testing.md)

## Testler

`python -m pytest` 248 test çalıştırır (gerçek MySQL, ayrı `isaretses_test` veritabanı).

"Başarılı model tahmini" testi gerçek çıkarım motorunu sabit olasılık döndüren sahte bir
ağ ile çalıştırır. Yalnızca API sözleşmesini sınar, model doğruluğunu ölçmez. Bu testler
`numpy` kurulu değilse atlanır.

## Güvenlik kontrol listesi

| Kontrol | Sonuç | Kanıt |
|---|---|---|
| Parolalar hash'leniyor | Evet (scrypt) | `test_password_is_hashed` |
| `.env` GitHub dışında | Evet | `.gitignore`; bütün Git geçmişi tarandı |
| Kaynak kodda gizli anahtar yok | Evet | Depo taraması |
| SQL sorguları güvenli | Evet; parametreli | `test_hostile_search`, `test_sql_injection_does_not_log_in` |
| Yetkisiz yönetici işlemi engelleniyor | Evet | `test_every_admin_address_is_protected`, `test_member_cannot_become_admin` |
| CSRF koruması çalışıyor | Evet | `test_csrf_token_is_required_and_renewed_on_login` |
| Oturum çerezi ayarları | `HttpOnly`, `SameSite=Lax`, yayında `Secure` | `test_session_cookie_is_protected_and_expires`, `test_production_settings` |
| Hata mesajlarında gizli bilgi yok | Evet | `test_unexpected_error_hides_details`, `test_model_error_hides_details` |
| İstek boyutu sınırlı | 1 MB | `test_too_large_request` |
| Giriş denemeleri sınırlı | 15 dakikada 5 hatalı deneme | `test_login_is_limited_after_five_failures` |
| Ham kamera görüntüsü saklanmıyor | Evet; API görüntü alanını reddeder | `test_invalid_landmarks` |
| Kişisel veri loglanmıyor | Evet | `test_login_does_not_write_personal_data_to_logs` |

### Bu fazda giderilenler

- İç içe geçmiş veya bozuk karakterli JSON 500 hatası veriyordu; artık 400 döner.
- Tarayıcı güvenlik başlıkları yoktu. Eklendi: Content-Security-Policy, `nosniff`,
  çerçeveye alma yasağı, Referrer-Policy, Permissions-Policy, yayında HSTS.
- CDN'den gelen Bootstrap ve MediaPipe başlangıç dosyalarına bütünlük özeti eklendi.
- `/api/predict` sınırsızdı; IP başına dakikada 120 istek sınırı kondu. Test gönderme
  dakikada 30 ile sınırlandı.
- Sayfalar tarayıcı önbelleğinde kalabiliyordu; artık `no-store`.

Yeni bir dış kaynak (CDN, video sitesi) kullanılacaksa `backend/security.py` içindeki
listeye eklenmelidir; yoksa tarayıcı engeller. Şablonlarda satır içi `<script>` çalışmaz.

### Bilinen sınırlar

- Oturum bilgisi imzalı çerezdedir. Çıkıştan önce çalınmış bir çerez, 8 saat dolana veya
  parola değişene kadar geçerli kalır.
- İstek sayaçları bellektedir (Faz 7'de sunucuya göre ele alınacak).
- `requirements-backend.txt` ile kurulan paketlerde bilinen açık bulunmadı (pip-audit). Kök
  `requirements.txt` içinde `pillow 13.0.0` (CVE-2026-137940, düzeltilmiş sürüm yok) ve
  `protobuf 4.25.9` (PYSEC-2026-1805) için kayıt var. `protobuf` düzeltmesi 5.29.6
  sürümündedir; TensorFlow ve MediaPipe ile uyumu denenmeden yükseltilmemelidir.

## Performans

Veri: 5.000 kullanıcı, 5.000 kelime, 200 ders, 50.000 test sonucu, 20.000 geri bildirim.
Her adres 25 kez (giriş 5 kez) Flask test istemcisiyle ölçüldü; ağ süresi dahil değildir.

| Adres | Ortalama | Sorgu sayısı |
|---|---:|---:|
| Kelime listesi / arama | 15 / 17 ms | 3 |
| Eğitim listesi | 9 ms | 1 |
| Test sorularını alma | 2 ms | 3 |
| Test gönderme | 7 ms | 6 |
| Test geçmişi | 4 ms | 3 |
| Yönetici listeleri | 2-31 ms | 3 |
| Giriş | 74 ms | 1 |

- Giriş, parola özeti bilerek yavaş hesaplandığı için uzun sürer.
- Kayıt sayısı artınca sorgu sayısı artmıyor (N+1 sorunu yok); ek indeks gerekmedi.
- Geliştirme sunucusuna 30 eş zamanlı istekle 400 istek: hepsi 200, ortalama 40 ms.
  Bu sonuç yayın sunucusunu temsil etmez.
- Model bir kez yüklenir: `test_successful_prediction_loads_model_once`.
- Kamera sayfası ilk açılışta yaklaşık 50 MB MediaPipe dosyası indirir. Bu indirme
  60 saniyelik hazırlık sınırını aşınca kamera açılıyor ama tanıma başlamıyordu
  (27.12.2026). Artık dosyalar önce, yüzdesi gösterilerek indirilir. Ayrı bir Chrome'da
  sahte kamerayla hazır olma süresi: boş önbellekle 30 saniye, sonraki açılışta 2 saniye.

## Canlı denemede "Belirsiz" sonucu (27.12.2026)

İlk kamera denemesinde tanıma yalnızca "Belirsiz" verdi. O denemelerin nedeni kayıtlı
değildir. İncelemede bulunan ve düzeltilenler (`landmarks.js`, `recognition.js`):

- Fareye uzanırken geçen elsiz kareler işarete dahil ediliyordu. 2 saniyelik kayıtta 1
  saniye el görünmezse istek model çalışmadan reddediliyordu. Artık yalnızca elin
  kalktığı aralık gönderilir; el indirilince işaret kendiliğinden biter.
- Eğitim videoları kare (512x512), web kamerası yataydır. Koordinatlar en-boy oranına
  göre düzeltilmiyordu. 100 yapay harekette bu hata 16:9 oranında 32, 4:3 oranında 4
  sonucu değiştirdi. `ai/scripts/live_recognition.py` aynı düzeltmeyi henüz içermez.
- Sayfa belirsizliğin nedenini göstermiyordu; artık kadraj, süre veya düşük güven yazılır.

### Gerçek işaret kayıtlarıyla ölçüm

AUTSL test bölümündeki 248 kayıt (6 kişi, yalnızca vücut ve el koordinatları) gerçek
modelden geçirildi. "Site kodu" satırlarında `landmarks.js` aynen çalıştırıldı. Bekleme ve
yakınlık, kayıtlar değiştirilerek canlandırıldı; gerçek web kamerası ölçümü değildir.

| Durum | Doğru tanınan |
|---|---:|
| Eğitimdeki gibi (referans) | %83,5 |
| Eski site: başta ve sonda 1 saniye, el kadraj dışında | %0 |
| Eski site: başta ve sonda 1 saniye, eller aşağıda görünür | %54,8 |
| Yeni site kodu: 1 saniye bekleme, doğru uzaklık | %81,5 |
| Yeni site kodu: omuzlar kadrajın %35'i | %64,9 |
| Yeni site kodu: omuzlar kadrajın %40'ı (masa başı) | %41,1 |
| Ayna görüntüsü (solak kullanıcı) | %54,0 |

Belirsiz sonuçlar yanlış sayılmıştır. Yeni kod işareti elin kalktığı andan yarım saniye önce
başlatır, indiği andan yarım saniye sonra bitirir ve bel görünmüyorsa uyarır. Yarım saniye
payı ve uyarı sınırı aynı 248 kayda bakılarak seçildiği için %81,5 biraz iyimser olabilir.

### Gerçek kamera denemesi

27.12.2026'da Ali Sadi Akkuş, MySQL'li tam sitede gerçek model ve kendi web kamerasıyla
denedi. Düzeltmelerden önce sonuç "Belirsiz" idi; düzeltmelerden sonra kameradan uzaklaşınca
yaptığı işaret doğru tanındı. Bu, kullanıcının bildirdiği tek bir başarılı denemedir;
canlı doğruluk oranı değildir.

Model tarafında kalan iki sınır eğitimle çözülebilir: kameraya yakın kullanıcı (eğitim
verisini yakınlaştırarak çoğaltma) ve solak kullanıcı (aynalayarak çoğaltma).

## Yedekleme

Komutlar: [database/README.md](../database/README.md#yedekleme)

26.12.2026'da geliştirme veritabanının yedeği `isaretses_test` veritabanına geri
yüklendi; bütün tabloların kayıt sayıları yedekle aynıydı. Otomatik testler ayrıca
Türkçe karakterleri, silinen ve sonradan eklenen tabloları ve yarıda kalan geri
yüklemeyi dener.

Teslim için kişisel veri içermeyen dosyalar: `database/schema.sql`, `database/seed_data.json`.

## Henüz yapılmayanlar

- 15 işaretin tamamının gerçek kamerayla, farklı kişilerle sistemli denenmesi ve canlı
  doğruluk oranının ölçülmesi. 27.12.2026'da gerçek model MySQL'li tam siteye bağlandı; tahminler ortalama 5-27 ms sürdü (yapay veri).
- Tanınmayan hareketlerin reddi: 60 rastgele yapay hareketin 47'sine model bir kelime
  verdi. Gerçek kamerayla ayrıca ölçülmeli.
- MariaDB/XAMPP üzerinde deneme
- Gönüllü kullanıcı testleri
