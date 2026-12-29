# İşaretSes — V2 teslim ve son kabul kaydı

**29.12.2026 | Bartın Üniversitesi — Gönüllülük Çalışmaları | Öğretim elemanı: Esin Oruç**

## 1. Teslim kapsamı

Teslim için seçilen sürüm, mevcut ana daldaki 15 izole Türk İşaret Dili (TİD) sınıfını destekleyen AUTSL V2 CNN+BiLSTM modelidir. 30 sınıflı V3/V3.1 deneysel çalışmaları kapsam dışındadır ve ana uygulamayla birleştirilmeyecektir. 15 sınıf asgari model hedefidir; 30 sınıf ilerideki genişletme olarak değerlendirilir.

Desteklenen işaretler: Selam, Hoşça kal, Teşekkür, Özür dilemek, Evet, Hayır, Tamam, Yardım, Nasıl, Nerede, Ben, Sen, Yemek, İçmek, Tuvalet.

| Modül | Sorumlu | Teslim durumu |
|---|---|---|
| Eğitim, ön işleme, model, Web AI entegrasyonu | Ceyda Çay | V2 kodu, model paketi ve ölçümler hazır; teknik kabul ekipçe tamamlandığı bildirildi |
| Flask/MySQL, REST API, yetkiler, güvenlik, yedekleme | Ali Sadi Akkuş | Geliştirme tamamlandı; tam uygulama teknik kabulü ekipçe tamamlandığı bildirildi |
| Arayüz, kamera, seslendirme, mobil ve erişilebilirlik | Sefa İçbudak | Geliştirme ve modül README tamamlandı; teknik kabul ekipçe tamamlandığı bildirildi |
| Teslim raporu ve ders sunumu | Tüm ekip | Rapor ve sunum hazır; ders gösterimi |

Uygulama tek tek işaretleri sınıflandırır; sürekli cümle çevirisi, tüm TİD söz varlığı ve yüz ifadesi tanıma yoktur. Profesyonel tercüman, tıbbi veya acil iletişim aracı değildir.

## 2. Ölçülen yapay zekâ sonuçları

Kaynak: [ölçüm kayıtları](../ai/results/improved_2026-12-25/metrics.json) ve [model eğitim raporu](../ai/docs/phase3_training.md).

| Ölçüt | İlk gerçek LSTM | Teslim V2 |
|---|---:|---:|
| Genel çevrimdışı test doğruluğu | %66,53 | **%88,71** |
| Macro F1 | 0,6463 | **0,8896** |
| Bilinen işaretlerde kapsama (eşik 0,65) | %61,29 | %91,13 |
| Kabul edilen tahminlerde doğruluk | %80,92 | %92,92 |

AUTSL, 15 sınıfın 2.401 örneği: 1.857 eğitim, 296 doğrulama, 248 test; kişi ayrımı 31/6/6. İlk ve V2 deneyleri aynı test bölümüyle karşılaştırılmıştır; bu yüzden sonuç keşifseldir. %85 doğruluk ve 0,80 Macro F1 hedefleri çevrimdışı deneyde karşılandı. %92,92 genel doğruluk değildir.

[Performans kayıtları](../ai/results/performance_2026-12-25/README.md): gerçek model ve sentetik girdilerle 60 eager + 60 graph ölçümünde ortalama model çıkarımı 235,18 → 3,63 ms, yerel test API'si 253,41 → 20,58 ms. Bu değerler fiziksel işaret bitiminden ekran/ses çıkışına toplam gecikme değildir. 50 ms tek gerçek tarayıcı istek-sonuç gözlemidir; uçtan uca 500 ms hedefi sistematik olarak ölçülmedi.

## 3. 29 Aralık güncel kaynak denetimi

Denetlenen ana dal commit'i: `f7099b99fde9a1ae176e5fc3044c68d3a35ca260`. Bu commit Sefa'nın PR #12 ve #13 değişikliklerini içerir. Model, uygulama, veritabanı ve arayüz kaynak kodları bu teslim dokümantasyonu çalışmasında değiştirilmedi.

