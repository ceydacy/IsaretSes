# İşaretSes — Frontend Modülü

**Geliştirici:** Sefa İçbudak  
**Proje:** İşaretSes — Yapay Zekâ Destekli Türk İşaret Dili Tanıma ve Engelsiz İletişim Platformu  
**Slogan:** *Her işaret bir ses, her ses bir köprü.*

## Kullanılan Teknolojiler
- HTML5, CSS3, Vanilla JavaScript
- Bootstrap 5.3 & Bootstrap Icons
- Jinja2 şablonları (Flask üzerinden sunulur)
- MediaDevices `getUserMedia` API (kamera kontrolü)
- Web Speech Synthesis API (Türkçe seslendirme)
- MediaPipe Web (tarayıcıda el/vücut koordinat çıkarımı)
- Fetch API (`api.js` üzerinden CSRF korumalı REST istekleri)

## Klasör Yapısı

```text
frontend/
├── templates/
│   ├── base.html          # Ortak yerleşim, navigasyon, footer, CSRF meta
│   ├── index.html         # Ana sayfa ve proje tanıtımı
│   ├── recognition.html   # Canlı işaret tanıma ekranı
│   ├── dictionary.html    # Türk İşaret Dili sözlüğü
│   ├── education.html     # Eğitim içerikleri
│   ├── quiz.html          # Mini test ve sonuç geçmişi
│   ├── events.html        # Gönüllülük etkinlikleri
│   ├── feedback.html      # 1–5 puanlı geri bildirim formu
│   ├── login.html         # Kullanıcı giriş ekranı
│   ├── register.html      # Kullanıcı kayıt ekranı
│   ├── admin.html         # Yönetici paneli (6 kaynak CRUD)
│   └── error.html         # Bağımsız hata sayfası (403/404/500)
└── static/
    ├── css/
    │   ├── style.css         # Marka renkleri ve bileşen stilleri
    │   ├── responsive.css    # Mobil/tablet uyum kuralları (360px+)
    │   └── accessibility.css # WCAG 2.2 AA odak, hareket ve yüksek kontrast
    └── js/
        ├── api.js         # CSRF ve zaman aşımı destekli REST istemcisi
        ├── dom.js         # XSS güvenli DOM yardımcıları (textContent)
        ├── main.js        # Ortak oturum çıkış davranışı
        ├── camera.js      # getUserMedia kamera yönetimi
        ├── speech.js      # Türkçe Web Speech seslendirme
        ├── landmarks.js   # İşaret yakalama ve koordinat yardımcıları
        ├── sentence.js    # Tanınan kelimelerden cümle çubuğu (seslendir, kopyala, geri al)
        ├── recognition.js # Canlı tanıma, güven eşiği, otomatik seslendirme
        ├── dictionary.js  # Sözlük arama, filtreleme ve sayfalama
        ├── education.js   # Eğitim kartları ve detay görünümü
        ├── quiz.js        # Mini test gönderimi ve geçmiş
        ├── events.js      # Etkinlik filtreleme ve listeleme
        ├── feedback.js    # Geri bildirim gönderimi
        ├── validation.js  # Form doğrulama ve parola görünürlüğü
        └── admin.js       # Yönetici paneli tablo ve form yönetimi
```

## Tasarım ve Erişilebilirlik Standartları
- **Yazı tipi:** Inter
- **Renk paleti (WCAG 2.2 AA uyumlu):**
  - Ana Lacivert (`--is-navy`): `#12384D`
  - Vurgu Turkuaz (`--is-teal`): `#0F766E` (`#FFFFFF` metinle `5.47:1` kontrast)
  - Vurgu Hover (`--is-teal-hover`): `#115E59` (`7.51:1` kontrast)
  - İkincil Metin (`--is-muted`): `#475569` (`#F1F5F9` zeminde `6.9:1` kontrast)
- **Erişilebilirlik:** Klavye ile gezinme (`skip-link`, `:focus-visible`), `aria-live` canlı bildirim alanları, `prefers-reduced-motion` ve Windows `forced-colors` yüksek kontrast desteği.
- **Responsive:** 360 px ve üzeri mobil, tablet ve masaüstü ekranlar.

## Gizlilik ve Güvenlik İlkeleri
- Normal kullanımda ham kamera görüntüleri kaydedilmez ve sunucuya gönderilmez; yalnızca el/vücut koordinatları geçici olarak tahmin isteğinde iletilir.
- Parolalar tarayıcı depolamasında (`localStorage` / `sessionStorage`) tutulmaz.
- Veri değiştiren tüm API istekleri `X-CSRFToken` başlığı ile gönderilir.
- Sunucudan gelen metinler `dom.js` üzerinden `textContent` ile işlenerek XSS'e karşı korunur.

## Yerel Çalıştırma Notu
Frontend şablonları Flask backend üzerinden sunulur (`python -m flask run`). Sayfa ve yetki testleri için proje kök dizininde `pytest tests/test_pages.py` çalıştırılabilir.


## 29 Aralık — V2 teslim kapsamı

Teslim için 15 işaretli V2 sürümü seçilmiştir. 30 işaretli deneysel model kullanılmaz. Güncel ölçüm, ekipçe tamamlandığı bildirilen teknik kabul ve çalıştırma yönergeleri: [V2 teslim ve son kabul kaydı](../docs/teslim_v2.md).
