# Faz 4 → Faz 5 — Backend ve frontend entegrasyon sözleşmesi

Ana dalda bulunan Flask `backend/routes/prediction.py`, `GET /api/model/status` ve `POST /api/predict` için henüz tahmin üretmeyen güvenli bir yer tutucu içeriyor. Frontend `recognition.js` kamera ve Web Speech API bileşenlerini hazırlamış durumda. Ekip üyelerinin dosyaları bu AI dalından değiştirilmemiştir.

## Ortak çıkarım motoru

`ai.scripts.live_inference` modülü kamera veya Flask bağımlılığı olmadan içe aktarılabilir. Yetkili yerel paket uygulamanın özel yapılandırmasından okunur ve model işlem başına bir kez yüklenir:

```python
from ai.scripts.live_inference import read_package, load_engine

package = read_package(private_model_bundle_path)
engine = load_engine(package)  # Başlangıçta bir kez; gerçek warm-up dahildir.
prediction = engine.predict_payload(payload)
```

Model hazır değilse durum API'si `ready: false` döndürmeye devam eder; model yüklenmedikçe tahmin üretilmez. Uygulama hata ayrıntılarını istemciye sızdırmamalıdır. Model ağırlığı, arşiv ve sunucu özel yolu herkese açık GitHub'a eklenmez.

## API talebi (planlanan)

`POST /api/predict` JSON gövdesi sadece iki alan içerir:

| Alan | Biçim |
|---|---|
| keypoints | (N,75,2 veya 3), N=10–180, sonlu sayılar; vücut, sol el, sağ el |
| confidences | (N,75), 0..1; vücut visibility, el varsa 1 yoksa 0 |

Ham görüntü, video, ses, yüz koordinatı, kişisel kimlik ve ek alanlar kabul edilmez. Tarayıcı MediaPipe iki omuz ve el noktalarını orijinal (aynalama öncesi) koordinat düzleminde çıkarır. Eksik el gruplarının koordinatı/güveni sıfırdır. Her istek yalnız tek izole işaret aralığının noktalarını taşır; sunucu bu noktaları kalıcı olarak saklamaz. Bu koordinatlar da kişisel veri niteliği taşıyabilir; web aşamasında kurum koşulları, HTTPS, bilgilendirme ve veri saklamama denetimi gereklidir.

## API yanıtı (örnek sözleşme, ölçülmüş tahmin değildir)

Başarılı tanıma için mevcut `success_response` sarmalayıcısı altında `data` alanında:

- `status`: accepted veya uncertain
- `word`: gerçek Türkçe sınıf etiketi, belirsizde null
- `confidence`: en yüksek model skoru, kalite reddinde null
- `reason`: null veya insufficient_frames / insufficient_tracking / invalid_landmarks / low_confidence
- `threshold`: 0,65
- `frame_count`, `tracked_ratio`, `processing_ms`, `inference_ms`

Belirsiz girdi geçerli bir işlevsel yanıttır (HTTP 200); sınıf etiketi gösterilmez, seslendirme kapatılır. Şema hatası HTTP 400, model yok/yüklenemedi HTTP 503. Sunucu istisnası kullanıcıya özel hata metni göstermeden uygun 5xx döner. Başarılı ve belirsiz durumlarda sunucu raw koordinatları loglamaz. CSRF, oturum güvenliği, istek boyutu sınırı ve hız sınırlaması önceki backend güvenlik düzenine uygun tutulur.

Frontend, accepted durumda Türkçe kelimeyi erişilebilir çıktı alanına yerleştirip mevcut `SpeechService.speak` işleviyle sadece seçilmiş/isteğe bağlı sesi sağlar. Uncertain durumda mevcut uyarı alanını açıp kelimeyi ve ses düğmesini temizler. Kamera durdurulunca tampon temizlenir. Ağ hatası eski tahmini yeni sonuç gibi göstermemelidir.

## İş paylaşımı

- AI (Ceyda): model paketi, çıkarım motoru, canlı kamera testi ve model/etiket şeması.
- Backend (Ali Sadi Akkuş): mevcut Flask tahmin rotalarını bu ortak motorla birleştir, yetki/güvenlik/hata testleri.
- Frontend (Sefa İçbudak): tarayıcı landmark yakalama, API bağlantısı, Türkçe ses ve erişilebilir durumlar.

Bu sözleşme ve çalışan çıkarım kodu hazırdır. Ana dalda web uçlarının gerçekten bağlandığı ve tarayıcıdan uçtan uca çalıştığı henüz doğrulanmamıştır; Faz 5'e ait entegrasyon kabulü gerekir.

## Faz 5 entegrasyon notu

Bu sözleşmenin Flask ve tarayıcı uygulaması ayrı entegrasyon dalında hazırlanmıştır. [Faz 5 kılavuzu ve kabul listesi](phase5_web_integration.md). Gerçek web kamera testi henüz tamamlanmamıştır.
