# İşaretSes - Backend Modülü

Geliştirici: Ali Sadi Akkuş

Python 3.11.9, Flask, SQLAlchemy ve MySQL 8.4 ile geliştirilen REST API.

## Durum

| Faz | Kapsam | Durum |
|---|---|---|
| 0 | Çalışma ortamı, Flask başlangıcı, `/api/health` | Tamamlandı |
| 1 | Veritabanı, modeller, migration, testler | Tamamlandı |
| 2 | Kayıt, giriş, yetkilendirme | Tamamlandı |
| 3 | REST API ve içerik yönetimi | Başlanmadı |
| 5 | Yapay zekâ modeli entegrasyonu | Eğitilmiş model bekleniyor |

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
paketleri `feature/ai` branch'indeki `requirements.txt` dosyasındadır.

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
| `cli.py` | `flask seed-demo` ve `flask create-admin` komutları |
| `models/` | Her tablo için bir SQLAlchemy modeli |
| `routes/` | Blueprint'ler (URL adresleri) |
| `services/auth_service.py` | Kayıt ve giriş kuralları |
| `utils/validators.py` | Gelen verilerin doğrulanması |
| `utils/decorators.py` | `@admin_required` yetki kontrolü |
| `utils/exceptions.py` | JSON yanıta çevrilen hata sınıfları |
| `utils/responses.py` | Ortak başarı ve hata yanıtları |

## Güvenlik kararları

- Parolalar Werkzeug scrypt ile hash'lenir; yanıtlara ve loglara yazılmaz.
- İstekteki `role` alanı yok sayılır; her yeni kayıt `user` rolüyle açılır.
- Hatalı parola ve kayıtsız e-posta aynı yanıtı alır.
- Aynı IP ve e-posta için 15 dakikada 5 hatalı girişten sonra beklemek gerekir.
- Pasife alınan hesabın açık oturumu da geçersiz olur. Oturum 8 saat sürer.
- Çerez `HttpOnly` ve `SameSite=Lax`; yayında ayrıca `Secure` (yalnızca HTTPS).

Bilinen sınırlar: İstek sayaçları uygulamanın belleğindedir; yeniden başlatınca
sıfırlanır ve birden çok sunucu işlemi arasında paylaşılmaz. Faz 7'de sunucu seçilirken
bu ve proxy arkasında gerçek IP adresinin alınması ele alınacaktır.
