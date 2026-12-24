"""Merkezi yapılandırma. Gizli değerler yalnızca ortam değişkenlerinden okunur."""
import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL

BASE_DIR = Path(__file__).resolve().parent.parent


class ConfigError(RuntimeError):
    """Eksik veya hatalı ortam değişkeni."""


def _required(name):
    value = os.getenv(name, "").strip()
    if not value or value == "CHANGE_ME":
        raise ConfigError(
            f"{name} tanımlı değil. .env.example dosyasını .env adıyla kopyalayıp "
            f"{name} değerini doldurun."
        )
    return value


def _database_url(database):
    port = os.getenv("DB_PORT", "3306")
    if not port.isdigit():
        raise ConfigError("DB_PORT bir sayı olmalıdır.")
    # URL.create paroladaki @, / gibi özel karakterleri güvenle işler.
    return URL.create(
        "mysql+pymysql",
        username=_required("DB_USER"),
        password=_required("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(port),
        database=database,
        query={"charset": "utf8mb4"},
    )


def get_config(name=None):
    """development, testing veya production ayarlarını sözlük olarak döndürür."""
    load_dotenv(BASE_DIR / ".env")
    name = name or os.getenv("APP_ENV", "development")
    if name not in {"development", "testing", "production"}:
        raise ConfigError(f"Geçersiz APP_ENV değeri: {name}")

    config = {
        "ENV_NAME": name,
        "DEBUG": name == "development" and os.getenv("FLASK_DEBUG") == "1",
        "TESTING": False,
        "SQLALCHEMY_ENGINE_OPTIONS": {
            "pool_pre_ping": True,  # kopmuş bağlantıyı kullanmadan önce fark et
            "pool_recycle": 1800,
            "connect_args": {
                "connect_timeout": 5,
                # Bütün tarihler UTC olarak saklanır.
                "init_command": "SET time_zone = '+00:00'",
            },
        },
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": name == "production",  # yalnızca HTTPS
        "PERMANENT_SESSION_LIFETIME": timedelta(hours=8),
        "WTF_CSRF_TIME_LIMIT": None,  # token oturumla birlikte geçersiz olur
        # Sayaçlar uygulamanın belleğindedir; yeniden başlatınca sıfırlanır.
        "RATELIMIT_STORAGE_URI": "memory://",
        "RATELIMIT_HEADERS_ENABLED": True,  # 429 yanıtına Retry-After ekler
        "MAX_CONTENT_LENGTH": 1024 * 1024,  # istek gövdesi en fazla 1 MB
    }

    if name == "testing":
        database = os.getenv("TEST_DB_NAME", "isaretses_test")
        if not database.endswith("_test"):
            # Testler tabloları siler; gerçek veritabanına yönelmesini engelle.
            raise ConfigError("TEST_DB_NAME '_test' ile bitmelidir.")
        config.update(
            TESTING=True,
            SECRET_KEY="yalnizca-test-icin",
            WTF_CSRF_ENABLED=False,
            SQLALCHEMY_DATABASE_URI=_database_url(database),
        )
    else:
        config.update(
            SECRET_KEY=_required("SECRET_KEY"),
            SQLALCHEMY_DATABASE_URI=_database_url(
                os.getenv("DB_NAME", "isaretses_db")
            ),
        )
    return config
