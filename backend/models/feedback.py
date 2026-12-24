from sqlalchemy import CheckConstraint, Enum, ForeignKey, Text
from sqlalchemy.dialects.mysql import TINYINT

from backend.extensions import db
from backend.models.base import (
    TABLE_OPTIONS,
    UnsignedInt,
    created_at_column,
    primary_key,
)


class Feedback(db.Model):
    """Kullanıcı geri bildirimi. user_id boşsa anonimdir."""

    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("rating BETWEEN 1 AND 5", name="rating_range"),
        TABLE_OPTIONS,
    )

    id = primary_key()
    user_id = db.Column(
        UnsignedInt, ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    rating = db.Column(TINYINT(unsigned=True), nullable=False)
    comment = db.Column(Text)
    status = db.Column(
        Enum("pending", "reviewed", name="feedback_status"),
        nullable=False,
        server_default="pending",
        index=True,
    )
    created_at = created_at_column()

    user = db.relationship("User", back_populates="feedback")
