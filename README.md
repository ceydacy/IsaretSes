# İşaretSes

**Yapay Zekâ Destekli Türk İşaret Dili (TİD) Tanıma ve Engelsiz İletişim Platformu**

> *Her işaret bir ses, her ses bir köprü.*

İşaretSes; Bartın Üniversitesi Robotik ve Yapay Zekâ bölümü **Gönüllülük Çalışmaları** dersi (Öğretim elemanı: **Esin Oruç**) kapsamında geliştirilen bir web uygulamasıdır. İşitme engelli bireyler ile işaret dili bilmeyen kişiler arasındaki günlük iletişim engelini azaltmayı amaçlar. Uygulama profesyonel işaret dili tercümanının yerine geçmez.

---

## Ekip ve Sorumluluklar

| Ekip Üyesi | Rol | Modül |
|---|---|---|
| **Ceyda Çay** | Yapay Zekâ Geliştiricisi | `ai/` — Veri seti, MediaPipe koordinat çıkarımı, model eğitimi ve değerlendirme |
| **Ali Sadi Akkuş** | Backend Geliştiricisi | `backend/`, `database/` — Flask REST API, MySQL, kimlik doğrulama, güvenlik ve model entegrasyonu |
| **Sefa İçbudak** | Frontend Geliştiricisi | `frontend/` — UI/UX, Bootstrap 5 şablonlar, kamera, Türkçe seslendirme, API bağlantıları ve WCAG 2.2 AA erişilebilirlik |

---

## Özellikler

- **Canlı İşaret Tanıma:** Tarayıcı kamerası üzerinden el/vücut koordinatlarıyla desteklenen **15 temel TİD işaretini** tanır; sonucu güven skoru ve istek-sonuç süresiyle yazılı ve Türkçe sesli olarak sunar.
  - *Desteklenen kelimeler:* Selam, Hoşça kal, Teşekkür, Özür dilemek, Evet, Hayır, Tamam, Yardım, Nasıl, Nerede, Ben, Sen, Yemek, İçmek, Tuvalet.
- **Türk İşaret Dili Sözlüğü:** Arama, kategori filtreleme, sayfalama, detay görünümü ve Türkçe seslendirme.
- **Eğitim ve Mini Testler:** Başlangıç seviyesi dersler, çoktan seçmeli testler ve oturum açan kullanıcılar için sonuç geçmişi.
- **Gönüllülük Etkinlikleri ve Geri Bildirim:** Planlanan/tamamlanan etkinlik listeleme ve 1–5 puanlı geri bildirim formu.
- **Yönetici Paneli:** Kullanıcılar, sözlük, eğitimler, sorular, etkinlikler ve geri bildirimler için rol kontrollü yönetim arayüzü.

---

## Teslim sürümü ve ölçülen sonuçlar (29.12.2026)

Teslim kapsamı 15 izole TİD işaretini destekleyen **AUTSL V2 (CNN + BiLSTM)** modelidir. 30 işaretlik genişletme ayrı bir gelecek çalışmasıdır; ana uygulamaya dahil değildir.

| Ölçüt | Gerçek sonuç |
|---|---:|
| Çevrimdışı test doğruluğu (248 örnek) | %88,71 |
| Macro F1 | 0,8896 |
| Sentetik girdilerle ortalama yerel test API süresi (graph) | 20,58 ms |

Sonuçlar [V2 değerlendirmesinden](ai/results/improved_2026-12-25/metrics.json) ve [performans kaydından](ai/results/performance_2026-12-25/README.md) alınmıştır; canlı kamera doğruluğu ve uçtan uca gecikme değildir. Sözlük, eğitim ve etkinlikler için başlangıç verileri demo/taslak niteliğindedir. 29.12.2026 tarihinde ekip Faz 6 teknik sistem kabulünü tamamladığını bildirdi; cihaz bazlı ayrıntılı ölçüm, sistematik saha doğruluğu ve gönüllü memnuniyeti sonucu ayrıca paylaşılmamıştır.

**[V2 teslim / kurulum / son kabul kılavuzu](docs/teslim_v2.md)**

---

## Proje Yapısı

```text
IsaretSes/
├── ai/              # Veri hattı, model eğitimi, değerlendirme ve AI dokümantasyonu
├── backend/         # Flask uygulaması, REST API rotaları, modeller ve servisler
├── data/            # Yerel veri seti dizini (büyük dosyalar repoya eklenmez)
├── database/        # Veritabanı şema ve yedekleme araçları
├── docs/            # REST API, veritabanı dokümantasyonu ve Postman koleksiyonu
├── frontend/        # Jinja2 şablonları, CSS ve JavaScript modülleri
├── migrations/      # Veritabanı migrasyonları
├── tests/           # Otomatik testler
├── .env.example     # Örnek ortam değişkenleri
├── requirements.txt # Temel Python bağımlılıkları
└── run.py           # Uygulama giriş noktası
```

---

## Teknolojiler

- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Bootstrap 5.3, Bootstrap Icons, Jinja2, MediaDevices `getUserMedia`, Web Speech Synthesis API, MediaPipe Web
- **Backend:** Python, Flask, MySQL / MariaDB, REST API, CSRF koruması ve rate limiting
- **Yapay Zekâ:** Python, MediaPipe, OpenCV, NumPy, TensorFlow / Keras, LSTM (yerel model paketi)

---

## Gizlilik ve Güvenlik

- Normal kullanımda ham kamera görüntüleri kaydedilmez ve sunucuya gönderilmez; yalnızca el/vücut koordinatları geçici olarak tahmin isteğinde iletilir.
- Parolalar tarayıcı depolamasında saklanmaz; veri değiştiren istekler `X-CSRFToken` ile korunur.
- Sunucudan gelen metinler `dom.js` üzerinden `textContent` ile işlenerek XSS'e karşı korunur.
- Model ağırlıkları ve veri setleri depoya eklenmez; canlı tahmin için yerel model paketi gerekir.

---

### Hızlı Kurulum Notu

1. Ortam değişkenlerini `.env.example` dosyasından `.env` olarak kopyalayıp doldurun.
2. Python sanal ortamı oluşturup bağımlılıkları kurun (`requirements.txt` ve `requirements-backend.txt`).
3. Ayrıntılı kurulum ve test adımları için modül kılavuzlarını inceleyin:
   - [AI geliştirme kaydı](ai/README.md)
   - [Backend kurulum kılavuzu](backend/README.md)
   - [Frontend kılavuzu](frontend/README.md)
4. Testleri çalıştırmak için: `pytest`

---

## Dokümantasyon

- [REST API dokümantasyonu](docs/api.md)
- [Veritabanı dokümantasyonu](docs/database.md)
- [Faz 5 yerel web/kamera testi ve ortak kabul listesi](ai/docs/phase5_web_integration.md)
- [Faz 6 sistem ve gönüllü test planı](ai/docs/phase6_system_testing.md)
- [Postman koleksiyonu](docs/postman_collection.json)
