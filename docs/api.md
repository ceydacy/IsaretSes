# API Dokümantasyonu

Yerel adres: `http://127.0.0.1:5000`. Bu belge çalışan bütün endpoint'leri içerir.

## Yanıt biçimi

```json
{ "success": true, "message": "İşlem başarılı.", "data": {} }
```

```json
{ "success": false, "message": "Kayıt bulunamadı.", "error_code": "NOT_FOUND" }
```

## GET /api/health

Uygulamanın ve veritabanının durumunu döndürür. Giriş gerektirmez.

**200**

```json
{
  "success": true,
  "message": "Sistem çalışıyor.",
  "data": { "application": "ok", "database": "ok" }
}
```

**503** (MySQL kapalı veya bağlantı bilgisi hatalı)

```json
{
  "success": false,
  "message": "Uygulama çalışıyor ancak veritabanına ulaşılamıyor.",
  "error_code": "DATABASE_UNAVAILABLE",
  "data": { "application": "ok", "database": "unavailable" }
}
```

## Oturum ve CSRF

Oturum çerezle tutulur; frontend parola veya oturum bilgisi saklamaz. İstek gövdesi
JSON olmalıdır. `POST`, `PUT`, `PATCH` ve `DELETE` isteklerinde CSRF token gerekir:

```js
const csrf = await fetch("/api/auth/csrf-token").then((r) => r.json());
let token = csrf.data.csrf_token;

const response = await fetch("/api/auth/login", {
  method: "POST",
  headers: { "Content-Type": "application/json", "X-CSRFToken": token },
  body: JSON.stringify({ email, password }),
});
const result = await response.json();
if (result.success) token = result.data.csrf_token; // girişte token yenilenir
```

Çıkıştan sonra token yeniden alınmalıdır. Sitenin kendi sayfalarında token,
`base.html` içindeki `<meta name="csrf-token">` etiketinden okunur ve `js/api.js`
tarafından isteklere otomatik eklenir.

## GET /api/auth/csrf-token

**200** `data`: `{ "csrf_token": "..." }`

## POST /api/auth/register

| Alan | Kural |
|---|---|
| `full_name` | Zorunlu, 2-100 karakter, `<` ve `>` içeremez |
| `email` | Zorunlu, geçerli e-posta; küçük harfe çevrilir |
| `password` | Zorunlu, 8-128 karakter |
| `password_confirm` | Gönderilirse `password` ile aynı olmalı |

Diğer alanlar (ör. `role`) yok sayılır. Kayıt, kullanıcının girişini yapmaz.

**201** `data`: `{ "user": { "id": 1, "full_name": "...", "email": "...", "role": "user" } }`

**400** Mesajlar ilgili form alanının altında gösterilebilir:

```json
{
  "success": false,
  "message": "Lütfen formdaki hataları düzeltin.",
  "error_code": "VALIDATION_ERROR",
  "data": { "fields": { "email": "Geçerli bir e-posta adresi girin." } }
}
```

**409** `EMAIL_ALREADY_EXISTS` · **429** aynı IP'den saatte 30'dan fazla istek

## POST /api/auth/login

Alanlar: `email`, `password`

**200** `data`: `{ "user": { ... }, "csrf_token": "..." }`

| HTTP | error_code | Anlamı |
|---|---|---|
| 400 | `VALIDATION_ERROR`, `INVALID_LANDMARKS` | Eksik alan |
| 401 | `INVALID_CREDENTIALS` | E-posta veya parola hatalı |
| 403 | `ACCOUNT_DISABLED` | Hesap pasif |
| 429 | `TOO_MANY_REQUESTS` | 15 dakikada 5 hatalı deneme; bekleme süresi (sn) `Retry-After` başlığında |

## POST /api/auth/logout

Giriş gerektirir. **200** başarılı · **401** `UNAUTHORIZED`

Yönlendirmeyi frontend yapar.

## GET /api/auth/me

**200** `data`: `{ "user": { ... } }` · **401** giriş yapılmamış

## PATCH /api/auth/me

Giriş gerektirir. Gövde: `{ "full_name": "Yeni Ad" }`. Diğer alanlar yok sayılır.

## POST /api/auth/change-password

Giriş gerektirir. Gövde: `{ "current_password": "...", "new_password": "..." }`

