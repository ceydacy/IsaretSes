# Faz 4 → Faz 5 — Backend ve frontend entegrasyon sözleşmesi

Ana dalda bulunan Flask `backend/routes/prediction.py`, `GET /api/model/status` ve `POST /api/predict` için henüz tahmin üretmeyen güvenli bir yer tutucu içeriyor. Bu, ana dalın ilgili rotasının durumudur. `feature/ai-phase5` entegrasyon dalında ise gerçek model servisi ve tarayıcı istemcisi tamamlanmış, yerel web tahmini ve manuel Türkçe seslendirme 25.12.2026 tarihinde çalışır olarak doğrulanmıştır. Ana dalın ve entegrasyon dalının birleştirilmesi ekip kabulünden sonra yapılmalıdır.

## Ortak çıkarım motoru

`ai.scripts.live_inference` modülü kamera veya Flask bağımlılığı olmadan içe aktarılabilir. Yetkili yerel paket uygulamanın özel yapılandırmasından okunur ve model işlem başına bir kez yüklenir:

```python
from ai.scripts.live_inference import read_package, load_preferred_engine

package = read_package(private_model_bundle_path)
engine = load_preferred_engine(package)  # Graph tercihli, başlangıçta eager geri dönüşü.
prediction = engine.predict_payload(payload)
```

Gerçek model hazır olduğunda durum API'si `execution_mode` (graph/eager) ve `fallback_from` (null veya graph) alanlarını da döndürür. Model hazır değilse durum API'si `ready: false` döndürmeye devam eder; model yüklenmedikçe tahmin üretilmez. Uygulama hata ayrıntılarını istemciye sızdırmamalıdır. Model ağırlığı, arşiv ve sunucu özel yolu herkese açık GitHub'a eklenmez.

## API talebi (entegrasyon dalında uygulanmış)

`POST /api/predict` JSON gövdesi sadece iki alan içerir:

| Alan | Biçim |
|---|---|
| keypoints | (N,75,2 veya 3), N=10–180, sonlu sayılar; vücut, sol el, sağ el |
| confidences | (N,75), 0..1; vücut visibility, el varsa 1 yoksa 0 |

Ham görüntü, video, ses, yüz koordinatı, kişisel kimlik ve ek alanlar kabul edilmez. Tarayıcı MediaPipe iki omuz ve el noktalarını orijinal (aynalama öncesi) koordinat düzleminde çıkarır. Eksik el gruplarının koordinatı/güveni sıfırdır. Her istek yalnız tek izole işaret aralığının noktalarını taşır; sunucu bu noktaları kalıcı olarak saklamaz. Bu koordinatlar da kişisel veri niteliği taşıyabilir; web aşamasında kurum koşulları, HTTPS, bilgilendirme ve veri saklamama denetimi gereklidir.

## API yanıtı (örnek sözleşme, ölçülmüş tahmin değildir)

Başarılı işlevsel yanıt `success: true`, `message` ve `data` alanlarını içerir. `data` altında:

- `status`: accepted veya uncertain
- `word`: gerçek Türkçe sınıf etiketi, belirsizde null
- `confidence`: en yüksek model skoru, kalite reddinde null
- `reason`: null veya insufficient_frames / insufficient_tracking / invalid_landmarks / low_confidence
- `threshold`: 0,65
- `frame_count`, `tracked_ratio`, `processing_ms`, `inference_ms`

Belirsiz girdi geçerli bir işlevsel yanıttır (HTTP 200); sınıf etiketi gösterilmez, seslendirme kapatılır. Şema hatası HTTP 400, model yok/yüklenemedi HTTP 503. Sunucu istisnası kullanıcıya özel hata metni göstermeden uygun 5xx döner. Başarılı ve belirsiz durumlarda sunucu raw koordinatları loglamaz. Mevcut uygulama CSRF ve istek boyutu sınırını kullanır; tam ekip uygulamasındaki oturum ve diğer güvenlik kontrolleri kabul aşamasında ayrıca doğrulanmalıdır.

Frontend, accepted durumda Türkçe kelimeyi erişilebilir çıktı alanına yerleştirip mevcut `SpeechService.speak` işleviyle sadece seçilmiş/isteğe bağlı sesi sağlar. Uncertain durumda mevcut uyarı alanını açıp kelimeyi ve ses düğmesini temizler. Kamera durdurulunca tampon temizlenir. Ağ hatası eski tahmini yeni sonuç gibi göstermemelidir.

## İş paylaşımı

- AI (Ceyda): model paketi, çıkarım motoru, canlı kamera testi ve model/etiket şeması.
- Backend (Ali Sadi Akkuş): mevcut Flask tahmin rotalarını bu ortak motorla birleştir, yetki/güvenlik/hata testleri.
- Frontend (Sefa İçbudak): tarayıcı landmark yakalama, API bağlantısı, Türkçe ses ve erişilebilir durumlar.

Sözleşme `ai/scripts/web_prediction.py`, `ai/scripts/web_model_service.py` ve `frontend/static/js/recognition.js` ile entegrasyon dalında uygulanmıştır. Ana dal henüz gerçek model servisini içermediğinden tam ekip uygulaması kabulü gerekir.

## Faz 5 entegrasyon notu

Bu sözleşmenin Flask ve tarayıcı uygulaması ayrı entegrasyon dalında hazırlanmıştır. [Faz 5 kılavuzu ve kabul listesi](phase5_web_integration.md). Bir gerçek yerel web tahmini ve manuel Türkçe seslendirme başarılıdır. 15 sınıfın doğruluk, gecikme, tam MySQL ve kullanıcı testleri Faz 6'dadır.
