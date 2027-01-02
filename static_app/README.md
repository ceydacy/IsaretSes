# Sunucusuz İşaretSes

Mevcut sayfalardan, sunucu ve veritabanı gerektirmeyen, telefona yüklenebilen bir site üretir.
Model ziyaretçinin tarayıcısında çalışır. Üyelik, yönetim paneli, etkinlikler ve geri bildirim bu sürümde yoktur.

```bash
python -m static_app.build --bundle <V2 paketi.zip>          # dist/isaretses klasörünü üretir
python -m static_app.verify_model --bundle <V2 paketi.zip>   # tarayıcı modelini TensorFlow ile karşılaştırır
python3 -m http.server 5005 --directory dist                 # http://localhost:5005/isaretses/
```

İlk iki komut `requirements.txt` ortamını, `verify_model` ayrıca Node.js'i ister (`--node` ile yolu verilebilir).

- `dist/` model ağırlıklarını içerir ve git tarafından yok sayılır. AUTSL kullanım koşulları ve ekip onayı
  netleşmeden yayınlamayın.
- Sözlük ve dersler `database/seed_data.json` dosyasından gelir; yönetim panelinde yapılan değişiklikler yansımaz.
- Ön işleme veya model değişirse `src/model.js` de güncellenmeli ve `verify_model` yeniden çalıştırılmalıdır.
- Algılama dosyaları ilk kamera açılışında indirilir; sonrasında uygulama çevrimdışı da çalışır.
