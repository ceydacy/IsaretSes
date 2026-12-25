"""Modellerin paylaştığı sütun tipleri ve tablo ayarları."""
from sqlalchemy import DateTime, FetchedValue, text
from sqlalchemy.dialects.mysql import INTEGER

from backend.extensions import db

# Bütün birincil ve yabancı anahtarlar aynı tipi kullanır.
UnsignedInt = INTEGER(unsigned=True)

# Türkçe sıralama kuralları: ı/I ve i/İ doğru eşleşir, "ş" ile "s" ayrı harftir.
# Bu karşılaştırma hem MySQL'de hem XAMPP ile gelen MariaDB'de bulunur.
TABLE_OPTIONS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_turkish_ci",
}


def primary_key():
    return db.Column(UnsignedInt, primary_key=True, autoincrement=True)


def created_at_column():
    return db.Column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )


def updated_at_column():
    """Kayıt her değiştiğinde MySQL tarafından güncellenir."""
    return db.Column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        server_onupdate=FetchedValue(),
    )