**200** `data`: `{ "csrf_token": "..." }`. Diğer cihazlardaki oturumlar kapanır.

## POST /api/auth/forgot-password

Gövde: `{ "email": "..." }`. Hesap varsa 30 dakika geçerli, tek kullanımlık bağlantı gönderir.

**200** Hesap olmasa veya pasif olsa da aynı yanıt verilir · **400** geçersiz e-posta ·
**429** aynı adres için 15 dakikada 3'ten fazla istek · **503** `MAIL_UNAVAILABLE` (yalnızca yayında, e-posta ayarlı değilse)

## POST /api/auth/reset-password

Gövde: `{ "token": "...", "password": "...", "password_confirm": "..." }`. `token`, e-postadaki
`/reset-password#token=...` bağlantısından gelir.

**200** `data`: `{ "user": { ... }, "csrf_token": "..." }`. Kullanıcının oturumu açılır, diğer
cihazlardaki oturumlar kapanır · **400** `INVALID_RESET_TOKEN` veya `VALIDATION_ERROR`

E-posta ayarları `.env.example` içindeki `MAIL_*` ve `PUBLIC_URL` değişkenleridir. Geliştirme
ortamında `MAIL_HOST` boşsa bağlantı terminale yazılır.

## Sözlük

`/api/dictionary` adresi `/api/signs` ile aynı yanıtı verir.

| Metot | Adres | Açıklama |
|---|---|---|
| GET | `/api/signs` | Yayındaki kelimeler |
| GET | `/api/signs/{id}` | Kelime ayrıntısı: `data.sign` |

Filtreler: `search` (veya `q`), `category`, `recognizable=1`, `page`, `per_page` (en fazla 100)

```json
{
  "items": [{
    "id": 1, "word": "Merhaba", "category": "selamlasma", "description": "",
    "media_url": null, "is_recognizable": false, "source_url": null, "license_info": null
  }],
  "count": 1, "total": 1, "page": 1, "pages": 1,
  "categories": ["selamlasma"]
}
```

## Eğitim ve mini test

| Metot | Adres | Giriş | `data` |
|---|---|---|---|
| GET | `/api/lessons` | Hayır | `{ "lessons": [...] }` |
| GET | `/api/lessons/{id}` | Hayır | `{ "lesson": { ..., "content": "..." } }` |
| GET | `/api/lessons/{id}/questions` | Evet | `{ "lesson_id", "lesson_title", "questions": [...] }` |
| POST | `/api/lessons/{id}/submit` | Evet | Aşağıda |
| GET | `/api/attempts/me` | Evet | Sayfalı test geçmişi |

`/api/quiz/{id}` ve `/api/quiz/{id}/submit` adresleri de soru alma ve gönderme için
kullanılabilir. Yayınlanmamış dersler 404 döner. Sorularla birlikte doğru cevap
gönderilmez.

Test gönderme gövdesi soru numarası → seçenek biçimindedir. Boş bırakılan soru yanlış
sayılır; puanı sunucu hesaplar. Dakikada en çok 30 test gönderilebilir.

```json
{ "answers": { "12": "A", "13": "C" } }
```

**201** `data`:

```json
{
  "id": 5, "lesson_id": 1, "lesson_title": "...",
  "total_questions": 2, "correct_answers": 1, "score": 50.0,
  "completed_at": "2027-01-15T11:00:00Z",
  "results": [{
    "question_id": 12, "selected": "A", "correct_option": "A",
    "is_correct": true, "explanation": "..."
  }]
}
```

## Etkinlikler ve geri bildirim

| Metot | Adres | Açıklama |
|---|---|---|
| GET | `/api/events` | `{ "events": [...] }`; filtre: `status=planned\|completed\|cancelled` |
| GET | `/api/events/{id}` | `{ "event": {...} }` |
| POST | `/api/feedback` | `{ "rating": 1-5, "comment": "isteğe bağlı" }` |

Bütün tarihler UTC olarak döner (`Z` ile biter); tarayıcı yerel saate çevirir. Giriş
yapılmadan gönderilen geri bildirim anonimdir. Aynı IP saatte 20 geri bildirim gönderebilir.

## Yapay zekâ

Faz 5 entegrasyon dalı, yerel v2 model paketiyle gerçek tahmin yapar. Model tanımlı veya yüklenebilir değilse önceki güvenli davranış korunur; uydurma tahmin yoktur.

