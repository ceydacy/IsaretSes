# Veritabanı Tasarımı

MySQL 8.4 LTS, InnoDB, `utf8mb4`, `utf8mb4_turkish_ci` (Türkçe sıralama; XAMPP'teki
MariaDB'de de bulunur). `users.email` genel kuralla (`utf8mb4_unicode_ci`) karşılaştırılır.
Tarihler UTC olarak saklanır.

```mermaid
erDiagram
    USERS ||--o{ LESSONS : creates
    USERS ||--o{ ATTEMPTS : completes
    USERS ||--o{ EVENTS : creates
    USERS o|--o{ FEEDBACK : submits
    LESSONS ||--o{ QUESTIONS : contains
    LESSONS ||--o{ ATTEMPTS : receives
    SIGNS o|--o{ QUESTIONS : references
```

Sütunların tam listesi: [database/schema.sql](../database/schema.sql)

## Silme kuralları

| İlişki | Kural | Neden |
|---|---|---|
| users → lessons | RESTRICT | İçerik sahipsiz kalmaz; hesap silinmek yerine pasife alınır |
| users → events | RESTRICT | Aynı |
| users → attempts | CASCADE | Hesap silinince kişisel test sonuçları da silinir |
| users → feedback | SET NULL | Yorum kalır, kullanıcı bağı kopar |
| lessons → questions | CASCADE | Soru, dersi olmadan anlamsızdır |
| lessons → attempts | RESTRICT | Sonuç geçmişi korunur; ders yayından kaldırılır |
| signs → questions | SET NULL | Kelime silinse de soru kalır |

## Veritabanının engellediği hatalar

- Aynı e-posta ile ikinci kayıt (büyük/küçük harf farkı dahil)
- 1–5 dışında geri bildirim puanı
- 0–100 dışında test puanı, toplamdan fazla doğru cevap, sorusuz test
- Olmayan kullanıcı, ders veya kelimeye bağlı kayıt
- Model etiketi olmadan "model tarafından tanınabilir" işaretlenen kelime
- Aynı kategoride aynı kelimenin tekrarı

## İlk taslağa eklenen kurallar

Proje planındaki yedi tablo ve sütunları değişmedi. Eklenenler: yukarıdaki kontroller,
`signs.model_label` için benzersizlik ve sık sorgulanan sütunlara indeksler.

## Ekipçe netleştirilecekler

- ER diyagramı akademik rapordaki diyagramla karşılaştırılmalı (rapor depoda yok).
- `signs.model_label` değerleri Ceyda'nın modelindeki sınıf etiketleriyle aynı olmalı.
- Demo kategorileri: `selamlasma`, `nezaket`, `ihtiyac` (Sefa'nın sözlük sayfasından)
  ve `genel`. Sözlük filtresi kategorileri API'den alır.
