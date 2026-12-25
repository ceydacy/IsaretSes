"""Yönetici API'leri. Buradaki bütün adresler yalnızca yöneticilere açıktır."""
from flask import Blueprint, abort, request
from flask_login import current_user
from sqlalchemy import or_, select
from sqlalchemy.orm import joinedload

from backend.extensions import db
from backend.models import Event, Feedback, Lesson, Question, Sign, User
from backend.services import admin_service as service
from backend.utils.pagination import paginate
from backend.utils.responses import success_response
from backend.utils.serializers import (
    admin_lesson_data,
    admin_question_data,
    admin_sign_data,
    admin_user_data,
    event_data,
    feedback_data,
)
from backend.utils.validators import (
    boolean_field,
    choice_field,
    get_json_object,
    validate_fields,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.before_request
def require_admin():
    """Kontrol tek yerdedir; yeni eklenen bir adres korumasız kalamaz."""
    if not current_user.is_authenticated:
        abort(401)
    if not current_user.is_admin:
        abort(403)


@admin_bp.after_request
def disable_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


def _search():
    return request.args.get("search", "").strip()


# --- Kullanıcılar -----------------------------------------------------------

@admin_bp.get("/users")
def list_users():
    query = select(User).order_by(User.id)
    if _search():
        query = query.where(or_(
            User.full_name.contains(_search(), autoescape=True),
            User.email.contains(_search(), autoescape=True),
        ))
    return success_response(paginate(query, admin_user_data))


@admin_bp.patch("/users/<int:user_id>")
def update_user(user_id):
    user = db.get_or_404(User, user_id)
    fields = validate_fields(get_json_object(), {"is_active": boolean_field()})
    service.set_user_active(user, fields["is_active"], current_user.id)
    return success_response({"item": admin_user_data(user)}, "Hesap güncellendi.")


# --- Sözlük -----------------------------------------------------------------

@admin_bp.get("/signs")
def list_signs():
    query = select(Sign).order_by(Sign.id)
    if _search():
        query = query.where(Sign.word.contains(_search(), autoescape=True))
    return success_response(paginate(query, admin_sign_data))


@admin_bp.post("/signs")
def create_sign():
    sign = service.save(Sign(), service.clean_sign(get_json_object()))
    return success_response({"item": admin_sign_data(sign)}, "Kelime eklendi.", 201)


@admin_bp.put("/signs/<int:sign_id>")
def update_sign(sign_id):
    sign = db.get_or_404(Sign, sign_id)
    service.save(sign, service.clean_sign(get_json_object()))
    return success_response({"item": admin_sign_data(sign)}, "Kelime güncellendi.")


@admin_bp.delete("/signs/<int:sign_id>")
def delete_sign(sign_id):
    """Kelime silinmez, pasife alınır; düzenlenerek yeniden yayınlanabilir."""
    service.save(db.get_or_404(Sign, sign_id), {"is_active": False})
    return success_response({"deleted": False}, "Kelime yayından kaldırıldı.")


# --- Eğitimler ----------------------------------------------------------------

@admin_bp.get("/lessons")
def list_lessons():
    query = select(Lesson).order_by(Lesson.id)
    if _search():
        query = query.where(Lesson.title.contains(_search(), autoescape=True))
    return success_response(paginate(query, admin_lesson_data))


@admin_bp.post("/lessons")
def create_lesson():
    fields = service.clean_lesson(get_json_object())
    lesson = service.save(Lesson(created_by=current_user.id), fields)
    return success_response({"item": admin_lesson_data(lesson)}, "Eğitim eklendi.", 201)


@admin_bp.put("/lessons/<int:lesson_id>")
def update_lesson(lesson_id):
    lesson = db.get_or_404(Lesson, lesson_id)
    service.save(lesson, service.clean_lesson(get_json_object()))
    return success_response({"item": admin_lesson_data(lesson)}, "Eğitim güncellendi.")


@admin_bp.delete("/lessons/<int:lesson_id>")
def delete_lesson(lesson_id):
    deleted = service.remove_lesson(db.get_or_404(Lesson, lesson_id))
    message = (
        "Eğitim silindi."
        if deleted
        else "Test sonuçları bulunduğu için eğitim yayından kaldırıldı."
    )
    return success_response({"deleted": deleted}, message)


# --- Sorular --------------------------------------------------------------------

@admin_bp.get("/questions")
def list_questions():
    query = select(Question).order_by(Question.lesson_id, Question.id)
    lesson_id = request.args.get("lesson_id", type=int)
    if lesson_id:
        query = query.filter_by(lesson_id=lesson_id)
    if _search():
        query = query.where(
            Question.question_text.contains(_search(), autoescape=True)
        )
    return success_response(paginate(query, admin_question_data))


@admin_bp.post("/questions")
def create_question():
    question = service.save(Question(), service.clean_question(get_json_object()))
    return success_response(
        {"item": admin_question_data(question)}, "Soru eklendi.", 201
    )


@admin_bp.put("/questions/<int:question_id>")
def update_question(question_id):
    question = db.get_or_404(Question, question_id)
    service.save(question, service.clean_question(get_json_object()))
    return success_response({"item": admin_question_data(question)}, "Soru güncellendi.")


@admin_bp.delete("/questions/<int:question_id>")
def delete_question(question_id):
    service.delete(db.get_or_404(Question, question_id))
    return success_response({"deleted": True}, "Soru silindi.")


# --- Etkinlikler ------------------------------------------------------------------

@admin_bp.get("/events")
def list_events():
    query = select(Event).order_by(Event.event_date.desc(), Event.id)
    if _search():
        query = query.where(Event.title.contains(_search(), autoescape=True))
    return success_response(paginate(query, event_data))


@admin_bp.post("/events")
def create_event():
    fields = service.clean_event(get_json_object())
    event = service.save(Event(created_by=current_user.id), fields)
    return success_response({"item": event_data(event)}, "Etkinlik eklendi.", 201)


@admin_bp.put("/events/<int:event_id>")
def update_event(event_id):
    event = db.get_or_404(Event, event_id)
    service.save(event, service.clean_event(get_json_object()))
    return success_response({"item": event_data(event)}, "Etkinlik güncellendi.")


@admin_bp.delete("/events/<int:event_id>")
def delete_event(event_id):
    service.delete(db.get_or_404(Event, event_id))
    return success_response({"deleted": True}, "Etkinlik silindi.")


# --- Geri bildirimler ---------------------------------------------------------------

@admin_bp.get("/feedback")
def list_feedback():
    query = (
        select(Feedback)
        .options(joinedload(Feedback.user))
        .order_by(Feedback.created_at.desc(), Feedback.id.desc())
    )
    status = request.args.get("status")
    if status in {"pending", "reviewed"}:
        query = query.filter_by(status=status)
    return success_response(paginate(query, feedback_data))


@admin_bp.patch("/feedback/<int:feedback_id>")
def update_feedback(feedback_id):
    feedback = db.get_or_404(Feedback, feedback_id)
    rules = {"status": choice_field("pending", "reviewed")}
    service.save(feedback, validate_fields(get_json_object(), rules))
    return success_response({"item": feedback_data(feedback)}, "Durum güncellendi.")
