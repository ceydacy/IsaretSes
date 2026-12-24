from sqlalchemy import Enum, ForeignKey, String, Text

from backend.extensions import db
from backend.models.base import (
    TABLE_OPTIONS,
    UnsignedInt,
    created_at_column,
    primary_key,
)


class Question(db.Model):
    """Mini test sorusu.

    correct_option ve explanation, test tamamlanmadan frontend'e gönderilmemelidir.
    """

    __tablename__ = "questions"
    __table_args__ = TABLE_OPTIONS

    id = primary_key()
    lesson_id = db.Column(
        UnsignedInt, ForeignKey("lessons.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    sign_id = db.Column(
        UnsignedInt, ForeignKey("signs.id", ondelete="SET NULL"), index=True
    )
    question_text = db.Column(Text, nullable=False)
    option_a = db.Column(String(255), nullable=False)
    option_b = db.Column(String(255), nullable=False)
    option_c = db.Column(String(255), nullable=False)
    option_d = db.Column(String(255), nullable=False)
    correct_option = db.Column(
        Enum("A", "B", "C", "D", name="question_option"), nullable=False
    )
    explanation = db.Column(Text)
    created_at = created_at_column()

    lesson = db.relationship("Lesson", back_populates="questions")
    sign = db.relationship("Sign", back_populates="questions")
