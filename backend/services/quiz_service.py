"""Mini test puanlama. Puan yalnızca burada, sunucuda hesaplanır."""
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select

from backend.extensions import db
from backend.models import Attempt, Question
from backend.utils.exceptions import ApiError, ValidationError

OPTIONS = {"A", "B", "C", "D"}


def lesson_questions(lesson):
    return db.session.scalars(
        select(Question).filter_by(lesson_id=lesson.id).order_by(Question.id)
    ).all()


def _clean_answers(raw_answers, questions):
    """{"12": "a"} biçimindeki cevapları {12: "A"} biçimine çevirir."""
    if not isinstance(raw_answers, dict):
        raise ValidationError({"answers": "Cevaplar bir JSON nesnesi olmalıdır."})
    question_ids = {str(question.id): question.id for question in questions}
    answers = {}
    for key, option in raw_answers.items():
        if key not in question_ids:
            raise ValidationError({"answers": "Bu derse ait olmayan bir soru var."})
        option = option.strip().upper() if isinstance(option, str) else ""
        if option not in OPTIONS:
            raise ValidationError({"answers": "Cevaplar A, B, C veya D olmalıdır."})
        answers[question_ids[key]] = option
    return answers


def submit_quiz(user, lesson, raw_answers):
    """Cevapları puanlar, sonucu kaydeder. Boş bırakılan soru yanlış sayılır."""
    questions = lesson_questions(lesson)
    if not questions:
        raise ApiError("Bu derse ait soru bulunamadı.", "NOT_FOUND", 404)
    answers = _clean_answers(raw_answers, questions)

    results = [
        {
            "question_id": question.id,
            "selected": answers.get(question.id),
            "correct_option": question.correct_option,
            "is_correct": answers.get(question.id) == question.correct_option,
            "explanation": question.explanation or "",
        }
        for question in questions
    ]
    correct = sum(result["is_correct"] for result in results)
    score = (Decimal(correct) * 100 / len(questions)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    attempt = Attempt(
        user_id=user.id,
        lesson_id=lesson.id,
        total_questions=len(questions),
        correct_answers=correct,
        score=score,
    )
    db.session.add(attempt)
    db.session.commit()
    return attempt, results
