# İşaretSes V3 — 30 sınıflı deney (27.12.2026)

**Durum:** Eğitim ve çevrimdışı değerlendirme tamamlandı. V3 deneysel; mevcut V2 yerine kullanılmamalıdır.

## Veri ve yöntem

AUTSL/OpenHands arşivinin 36.302 örneği, 43 farklı işaretleyici ve 226 sınıf sözlüğü doğrulanmıştır. Seçilen 30 sınıf için kişi bağımsız resmi ayrım kullanılmıştır (31 eğitim, 6 doğrulama, 6 test kişisi). Eğitim 3.726, doğrulama 592, test 500 örnek içerir. Eğitim örneklerinin her biri için bir geometrik varyant eklenmiştir; doğrulama/test değiştirilmemiştir. 196 kapsam dışı sınıftan doğrulama ve test başına 588 örnek seçilmiştir; ön işlemede atlanan örnek yoktur. CNN + BiLSTM, 199.294 parametre, 40 epoch, en iyi doğrulama Macro F1 ile seçilen epoch 35. TensorFlow 2.22.0, Keras 3.15.1; GPU kullanılmıştır.

## Ölçülen sonuçlar

| Ölçüt | Sonuç | Durum |
|---|---:|---|
| Bilinen sınıflar, test doğruluğu (430/500) | %86,00 | ≥ %85 karşılandı |
| Test Macro F1 | 0,857558 | ≥ 0,80 karşılandı |
| Doğrulama doğruluğu | %87,84 | — |
| Doğrulama Macro F1 | 0,877196 | — |
| Eski 15 sınıfın V3 içindeki doğruluğu | %89,52 | — |
| Yeni 15 sınıfın V3 içindeki doğruluğu | %82,54 | — |

V2'nin önceki çevrimdışı sonuçları: %88,71 doğruluk, 0,8896 Macro F1 (15 sınıf). Farklı sınıf kapsamları nedeniyle genel skorlar doğrudan eşdeğer değildir. V3'ün karışıklık matrisinde özellikle Kötü (6/17 doğru), Siz (8/16 doğru) ve Rica etmek (12/17 doğru) daha fazla hata içerir. Bu değerler kaydedilmiş şekilden okunmuş, daha sonra orijinal confusion_matrix.csv ve classification_report.csv ile doğrulanmıştır.

## Belirsizlik değerlendirmesi

Doğrulama kümesinde belirlenen adaylar içinde kabul doğruluğu ≥ %90, bilinen kapsama ≥ %60 ve kapsam dışı yanlış kabul ≤ %20 hedeflerini aynı anda sağlayan karar kuralı bulunmamıştır. Bu nedenle yalnız tanısal, önceden belirlenen 0,85 güven / 0,15 ilk iki olasılık farkı kuralı uygulanmıştır. Testte:
- Bilinen kapsama: %83,20 (416/500).
- Kabul edilen bilinen örneklerde doğruluk: %93,27 (388/416); genel test doğruluğu değildir.
- Bilinen örneklerin tümünde doğru kabul: %77,60 (388/500).
- Kapsam dışı yanlış kabul: %61,05 (359/588); ≤ %20 hedefi sağlanmadı.

Doğrulama grid'inde en düşük kapsam dışı yanlış kabul %49,66 (292/588; güven 0,95); bu satırda bilinen kapsama %72,47 ve kabul doğruluğu %97,44 olsa da üç hedef birlikte sağlanmamıştır. V3 dağıtım için uygun değildir. Bilinmeyen hareket reddini geliştirme çalışması, doğrulama verisine göre yapılmalı; test eşiği sonuca göre değiştirilmemelidir. AUTSL test kişileri önceki V2 deneylerinde de kullanıldığı için sonuç keşifsel/karşılaştırmalıdır; bağımsız canlı kullanıcı doğrulaması veya uçtan uca gecikme ölçümü değildir.

## Kanıtlar ve sınırlamalar

Dosyalar ekip üyesi tarafından gönderilen çalıştırılmış `04_IsaretSes_AUTSL_V3_30.ipynb` defterinin kayıtlı çıktılarından çıkarılmıştır. GitHub'daki düzeltilmiş defter ile deney kodu karşılaştırılmış; yalnız ek kontrol ifadeleri ve hata mesajı farkı görülmüştür. `metrics.json` gerçek JSON çıktısıdır; `history_logged.csv` terminale basılan yuvarlanmış epoch değerleridir (orijinal history.csv değil). `class_counts_known.csv` görünen eğitim/doğrulama/test tablosundan; PNG'ler defterin kayıtlı şekillerinden alınmıştır. Orijinal V3 ZIP daha sonra teslim alınmıştır. ZIP CRC kontrolü başarılı; içindeki Keras modelinin SHA-256 değeri hem `metrics.json` hem `model_config.json` ile birebir eşleşir. Model arşivinin CRC kontrolü başarılı; mimari 30×225 giriş, 30 softmax çıkış olarak doğrulanmıştır. Confusion matrix CSV'sinden 430/500 = %86 doğruluk ve 0,8575582880 Macro F1 yeniden hesaplanmıştır. Orijinal CSV raporları, sınıf/etiket/kaynak ve konfigürasyon dosyaları bu klasöre eklendi; model ağırlığı eklenmedi. Bu ortamda TensorFlow bulunmadığı için modelin çalıştırılması ayrıca Colab'da yapılacaktır.

Ham kamera, kişi kimliği, koordinat örnekleri veya model ağırlıkları depoya eklenmemiştir. V2 ve main dalı değiştirilmemiştir.

