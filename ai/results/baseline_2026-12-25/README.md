# İlk gerçek AUTSL LSTM deneyi — 25.12.2026

Bu dizindeki sekiz çıktı dosyası, Ceyda Çay'ın Colab çalışması sonucunda gönderdiği `isaretses_model_results.zip` paketinden **değiştirilmeden** çıkarılmıştır. ZIP ve içindeki Keras arşivinin dosya bütünlüğü denetlenmiştir. Eğitim bu depoda yeniden yapılmamıştır; ölçümler özgün Colab çalışmasına aittir.

| Dosya | İçerik |
|---|---|
| [metrics.json](metrics.json) | Gerçek test ölçümleri, hedef durumu, kişi/örnek sayıları |
| [history.csv](history.csv) | 19 epoch eğitim ve doğrulama geçmişi |
| [classification_report.csv](classification_report.csv) | 15 sınıfın precision, recall, F1 ve destek değerleri |
| [training.png](training.png) | Eğitim/doğrulama eğrileri |
| [confusion_matrix.png](confusion_matrix.png) | Kişi bağımsız test karmaşıklık matrisi |
| [labels.json](labels.json) | Model çıkış sırasındaki 15 gerçek TİD kelimesi |
| [model_config.json](model_config.json) | Giriş şeması, sınıf ID'leri, kaynak ve eşik adayı |
| [label_sources.json](label_sources.json) | Kullanılan etiket kaynakları ve özetleri |

**Gerçek test sonucu:** %66,53 doğruluk; 0,6463 Macro F1; 248 örnek. Hedefler henüz karşılanmadı. Ayrıntılar [Faz 3 deney raporunda](../../docs/phase3_training.md).

Model ağırlıkları, ham videolar, koordinat dosyaları ve katılımcı kimlikleri açık GitHub deposuna yüklenmemiştir. Yerel model entegrasyonunda [ön işleme kodu](../../scripts/openhands_features.py) ve model yapılandırması birlikte kullanılmalıdır.
