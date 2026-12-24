# İşaretSes - Backend Modülü

Geliştirici: Ali Sadi Akkuş

Python 3.11.9, Flask, SQLAlchemy ve MySQL 8.4 ile geliştirilen REST API.

## Durum

| Faz | Kapsam | Durum |
|---|---|---|
| 0 | Çalışma ortamı, Flask başlangıcı, `/api/health` | Tamamlandı |
| 1 | Veritabanı, modeller, migration, testler | Tamamlandı |
| 2 | Kayıt, giriş, yetkilendirme | Başlanmadı |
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
| `extensions.py` | Veritabanı, migration, oturum ve CSRF eklentileri |
| `errors.py` | Hataları ortak JSON biçimine çevirir |
| `cli.py` | `flask seed-demo` komutu |
| `models/` | Her tablo için bir SQLAlchemy modeli |
| `routes/` | Blueprint'ler (URL adresleri) |
| `utils/responses.py` | Ortak başarı ve hata yanıtları |
