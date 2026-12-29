# Faz 4 — Eğitilmiş modelin canlı kamera prototipine entegrasyonu

**Bartın Üniversitesi | İşaretSes | Yapay zekâ geliştiricisi: Ceyda Çay**

**Durum (25.12.2026):** Kamera-tahmin kodu, ortak çıkarım motoru ve otomatik testler hazır. Gerçek v2 model paketinin Keras arşiv içeriği ve şeması denetlendi. Ceyda, 25.12.2026 tarihinde Windows ortamında gerçek model yükleme ve sentetik girdi kontrolünün başarılı olduğunu terminal çıktısıyla bildirdi. Kamera açılıp bazı etiketler üretildi; tüm sınıfların gerçek kabul testi bekliyor. Bu belge canlı doğruluk veya 500 ms hedefine ulaşıldığı iddiasında bulunmaz.

## Akış ve kapsam

```mermaid
flowchart TD
 A[Yetkili yerel v2 model paketi] --> B[Model ve sözlük şema doğrulaması]
 B --> C[Modeli yükle ve sentetik girişle ısıt]
 C --> D[Kullanıcı kamerayı açar]
 D --> E[SPACE ile tek izole işaret yakala]
 E --> F[MediaPipe Holistic: 33 vücut + 21 sol el + 21 sağ el]
 F --> G[SPACE ile işaret aralığını bitir]
 G --> H{Kare / görünürlük yeterli mi?}
 H -- Hayır --> I[Belirsiz: kelime üretme]
 H -- Evet --> J[Eğitimle aynı ön işleme: 30 x 225]
 J --> K[CNN + BiLSTM: 15 sınıf]
 K --> L{En yüksek model skoru >= 0.65?}
 L -- Hayır --> I
 L -- Evet --> M[Türkçe kelime ve model skoru]
 I --> N[Yazılım gecikmesi ve anonim sayım]
 M --> N
 N --> E
```

