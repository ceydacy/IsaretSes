from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, text
from sqlalchemy.dialects.mysql import SMALLINT

from backend.extensions import db
from backend.models.base import TABLE_OPTIONS, UnsignedInt, primary_key


class Attempt(db.Model):
    """Tamamlanmış bir mini test. Puanı backend hesaplar."""

    __tablename__ = "attempts"
    __table_args__ = (
        CheckConstraint("total_questions > 0", name="total_positive"),
        CheckConstraint("correct_answers <= total_questions", name="correct_in_range"),
        CheckConstraint("score BETWEEN 0 AND 100", name="score_range"),
        # "Test geçmişim" sorgusu: kullanıcının sonuçları tarihe göre.
        Index(None, "user_id", "completed_at"),
        TABLE_OPTIONS,
    )

    id = primary_key()
    user_id = db.Column(
        UnsignedInt, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    lesson_id = db.Column(
        UnsignedInt, ForeignKey("lessons.id", ondelete="RESTRICT"),
        nullable=False, index=True,
    )
    total_questions = db.Column(SMALLINT(unsigned=True), nullable=False)
    correct_answers = db.Column(SMALLINT(unsigned=True), nullable=False)
    score = db.Column(Numeric(5, 2), nullable=False)
    completed_at = db.Column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )

    user = db.relationship("User", back_populates="attempts")
    lesson = db.relationship("Lesson", back_populates="attempts")
