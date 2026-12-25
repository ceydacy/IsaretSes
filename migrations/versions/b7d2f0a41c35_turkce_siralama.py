"""tablolari utf8mb4_turkish_ci siralamasina cevir

Revision ID: b7d2f0a41c35
Revises: fca716f6cd4f

İlk migration'ı farklı sıralamalarla (tr_0900 veya unicode) çalıştırmış
bilgisayarları aynı duruma getirir. utf8mb4_turkish_ci hem MySQL'de hem
MariaDB'de vardır.
"""
from alembic import op

revision = "b7d2f0a41c35"
down_revision = "fca716f6cd4f"
branch_labels = None
depends_on = None

TABLES = ("users", "signs", "lessons", "questions", "attempts", "events", "feedback")


def _convert(collation):
    for table in TABLES:
        op.execute(
            f"ALTER TABLE {table} CONVERT TO CHARACTER SET utf8mb4 COLLATE {collation}"
        )
    # E-postada I ve i aynı harf sayılmalıdır; Türkçe kural kullanılmaz.
    op.execute(
        "ALTER TABLE users MODIFY email VARCHAR(254) "
        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL"
    )


def upgrade():
    _convert("utf8mb4_turkish_ci")


def downgrade():
    _convert("utf8mb4_unicode_ci")
