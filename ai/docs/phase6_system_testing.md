# Faz 6 — Sistem ve gönüllü kullanıcı testleri

> **29.12.2026 kapanış notu:** Ekip Faz 6 teknik sistem kabulünü tamamladığını bildirdi. Aşağıdaki önceki test planı ve boş şablonlar tarihsel kayıt olarak korunmuştur. Bireysel cihaz, doğrulanmış canlı doğruluk, fiziksel uçtan uca gecikme ve gönüllü ölçümleri için ayrıntılı yeni veri bildirilmemiştir. Güncel sonuç: [V2 teslim ve son kabul kaydı](../../docs/teslim_v2.md).


**İşaretSes – Bartın Üniversitesi | Başlangıç: 25.12.2026**

**Durum:** Ceyda'nın yerel web tahmini ve manuel Türkçe seslendirme kabulü tamamlandı. Tam Flask/MySQL sistemi, doğrulanmış TİD işaretleri, gönüllü katılımı, gecikme ve memnuniyet ölçümleri henüz tamamlanmadı. Aşağıdaki liste plan ve kayıt şablonudur; yapılmış sonuç değildir.

## Giriş ve ekip görevleri

| Sorumlu | Faz 6 işi | Tamamlanma kanıtı |
|---|---|---|
| Ceyda Çay – Yapay zekâ | 15 sınıf, belirsizlik, eşik, istek-sonuç ve uçtan uca gecikme | Anonim deneme tablosu, gerçek metrikler, hata analizi |
| Ali Sadi Akkuş – Backend | Model sözlüğü ve seed eşleşmesi; Flask/MySQL + model; kayıt/giriş, yetki, API testleri | Ayrı test veritabanı üzerinde test raporu, entegrasyon commit'i |
| Sefa İçbudak – Frontend | Gerçek model arayüzü korunarak frontend düzeltmelerini birleştir; kamera, ses, belirsizlik, mobil, klavye kontrolleri | Tarayıcı/cihaz test listesi; kişisel bilgi içermeyen arayüz kanıtları |
| Üç ekip üyesi | TİD uzmanı/dernek/eğitmen ile iş birliği, farkındalık etkinliği, gönüllü test ve raporlama | Gerçekleşme tarihi, anonim toplam katılım ve geri bildirim, izinli etkinlik kanıtı |

## 1. Öncelik: teknik sistem testleri

Yerel web modeli için Faz 5 kılavuzu geçerlidir. Ali Sadi ve Sefa tam uygulamayı aynı entegrasyon sürümünde çalıştırmalıdır. Sefa'nın demo tahmin kodu gerçek tahminin yerine geçirilmemelidir.

- [ ] Model hazırlanıyor/hazır değil/hazır durumları doğru gösterilir.
- [ ] Gerçek model ve etiket sözlüğü doğru yüklenir (15 sınıf).
- [ ] Kamera izni kabul/reddetme, üç aç/kapat döngüsü ve pencere kapatınca cihazın serbest kalması.
- [ ] Tek işaret başlangıç/bitiş, sonuç temizleme, düşük güven ve yetersiz görünürlük.
- [ ] Manuel Türkçe ses, varsa otomatik ses; ses hizmeti yoksa yazılı çıktı.
- [ ] İstek hatası, zaman aşımı, model eksikliği, yanlış şekilli istek; uydurma sonuç yok.
- [ ] Giriş, kayıt, yetki, yönetici, sözlük, eğitim, quiz, etkinlik ve geri bildirim (tam MySQL uygulaması).
- [ ] Mobil görünüm, küçük ekran, klavye odak sırası, kontrast ve erişilebilir durum mesajları.
- [ ] Ham kamera ve koordinatların disk/veritabanına kalıcı yazılmaması; loglarda hassas içerik olmaması.

Otomatik testleri tekrar çalıştırın:

```cmd
python -m unittest ai.scripts.test_live_inference ai.scripts.test_web_model_service -v
```

