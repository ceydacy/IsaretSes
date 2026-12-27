# V3.1: kapsam dışı işareti reddetme deneyi — 27.12.2026

Kaynak: Ceyda Çay'ın Colab çalışmasından alınan `results_v31_20261227_190536_2289ab_paket.zip`.
ZIP ve taban ağırlığı SHA-256 denetlendi. Model yeniden eğitilmedi: V3 sınıflandırıcı donduruldu. Seçilen ikili sınıflandırıcı HistGradientBoosting; 100 özellik, doğrulamada seçilen dedektör eşiği 0,35 ve softmax eşiği 0,90.

| Ölçüt | Hedef | Doğrulama | Test |
|---|---:|---:|---:|
| Kabul edilenlerde doğruluk | ≥ %90 | %95,96 (404/421) | %97,06 (330/340) |
| Bilinenlerde kapsama | ≥ %60 | %71,11 (421/592) | %68 (340/500) |
| Kapsam dışı yanlış kabul | ≤ %20 | %19,18 (94/490) | %16,33 (80/490) |

Aynı 490 kapsam dışı test örneğinde V3 referans kuralı 281, V3.1 ise 80 örneği yanlış kabul etti (%57,35 → %16,33; 41,02 yüzde puan fark). Bilinenlerde V3 referans kapsaması %83,2, kabul edilenlerde doğruluk %93,27 idi. V3.1'in 500 bilinen örnek içindeki doğru kabul oranı %66'dır. Taban modelin tüm bilinen örneklerde doğruluğu %86 ve Macro F1'i 0,857558 olarak değişmeden kaldı. %97,06 genel doğruluk değildir.

Kişi ayrımı: 31/6/6; kapsam dışı sınıf ayrımı: 98/49/49. Testte 49 daha önce dedektör eğitiminde görülmemiş kapsam dışı sınıf ve 490 örnek kullanıldı. AUTSL'nin daha önceki V3 deneyindeki test kişileri yeniden kullanıldı; deney keşifseldir. Canlı kamera başarısı, gecikme veya bağımsız saha genellemesi ölçülmedi. Hiçbir örnek kalite filtresinde atlanmadı.

- [Orijinal metrikler](metrics.json)
- [Doğrulama kararı](validation_decision.json)
- [Eşik araması](validation_gate_grid.csv)
- [Model yapılandırması](model_config.json)
- [Sözlük](labels.json) ve [etiket kaynakları](label_sources.json)
- [Taşınabilir reddedici dönüşüm raporu](portable_conversion.json)

Taşınabilir ağaç JSON formatı, yalnız bu doğrulanmış kaynak modelden üretildi. 7325 sentetik satırda karşılaştırılan kararlar birebir eşit; en büyük olasılık farkı yaklaşık 1,11e-16. Kaynak sklearn 1.6.1, dönüşüm karşılaştırması 1.8.0 ile yapıldı; orijinal sürüm doğrulaması halen bekliyor. Gerçek TensorFlow ve canlı web testi kullanıcı bilgisayarında yapılacaktır. Keras ağırlıkları, joblib, sayısal ağaçlar ve veri seti GitHub'a eklenmedi; özel ve yetkili yerel kullanım için ayrı paket oluşturuldu.
