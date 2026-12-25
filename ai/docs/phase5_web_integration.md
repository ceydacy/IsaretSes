# Faz 5 — Yapay zekâ, web ve seslendirme entegrasyonu

**25.12.2026 | İşaretSes — Bartın Üniversitesi**

## Durum ve sorumluluk

Bu dal, ana daldaki backend ve frontend çalışması ile Ceyda Çay'ın feature/ai dalındaki eğitim ve canlı çıkarım kodunu birleştirir. Ana dal doğrudan değiştirilmez. Ali Sadi Akkuş (backend) ve Sefa İçbudak (frontend) birlikte entegrasyon kabulünü kontrol etmelidir.

- Ceyda: model paketi ve gerçek model çıkarımı, 15 işaret doğrulaması.
- Ali Sadi: tam Flask/MySQL uygulamasında API, yetki, hata yönetimi ve veritabanı regresyon testleri.
- Sefa: kamera, başlangıç/bitiş, belirsiz çıktı, Türkçe ses, mobil görünüm ve erişilebilirlik.

## Akış

Tarayıcı kamerası → MediaPipe Holistic (33 vücut, 21 sol el, 21 sağ el) → geçici koordinat/güven tamponu → POST /api/predict → eğitimde kullanılan 30 × 225 ön işleme → gerçek v2 CNN+BiLSTM → Türkçe etiket veya Belirsiz → isteğe bağlı Türkçe tarayıcı sesi.

- GET /api/model/status gerçek paketin yüklenip ısındığını denetler. Model yoksa ready=false, tahmin endpoint'i 503 MODEL_NOT_READY; geçersiz veri 400 INVALID_LANDMARKS. Eşik 0,65. 10–179 kare manuel yakalama, en çok 8 saniye; sınırda iptal.
- Konfigürasyon ve model yalnız kullanıcının yerel paketinden yüklenir, model ağırlığı GitHub'a eklenmez.
- Tarayıcıda MediaPipe Holistic için sabit sürümlü jsDelivr varlıkları kullanılır. İlk açılışta internet gerekir; veri seti çıkarımına yakın modelComplexity=2 kullanılır. Kaynak: https://www.npmjs.com/package/@mediapipe/holistic . Yerel üçüncü taraf varlık dağıtımı üretim aşamasına bırakılmıştır.
- Ham kamera görüntüsü tarayıcıda işlenir; uygulama sunucusuna yalnız koordinat ve güven dizileri iletilir. Kod bunları diske/veritabanına kaydetmez. Koordinatlar da kişisel veri potansiyeli taşıdığından yalnız yetkili yerel deneme, bilgilendirme ve uygun koruma altında kullanılmalıdır. Gerçek kullanıcı yayını için HTTPS, güvenlik ve üçüncü taraf bağımlılık değerlendirmesi gerekir.
- Türkçe ses cihazın ses motoruna bağlıdır. Türkçe ses yoksa yazılı sonuç korunur; tarayıcı ses hizmetinin yerel/uzak çalışması cihaz ayarına bağlıdır. Eşik açık-küme garantisi değildir.
- İstek-sonuç süresi ağ, sunucu ve tarayıcı yanıt işleme süresinin yaklaşık ölçümüdür; fiziksel işaret bitiminden ses çıkışına kadar tam gecikme ölçümü değildir.

## Windows — veritabanı olmadan aynı tanıma ekranını test etme

Önce proje klasörüne girin. Yerel değişiklikler varsa silmeyin, ekip ile birlikte koruyun.

```cmd
git status --short
git fetch origin
git switch -c feature/ai-phase5 --track origin/feature/ai-phase5
.venv\Scripts\activate
python -m unittest ai.scripts.test_web_model_service -v
python -m ai.scripts.web_demo --bundle "%USERPROFILE%\Downloads\results_v2_20261225_161807_paket.zip"
```

Dal zaten yerelde varsa `git switch feature/ai-phase5` ve `git pull --ff-only origin feature/ai-phase5` kullanın. Önceden çalışan Python ortamını koruyun. Flask veya Flask-WTF eksikse mevcut ortamın sürüm ve bağımlılıklarını kontrol ederek ilgili backend gereksinimlerini kurun; TensorFlow sürümünü rastgele güncellemeyin.

Tarayıcı: http://127.0.0.1:5001/ . Kamerayı başlatın, izin verin. Model ve algılama hazır olduğunda İşareti Başlat, tek işaret yapın, İşareti Bitir. Tahmin kabul edilirse Türkçe kelime ve güven gösterilir. Türkçe Seslendir ile ses deneyin. Ctrl+C sunucuyu kapatır. Bu yerel test ekranı tam kayıt/üyelik/veritabanı uygulamasının yerine geçmez.

