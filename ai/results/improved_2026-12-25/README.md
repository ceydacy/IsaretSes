# İyileştirilmiş CNN + BiLSTM — 25.12.2026

Kaynak: Ceyda Çay'ın Colab'dan indirdiği `results_v2_20261225_161807_paket.zip` (ZIP ve içindeki Keras dosyası CRC kontrolünden geçti). Aşağıdaki dokuz veri/ölçüm dosyası gerçek paketten değiştirilmeden çıkarılmıştır. İlk model ile seçilen modelin ön işleme dosyaları byte düzeyinde aynıdır. Model ağırlıkları bu depoya alınmamıştır.

| Ölçüt | İlk model | İyileştirilmiş model |
|---|---:|---:|
| Doğrulama Macro F1 | 0,7015 | 0,8849 |
| Test doğruluğu | %66,53 | %88,71 |
| Test Macro F1 | 0,6463 | 0,8896 |
| Eşikli kapsama | %61,29 | %91,13 |
| Kabul edilenlerde doğruluk | %80,92 | %92,92 |

%85 doğruluk ve 0,80 Macro F1 hedefleri bu kontrollü testte karşılanmıştır. İkinci test aynı kişi bağımsız test bölmesinde, ilk model değerlendirildikten sonra gerçekleştirildiğinden keşifsel/karşılaştırmalı sonuç olarak yorumlanır. Canlı kamera başarısı ve bilinmeyen işaretlerde reddetme performansı henüz ölçülmemiştir.

## Deney dosyaları

- [metrics.json](metrics.json) — gerçek metrikler ve model seçim protokolü
- [history.csv](history.csv) — seçilen modelin gerçek eğitim geçmişi
- [candidate_history.csv](candidate_history.csv) — aday modelin eğitim geçmişi (28 epoch)
- [classification_report.csv](classification_report.csv) — sınıf bazında precision/recall/F1
- [training.png](training.png) — eğitim ve doğrulama eğrileri
- [confusion_matrix.png](confusion_matrix.png) — kişi bağımsız test matrisi
- [labels.json](labels.json) — 15 sınıfın çıkış sırası
- [model_config.json](model_config.json) — seçilen model, özellik şeması ve aday eşik
- [label_sources.json](label_sources.json) — etiket kaynakları ve SHA-256 değerleri

Önceki model [baseline_2026-12-25](../baseline_2026-12-25/README.md) dizininde karşılaştırma için korunur. [Deney yöntemi ve yorum](../../docs/phase3_training.md).
