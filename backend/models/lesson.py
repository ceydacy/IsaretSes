from sqlalchemy import Enum, ForeignKey, String, Text, false

from backend.extensions import db
from backend.models.base import (
    TABLE_OPTIONS,
    UnsignedInt,
    created_at_column,
    primary_key,
    updated_at_column,
)


class Lesson(db.Model):
    """Eğitim içeriği. Varsayılan olarak taslaktır."""

    __tablename__ = "lessons"
    __table_args__ = TABLE_OPTIONS

    id = primary_key()
    title = db.Column(String(150), nullable=False)
    description = db.Column(Text)
    content = db.Column(Text, nullable=False)
    difficulty = db.Column(
        Enum("beginner", "intermediate", "advanced", name="lesson_difficulty"),
        nullable=False,
        server_default="beginner",
    )
    media_url = db.Column(String(500))
    created_by = db.Column(
        UnsignedInt, ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False, index=True,
    )
    is_published = db.Column(
        db.Boolean, nullable=False, server_default=false(), index=True
    )
    created_at = created_at_column()
    updated_at = updated_at_column()

    creator = db.relationship("User", back_populates="lessons")
    questions = db.relationship(
        "Question", back_populates="lesson", cascade="all, delete", passive_deletes=True
    )
    attempts = db.relationship(
        "Attempt", back_populates="lesson", passive_deletes="all"
    )
