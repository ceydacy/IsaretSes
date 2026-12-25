"""Modelleri API yanıtlarına çevirir. Yalnızca gereken alanlar gönderilir."""


def iso_utc(value):
    """Veritabanındaki UTC tarihi, saat dilimi belli olacak şekilde yazar."""
    return value.isoformat() + "Z" if value else None


def user_data(user):
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
    }


def admin_user_data(user):
    return {
        **user_data(user),
        "is_active": user.is_active,
        "created_at": iso_utc(user.created_at),
    }


def sign_data(sign):
    return {
        "id": sign.id,
        "word": sign.word,
        "category": sign.category,
        "description": sign.description or "",
        "media_url": sign.media_url,
        "is_recognizable": sign.is_recognizable,
        "source_url": sign.source_url,
        "license_info": sign.license_info,
    }


def admin_sign_data(sign):
    return {
        **sign_data(sign),
        "model_label": sign.model_label,
        "is_active": sign.is_active,
    }


def lesson_data(lesson, include_content=False):
    data = {
        "id": lesson.id,
        "title": lesson.title,
        "description": lesson.description or "",
        "difficulty": lesson.difficulty,
        "media_url": lesson.media_url,
    }
    if include_content:
        data["content"] = lesson.content
    return data


def admin_lesson_data(lesson):
    return {**lesson_data(lesson, True), "is_published": lesson.is_published}


def question_data(question):
    """Doğru cevap ve açıklama bilerek eklenmez."""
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


def admin_question_data(question):
    return {
        "id": question.id,
        "lesson_id": question.lesson_id,
        "sign_id": question.sign_id,
        "question_text": question.question_text,
        "option_a": question.option_a,
        "option_b": question.option_b,
        "option_c": question.option_c,
        "option_d": question.option_d,
        "correct_option": question.correct_option,
        "explanation": question.explanation,
    }


def attempt_data(attempt):
    return {
        "id": attempt.id,
        "lesson_id": attempt.lesson_id,
        "lesson_title": attempt.lesson.title,
        "total_questions": attempt.total_questions,
        "correct_answers": attempt.correct_answers,
        "score": float(attempt.score),
        "completed_at": iso_utc(attempt.completed_at),
    }


def event_data(event):
    return {
        "id": event.id,
        "title": event.title,
        "description": event.description or "",
        "location": event.location or "",
        "event_date": iso_utc(event.event_date),
        "status": event.status,
    }


def feedback_data(feedback):
    return {
        "id": feedback.id,
        "user": feedback.user.full_name if feedback.user else None,
        "rating": feedback.rating,
        "comment": feedback.comment or "",
        "status": feedback.status,
        "created_at": iso_utc(feedback.created_at),
    }