| Metot | Adres | Yanıt |
|---|---|---|
| GET | `/api/model/status` | **200** `data.ready`; model hazırsa eşik, sınıf sayısı, gerçek `execution_mode` (graph/eager), `fallback_from` (null veya graph) |
| POST | `/api/predict` | **200** gerçek tahmin veya belirsizlik; **400** INVALID_LANDMARKS; **503** MODEL_NOT_READY veya MODEL_ERROR |

İstek JSON gövdesi yalnız `keypoints` (N × 75 × 2/3) ve `confidences` (N × 75) alanlarıdır. En çok 180 kare, 1 MB istek sınırı, güven 0–1. IP başına dakikada en çok 120 istek gönderilebilir (429). Kabul edilen tahminin `data.word` alanı Türkçe etikettir; belirsizde null. [Ayrıntılı sözleşme](../ai/docs/phase4_api_contract.md), [çalıştırma ve kabul](../ai/docs/phase5_web_integration.md). Postman'deki hazır-değil senaryosu model tanımsızken geçerlidir.


## Yönetici

`/api/admin` altındaki her adres giriş yapmamış kullanıcıya **401**, yönetici olmayana
**403** döner. Listeler sayfalıdır (`page`, `per_page`) ve `search` destekler.

| Kaynak | Liste | Ekle | Güncelle | Kaldır |
|---|---|---|---|---|
| `users` | GET | - | PATCH `{ "is_active": false }` | - |
| `signs` | GET | POST | PUT `/{id}` | DELETE: pasife alır |
| `lessons` | GET | POST | PUT `/{id}` | DELETE: siler; test sonucu varsa yayından kaldırır |
| `questions` | GET (`lesson_id` filtresi) | POST | PUT `/{id}` | DELETE: siler |
| `events` | GET | POST | PUT `/{id}` | DELETE: siler |
| `feedback` | GET (`status` filtresi) | - | PATCH `{ "status": "reviewed" }` | - |

PUT kaydın tamamını değiştirir: gönderilmeyen isteğe bağlı alanlar boşalır.

| Kaynak | Zorunlu alanlar | İsteğe bağlı alanlar |
|---|---|---|
| `signs` | `word`, `category` | `description`, `media_url`, `model_label`, `is_recognizable`, `source_url`, `license_info`, `is_active` |
| `lessons` | `title`, `content` | `description`, `difficulty`, `media_url`, `is_published` |
| `questions` | `lesson_id`, `question_text`, `option_a`-`option_d`, `correct_option` | `sign_id`, `explanation` |
| `events` | `title`, `event_date` | `description`, `location`, `status` |

- `is_recognizable: true` için `model_label` zorunludur.
- `event_date` ISO 8601 biçimindedir; saat dilimi yazılmazsa Türkiye saati sayılır.
- Tarihi gelmemiş etkinlik `completed` yapılamaz.
- Yönetici kendi hesabını pasife alamaz (409).

## Postman

[postman_collection.json](postman_collection.json) dosyasını Postman'de **Import** ile
açın. CSRF token her istekte otomatik alınır. Yönetici klasörü için koleksiyonun
**Variables** sekmesine kendi yönetici e-posta ve parolanızı yazın; dolu hâlini
paylaşmayın. İstekleri sırayla çalıştırın.

## Ortak hata kodları

| HTTP | error_code |
|---|---|
| 400 | `BAD_REQUEST`, `CSRF_ERROR`, `VALIDATION_ERROR` |
| 401 | `UNAUTHORIZED`, `INVALID_CREDENTIALS` |
| 403 | `FORBIDDEN`, `ACCOUNT_DISABLED` |
| 404 | `NOT_FOUND` |
| 405 | `METHOD_NOT_ALLOWED` |
| 409 | `CONFLICT`, `EMAIL_ALREADY_EXISTS` |
| 413 | `PAYLOAD_TOO_LARGE` |
| 415 | `UNSUPPORTED_MEDIA_TYPE` |
| 429 | `TOO_MANY_REQUESTS` |
| 500 | `INTERNAL_ERROR` |
| 503 | `DATABASE_UNAVAILABLE`, `MODEL_NOT_READY`, `MODEL_ERROR`, `SERVICE_UNAVAILABLE` |
