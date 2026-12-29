# İşaretSes - Backend Modülü

Geliştirici: Ali Sadi Akkuş

Python 3.11.9, Flask, SQLAlchemy ve MySQL 8.4 ile geliştirilen REST API.

## Durum

| Faz | Kapsam | Durum |
|---|---|---|
| 0 | Çalışma ortamı, Flask başlangıcı, `/api/health` | Tamamlandı |
| 1 | Veritabanı, modeller, migration, testler | Tamamlandı |
| 2 | Kayıt, giriş, yetkilendirme | Tamamlandı |
| 3 | REST API, içerik yönetimi, yönetici API'leri | Tamamlandı |
| 4 | Sayfalar ve frontend bağlantısı | Tamamlandı; ekip teknik kabulü 29.12.2026 tarihinde bildirildi |
| 5 | Yapay zekâ modeli entegrasyonu | Bağlandı; model paketi yerelde gerekir |
| 6 | Güvenlik, performans, yedekleme | Backend tamamlandı: [rapor](../docs/phase6_backend.md) |

## Kurulum (Windows, CMD)

Projeyi `C:\projeler` gibi kısa bir yola klonlayın; çok uzun yollarda paket
kurulumu Windows'un yol sınırına takılabilir.

```cmd
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements-backend.txt
copy .env.example .env
```

1. Veritabanını oluşturun: [database/README.md](../database/README.md)
2. `.env` dosyasında `SECRET_KEY` ve `DB_PASSWORD` değerlerini doldurun.
3. Tabloları ve demo verilerini ekleyip uygulamayı başlatın:

```cmd
flask db upgrade
flask seed-demo
python run.py
```

Yönetici hesabı yalnızca terminalden oluşturulur (parola ekranda görünmez):

```cmd
flask create-admin
```

- Ana sayfa: http://127.0.0.1:5000/
- Sistem durumu: http://127.0.0.1:5000/api/health

`requirements-backend.txt` yalnızca backend paketlerini içerir. Yapay zekâ
paketleri kök klasördeki `requirements.txt` dosyasındadır.

## Testler

```cmd
python -m pytest
```

Testler gerçek MySQL üzerinde, ayrı `isaretses_test` veritabanında çalışır ve bu
veritabanındaki tabloları silip yeniden oluşturur. Adı `_test` ile bitmeyen bir
veritabanında çalışmazlar.

## Yapı

| Dosya | Görevi |
|---|---|
| `__init__.py` | `create_app()`: uygulamayı kurar (Application Factory) |
| `config.py` | Ortam değişkenlerinden ayarları okur |
| `extensions.py` | Veritabanı, migration, oturum, CSRF ve istek sınırı eklentileri |
| `errors.py` | Hataları ortak JSON biçimine çevirir |
| `security.py` | Güvenlik başlıkları (CSP) ve güvenli JSON okuma |
| `cli.py` | `flask seed-demo`, `create-admin`, `backup-db`, `restore-db` komutları |
| `models/` | Her tablo için bir SQLAlchemy modeli |
| `routes/` | Blueprint'ler (URL adresleri) |
| `services/` | Kayıt/giriş, mini test puanlama, yönetici işlemleri ve yedekleme |
| `utils/validators.py` | Gelen verilerin doğrulanması |
| `utils/serializers.py` | Modellerin hangi alanlarının API'ye gönderileceği |
| `utils/pagination.py` | Listelerin sayfalanması |
| `utils/exceptions.py` | JSON yanıta çevrilen hata sınıfları |
| `utils/responses.py` | Ortak başarı ve hata yanıtları |

## Güvenlik kararları

- Parolalar Werkzeug scrypt ile hash'lenir; yanıtlara ve loglara yazılmaz.
- İstekteki `role` alanı yok sayılır; her yeni kayıt `user` rolüyle açılır.
- Hatalı parola ve kayıtsız e-posta aynı yanıtı alır.
- Aynı IP ve e-posta için 15 dakikada 5 hatalı girişten sonra beklemek gerekir.
- Bütün `/api/admin` adresleri tek bir yerde (`routes/admin.py`, `require_admin`) korunur.
- Mini test puanı sunucuda hesaplanır; doğru cevaplar test bitmeden gönderilmez.
- Pasife alınan veya parolası değişen hesabın eski oturumları geçersiz olur. Oturum 8 saat sürer.
- Çerez `HttpOnly` ve `SameSite=Lax`; yayında ayrıca `Secure` (yalnızca HTTPS).

Bilinen sınırlar: İstek sayaçları uygulamanın belleğindedir; yeniden başlatınca
sıfırlanır ve birden çok sunucu işlemi arasında paylaşılmaz. Kalıcı yayın kapsam dışıdır; ileride yayınlanacaksa bu ve proxy arkasında gerçek IP adresinin alınması ele alınmalıdır.


## Faz 5 model bağlantısı — entegrasyon dalı

Önceden yalnız hazır-değil yanıtı döndüren model endpoint'i artık yerel v2 paketini kullanabilen bir ortak servis ile bağlanmıştır. MySQL kurulumunu gerektirmeyen aynı tanıma ekranı ve tam uygulama yönergeleri: [Faz 5 entegrasyon kılavuzu](../ai/docs/phase5_web_integration.md). 29.12.2026 tarihinde ekip tam yerel uygulamanın Faz 6 teknik kabulünü tamamladığını bildirdi.


## 29 Aralık — V2 teslim kapsamı

Teslim için 15 işaretli V2 sürümü seçilmiştir. 30 işaretli deneysel model kullanılmaz. Güncel ölçüm, teknik kabul durumu ve çalıştırma yönergeleri: [V2 teslim ve son kabul kaydı](../docs/teslim_v2.md).
