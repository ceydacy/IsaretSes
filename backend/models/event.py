from sqlalchemy import DateTime, Enum, ForeignKey, String, Text

from backend.extensions import db
from backend.models.base import (
    TABLE_OPTIONS,
    UnsignedInt,
    created_at_column,
    primary_key,
    updated_at_column,
)


class Event(db.Model):
    """Gönüllülük etkinliği."""

    __tablename__ = "events"
    __table_args__ = TABLE_OPTIONS

    id = primary_key()
    title = db.Column(String(150), nullable=False)
    description = db.Column(Text)
    location = db.Column(String(255))
    event_date = db.Column(DateTime, nullable=False, index=True)
    status = db.Column(
        Enum("planned", "completed", "cancelled", name="event_status"),
        nullable=False,
        server_default="planned",
    )
    created_by = db.Column(
        UnsignedInt, ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False, index=True,
    )
    created_at = created_at_column()
    updated_at = updated_at_column()

    creator = db.relationship("User", back_populates="events")
