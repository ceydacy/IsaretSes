# V3.1 — yerel 30 kelime web deneyi

Ana dal ve V2 varsayılanı korunur. Bu deneysel dalda yalnız yerel `web_demo` için açık `--model-variant v31` seçimi vardır; tam Flask/MySQL uygulaması V2 varsayılanında kalır. Başka bir modele otomatik geçiş, sahte sonuç veya yeniden eğitim yoktur. Onaylanan Keras modeli ve sayısal dedektör dosyalarının SHA-256 özeti zorunludur. Sunucuda pickle/joblib çalıştırılmaz.

## Windows CMD

Önce orijinal Colab ZIP'ini ve ayrıca verilen **IsaretSes_V31_Canli_Test.zip** dosyasını özel, yerel bir konumda saklayın. ZIP'i açmayın; Git'e eklemeyin.

```cmd
cd /d "%USERPROFILE%\Desktop\ISARETSES\isaretses"
git fetch origin
git switch feature/ai-v3-30
git pull --ff-only origin feature/ai-v3-30
.venv\Scripts\activate
python -m ai.scripts.web_demo --model-variant v31 --bundle "%USERPROFILE%\Downloads\IsaretSes_V31_Canli_Test.zip" --check
python -m ai.scripts.web_demo --model-variant v31 --bundle "%USERPROFILE%\Downloads\IsaretSes_V31_Canli_Test.zip"
```

İlk geçişte dal yerelde yoksa `git switch -c feature/ai-v3-30 --track origin/feature/ai-v3-30`. Yerel değişiklik varsa silmeden önce `git status --short` ile kontrol edin. Site: http://127.0.0.1:5001. Çıkış Ctrl+C.

API giriş şeması değişmez: 75 nokta × xy(z) ve güven dizileri. Çıkarım ön işlemesi 30×225. Model 30 sınıflı softmax ve 64 boyutlu gömme üretir. İkili dedektör 100 özellikten bilinenlik skoru üretir. Dedektör <0,35 ise `unsupported_sign`, softmax <0,90 ise `low_confidence`; iki durumda da kelime null ve seslendirme kapalı. Güven skoru en yüksek softmax olup gerçek doğruluk veya kalibre edilmiş olasılık değildir. `/api/model/status` aktif sözlüğü ve deneysel model kimliğini bildirir. Hatalarda kelime üretilmez. Webcam ve ham görüntü aktarımı değişmez.

## Birleştirme öncesi kontrol

- [ ] Orijinal sklearn 1.6.1 sürümünde sayısal reddedici karşılaştırması: orijinal Colab paketine ve taşınabilir pakete erişilen bu sürümde `python -m ai.scripts.export_v31_portable --source results_v31_20261227_190536_2289ab_paket.zip --verify IsaretSes_V31_Canli_Test.zip`. Yalnız kaynak projenin SHA ile sabitlenmiş güvenilir joblib'i açılır. Dönüşüm ortamı 1.8.0 ile sınırlı karşılaştırma verdi; orijinal sürüm kontrolü zorunludur.
- [ ] Gerçek Keras yükleme ve sentetik giriş için Windows `--check`.
- [ ] `python -m unittest ai.scripts.test_live_inference ai.scripts.test_web_model_service ai.scripts.test_v31_live -v`.
- [ ] `node --test tests/test_recognition_lifecycle.cjs`.
- [ ] 30 kelimenin doğru teknik sözlüğü, kamera başlangıç/durdurma ve metin/seslendirme.
- [ ] Aydınlık ortamda bilinen ve kapsam dışı TİD işaretleri: doğru tahmin, yanlış kabul, belirsiz çıktı, gecikme ve kapsamayı kaydedin. Doğru uygulamayı bilmediğimiz işaretlerden doğruluk sonucu üretmeyin.
- [ ] Güncel main ile çakışmaları kontrol edip ekipçe değerlendirin.

Yerel sentetik testler gerçek TİD doğruluğu değildir. Backend/Flask ve Keras'ın gerçek yüklemesi bu ortamda çalıştırılmadı. Gerçek canlı kabul ve orijinal sürüm eşdeğerliği tamamlanmadan deneysel etiket kaldırılmaz.
