# Faz 1 — Yerel MediaPipe kamera prototipi

## Amaç

Veri seti beklenirken el, yüz ve vücut işaret noktalarının gerçek zamanlı
çıkarılması ve model için tekrar kullanılabilir bir prototip hazırlanır.
Bu modül henüz kelimeleri tanımaz; eğitim veya çıkarım modeli içermez.

## Yerel Windows çalıştırma

Daha önce Faz 0'da hazırlanan sanal ortamı kullanın. Repo kökünde CMD:

```cmd
git status --short
git switch feature/ai
git pull --ff-only origin feature/ai
.venv\Scripts\activate
python -c "import numpy, cv2, mediapipe as mp; print(numpy.__version__, cv2.__version__, mp.__version__)"
python -m unittest discover -s ai/scripts -p "test_*.py" -v
python -m ai.scripts.camera_demo
```

Git yerel değişiklik gösterirse önce onları koruyun; zorla reset uygulamayın.
İçe aktarma kontrolü başarısızsa önce Python ve bağımlılık sürümlerini inceleyin.
Projedeki MediaPipe 0.10.21 sürümü ve NumPy 1.26.4 sabitlemesi kullanılır.
Bu masaüstü kamera demosu Colab'da çalıştırılmak için tasarlanmamıştır.
Kamera açılmazsa Windows kamera izinlerini kontrol edin, diğer kamera kullanan
uygulamaları kapatın veya `python -m ai.scripts.camera_demo --camera 1` deneyin.
Q/ESC veya pencereyi kapatma ile çıkılır.

## Geçici özellik şeması

| Grup | Nokta | Nokta başına alan | Boyut | Vektör dilimi (son hariç) |
|---|---:|---|---:|---|
| Vücut | 33 | x, y, z, visibility | 132 | 0:132 |
| Yüz | 468 | x, y, z | 1404 | 132:1536 |
| Sol el | 21 | x, y, z | 63 | 1536:1599 |
| Sağ el | 21 | x, y, z | 63 | 1599:1662 |
| Toplam | 543 | | 1662 | |

Her kare float32, eksik gruplar sıfır, NaN/sonsuz veya yanlış boyut hata.
Ek iris noktaları kapatılmıştır. Kamera görüntüsünün yalnız ekrandaki önizlemesi
ayna görüntüsüdür; koordinatlar ayna öncesi, orijinal kareden çıkarılır.
Demo 30 karelik geçici pencere tutar; gerekli vücut/el takibi kaybolduğunda
pencere sıfırlanır. 30 kare dolması hareketin tamamlandığı anlamına gelmez.
Pencere süresi kamera FPS değerine göre değişir; eğitimde sabit uzunluk ve
zamansal örnekleme politikası veri incelemesinden sonra kararlaştırılacaktır.

TurkSign446 veri seti açıklamasında 1662 özellik geçmektedir;
**grup sırası, koordinat ölçeklendirmesi, ayna yönü, eksik nokta politikası ve
zaman dizisi düzeni gerçek veri/dokümantasyonla doğrulanmadan uyum iddia edilmez.**
Eğitim ve canlı çıkarımda aynı doğrulanmış şema kullanılacaktır.

## Güvenlik ve mahremiyet

Kamera yalnız kullanıcı komutuyla açılır. Görüntü ve koordinatlar sadece
işlem belleğinde tutulur; kayıt, ağ üzerinden aktarım ve kimlik tespiti yoktur.
Kamera testi izni olmayan kişilerin görüntüleriyle yapılmamalıdır.
Takip durumları model güven skoru değildir.

## Test kaydı — 23.12.2026

- Geliştirme ortamında 11 sentetik özellik/pencere ve 4 AUTSL envanter testi başarılı oldu (15/15).
- Ceyda Çay yerel bilgisayarında kameranın açıldığını, el/parmak, yüz ve vücut noktalarının algılandığını, iki elin takip edildiğini ve 30/30 pencerenin hazır olduğunu bildirdi. Bu, ekip tarafından bildirilen işlevsel kontroldür; bağımsız kamera testi veya ölçüm raporu değildir.
- Takip kaybı, kapanış, farklı aydınlatma ve katılımcılar için kapsamlı kabul testleri bu kayıtta doğrulanmadı. Donanım, FPS ve gecikme ölçümü kaydedilmedi.
- Eğitim verisi erişimi, doğruluk, Macro F1 ve uçtan uca gecikme bekliyor.

## Test planı

- Otomatik: sentetik nokta grupları, boyut, alan sırası, NaN kontrolü,
  eksik grup, kayan pencere, takip kaybı (gerçek kişi verisi kullanılmaz).
- Bilgisayarda elle: tek el, iki el, yüz/vücut, eller görüşten çıkınca uyarı,
  30 kare pencere dolması ve Q/ESC ile kamera kapanması.
- Ekrandaki ms değeri yalnız MediaPipe ve özellik/pencere işleme süresinin
  son 30 kare ortalamasıdır; kamera yakalama, çizim, model, web ve ses
  gecikmeleri dahil değildir. 500 ms hedefi henüz ölçülmedi.
- Kişi bağımsız doğruluk ve Macro F1 henüz ölçülmedi.

Kaynak: [MediaPipe Holistic legacy API](https://chuoling.github.io/mediapipe/solutions/holistic.html);
[TurkSign446](https://zenodo.org/records/17267294).
