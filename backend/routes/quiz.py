"""Quiz soruları ve deneme kayıtları API uç noktaları."""
from decimal import Decimal, ROUND_HALF_UP
from flask import Blueprint, session

from backend.extensions import db
from backend.models.attempt import Attempt
from backend.models.lesson import Lesson
from backend.models.question import Question
from backend.utils.exceptions import ApiError, ValidationError
from backend.utils.responses import success_response
from backend.utils.validators import get_json_object

quiz_bp = Blueprint("quiz", __name__, url_prefix="/api/quiz")

VALID_OPTIONS = {"A", "B", "C", "D"}


def _serialize_question(question):
    return {
        "id": question.id,
        "lesson_id": question.lesson_id,
        "sign_id": question.sign_id,
        "question_text": question.question_text,
        "options": {
            "A": question.option_a,
            "B": question.option_b,
            "C": question.option_c,
            "D": question.option_d,
        },
    }


@quiz_bp.get("/<int:lesson_id>")
def get_quiz_questions(lesson_id):
    lesson = Lesson.query.filter(
        Lesson.id == lesson_id, Lesson.is_published.is_(True)
    ).first()
    if not lesson:
        raise ApiError("Ders bulunamadı.", "NOT_FOUND", 404)

    questions = (
        Question.query.filter(Question.lesson_id == lesson_id)
        .order_by(Question.id.asc())
        .all()
    )
    return success_response(
        data={
            "lesson_id": lesson.id,
            "questions": [_serialize_question(q) for q in questions],
        }
    )


@quiz_bp.post("/<int:lesson_id>/submit")
def submit_quiz(lesson_id):
    user_id = session.get("user_id")
    if not user_id:
        raise ApiError("Quiz göndermek için giriş yapmalısınız.", "UNAUTHORIZED", 401)

    lesson = Lesson.query.filter(
        Lesson.id == lesson_id, Lesson.is_published.is_(True)
    ).first()
    if not lesson:
        raise ApiError("Ders bulunamadı.", "NOT_FOUND", 404)

    questions = (
        Question.query.filter(Question.lesson_id == lesson_id)
        .order_by(Question.id.asc())
        .all()
    )
    if not questions:
        raise ApiError("Bu derse ait quiz sorusu bulunamadı.", "NOT_FOUND", 404)

    payload = get_json_object()
    raw_answers = payload.get("answers")
    if not isinstance(raw_answers, dict):
        raise ValidationError("'answers' alanı nesne (JSON object) olmalıdır.")

    normalized_answers = {}
    for q_id_raw, opt_raw in raw_answers.items():
        try:
            q_id = int(q_id_raw)
        except (TypeError, ValueError):
            raise ValidationError("Geçersiz soru kimliği.")
        opt = str(opt_raw or "").strip().upper()
        if opt not in VALID_OPTIONS:
            raise ValidationError("Cevaplar A, B, C veya D olmalıdır.")
        normalized_answers[q_id] = opt

    total_questions = len(questions)
    correct_answers = 0
    results = []

    for question in questions:
        selected = normalized_answers.get(question.id)
        expected = str(question.correct_option or "").strip().upper()
        is_correct = selected == expected
        if is_correct:
            correct_answers += 1
        results.append(
            {
                "question_id": question.id,
                "selected": selected,
                "correct_option": expected,
                "is_correct": is_correct,
                "explanation": question.explanation or "",
            }
        )

    score_value = (
        Decimal(correct_answers) * Decimal("100") / Decimal(total_questions)
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    attempt = Attempt(
        user_id=user_id,
        lesson_id=lesson.id,
        total_questions=total_questions,
        correct_answers=correct_answers,
        score=score_value,
    )
    db.session.add(attempt)
    db.session.commit()

    return success_response(
        data={
            "attempt_id": attempt.id,
            "lesson_id": lesson.id,
            "total_questions": total_questions,
            "correct_answers": correct_answers,
            "score": float(score_value),
            "results": results,
        },
        message="Quiz değerlendirildi.",
        status=201,
    )