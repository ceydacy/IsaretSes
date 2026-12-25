"""Geri bildirim gönderme. Giriş yapılmamışsa geri bildirim anonim kaydedilir."""
from flask import Blueprint
from flask_login import current_user

from backend.extensions import db, limiter
from backend.models import Feedback
from backend.utils.responses import success_response
from backend.utils.validators import (
    get_json_object,
    integer_field,
    text_field,
    validate_fields,
)

feedback_bp = Blueprint("feedback", __name__, url_prefix="/api/feedback")

RULES = {
    "rating": integer_field(1, 5),
    "comment": text_field(2000, required=False),
}


@feedback_bp.post("")
@limiter.limit("20 per hour")
def create_feedback():
    fields = validate_fields(get_json_object(), RULES)
    user_id = current_user.id if current_user.is_authenticated else None
    feedback = Feedback(user_id=user_id, **fields)
    db.session.add(feedback)
    db.session.commit()
    return success_response({"id": feedback.id}, "Geri bildiriminiz alındı.", 201)
