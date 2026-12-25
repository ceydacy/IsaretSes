"""Yayınlanmış eğitim içerikleri."""
from flask import Blueprint
from sqlalchemy import select

from backend.extensions import db
from backend.models import Lesson
from backend.utils.responses import success_response
from backend.utils.serializers import lesson_data

lessons_bp = Blueprint("lessons", __name__, url_prefix="/api/lessons")


def published_lesson_or_404(lesson_id):
    return db.first_or_404(select(Lesson).filter_by(id=lesson_id, is_published=True))


@lessons_bp.get("")
def list_lessons():
    lessons = db.session.scalars(
        select(Lesson).filter_by(is_published=True).order_by(Lesson.id)
    )
    return success_response({"lessons": [lesson_data(lesson) for lesson in lessons]})


@lessons_bp.get("/<int:lesson_id>")
def get_lesson(lesson_id):
    lesson = published_lesson_or_404(lesson_id)
    return success_response({"lesson": lesson_data(lesson, include_content=True)})
