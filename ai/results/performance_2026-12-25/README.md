# Faz 6 — Gerçek model performans karşılaştırması (25.12.2026)

**Kaynak:** Ceyda Çay tarafından paylaşılan Windows CMD terminal çıktısı. 30/85/150 kare grubunun her biri için 3 ısınma + 20 ölçüm. Model SHA-256: `ecfe7192f9f2a6b1c50e05704a0bc6ea5e58b7ee725e4377bee12fd1b1313733`. Eager (önceki varsayılan yürütme) modu, gerçek model, sentetik landmark, yerel Flask test istemcisi.

[Özet CSV](eager_terminal_summary.csv) terminalde iki ondalık basamakta gösterilen grup istatistikleridir. Ham 60 denemenin CSV/JSON dosyaları henüz paylaşılmadı; bireysel deneme veya birleşik p95 uydurulmadı. Cihaz adı, kullanıcı yolu veya ham veri eklenmedi.

| Kare | Deneme | Ön işleme ort. (ms) | Model ort. (ms) | API ort. (ms) | API medyan (ms) | API p95 (ms) | API maks. (ms) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 20 | 0,41 | 238,56 | 244,85 | 239,90 | 275,72 | 293,36 |
| 85 | 20 | 0,60 | 237,67 | 252,54 | 250,56 | 260,50 | 269,79 |
| 150 | 20 | 0,74 | 229,32 | 262,84 | 245,89 | 315,40 | 405,71 |

Ortalama API süresi (eşit sayıda grup ölçümü, yuvarlanmış özetlerden): **253,41 ms**. 60 yerel API ölçümünün maksimumu **405,71 ms**. Ortalama model çıkarımı 235,18 ms; ön işleme tek başına 1 ms altı ortalama. Model çıkarımı motor toplamının çok büyük bölümünü oluşturur. 150 kare için JSON ve API maliyeti artmış olabilir; ayrı detaylı zaman profili olmadan kesin neden söylenemez.

## Yorum ve sonraki deney

Her yerel API denemesi 500 ms altındadır; fakat bu kamera, MediaPipe, tarayıcı ve fiziksel işaret bitimi veya ses çıkışını içermez. İlk web ekranındaki **684 ms** gözleminin nedenini bu iki farklı protokolden kesin olarak ayıramayız. Fiziksel işaret sonrası hedef henüz doğrulanmadı.

TensorFlow `tf.function` ile sabit 1×30×225 grafik modu deneysel olarak hazırlanmıştır. Ağırlıklar, model mimarisi, ön işleme ve eşik değişmez. Önce sentetik olasılık çıktısı, sınıf indeksi ve eşik kararlarında eager/graph eşdeğerlik denetimi, ardından aynı ölçüm protokolü. İkinci deney tamamlandı; ölçümler aşağıdadır.

## Grafik modu: ikinci gerçek deney (25.12.2026)

Kaynak: Ceyda Çay'ın Windows CMD çıktısı, aynı paket SHA-256, aynı 30/85/150 kare protokolü, her grupta 3 ısınma + 20 ölçüm. **11 sentetik eşdeğerlik örneği başarılı; terminalde bildirilen en büyük olasılık farkı 0.** Test, gerçek TİD doğruluk eşdeğerliği değildir. [Grafik modu terminal özeti CSV](graph_terminal_summary.csv). Ham tekil deneme kayıtları paylaşılmadığı için yalnız terminalde raporlanan istatistikler kullanılmıştır.

| Kare | Deneme | Ön işleme ort. (ms) | Model ort. (ms) | API ort. (ms) | API medyan (ms) | API p95 (ms) | API maks. (ms) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 20 | 0,39 | 3,57 | 9,47 | 9,40 | 10,50 | 10,51 |
| 85 | 20 | 0,61 | 3,80 | 19,09 | 19,05 | 22,51 | 25,66 |
| 150 | 20 | 0,64 | 3,51 | 33,19 | 26,41 | 35,51 | 158,85 |

Eşit grup büyüklükleri ve yuvarlanmış terminal ortalamaları üzerinden:

| Metrik | Eager (ms) | Graph (ms) | Hızlanma (yaklaşık) |
|---|---:|---:|---:|
| Model ortalama | 235,18 | 3,63 | 64,85× |
| Yerel API ortalama | 253,41 | 20,58 | 12,31× |
| 85 kare yerel API ortalama | 252,54 | 19,09 | 13,23× |
| 85 kare yerel API p95 | 260,50 | 22,51 | 11,57× |

Ortalama model süresi yaklaşık %98,46; yerel API süresi %91,88 azaldı. Grafik modunda 60 yerel API ölçümünün en büyük değeri 158,85 ms idi. Tüm ölçümler 500 ms altında olsa da yalnız sentetik girdinin yerel işlenmesini kapsar. Eager ve graph arasında 120 toplam ölçüm yapılmıştır; medyan ve yüzdelikler gruplara aittir, birleşik yüzdelik hesaplanmamıştır.

**Uygulama kararı:** Canlı web ve masaüstü prototipinde artık başlangıçta graph tercih edilir; ilk yükleme/ısınmada başarısız olursa eager denenir. Kullanıcı açıkça eager seçebilir. Model ağırlıkları, sınıf sırası, ön işleme ve karar eşiği değişmedi. Bu kod güncellemesinden sonra gerçek tarayıcı ve fiziksel işaret testi henüz yapılmadı; ölçüm sonrası yeniden doğrulanacaktır. İki deney de çevrimdışı TİD doğruluğu veya nihai kullanıcı gecikmesi olarak raporlanmaz.
