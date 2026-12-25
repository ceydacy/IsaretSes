"""Yönetici işlemlerinin doğrulama kuralları ve kayıt işlemleri."""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.extensions import db
from backend.models import Attempt, Lesson, Sign
from backend.utils.exceptions import ApiError, ValidationError
from backend.utils.validators import (
    boolean_field,
    choice_field,
    datetime_field,
    integer_field,
    text_field,
    url_field,
    validate_fields,
)

MAX_ID = 4_294_967_295  # INT UNSIGNED üst sınırı

SIGN_RULES = {
    "word": text_field(100),
    "category": text_field(100),
    "description": text_field(5000, required=False),
    "media_url": url_field(),
    "model_label": text_field(100, required=False),
    "is_recognizable": boolean_field(default=False),
    "source_url": url_field(),
    "license_info": text_field(255, required=False),
    "is_active": boolean_field(default=True),
}
LESSON_RULES = {
    "title": text_field(150),
    "description": text_field(5000, required=False),
    "content": text_field(15000),
    "difficulty": choice_field(
        "beginner", "intermediate", "advanced", default="beginner"
    ),
    "media_url": url_field(),
    "is_published": boolean_field(default=False),
}
QUESTION_RULES = {
    "lesson_id": integer_field(1, MAX_ID),
    "sign_id": integer_field(1, MAX_ID, required=False),
    "question_text": text_field(5000),
    "option_a": text_field(255),
    "option_b": text_field(255),
    "option_c": text_field(255),
    "option_d": text_field(255),
    "correct_option": choice_field("A", "B", "C", "D"),
    "explanation": text_field(5000, required=False),
}
EVENT_RULES = {
    "title": text_field(150),
    "description": text_field(5000, required=False),
    "location": text_field(255, required=False),
    "event_date": datetime_field(),
    "status": choice_field("planned", "completed", "cancelled", default="planned"),
}


def clean_sign(data):
    fields = validate_fields(data, SIGN_RULES)
    if fields["is_recognizable"] and not fields["model_label"]:
        raise ValidationError(
            {"model_label": "Tanınabilir kelime için model etiketi zorunludur."}
        )
    return fields


def clean_lesson(data):
    return validate_fields(data, LESSON_RULES)


def clean_question(data):
    fields = validate_fields(data, QUESTION_RULES)
    errors = {}
    if db.session.get(Lesson, fields["lesson_id"]) is None:
        errors["lesson_id"] = "Ders bulunamadı."
    if fields["sign_id"] and db.session.get(Sign, fields["sign_id"]) is None:
        errors["sign_id"] = "Kelime bulunamadı."
    if errors:
        raise ValidationError(errors)
    return fields


def clean_event(data):
    fields = validate_fields(data, EVENT_RULES)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if fields["status"] == "completed" and fields["event_date"] > now:
        raise ValidationError(
            {"status": "Tarihi gelmemiş etkinlik tamamlandı olarak işaretlenemez."}
        )
    return fields


def save(record, fields):
    """Yeni veya mevcut kaydı yazar. Benzersizlik ihlali 409 olarak bildirilir."""
    for name, value in fields.items():
        setattr(record, name, value)
    db.session.add(record)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ApiError(
            "Aynı bilgilerle başka bir kayıt var.", "CONFLICT", 409
        ) from None
    return record


def delete(record):
    db.session.delete(record)
    db.session.commit()


def remove_lesson(lesson):
    """Dersi siler. Test sonucu varsa geçmiş korunsun diye yayından kaldırır."""
    has_attempts = db.session.scalar(
        select(Attempt.id).filter_by(lesson_id=lesson.id).limit(1)
    )
    if has_attempts:
        lesson.is_published = False
        db.session.commit()
        return False
    delete(lesson)
    return True


def set_user_active(user, active, current_user_id):
    if user.id == current_user_id and not active:
        raise ApiError("Kendi hesabınızı pasife alamazsınız.", "CONFLICT", 409)
    user.is_active = active
    db.session.commit()
