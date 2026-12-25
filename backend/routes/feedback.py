"""Geri bildirim API uç noktaları."""
from flask import Blueprint, session

from backend.extensions import db
from backend.models.feedback import Feedback
from backend.utils.exceptions import ValidationError
from backend.utils.responses import success_response
from backend.utils.validators import get_json_object

feedback_bp = Blueprint("feedback", __name__, url_prefix="/api/feedback")


@feedback_bp.post("")
def create_feedback():
    payload = get_json_object()

    raw_rating = payload.get("rating")
    try:
        rating = int(raw_rating)
    except (TypeError, ValueError):
        raise ValidationError("Puan 1 ile 5 arasında bir tam sayı olmalıdır.")

    if rating < 1 or rating > 5:
        raise ValidationError("Puan 1 ile 5 arasında olmalıdır.")

    comment = (payload.get("comment") or "").strip()
    if len(comment) > 2000:
        raise ValidationError("Yorum en fazla 2000 karakter olabilir.")

    user_id = session.get("user_id")

    item = Feedback(
        user_id=user_id,
        rating=rating,
        comment=comment or None,
    )
    db.session.add(item)
    db.session.commit()

    return success_response(
        data={
            "id": item.id,
            "rating": item.rating,
            "comment": item.comment,
            "status": getattr(item, "status", "pending"),
        },
        message="Geri bildiriminiz alındı.",
        status=201,
    )


@feedback_bp.get("")
def list_feedback_summary():
    total = Feedback.query.count()
    return success_response(data={"total": total})