Node mevcutsa: `node --test tests/test_landmarks.cjs tests/test_recognition_lifecycle.cjs`. Tam backend testlerini yalnız ayrı test veritabanında, backend kılavuzuna göre çalıştırın.

## 2. Model doğrulaması – gerçek TİD işaretleri

Sınıflar: Selam, Hoşça kal, Teşekkür, Özür dilemek, Evet, Hayır, Tamam, Yardım, Nasıl, Nerede, Ben, Sen, Yemek, İçmek, Tuvalet.

Önce iki veya üç desteklenen işaret ile teknik akışı deneyin; TİD bilen veya uzman tarafından işareti doğrulanmış kişilerle sınıf başına mümkünse üç tekrar ve çeşitli kişiler hedefleyin. 15 × 3 = 45 doğrulanmış işaret denemesi küçük bir başlangıç örneklemidir; farklı kişilerin/aydınlatmanın etkisini ayrıca kaydedin. Bu sayı bir plan, sonuç değil. İşaretin doğru yapıldığından emin olunamıyorsa beklenen etiketi doğrulanmamış olarak bırakın; ölçülen canlı doğruluğa katmayın. TİD bilmeyen gönüllüler arayüz kullanılabilirliği için ayrıca değerlendirilir; model doğruluğu için 10 gönüllünün TİD biliyor olması zorunlu değildir.

Her doğrulanmış denemede beklenen etiket, tahmin edilen etiket veya belirsiz, güven, yaklaşık istek-sonuç süresi ve koşul kaydedilir. Yalnız kimlikten arındırılmış kayıt; ad, fotoğraf, iletişim, ham kamera, koordinatlar ve tıbbi bilgi kaydedilmez.

- Genel canlı doğruluğu = doğru kabul edilen / tüm doğrulanmış denemeler (belirsizler dahil).
- Kabul oranı = kabul edilen / tüm doğrulanmış denemeler.
- Kabul edilenler içindeki doğruluk = doğru kabul edilen / kabul edilen.
- Macro F1: yalnız doğrulanmış hedef sınıflar üzerinde her sınıfın F1 ortalaması. Belirsiz sonuçlar o hedef etiket için başarısız tahmin sayılır; Macro F1 hesabında 15 hedef etiketi belirtin. Yeterli veri/sınıf yoksa sonuçları sınırlı olarak raporlayın.
- Tanınmayan hareket testleri ayrı: el/omuz yok, nötr poz, desteklenmeyen işaret, kısa yakalama. Bu testlerde yanlış kabul oranını ayrıca raporlayın. Modelin açık-küme reddi garantisi yoktur.
- Çevrimdışı AUTSL %88,71 / Macro F1 0,8896 ile gerçek canlı ölçümler ayrı raporlanır. Model seçimi önceden doğrulama kümesinde yapılmıştır; aynı çevrimdışı test bölümü tekrar kullanıldığından sonuç keşifsel niteliktedir.

Boş deneme tablosu: [live_trials_template.csv](test_templates/live_trials_template.csv). Test ölçümlerini değiştirmeden önceki sonuçları saklayın; veri yoksa NA kullanın.

## 3. Gecikme

Gerçek modeli sentetik landmark dizileriyle ölçen [otomatik performans aracı ve çalıştırma kılavuzu](phase6_performance_benchmark.md) hazırlandı. Araçta 7 otomatik test başarılı; 60 eager ve 60 graph ölçümü kullanıcı bilgisayarında tamamlandı. Yerel API benchmark'ı ve gerçek tarayıcı ölçümü ayrı kaydedilecektir.

