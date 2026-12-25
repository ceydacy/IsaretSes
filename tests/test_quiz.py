"""Eğitimler, mini test, etkinlikler ve geri bildirim."""
from datetime import datetime

import pytest
from sqlalchemy import func, select

from backend.extensions import db
from backend.models import Attempt, Event, Feedback, Lesson, Question, User


@pytest.fixture
def content(clean_app, member):
    """3 sorulu yayında bir ders, bir taslak ders ve bir etkinlik."""
    with clean_app.app_context():
        owner = db.session.scalar(select(User))
        lesson = Lesson(title="Ders", content="Metin", creator=owner, is_published=True)
        for answer in "ABC":
            lesson.questions.append(Question(
                question_text="Soru?", option_a="1", option_b="2", option_c="3",
                option_d="4", correct_option=answer, explanation="gizli-aciklama",
            ))
        draft = Lesson(title="Taslak", content="Metin", creator=owner)
        event = Event(title="Buluşma", event_date=datetime(2027, 1, 15, 11), creator=owner)
        db.session.add_all([lesson, draft, event])
        db.session.commit()
        return {
            "lesson": lesson.id,
            "draft": draft.id,
            "event": event.id,
            "questions": [question.id for question in lesson.questions],
        }


def submit(client, content, answers):
    return client.post(
        f"/api/lessons/{content['lesson']}/submit", json={"answers": answers}
    )


def attempt_count(app):
    with app.app_context():
        return db.session.scalar(select(func.count(Attempt.id)))


# --- Eğitimler --------------------------------------------------------------

def test_only_published_lessons_are_visible(guest, content):
    lessons = guest.get("/api/lessons").json["data"]["lessons"]
    assert [lesson["title"] for lesson in lessons] == ["Ders"]
    detail = guest.get(f"/api/lessons/{content['lesson']}")
    assert detail.json["data"]["lesson"]["content"] == "Metin"
    assert guest.get(f"/api/lessons/{content['draft']}").status_code == 404


# --- Mini test --------------------------------------------------------------

def test_questions_do_not_reveal_answers(member, content):
    response = member.get(f"/api/lessons/{content['lesson']}/questions")
    assert len(response.json["data"]["questions"]) == 3
    assert "correct_option" not in response.text
    assert "gizli-aciklama" not in response.text


def test_quiz_needs_login(clean_app, guest, content):
    assert guest.get(f"/api/lessons/{content['lesson']}/questions").status_code == 401
    assert submit(guest, content, {}).status_code == 401
    assert guest.get("/api/attempts/me").status_code == 401
    assert attempt_count(clean_app) == 0


@pytest.mark.parametrize(("options", "correct", "score"), [
    ("ABC", 3, 100.0), ("ABD", 2, 66.67), ("ADD", 1, 33.33), ("DDD", 0, 0.0),
])
def test_score_is_calculated_by_server(member, content, options, correct, score):
    answers = {str(i): o for i, o in zip(content["questions"], options)}
    response = member.post(
        f"/api/lessons/{content['lesson']}/submit",
        json={"answers": answers, "score": 100, "correct_answers": 3},
    )
    assert response.status_code == 201
    data = response.json["data"]
    assert (data["correct_answers"], data["score"]) == (correct, score)
    assert [r["correct_option"] for r in data["results"]] == ["A", "B", "C"]
    history = member.get("/api/attempts/me").json["data"]["items"]
    assert [(item["score"], item["lesson_title"]) for item in history] == [(score, "Ders")]


def test_blank_answers_count_as_wrong(member, content):
    data = submit(member, content, {}).json["data"]
    assert (data["correct_answers"], data["total_questions"]) == (0, 3)


@pytest.mark.parametrize("answers", [
    None, [], "A", {"999999": "A"}, {"abc": "A"}, {"FIRST": "E"}, {"FIRST": 1},
    {"FIRST": None},
])
def test_invalid_answers_are_rejected(clean_app, member, content, answers):
    if isinstance(answers, dict) and "FIRST" in answers:
        answers = {str(content["questions"][0]): answers["FIRST"]}
    assert submit(member, content, answers).status_code == 400
    assert attempt_count(clean_app) == 0


def test_draft_lesson_has_no_quiz(member, content):
    draft = content["draft"]
    assert member.get(f"/api/lessons/{draft}/questions").status_code == 404
    assert member.post(f"/api/lessons/{draft}/submit", json={}).status_code == 404


def test_history_shows_only_own_attempts(member, admin, content):
    submit(member, content, {})
    assert member.get("/api/attempts/me").json["data"]["total"] == 1
    assert admin.get("/api/attempts/me").json["data"]["total"] == 0


# --- Etkinlikler --------------------------------------------------------------

def test_events(guest, content):
    events = guest.get("/api/events").json["data"]["events"]
    assert events[0]["event_date"] == "2027-01-15T11:00:00Z"
    assert guest.get("/api/events?status=completed").json["data"]["events"] == []
    assert guest.get(f"/api/events/{content['event']}").status_code == 200
    assert guest.get("/api/events/999999").status_code == 404


# --- Geri bildirim --------------------------------------------------------------

def test_feedback_is_linked_to_member_or_anonymous(clean_app, member, guest):
    body = {"rating": 5, "comment": "Çok iyi", "status": "reviewed", "user_id": 1}
    assert member.post("/api/feedback", json=body).status_code == 201
    assert guest.post("/api/feedback", json={"rating": 3}).status_code == 201
    with clean_app.app_context():
        first, second = db.session.scalars(select(Feedback).order_by(Feedback.id))
        assert first.user.email == "uye@example.com" and first.status == "pending"
        assert second.user_id is None and second.comment is None


@pytest.mark.parametrize("body", [
    {}, {"rating": 0}, {"rating": 6}, {"rating": "5"}, {"rating": 4.5},
    {"rating": True}, {"rating": 5, "comment": "x" * 2001}, {"rating": 5, "comment": 1},
])
def test_invalid_feedback(guest, body):
    response = guest.post("/api/feedback", json=body)
    assert response.status_code == 400
    assert response.json["error_code"] == "VALIDATION_ERROR"
