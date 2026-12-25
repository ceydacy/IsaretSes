# Faz 6 — Otomatik gerçek model performans testi

**İşaretSes | Bartın Üniversitesi | 25.12.2026**

## Amaç

İlk yerel web gözleminde istek-sonuç süresi 684 ms idi. Bu tek gözlemden modelin yavaş olduğu veya 500 ms hedefinin karşılanamadığı yönünde genel sonuç çıkarılmaz. Önce gerçek v2 modeli ile yerel işlem maliyetlerini ayrı ayrı ölçmek gerekir.

`benchmark_performance.py` mevcut doğrulanmış CNN+BiLSTM paketini güvenli yükleme ve ısınma ile açar, deterministik sentetik 75-nokta landmark dizileri oluşturur. Gerçek Flask `/api/predict` rotasını CSRF koruması açıkken test istemcisinden çağırır; başka sunucu/port veya MySQL kurulumu gerekmez. Yetersiz kare/kalite nedeniyle model çağrısı yapılmazsa ölçüm başarısız sayılır, sahte hız sonucu üretilmez. Her grup için ölçüm dışında ısınma yapılır. Bir işlemden sonraki işlem sıralıdır, yük/stres testi değildir.

## Windows CMD

Kamera/web sunucusu açıksa durdurup CPU yükünü azaltın. Çalışan venv ve model paketini koruyun. Proje kökünde:

```cmd
git status --short
git pull --ff-only origin feature/ai-phase5
.venv\Scripts\activate
python -m unittest ai.scripts.test_benchmark_performance -v
python -m ai.scripts.benchmark_performance --bundle "%USERPROFILE%\Downloads\results_v2_20261225_161807_paket.zip"
```

Varsayılan: 30, 85, 150 kare; her grupta 3 ısınma ve 20 ölçüm (toplam 60 ölçüm). Hızlı deneme için `--frames 85 --runs 10 --warmup 3` ekleyin. Bu protokolü değiştirdiğinizde gerçek rapor metadatasında kullanılan değerler yer alır. Gerçek model yüklendiğinde doğru kaydedilmiş model özeti terminalde görünür. Beklenen paket SHA-256 (model dosyası): ecfe7192f9f2a6b1c50e05704a0bc6ea5e58b7ee725e4377bee12fd1b1313733.

## Metrikler

| Alan | Anlamı |
|---|---|
| preprocess_only_ms | Eğitimle aynı ön işleme, API çağrısından ayrı mikro ölçüm |
| model_inference_ms | Gerçek Keras model çağrısı ve olasılık çıktı denetimi |
| engine_total_ms | Motor giriş doğrulama, görünürlük, ön işleme, model ve sonuç |
| engine_non_model_ms | Motor toplamı eksi model çıkarımı; yalnız ön işleme değil |
| api_test_client_ms | Yerel Flask test istemcisi; JSON kodlama/çözme, CSRF, route, çıkarım |
| api_overhead_ms | Yerel API toplamı eksi motor toplamı (yaklaşık ek maliyet) |

Her grupta min, aritmetik ortalama, medyan, p95 (NumPy yüzdelik; doğrusal ara değer), max ve gerçek deneme sayısı verilir. Paket okuma/model yükleme/ilk ısınma ayrıca kaydedilir. Grafik üç medyanı karşılaştırır; ön işleme ayrı ölçüldüğü için kalemler yığılmış toplama değildir.

Kamera/MediaPipe, tarayıcı JavaScript, gerçek HTTP ağı, fiziksel işaret sonu, ekran ve ses çıkışı ölçülmez. Sentetik geometrilerin doğru TİD etiketi yoktur; doğruluk veya canlı kabul oranı hesaplanmaz. Yerel API sonucu 500 ms altında dahi olsa proje hedefi tek başına doğrulanmaz. Model hızını değerlendirmek için cihaz CPU/GPU ve TensorFlow sürümü kaydedilir.

## Çıktılar ve paylaşım

Varsayılan benzersiz klasör `ai/models/local/benchmark_...` (gitignore ile yerel). `--out` farklı, mevcut olmayan bir klasörü seçebilir.

- `latency_trials.csv`: ölçülen deneme süreleri; ham landmark, resim veya tahmin kelimesi yok.
- `latency_summary.json`: metrik özetleri ve model özet değeri; kullanıcı adı, dosya yolu, model ağırlığı yok.
- `latency_medians.png`: Matplotlib bulunursa karşılaştırmalı grafik.

Ölçüm bittikten sonra terminal çıktısı ve bu kişisel veri içermeyen raporları inceleyerek GitHub'a yalnız gerçek sonuçlar eklenir. Model ZIP ve veri seti yine yerel kalır. Optimizasyondan önce temel rapor korunmalıdır.

## Geliştirme testleri (25.12.2026)

`python -m unittest ai.scripts.test_benchmark_performance -v`: 5/5 başarılı (sentetik/fake istemci ile şema, istatistik, ısınma, hata ve rapor güvenliği).
Birleşik Python koşusunda 33 testten 29 başarılı, 4 Flask bağımlılığı eksikliği nedeniyle atlandı. Aynı dört Flask testi Ceyda'nın Windows ortamında önceden başarılı olarak raporlanmıştır. Gerçek model paketinin arşiv ve SHA-256 doğrulaması bu ortamda başarılı oldu; TensorFlow/Flask kurulmadığı için gerçek süre ölçümü yapılmadı. İlk gerçek benchmark için ekip bilgisayarındaki çalıştırma bekleniyor.

## 25.12.2026 — Gerçek ilk ölçüm ve deneysel optimizasyon

Ceyda'nın gerçek terminal çıktısında 60 deneme tamamlandı. [Sonuç özeti ve CSV](../results/performance_2026-12-25/README.md). 85 kare grubunda API ortalama 252,54 ms, model 237,67 ms; tüm grupların API maksimumu 405,71 ms. Bunlar fiziksel işaret-sonuç gecikmesi değildir.

İkinci deney (mevcut model ağırlıkları korunur):

```cmd
python -m ai.scripts.benchmark_performance --bundle "%USERPROFILE%\Downloads\results_v2_20261225_161807_paket.zip" --execution-mode graph
```

Grafik modu TensorFlow sabit giriş imzası ile çalışır. Keras öğrenme/eğitim modu kullanılmaz, model ağırlığı yeniden eğitilmez. Eager ile 11 farklı sentetik kare grubunda (varsayılan kare grupları dahil) tüm olasılık değerleri belirtilen toleransla, sınıf indeksi ve güven eşiği kararı eşleşmezse deney durur. Bu kontrol gerçek TİD doğruluk eşdeğerliği değildir; grafik modunda saha testi gereklidir. Model yükleme/ilk izleme maliyeti ana ölçüm dışında ayrı kayıt edilir. Varsayılan canlı uygulama halen eager; başarılı gerçek karşılaştırma ve saha kontrolünden sonra değişiklik değerlendirilir.

İki yeni sentetik eşdeğerlik testinin eklenmesiyle benchmark araç testleri 7/7 başarılı; geliştirme ortamındaki birleşik Python koşusunda 35 test, 31 başarılı ve 4 Flask bağımlılığı nedeniyle atlandı. Gerçek graph çalışma süresi bu ortamda TensorFlow olmadığı için ölçülmedi.