İlk gerçek yerel web denemesinde istek-sonuç süresi 684 ms görüldü. 25.12.2026 tarihinde Ceyda'nın gerçek model ile 60 sentetik yerel API ölçümü tamamlandı (maksimum 405,71 ms): [ölçüm özeti](../results/performance_2026-12-25/README.md). Grafik karşılaştırması tamamlandı: 11 sentetik eşdeğerlik örneği başarılı, yerel API ortalaması 253,41 → 20,58 ms, graph maksimumu 158,85 ms. Canlı uygulamada artık graph tercih edilir. Yeni web sürümünde bir istek-sonuç ölçümü bildirildi; gerçek çalışma modu ve fiziksel işaret-sonuç gecikmesi ayrıca doğrulanacaktır. İlk 684 ms tarayıcı değeri tek örnektir ve 500 ms hedefinin altında değildir. Önce model hazırken birkaç ısınma denemesi yapın (ayrı işaretleyin), ardından en az 10 gerçek işlem süresi kaydedin; ortalama, medyan ve p95'i hesaplayın. Cihaz, tarayıcı, model sürümü ve internet koşulu gibi kişisel olmayan bağlamı raporlayın. Hedef, hareket tamamlandıktan sonra çıktı gecikmesidir; arayüzde gösterilen yalnız istek-sonuç süresi olduğundan kullanıcı eylemi/işaret bitimi ile metnin ve sesin çıkışı arasındaki süreyi ayrıca uygun yöntemle ölçün. Tam ölçüm olmadan hedefe ulaşıldığını iddia etmeyin. Ölçüm varsa manuel tuşa basma ile gerçek fiziksel işaret bitiminin farklı olduğunu belirtin.

### Yeni web sürümünde ilk deneme (25.12.2026)

Ceyda Çay tarafından bildirilen arayüz çıktısı:

| Alan | Gözlem |
|---|---|
| Modelin gösterdiği kelime | Yemek |
| Güven skoru | %89,7 |
| İstek-sonuç süresi | 50 ms |
| Deneme sayısı | 1 |

Bu sonuç yeni web sürümünün tahmin ürettiğine ilişkin işlevsel gözlemdir. Beklenen gerçek işaret etiketi ve çalışma modu (graph/eager) ayrıca teyit edilmedi; güven skoru sınıflandırma doğruluğu değildir. Bu tek istek-sonuç süresi 500 ms altındadır; önceki 684 ms tek gözleminden düşüktür, fakat koşullar eşleştirilmediğinden ölçülen fark genellenebilir hızlanma olarak sunulmaz. Fiziksel işaret bitimi/ekran/ses çıkışı dahil uçtan uca hedefi ve 10 denemelik tarayıcı testi henüz doğrulanmadı. Bu rapora kişisel veri veya kamera görüntüsü eklenmedi; yalnız kullanıcının bildirdiği teknik sonuç yer alır. Normal kullanımda veri saklamama gereksinimi ayrıca denetlenecektir.

## 4. Gönüllülük ve kullanılabilirlik

- En az 10 gönüllü katılımcı ve en az 1 farkındalık etkinliği hedefi korunur, henüz başarılmış değildir.
- Üniversitede danışmanla uygun test ve etkinlik koşullarını önceden belirleyin. Katılım isteğe bağlı; kişiler istemedikleri aşamada ayrılabilir. Yaş ve kurum koşullarına uygun izin/onay alın; izin olmadan görüntü paylaşmayın.
- TİD eğitmeni veya TİD bilen kişi ile doğru işaretler ve model sınırları hakkında görüşme planlayın. Uygulama profesyonel tercüman yerine veya kritik sağlık/acil durum iletişiminde kullanılmaz.
- Görevler: Canlı Tanıma sayfasını bulma, kamerayı açma/kapama, tahmin ve belirsizlik alanını anlama, seslendirme, sözlüğe erişme. Gerçek kayıt gerektirmeyen yerel prototip veya test hesabı kullanın.
- Katılımcıya "Uygulamadan genel olarak memnun kaldım" (1–5), "Arayüzü kullanmak kolaydı" (1–5), "Belirsizlik uyarısını anlayabildim" (1–5) sorularını isteğe bağlı, kimlik bilgisi almadan sorun.
- Memnuniyet = genel memnuniyet sorusuna 4 veya 5 veren kişi / geçerli yanıt veren kişi × 100. Hedef %80; yanıtsızları ayrı sayın ve örneklem büyüklüğünü yazın.
- Gerçekleşmeyen etkinlik, yapılmayan görüşme veya eksik katılım uydurulmaz. 10 kişiye ulaşılamazsa gerçek sayıyı ve sınırlılığı raporlayın.