| Kontrol | Gerçek sonuç |
|---|---|
| AI Python test modülleri, Python 3.12 / NumPy; 65 test | 61 geçti; 4 Flask/Flask-WTF eksikliği nedeniyle atlandı; başarısız yok |
| JavaScript landmark ve kamera yaşam döngüsü, Node 24 | 14/14 geçti |
| Orijinal V2 ZIP CRC, paket şeması ve 15 sınıf | Geçti (TensorFlow çalıştırılmadı) |
| Sözlük seed etiketleri | 23 sözlük kaydının 15 tanınabilir etiketi, V2 sınıflarıyla tam eşleşiyor |
| Tam Flask/MySQL ve gerçek kamera | Bu denetim ortamında çalıştırılmadı; daha sonra ekip yerel teknik kabulü tamamladığını bildirdi |

Bu testler canlı doğruluğu ölçmez. 25 Aralık'ta Ceyda'nın Windows bilgisayarında [42 AI/Flask/benchmark testi](../ai/docs/phase6_system_testing.md) geçmişti. 27 Aralık'ta Ali Sadi'nin MySQL'li tam sitede gerçek kamerayla başarılı bir işaret denemesi [backend raporunda](phase6_backend.md) kayıtlıdır. Bunlar tüm cihaz ve işaretler için kabul belgesi değildir.

**İçerik sınırı:** Seed içindeki sözlük açıklamaları doğrulanmamış DEMO kayıtlarıdır; eğitim dersi taslak (yayınlanmamış) ve etkinlik örnek kayıttır. Bunlar gerçek eğitim materyali veya gerçekleşmiş gönüllülük etkinliği olarak anlatılmaz. Eğitim ve etkinlik modüllerinin teknik işleyişi ayrıca gösterilebilir. Kullanıcı, şu an ek etkinlik/uzman görüşmesi yerine ders sunumuna odaklanmayı seçmiştir; 10 gönüllü ve %80 memnuniyet hedefi ölçülmüş sonuç değildir.

## 4. Kurulum ve demo — yalnız V2

Windows CMD, önceden çalışan Python ortamını ve model paketini koruyun. Başka dalda kaydedilmemiş dosya varsa silmeden önce `git status --short` ile kontrol edin.

```cmd
cd /d "%USERPROFILE%\Desktop\ISARETSES\isaretses"
git status --short
git fetch origin
git switch main
git pull --ff-only origin main
.venv\Scripts\activate
python -m ai.scripts.live_recognition --bundle "%USERPROFILE%\Downloads\results_v2_20261225_161807_paket.zip" --check
```

Paketin adı değiştirilmişse doğru yerel yolu kullanın. Onaylanan V2 model ağırlığı SHA-256: `ecfe7192f9f2a6b1c50e05704a0bc6ea5e58b7ee725e4377bee12fd1b1313733`. Paketi, veriyi ve gizli .env dosyalarını GitHub'a eklemeyin.

MySQL'siz kamera modeli demo (yerel test ekranı):
```cmd
python -m ai.scripts.web_demo --bundle "%USERPROFILE%\Downloads\results_v2_20261225_161807_paket.zip"
```
http://127.0.0.1:5001/ — kamera ve seslendirme. Sunucudan çıkış Ctrl+C.

Tam siteyi göstermek için [backend](../backend/README.md) ve [veritabanı](../database/README.md) kılavuzlarındaki önceden yapılandırılmış MySQL/.env/şema ayarlarını kullanın. İlk defa kuruluyorsa önce bu kılavuzları uygulayın; var olan veritabanını silmeyin. CMD:

```cmd
set "MODEL_BUNDLE=%USERPROFILE%\Downloads\results_v2_20261225_161807_paket.zip"
python run.py
```

http://127.0.0.1:5000/ — tam uygulama. Canlı Tanıma ekranında modelin hazır olduğu görülmeli. İlk MediaPipe indirmesi için internet ve kamera izni gerekir. Daha önce çalışan paket sürümlerini sebepsiz değiştirmeyin.

## 5. Kapanış testleri

AI temel otomatik kontrolü (kök dizinde, etkin sanal ortam):
```cmd
python -m unittest ai.scripts.test_live_inference ai.scripts.test_web_model_service ai.scripts.test_benchmark_performance -v
node --test tests/test_landmarks.cjs tests/test_recognition_lifecycle.cjs
```

### Windows kapanış kaydı — 29.12.2026