## Tam ekip uygulaması

Backend kılavuzundaki MySQL, .env, migration, seed ve requirements-backend kurulumunu tamamlayın. Mevcut AI ortamı ve backend bağımlılıkları birlikte uyumlu olmalıdır. CMD:

```cmd
set "MODEL_BUNDLE=%USERPROFILE%\Downloads\results_v2_20261225_161807_paket.zip"
python run.py
```

Uygulamanın yazdırdığı yerel URL'de Canlı Tanıma sayfasını açın. Paket tanımsızsa diğer backend işlevleri çalışmaya devam eder ve model hazır değil bilgisi gösterilir. Paket yüklenemezse önce Faz 4 --check komutunu çalıştırıp sorunu çözün ve sunucuyu yeniden başlatın. Model yükleme yalnız ilk erişimde yapılır.

## Otomatik test kaydı

```text
python -m unittest ai.scripts.test_live_inference ai.scripts.test_web_model_service -v
28 test: 24 başarılı, 4 atlandı (Flask/Flask-WTF mevcut değil).
node --test tests/test_landmarks.cjs
3 başarılı, 0 başarısız.
node --check frontend/static/js/recognition.js
Başarılı.
Python syntax compilation: başarılı.
```

Testler sentetik landmark veya sahte motor kullanır; gerçek web kamera doğruluğu, MySQL ve ses doğrulaması değildir. Flask bağımlılıkları bulunan ekip bilgisayarında dört atlanan test daha sonra çalıştırılmıştır; aşağıdaki Windows kaydına bakınız.

## Kabul listesi (kısmen doğrulandı)