İzole işaretlerin başlangıç/bitişi bu ilk prototipte kullanıcı kontrollüdür. Hareket aralığı boyunca kamera akışı ve landmark çıkarımı canlıdır. Otomatik işaret sonu algılama veya kesintisiz cümle çevirisi yapılmaz. Tek bir işaret için 10–179 karelik yakalama ve en fazla 8 saniye güvenlik sınırı vardır; 180. kareye veya zaman sınırına ulaşıldığında yakalama iptal edilir. (Ortak motor, dış API'de 180 kareye kadar giriş kabul eder.) Bu sınırlar deneysel canlı giriş korumasıdır; veri setindeki tüm işaret süreleri ve gerçek kamera hızıyla test edilmelidir.

Tanınmayan işaretleri kesin saptamak mümkün değildir; %65 doğrulama aday eşiği yalnızca düşük skorlu tahminlerin ekrana kelime olarak gönderilmesini önler. El ve iki omuz güvenilir biçimde görünmeyen karelerin oranı da kontrol edilir. Yeterli olmayan görüntü, eksik noktalar veya kısa girdi kelime üretmez. Model yüz kimliği tanımaz; yüz noktaları sınıflandırıcıya eklenmez.

## Yerel Windows çalıştırma (CMD)

1. Colab'dan indirilen **results_v2_20261225_161807_paket.zip** dosyasını kişisel/izinli bilgisayarda saklayın. Model ZIP dosyası GitHub'da bulunmaz. Testte kullanmak için ilk model ZIP'ini değil, iyileştirilmiş v2 dosyasını seçin.
2. Proje klasöründeki CMD terminalinde mevcut sanal ortamı etkinleştirin. Yerel değişiklikleri koruyun; zorla sıfırlama yapmayın.

```cmd
git status --short
git switch feature/ai
git pull --ff-only origin feature/ai
.venv\Scripts\activate
python -c "import cv2, mediapipe, tensorflow as tf; print(cv2.__version__, mediapipe.__version__, tf.__version__)"
```

3. ZIP normal İndirilenler konumundaysa aşağıdaki komutları sırasıyla çalıştırın. Farklı konumdaysa `--bundle` değerini gerçek dosya yolu ile değiştirin.

```cmd
python -m unittest ai.scripts.test_live_inference -v
python -m ai.scripts.live_recognition --bundle "%USERPROFILE%\Downloads\results_v2_20261225_161807_paket.zip" --check
python -m ai.scripts.live_recognition --bundle "%USERPROFILE%\Downloads\results_v2_20261225_161807_paket.zip"
```

`--check` Keras modelini gerçekten yükleyip 30 × 225 sentetik sıfır dizisiyle çıktı boyutu/olasılık kontrolünü çalıştırır; bir işaret tahmini veya doğruluk testi değildir. Yalnız dosya/konfigürasyon denetimi için `--inspect` kullanılabilir (TensorFlow gerekmez). Kamera bulunmazsa `--camera 1` seçeneğini deneyin. Keras paketinin kaydedildiği sürüm 3.15.1'dir. Ekip bilgisayarındaki TensorFlow/Keras sürüm uyumu ancak yukarıdaki gerçek `--check` ile doğrulanır; yükleme hatası halinde sürüm ve hata metnini kaydedin, bağımlılıkları rastgele değiştirmeyin.

4. Kamera penceresinde **SPACE** ile yakalamayı başlatın; kadrajda omuzlar ve eller görünürken tek işareti tamamlayıp tekrar **SPACE** ile bitirin. Sonuç Türkçe kelime ve model skoru ya da Belirsiz olarak gösterilir. **C** ile temizleyin, **Q/ESC** ile kamera ve pencereyi kapatın. Model 15 sınıflıdır. Profili olmayan işaretler için güvenilir açık-küme tanıma iddia edilemez.

## Eğitimle canlı çıkarım uyumu

| Özellik | Değer |
|---|---|
| Nokta sırası | 33 vücut, 21 sol el, 21 sağ el |
| Ham kare | 75 × 3 (x,y,z), ayrıca 75 güven |
| Ön işleme | Aynı [openhands_features.py](../scripts/openhands_features.py): x,y + varlık; omuz normalizasyonu |
| Model girişi | (1,30,225) |
| Model çıkışı | (1,15), Softmax |
| Aday eşik | 0,65 |
| Model | `v2_conv_bilstm` |
| Model SHA-256 (gerçek sağlanan paket) | `ecfe7192f9f2a6b1c50e05704a0bc6ea5e58b7ee725e4377bee12fd1b1313733` |

[Aynı OpenHands çıkarım betiği](https://github.com/AI4Bharat/OpenHands/blob/main/scripts/mediapipe_extract.py) normalleştirilmiş MediaPipe koordinatlarını ve vücut/el nokta sırasını kullanır. Masaüstü varsayılanı mevcut kamera prototipiyle uyumlu MediaPipe model_complexity=1'dir; veri seti çıkarım betiği complexity=2 kullanır. Daha yakın ayar için `--complexity 2` seçeneği vardır; bu ayar ve farklı kamera koşullarının etkisi gerçek test ile ölçülecektir. Koordinatlar ve canlı masaüstü önizlemesi ayna uygulanmadan elde edilir. Web ekranında varsayılan aynasızdır; isteğe bağlı yatay çevirme yalnız görüntü ve çizilen noktaların görünümünü değiştirir, model girdisini değiştirmez.

Yerel model paketi okunurken yalnız sözlük, yapılandırma ve Keras arşivi kullanılır; ZIP tamamı disk üzerine açılmaz. Geçici model dosyası yüklemeden sonra kaldırılır. Kameradan alınan görüntüler ve landmark dizileri bellekte kalır; görüntü veya koordinat kaydetme ve ağ aktarımı yoktur. Normal kullanımda sonuçlar dosyaya yazılmaz.

## Gecikme ölçümü

İsteğe bağlı toplu anonim ölçüm raporu:

```cmd
python -m ai.scripts.live_recognition --bundle "%USERPROFILE%\Downloads\results_v2_20261225_161807_paket.zip" --report "ai\models\local\phase4_camera_report.json"
```

Ölçümler: Model çalışma süresi; bitir tuşu sonrası ön işleme ve tahmin; bitir tuşu algılandığı andan OpenCV sunma çağrısına kadar yazılım ölçümü. Medyan, p95 ve en yüksek süreler/örnek sayıları kaydedilir. Dosya isimleri benzersiz olmalı; eski rapor üzerine yazılmaz. Raporda ham görüntü, landmark, tahmin kelimesi, kimlik veya kişiye özgü kayıt bulunmaz.

500 ms proje hedefi fiziksel işaret tamamlandıktan sonra çıktı gecikmesidir. Bu prototipte gözlenen tuş-sonuç gecikmesi onun **yaklaşık yazılım ölçümüdür**; otomatik işaret sonu algılama, kamera/screen donanımı, web ve ses gecikmeleri dahil değildir. Hedefe ulaşıldığı ancak uygun gerçek test protokolüyle söylenebilir.

## Test kanıtları

| Test | Durum |
|---|---|
| Gerçek v2 ZIP ve Keras iç arşiv bütünlüğü, sözlük, giriş/çıkış ve model seçimi | Başarılı |
| İlk model ZIP'inin yanlışlıkla kullanımının reddedilmesi | Başarılı |
| Ham dizi → 30 × 225, 2B/3B uyumu, eksik el/omuz, kısa ve hatalı girdi, düşük model skoru | Başarılı (sentetik) |
| Yüksek skorda doğru etiket indeksi, geçersiz model çıktısının reddedilmesi | Başarılı (sahte modelle) |
| Yakalama başlatma/bitirme, tampon temizleme, kare sınırı | Başarılı (sentetik) |
| Kamera döngüsü ve kaynak kapatma | Başarılı (sahte kamera ve sahte modelle) |
| API veri biçimi ve anonim süre raporu | Başarılı (sentetik) |
| Toplam Faz 4 otomatik test | **20/20** |
| Keras ile gerçek model çalıştırma | Başarılı (Ceyda’nın paylaştığı Windows terminal çıktısı) |
| Gerçek canlı kamera ve TİD testleri | Kısmi kullanıcı bildirimi; sistematik 15 sınıf testi bekliyor |
| Türkçe ses ve web API | Faz 5 entegrasyon dalında bağlandı; bir gerçek yerel web tahmini ve manuel seslendirme başarılı |

[Çıkarım motoru](../scripts/live_inference.py), [kamera kodu](../scripts/live_recognition.py), [test kodu](../scripts/test_live_inference.py).

## Ekip bilgisayarında kabul kontrol listesi

- [x] `--check` gerçek model yükleme kontrolü başarılı (ekip bilgisayarı).
- [ ] Kamera açılır, vücut ve el noktaları görüntülenir, yüz çizilmez.
- [ ] SPACE başlangıç ve bitişten sonra Türkçe metin/skor veya Belirsiz üretir.
- [ ] Kamera önünde el/omuz yokken kelime üretilmez; kısa yakalama reddedilir.
- [ ] C ile öncekiler temizlenir, Q/ESC ile kamera serbest kalır.
- [ ] TİD bilen kişiyle 15 hedef işarette mümkünse farklı tekrarlar; yanlış, belirsiz ve kabul edilen örnekleri anonim olarak say.
- [ ] Sınıf dışı hareket, eksik el, farklı kamera/aydınlatma ile test.
- [ ] Anonim süre raporundaki medyan/p95 ölçümlerini kaydet.
- [ ] Canlı performans sonuçlarını gerçek ölçümlerle raporla.

Faz 3'teki %88,71 / 0,8896 skorları kontrollü kişi bağımsız veri seti üzerindedir; bu aşamadaki canlı sonuç değildir. Uygulama tercüman yerine geçmez, sağlık/acil durum iletişimi için uygun değildir.

### 25.12.2026 kısmi saha kaydı

Kullanıcı Nerede, Hayır, Özür dilemek, Sen ve Nasıl etiketlerinin göründüğünü bildirdi. TİD uzmanı ile doğrulama, deneme sayıları, doğru/yanlış oranı ve gecikme henüz ölçülmedi; bu bildirim bir doğruluk testi değildir.

## Faz 6 çıkarım optimizasyonu

25.12.2026 gerçek model/sentetik benchmark karşılaştırması sonrası bu kamera komutu başlangıçta graph seçer; başlangıç başarısızsa eager denenir. `--execution-mode eager` ile eski mod açıkça istenebilir. Terminal gerçek modu gösterir. [Ölçümler ve sınırlar](../results/performance_2026-12-25/README.md). Canlı kamera testi yeni modla tekrar yapılmalıdır.
