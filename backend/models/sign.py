from sqlalchemy import CheckConstraint, String, Text, UniqueConstraint, false, true

from backend.extensions import db
from backend.models.base import (
    TABLE_OPTIONS,
    created_at_column,
    primary_key,
    updated_at_column,
)


class Sign(db.Model):
    """Türk İşaret Dili sözlüğündeki bir kelime."""

    __tablename__ = "signs"
    __table_args__ = (
        # Eş sesli kelimeler (ör. "yüz") farklı kategorilerde bulunabilir.
        UniqueConstraint("word", "category"),
        CheckConstraint(
            "is_recognizable = 0 OR model_label IS NOT NULL",
            name="recognizable_has_label",
        ),
        TABLE_OPTIONS,
    )

    id = primary_key()
    word = db.Column(String(100), nullable=False)
    category = db.Column(String(100), nullable=False, index=True)
    description = db.Column(Text)
    media_url = db.Column(String(500))
    # Modelin sınıf etiketi. Model bu kelimeyi tanımıyorsa NULL kalır.
    model_label = db.Column(String(100), unique=True)
    is_recognizable = db.Column(db.Boolean, nullable=False, server_default=false())
    source_url = db.Column(String(500))
    license_info = db.Column(String(255))
    is_active = db.Column(db.Boolean, nullable=False, server_default=true())
    created_at = created_at_column()
    updated_at = updated_at_column()

    questions = db.relationship("Question", back_populates="sign", passive_deletes=True)
