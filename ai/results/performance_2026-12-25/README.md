# Faz 6 — İlk gerçek model performans ölçümleri (25.12.2026)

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

TensorFlow `tf.function` ile sabit 1×30×225 grafik modu deneysel olarak hazırlanmıştır. Ağırlıklar, model mimarisi, ön işleme ve eşik değişmez. Önce sentetik olasılık çıktısı, sınıf indeksi ve eşik kararlarında eager/graph eşdeğerlik denetimi, ardından aynı ölçüm protokolü. Gerçek grafik modu ölçümleri henüz yok; web ve masaüstü canlı uygulaması eager modunda kalır.
