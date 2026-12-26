"""Mini testler. Yalnızca giriş yapan kullanıcılar katılabilir.

/api/quiz/... adresleri /api/lessons/... adresleriyle aynı yanıtı verir.
"""
from flask import Blueprint
from flask_login import current_user, login_required
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from backend.extensions import limiter
from backend.models import Attempt
from backend.routes.lessons import published_lesson_or_404
from backend.services.quiz_service import lesson_questions, submit_quiz
from backend.utils.pagination import paginate
from backend.utils.responses import success_response
from backend.utils.serializers import attempt_data, question_data
from backend.utils.validators import get_json_object

quiz_bp = Blueprint("quiz", __name__)


@quiz_bp.get("/api/lessons/<int:lesson_id>/questions")
@quiz_bp.get("/api/quiz/<int:lesson_id>")
@login_required
def get_questions(lesson_id):
    lesson = published_lesson_or_404(lesson_id)
    return success_response({
        "lesson_id": lesson.id,
        "lesson_title": lesson.title,
        "questions": [question_data(item) for item in lesson_questions(lesson)],
    })


@quiz_bp.post("/api/lessons/<int:lesson_id>/submit")
@quiz_bp.post("/api/quiz/<int:lesson_id>/submit")
@limiter.limit("30 per minute")
@login_required
def submit(lesson_id):
    lesson = published_lesson_or_404(lesson_id)
    attempt, results = submit_quiz(
        current_user, lesson, get_json_object().get("answers")
    )
    return success_response(
        {**attempt_data(attempt), "results": results}, "Test değerlendirildi.", 201
    )


@quiz_bp.get("/api/attempts/me")
@login_required
def my_attempts():
    query = (
        select(Attempt)
        .filter_by(user_id=current_user.id)
        .options(joinedload(Attempt.lesson))
        .order_by(Attempt.completed_at.desc(), Attempt.id.desc())
    )
    return success_response(paginate(query, attempt_data))
