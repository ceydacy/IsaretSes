# API Dokümantasyonu

Yerel adres: `http://127.0.0.1:5000`. Bu belge yalnızca çalışan endpoint'leri içerir.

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

Çıkıştan sonra token yeniden alınmalıdır.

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
| 400 | `VALIDATION_ERROR` | Eksik alan |
| 401 | `INVALID_CREDENTIALS` | E-posta veya parola hatalı |
| 403 | `ACCOUNT_DISABLED` | Hesap pasif |
| 429 | `TOO_MANY_REQUESTS` | 15 dakikada 5 hatalı deneme; bekleme süresi (sn) `Retry-After` başlığında |

## POST /api/auth/logout

Giriş gerektirir. **200** başarılı · **401** `UNAUTHORIZED`

Yönlendirmeyi frontend yapar.

## GET /api/auth/me

**200** `data`: `{ "user": { ... } }` · **401** giriş yapılmamış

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
| 503 | `DATABASE_UNAVAILABLE`, `SERVICE_UNAVAILABLE` |

Planlanan diğer endpoint'ler geliştirildikçe eklenecektir.
