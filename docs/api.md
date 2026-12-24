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

## Ortak hata kodları

| HTTP | error_code |
|---|---|
| 400 | `BAD_REQUEST`, `CSRF_ERROR` |
| 401 | `UNAUTHORIZED` |
| 403 | `FORBIDDEN` |
| 404 | `NOT_FOUND` |
| 405 | `METHOD_NOT_ALLOWED` |
| 409 | `CONFLICT` |
| 413 | `PAYLOAD_TOO_LARGE` |
| 415 | `UNSUPPORTED_MEDIA_TYPE` |
| 429 | `TOO_MANY_REQUESTS` |
| 500 | `INTERNAL_ERROR` |
| 503 | `DATABASE_UNAVAILABLE`, `SERVICE_UNAVAILABLE` |

Planlanan diğer endpoint'ler geliştirildikçe eklenecektir.
