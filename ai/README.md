# İşaretSes — Yapay zekâ geliştirme günlüğü

**Bartın Üniversitesi | Gönüllülük Çalışmaları | Yapay zekâ geliştiricisi: Ceyda Çay**

İşaretSes, günlük Türk İşaret Dili (TİD) işaretlerini sınırlı bir sözlük içinde sınıflandırarak iletişimi desteklemeyi amaçlayan bir araştırma prototipidir. Sistem profesyonel tercüman veya acil durum iletişim aracı değildir.

## Aşamalar ve kanıtlar (25.12.2026)

| Faz | Çalışma | Durum / kanıt |
|---|---|---|
| 0 | Python, GitHub, Colab ortamı | Kurulum yapıldı. [Ortam kontrolü](notebooks/00_Environment_Setup.ipynb) |
| 1 | Kamera ve veri kaynağı araştırması | Temel kamera/landmark denemesi ekipçe çalışır olarak bildirildi; [kamera](docs/phase1_camera.md), [pilot](docs/phase1_pilot.md), [veri seti kararı](docs/phase1_dataset.md). Canlı model kabul testi ayrı. |
| 2 | Gerçek TİD etiketleri, envanter ve ön işleme | OpenHands AUTSL: 36.302 örnek, 43 kişi; 15 sınıfta 2.401 örnek işlendi. [Eğitim notebook'u](notebooks/03_IsaretSes_OpenHands_AUTSL.ipynb). |
| 3 | İlk LSTM modeli | 19 epoch eğitim tamamlandı; kişi bağımsız test doğruluğu %66,53, Macro F1 0,6463. [Deney raporu](docs/phase3_training.md), [ölçümler](results/baseline_2026-12-25/metrics.json). |
| 3 (iyileştirme) | CNN + BiLSTM, eğitim verisi artırma ve doğrulamaya göre model seçimi | Eğitim tamamlandı; %88,71 test doğruluğu, 0,8896 Macro F1; iki hedef karşılandı. [İyileştirme betiği](scripts/colab_improve_autsl.py), [gerçek v2 sonuçları](results/improved_2026-12-25/README.md). |
| 4 | Canlı kamera tahmini ve web entegrasyonu | Yerel kamera tahmin prototipi, ortak çıkarım motoru, 20/20 sentetik test ve gerçek v2 paket denetimi hazır. Gerçek Keras yükleme başarılı olarak bildirildi; kamera kısmi etiket üretti, sistematik kabul testi bekliyor. [Faz 4 kılavuzu](docs/phase4_live_recognition.md), [Faz 5 API sözleşmesi](docs/phase4_api_contract.md). |
| 5 | Web model ve kamera entegrasyonu | Kod ve otomatik testler: [Faz 5 kılavuzu](docs/phase5_web_integration.md). Windows üzerinde 28/28 Python testi başarılı; 6/6 JavaScript regresyon testi başarılı. Kamera yeniden aç/kapat çalışıyor olarak bildirildi. Bir gerçek web tahmini (Hoşça kal) ve manuel Türkçe seslendirme çalıştı; Ceyda'nın temel Faz 5 görevi tamamlandı. 684 ms tek istek-sonuç ölçümü hedefin üzerinde; doğruluk ve gecikme testleri ile tam MySQL ve ekip kabulü bekliyor. |
| 6 | Sistem ve gönüllü kullanıcı testleri | Başladı: [test planı ve boş kayıt şablonları](docs/phase6_system_testing.md). [60 eager + 60 graph, gerçek model ile sentetik yerel API performans ölçümü](results/performance_2026-12-25/README.md) tamamlandı. Ortalama model çıkarımı 235,18 → 3,63 ms; yerel API 253,41 → 20,58 ms. Graph canlı uygulamada başlangıç tercihi, gerçek kamera doğruluğu, yeniden web kabulü, uçtan uca gecikme ve etkinlik bekliyor. |
| 7 | Rapor ve sunum | Plan aşamasında; gerçekleştirilmemiş çalışmalar sonuç olarak gösterilmez. |

## Colab kullanımı

- [Ana notebook'u Colab'da aç](https://colab.research.google.com/github/ceydacy/IsaretSes/blob/feature/ai/ai/notebooks/03_IsaretSes_OpenHands_AUTSL.ipynb).
- Notları sırayla okuyarak kod hücrelerini çalıştırın. İlk çalışmada yetkili arşiv yaklaşık 1,5 GB indirilir. Daha önce indirilmiş veri arşivi yerinde korunur.
- GitHub raw sunucusu hata verirse, [devam betiği](scripts/colab_continue_autsl.py) mevcut Colab oturumundaki doğrulanmış etiketler ve arşivle işlemi sürdürür; dosyayı yükleyip aynı oturumda çalıştırın.
- İkinci deney için notebook'un sonundaki isteğe bağlı hücre kullanılabilir veya [iyileştirme betiği](scripts/colab_improve_autsl.py) aynı başarılı Colab oturumunda çalıştırılabilir. İlk modelin sonuç klasörü korunur.
- Windows'a özgü requirements.txt dosyasını Colab'a doğrudan kurmayın.

## Veri kaynağı ve önceki denemeler

Seçilen veri: [OpenHands AUTSL – Zenodo v7](https://doi.org/10.5281/zenodo.6674324), [OpenHands makalesi](https://aclanthology.org/2022.acl-long.150/) ve [AUTSL kaynak koşulları](https://cvml.ankara.edu.tr/datasets/). Bu çalışma akademik, ticari olmayan prototip amacıyla yürütülmektedir. Model/ham veri dağıtımı için ayrıca ilgili haklar ve kurum koşulları değerlendirilir; depoya veri arşivi, ham koordinat, katılımcı kimlikleri ya da model ağırlıkları eklenmez.

TurkSign446 için erişim talebi, ekibin bildirdiği üzere veri sahibinin devam eden çalışması nedeniyle olumsuz yanıtlandı. Kaggle AUTSL Mini değerlendirmesi ve ilk deneyler:
[envanter](notebooks/02_AUTSL_Mini_Inventory.ipynb), [önceki düzeltilmiş aday defteri](notebooks/03_IsaretSes_AUTSL_V2.ipynb).
24.12.2026 tarihli ilk denemede kişi klasörlerinin kelime etiketi sanılması nedeniyle bildirilen %100 sonuç geçersizdir. Bu kayıtlar şeffaflık için korunmuştur; güncel deneyde gerçek sınıf sözlüğü kullanılır.

## Ön işleme testi

Dört sentetik 2B/3B giriş, eksik nokta ve hatalı şema testi geçti: [test kodu](scripts/test_openhands_features.py). Bunlar canlı işaret doğruluğunu ölçmez.

## Model özeti ve sınırlar

- 15 izole işaret, 30 kare × 225 özellik; 33 vücut, 21 sol el ve 21 sağ el noktası × (x, y, varlık).
- Yüz landmark'ları hazır koordinat setinde yoktur; yüz tanıma/ifade analizi desteklenmez.
- Eğitim/doğrulama/test kişileri ayrıdır (31/6/6).
- İlk modelde %85 doğruluk ve 0,80 Macro F1 hedefleri karşılanmamış, ikinci CNN + BiLSTM modelinde bu iki çevrimdışı hedef karşılanmıştır (%88,71 ve 0,8896).
- %65 güven eşiği doğrulama üzerinde seçilmiş aday eşiktir; kapalı sınıf testinde kabul edilen tahminlerde doğruluk %80,92, kapsama %61,29. İkinci modelde aynı eşik için kabul edilen tahminlerin doğruluğu %92,92 ve kapsama %91,13. Eşikli doğruluk genel doğruluk değildir. İkinci test aynı test kümesinde karşılaştırmalı/keşifsel değerlendirmedir; canlı kamera başarısını göstermez.
- Ham kamera görüntülerinin saklanmaması tasarım gereksinimidir; canlı sistemde ayrıca doğrulanır.

## Sonuç kayıtları

[İlk gerçek deney: 25.12.2026](results/baseline_2026-12-25/README.md) — ölçümler, eğitim geçmişi, sınıflandırma raporu, sözlük ve model yapılandırması, grafikler ve etiket kaynakları. Sonuç dosyaları kullanıcının Colab'dan indirdiği gerçek ZIP'ten alınmıştır; sonradan uydurulmuş sonuç yoktur.

[İyileştirilmiş modelin gerçek deneyi: 25.12.2026](results/improved_2026-12-25/README.md) — ikinci modelin Colab ZIP paketinden alınan sonuçlar, grafikler ve deney yapılandırması. Fazlar 2–3 tamamlanmıştır. Faz 4 gerçek model yükleme başarılı olarak bildirildi; tam canlı kabul beklemektedir.


## Faz 4 — Yerel model çalıştırma

İyileştirilmiş v2 ZIP paketini özel yerel klasörde saklayarak [kamera kılavuzundaki](docs/phase4_live_recognition.md) adımları izleyin. [Ortak çıkarım motoru](scripts/live_inference.py), [canlı kamera uygulaması](scripts/live_recognition.py) ve [otomatik testler](scripts/test_live_inference.py).

## V3 — 30 sınıf deneysel genişletme (27.12.2026)

Bu deneysel dal V3/V3.1 çalışmalarını içerir; ana daldaki V2 modeli ve ekranı değiştirilmez. V3 eğitimi tamamlanmıştır (%86 doğruluk, 0,857558 Macro F1); kapsam dışı reddetme hedefi sağlanmadığı için dağıtıma hazır değildir. [Doğrulanmış gerçek V3 sonuçları](results/v3_30_2026-12-27/README.md).

- [V3 Colab eğitim defteri](notebooks/04_IsaretSes_AUTSL_V3_30.ipynb)
- [Deney protokolü ve çalıştırma kılavuzu](docs/v3_30_experiment.md)
- [Sentetik protokol testleri](scripts/test_autsl_v3_protocol.py)

## V3.1 — deneysel reddetme iyileştirmesi

V3 ağırlıklarını değiştirmeyen ve kapsam dışı sınıfları ayrı tutan doğrulama kontrollü ikili reddetme deneyi hazırlandı. Gerçek V3.1 offline deneyde üç hedef de sağlandı: kabul edilenlerde %97,06 doğruluk, %68 kapsama, %16,33 kapsam dışı yanlış kabul. Bu genel doğruluk değildir. Canlı testler beklemektedir.

- [V3.1 Colab defteri](notebooks/05_IsaretSes_AUTSL_V31_Rejector.ipynb)
- [Protokol ve sınırlamalar](docs/v31_rejector.md)
- [9 sentetik otomatik test](scripts/test_autsl_v31_rejector.py)


- [V3.1 gerçek sonuçları](results/v31_2026-12-27/README.md)
- [V3.1 yerel web deneyi](docs/v31_live_trial.md) (opsiyonel; ana dal V2 kalır)