Ceyda Çay, V2 yerel web ekranının çalıştığını bildirdi ve ardından yukarıdaki iki otomatik test komutunun gerçek CMD çıktısını paylaştı:

| Test grubu | Geçen / toplam | Başarısız | Atlanan | Test paketinin çalışma süresi |
|---|---:|---:|---:|---:|
| Python: canlı çıkarım, Flask web servisi, benchmark | 42/42 | 0 | 0 | 0,284 sn |
| JavaScript: landmark ve kamera yaşam döngüsü | 14/14 | 0 | 0 | 229,0933 ms |

Toplam 56/56 başarılıdır. Özellikle denetim ortamında eksik Flask/Flask-WTF nedeniyle atlanan dört ilgili test, Windows çıktısında başarıyla çalışmıştır. Kaynak kullanıcı tarafından bildirilen güncel ana dal denemesidir; terminal çıktısında commit SHA yer almadığından ayrıca sürüm kimliği teyit edilmemiştir. Bu süreler test paketinin çalışma süresidir, model tahmin gecikmesi değildir. Sentetik testler gerçek tüm işaretlerin doğruluğunu ölçmez. Yerel web demo çalışması bildirildi. Daha sonraki Windows kurulumunda tam Flask/MySQL uygulaması açıldı ve 29 Aralık'ta ekip Faz 6 teknik testlerinin tamamlandığını bildirdi. Bu bildirim sayısal saha doğruluğu veya uçtan uca gecikme ölçümü yerine geçmez.

Tüm backend testleri yalnızca **ayrı, adı _test ile biten** veritabanında, mevcut test kayıtlarını silme etkisi bilerek:
```cmd
python -m pytest tests -v
```

| Son kabul | Sorumlu | Durum |
|---|---|---|
| Güncel V2 yerel web demo ve iki otomatik test grubu | Ceyda | Çalıştığı bildirildi; 42/42 + 14/14 test başarılı |
| Canlı tanıma ve belirsizlik işlevsel kabulü | Ceyda | Ekipçe tamamlandığı bildirildi; sınıf başına doğrulanmış saha ölçümleri paylaşılmadı |
| Kamera başlat/durdur/yeniden başlat, metin ve ses, mobil/klavye | Sefa | Faz 6 teknik kabulü ekipçe tamamlandığı bildirildi; ayrı cihaz ölçüm tablosu paylaşılmadı |
| Tam Flask/MySQL; kayıt/giriş, yetki, sözlük, eğitim/test, geri bildirim, admin | Ali Sadi | Faz 6 teknik kabulü ekipçe tamamlandığı bildirildi; ayrıntılı son test dökümü paylaşılmadı |
| Veri kalıcılığı/kişisel bilgi kontrolü ve bağımlılık sınırları | Ekip | Teknik kabul tamamlandığı bildirildi; bağımsız güvenlik/erişilebilirlik denetimi iddia edilmez |
| Sunum ve başarı değerlerinin doğru aktarımı | Ekip | Rapor ve sunum hazır; ders sunumu yapılacak |

[Canlı deneme ve kullanılabilirlik planı](../ai/docs/phase6_system_testing.md) — anonim şablonlar; gerçek olmayan sonuçlar doldurulmaz. Derste gösterim, sistematik doğruluk testi veya gönüllü etkinliği ile aynı şey değildir.

## 6. Son karar

Teslim sürümü V2; yeni model eğitimi veya V3.1 merge yok. 29.12.2026 tarihinde Ceyda Çay ekip olarak Faz 6 teknik sistem testlerini tamamladıklarını bildirdi. Önceden paylaşılan 42/42 Python ve 14/14 JavaScript test kanıtı korunur. Sonraki LiteRT ve kalıcı hosting deneyleri teslim kapsamı dışında tutulur. Rapor ve sunum hazırdır; ders gösterimi kalmıştır. Sistematik saha doğruluğu, gerçek uçtan uca gecikme, gönüllü katılımı ve memnuniyet için yeni sayısal sonuç bildirilmemiştir. Uygulama yerel ders prototipi olarak sunulacak; üretim ortamı, yaygın erişilebilirlik uyumu ve güvenlik garantisi iddia edilmeyecektir.
