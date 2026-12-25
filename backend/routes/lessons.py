"""Eğitim ve dersler API uç noktaları."""
from flask import Blueprint

from backend.models.lesson import Lesson
from backend.utils.exceptions import ApiError
from backend.utils.responses import success_response

lessons_bp = Blueprint("lessons", __name__, url_prefix="/api/lessons")


def _serialize_lesson(lesson, include_content=False):
    data = {
        "id": lesson.id,
        "title": lesson.title,
        "description": lesson.description or "",
        "difficulty": getattr(lesson, "difficulty", "beginner"),
        "media_url": getattr(lesson, "media_url", None),
    }
    if include_content:
        data["content"] = lesson.content
    return data


@lessons_bp.get("")
def list_lessons():
    lessons = (
        Lesson.query.filter(Lesson.is_published.is_(True))
        .order_by(Lesson.id.asc())
        .all()
    )
    return success_response(data={"lessons": [_serialize_lesson(l) for l in lessons]})


@lessons_bp.get("/<int:lesson_id>")
def get_lesson(lesson_id):
    lesson = Lesson.query.filter(
        Lesson.id == lesson_id, Lesson.is_published.is_(True)
    ).first()
    if not lesson:
        raise ApiError("Ders bulunamadı.", "NOT_FOUND", 404)
    return success_response(data={"lesson": _serialize_lesson(lesson, include_content=True)})