Boş kayıt şablonu: [usability_template.csv](test_templates/usability_template.csv). Katılımcı kodları rastgele ve kimlikle ilişkilendirilemeyecek şekilde kullanılmalı; kişisel veya hassas kayıtlar bu depoya yüklenmemelidir. Yalnız anonim/toplulaştırılmış sonuçlar ve izinli, kişisel veri içermeyen belgeler GitHub'a eklenir.

## 5. Faz 6 çıkış koşulları

Aşağıdakiler kanıtlandığında veya eksikler gerçekçi biçimde raporlandığında Faz 7'ye geçilir:

- [ ] Tam Flask/MySQL/AI birleştirme kabulü (ekip).
- [ ] Doğrulanmış canlı işaretler ve belirsizlik testleri.
- [ ] Gecikme; 500 ms hedefiyle dürüst karşılaştırma.
- [ ] Türkçe ses, mobil ve erişilebilirlik testleri.
- [ ] Gönüllü katılım ve memnuniyet ölçümü.
- [ ] Farkındalık etkinliği ve uzman görüşmesi durum kaydı.
- [ ] Veri saklamama kontrolü; tüm açık sorunların ve sonuçların raporlanması.

**Güncel otomatik test kanıtı (25.12.2026):** Ceyda'nın Windows ortamında `cac768a` sürümünde aşağıdaki birleşik komut çalıştırıldı:

```cmd
python -m unittest ai.scripts.test_live_inference ai.scripts.test_web_model_service ai.scripts.test_benchmark_performance -v
```

| Test grubu | Başarılı / toplam |
|---|---:|
| Çıkarım motoru, paket, kamera döngüsü ve mod seçimi | 25 / 25 |
| Web servisi ve Flask sözleşmesi (CSRF dahil) | 10 / 10 |
| Performans aracı | 7 / 7 |
| **Python toplam** | **42 / 42** |

Terminal: `Ran 42 tests in 0.362s`, `OK`. Başarısız: 0; atlanan: 0. Önceki geliştirme ortamında ayrıca 7/7 JavaScript testi başarılıydı. Bunlar sentetik/otomatik yazılım kontrolleridir; gerçek TİD doğruluğu, tüm Flask/MySQL uygulamasının entegrasyonu veya gönüllü kullanıcı testi değildir. Yeni web sürümünde 50 ms istek-sonuç gözlemi ve önceki manuel seslendirme kanıtı mevcuttur. Graph/eager çalışma durumu ve yeni saha gecikme ölçümleri ayrıca teyit edilecektir.

## 6. 29.12.2026 teknik kapanış

Ekip teknik kabulü tamamladığını bildirdi. Ceyda'nın 29 Aralık Windows terminal çıktısında 42/42 Python ve 14/14 JavaScript testi başarılıdır; hata ve atlama yoktur. Tam Flask/MySQL uygulamasının yerel çalışması da bildirildi. Bu sonuçlar, önceki 25 Aralık deneylerine ek kapanış kanıtıdır. Saha doğruluğu, fiziksel uçtan uca gecikme, gönüllü sayısı ve memnuniyet için sistematik yeni ölçümler paylaşılmadığından başarı iddia edilmez. 15 sınıflı V2 yerel ders teslimi korunur; 30 sınıf ve kalıcı hosting çalışmaları kapsam dışıdır. Ayrıntılar: [son kabul kaydı](../../docs/teslim_v2.md).