- [x] Gerçek paketle sunucu açılır; model bağlantısı Hazır (Ceyda'nın yerel web ekranı, 25.12.2026).
- [x] 4 Flask sözleşme testi başarıyla çalışır (Ceyda'nın Windows terminal çıktısı).
- [ ] Kamera izni ve MediaPipe açılır, kapatırken akış serbest kalır. Kamera yeniden aç/kapat düzeltmesi kullanıcı tarafından çalışıyor olarak bildirildi; medya akışının serbest kaldığı ayrıca ölçülmedi.
- [ ] Bilinen işaretler, sınıf dışı hareketler, eksik omuz/el, kısa yakalama test edilir.
- [x] Bir gerçek web tahmininde Türkçe metin ve manuel seslendirme çalıştı (ekran çıktısı + kullanıcı bildirimi).
- [ ] Belirsizlik, temizleme ve otomatik seslendirme kabul testleri ayrıca yapılır.
- [ ] Tam Flask/MySQL uygulamasının backend testleri ayrı test veritabanında çalıştırılır.
- [ ] Mobil/tarayıcı ve erişilebilirlik kontrolü yapılır.
- [ ] Ham görüntü veya koordinat kalıcı kaydı olup olmadığı gözlenir.
- [ ] Gerçek işaret doğruluğu, gecikme, gönüllü testi ve memnuniyet planı tamamlanır.

Bu kayıt yapılan geliştirme ve gerçek testleri ayırır. Ceyda'nın temel Faz 5 yerel web kabulü tamamlandı, tam ekip uygulaması ve sistematik kabul testleri Faz 6'ya taşındı.

## Sözlük ve eğitim içeriği (ortak ekip işi)

Ana dalın database/seed_data.json dosyasındaki 15 başlangıç kelimesi henüz güncel 15 model sınıfıyla eşleşmiyor ve açıklamalar DEMO olarak işaretli. Tanıma ekranında gerçek modelin 15 etiketi listelenmiştir; seed kayıtları, model_label/is_recognizable alanları, eğitim içerikleri ve mini quiz soruları TİD uzmanı ile doğrulanarak ekip tarafından uyumlanmalıdır. Demo kayıtları doğrulanmış TİD eğitimi olarak sunulmamalıdır.


## Kamera yeniden başlatma düzeltmesi (25.12.2026)

Ekip bilgisayarında yerel test ekranının açıldığı, kamera aç/kapat düğmelerinin yalnız bir kez kullanılabildiği bildirildi. Kod incelemesinde MediaPipe'in bekleyen send/close işlemlerinin sınırsız süreyle arayüzü kilitleyebilmesi saptandı. Kapatma, medya akışını hemen durdurur; eski oturum geçersiz kılınır. Sıradaki kare ayrı bir geçici bellek tuvalinden çıkarılır. Kaynak temizleme için sınırlı bekleme (1 + 1,5 saniye) kullanılır; eski sonuçlar yok sayılır. Takılan üçüncü taraf WASM işleminin tam kaynak bırakması tarayıcıya bağlıdır. Ham kareler diske veya sunucuya gönderilmez.

```text
node --test tests/test_landmarks.cjs tests/test_recognition_lifecycle.cjs
6 başarılı, 0 başarısız.
```

Yeni 3 test: üç aç/kapat çevrimi, takılan send/close sonrası tekrar başlatma ve eski callback'in reddi, kamera başlatma hatasından sonra tekrar deneme. Bunlar sahte DOM/kamera/MediaPipe ile otomatik regresyon testleridir; Ceyda düzeltme sonrası kamerayı tekrar açıp kapatabildiğini bildirdi. Sistematik cihaz testleri henüz tamamlanmadı.

## Ekip bilgisayarında yeniden çalıştırılan Python testleri (25.12.2026)

Ceyda Çay'ın paylaştığı gerçek Windows CMD çıktısı, güncel entegrasyon dalında aşağıdaki komutla daha önce atlanan Flask testleri dahil 28 testin hepsinin geçtiğini gösteriyor:

```text
python -m unittest ai.scripts.test_live_inference ai.scripts.test_web_model_service -v
...
Ran 28 tests in 0.250s
OK
```

- Canlı çıkarım motoru, paket, yakalama ve rapor testleri: 20/20.
- Model servisi sözleşmesi: 4/4.
- Flask sözleşmesi (CSRF, model yok, sayfa, tahmin): 4/4.
- Toplam: 28 başarılı, 0 başarısız, 0 atlanan. 6 JavaScript regresyon testi de önceki geliştirme ortamında başarılıdır.

Bu sonuç sentetik/sahte model kullanan otomatik yazılım testlerinin başarısını gösterir. 0,250 saniye tüm test paketinin çalışma süresidir, gerçek kamera tahmin gecikmesi değildir. TİD doğruluğu ve tam MySQL sistemi kabul testleri bekliyor. Gerçek web tahmini ve manuel seslendirme daha sonra bir örnekte doğrulandı; aşağıdaki kayıt.

## Gerçek web tahmini ve seslendirme kabulü (25.12.2026)

Ceyda'nın paylaştığı yerel tarayıcı ekranında kamera izni Verildi, model bağlantısı Hazır ve tahmin sonucu görüntülendi. Kullanıcı Türkçe seslendirmenin çalıştığını da bildirdi. Kişilerin bulunduğu ekran görüntüsü depoya aktarılmadı; yalnız kişisel bilgi içermeyen teknik sonuçlar kaydedildi.

| Gözlem | Ölçülen / bildirilen sonuç |
|---|---|
| Tahmin edilen etiket | Hoşça kal |
| Model güven skoru | %81,4 |
| Yakalanan kare sayısı | 85 |
| Tarayıcıda istek-sonuç süresi | 684 ms |
| Manuel Türkçe seslendirme | Çalıştı (kullanıcı bildirimi) |
| Beklenen gerçek TİD işareti | Doğrulanmamış |

Bu bir gerçek web işlevsellik denemesidir; etiket doğruluğu TİD uzmanı tarafından doğrulanmadı. %81,4 tek tahminin model skorudur, doğruluk değildir. 684 ms tek denemenin tarayıcı istek-sonuç süresidir, işaret bitiminden ses çıkışına kadar tam gecikme değildir; 500 ms hedefinin altında da değildir. Daha çok ölçüm ve uygun gecikme testi [Faz 6 planında](phase6_system_testing.md) yer alır. Ceyda'nın temel Faz 5 web entegrasyonu tamamlanmış kabul edilmiştir; tüm projenin tamamlandığı anlamına gelmez.

## Faz 6 performans güncellemesi

Grafik modu 25.12.2026 tarihli gerçek sentetik benchmark ile karşılaştırıldı. Web uygulaması şimdi graph modunu tercih eder; yalnız başlangıçta yükleme/ısınma başarısız olursa eager denenir. Terminalde ve model durumunda gerçek mod görünür. Yerel demo için `--execution-mode eager`, tam Flask uygulaması için `set "MODEL_EXECUTION_MODE=eager"` ile açık geri dönüş yapılabilir. Varsayılanı kullanmak için değişkeni kaldırın veya graph seçin. [Karşılaştırma kanıtı](../results/performance_2026-12-25/README.md). Yeni sürümün gerçek tarayıcı ölçümü henüz bekliyor.
