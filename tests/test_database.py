"""Tablolar, kısıtlar ve ilişkiler (gerçek MySQL)."""
import json
from datetime import datetime

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import func, inspect, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from backend.cli import seed_demo_data
from backend.config import BASE_DIR
from backend.extensions import db
from backend.models import Attempt, Event, Feedback, Lesson, Question, Sign, User

TABLES = {"users", "signs", "lessons", "questions", "attempts", "events", "feedback"}


def make_question(lesson, **values):
    defaults = dict(
        lesson=lesson, question_text="Soru?", option_a="1", option_b="2",
        option_c="3", option_d="4", correct_option="A",
    )
    return Question(**{**defaults, **values})


def make_attempt(user, lesson, **values):
    defaults = dict(
        user_id=user.id, lesson_id=lesson.id,
        total_questions=4, correct_answers=3, score=75,
    )
    return Attempt(**{**defaults, **values})


def assert_rejected(session, record):
    session.add(record)
    with pytest.raises(DBAPIError):
        session.commit()
    session.rollback()


# --- Şema ---------------------------------------------------------------

def test_all_tables_exist(app, session):
    assert set(inspect(db.engine).get_table_names()) == TABLES | {"alembic_version"}


def test_schema_sql_matches_migrations(app, schemas):
    assert set(schemas["schema.sql"]) == TABLES
    assert schemas["schema.sql"] == schemas["migrations"]


def test_models_match_migrations(app, session):
    with db.engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"compare_type": True})
        assert compare_metadata(context, db.metadata) == []


def test_tables_use_innodb_and_turkish_utf8mb4(session):
    rows = session.execute(text(
        "SELECT engine, table_collation FROM information_schema.tables "
        "WHERE table_schema = DATABASE() AND table_name <> 'alembic_version'"
    )).all()
    assert set(map(tuple, rows)) == {("InnoDB", "utf8mb4_turkish_ci")}


# --- Kullanıcılar ----------------------------------------------------------

def test_password_is_hashed(user):
    assert "guvenli-test-parolasi" not in user.password_hash
    assert user.check_password("guvenli-test-parolasi")
    assert not user.check_password("yanlis")


def test_new_user_defaults(user):
    assert user.role == "user"
    assert user.is_active is True
    assert user.created_at is not None


@pytest.mark.parametrize("email", ["test@example.com", "TEST@EXAMPLE.COM"])
def test_duplicate_email_is_rejected(session, user, email):
    session.add(User(full_name="Diğer", email=email, password_hash="x"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_duplicate_email_is_rejected_by_mysql_itself(session, user):
    # Model katmanını atlayarak büyük/küçük harf kuralını veritabanında dene.
    with pytest.raises(IntegrityError):
        session.execute(text(
            "INSERT INTO users (full_name, email, password_hash) "
            "VALUES ('Diğer', 'TEST@EXAMPLE.COM', 'x')"
        ))


def test_unknown_role_is_rejected(session):
    assert_rejected(
        session,
        User(full_name="A", email="a@example.com", password_hash="x", role="root"),
    )


def test_updated_at_changes_on_update(session, user):
    session.execute(text("UPDATE users SET updated_at = '2020-01-01'"))
    session.commit()
    user.full_name = "Yeni Ad"
    session.commit()
    assert user.updated_at.year > 2020


# --- Türkçe karakterler -----------------------------------------------------

def test_turkish_characters_round_trip(session):
    word = "ığüşöç İĞÜŞÖÇ 🤟"
    session.add(Sign(word=word, category="genel"))
    session.commit()
    session.expire_all()
    assert session.scalar(select(Sign.word)) == word


@pytest.mark.parametrize(
    ("search", "found"), [("IŞIK", True), ("ışık", True), ("işik", False)]
)
def test_turkish_case_insensitive_search(session, search, found):
    session.add(Sign(word="Işık", category="genel"))
    session.commit()
    match = session.scalar(select(Sign).where(Sign.word == search))
    assert (match is not None) is found


# --- Geçersiz değerler ---------------------------------------------------------

@pytest.mark.parametrize("rating", [0, 6, -1, None])
def test_invalid_rating_is_rejected(session, rating):
    assert_rejected(session, Feedback(rating=rating))


@pytest.mark.parametrize("rating", [1, 5])
def test_valid_anonymous_feedback(session, rating):
    feedback = Feedback(rating=rating)
    session.add(feedback)
    session.commit()
    assert feedback.user_id is None
    assert feedback.status == "pending"


@pytest.mark.parametrize("values", [
    {"score": 101}, {"score": -1}, {"correct_answers": 5}, {"total_questions": 0},
])
def test_invalid_attempt_is_rejected(session, user, lesson, values):
    assert_rejected(session, make_attempt(user, lesson, **values))


def test_attempt_for_missing_user_is_rejected(session, user, lesson):
    assert_rejected(session, make_attempt(user, lesson, user_id=999_999))


def test_invalid_correct_option_is_rejected(session, lesson):
    assert_rejected(session, make_question(lesson, correct_option="E"))


def test_recognizable_sign_needs_model_label(session):
    assert_rejected(session, Sign(word="Su", category="ihtiyac", is_recognizable=True))


def test_same_word_only_once_per_category(session):
    session.add(Sign(word="Yüz", category="sayilar"))
    session.add(Sign(word="Yüz", category="vucut"))
    session.commit()
    assert_rejected(session, Sign(word="Yüz", category="vucut"))


# --- Silme kuralları -----------------------------------------------------------

def test_deleting_user_removes_attempts_and_anonymizes_feedback(session, user, lesson):
    student = User(full_name="Öğrenci", email="ogrenci@example.com", password_hash="x")
    session.add(student)
    session.flush()
    session.add_all([
        make_attempt(student, lesson),
        Feedback(user_id=student.id, rating=4),
    ])
    session.commit()
    session.delete(student)
    session.commit()
    assert session.scalar(select(func.count(Attempt.id))) == 0
    assert session.scalar(select(Feedback)).user_id is None


def test_user_with_lessons_cannot_be_deleted(session, user, lesson):
    session.delete(user)
    with pytest.raises(IntegrityError):
        session.commit()


def test_user_with_events_cannot_be_deleted(session, user):
    session.add(Event(title="E", event_date=datetime(2027, 1, 1), creator=user))
    session.commit()
    session.delete(user)
    with pytest.raises(IntegrityError):
        session.commit()


def test_deleting_lesson_removes_questions(session, lesson):
    session.add(make_question(lesson))
    session.commit()
    session.delete(lesson)
    session.commit()
    assert session.scalar(select(func.count(Question.id))) == 0


def test_lesson_with_attempts_cannot_be_deleted(session, user, lesson):
    session.add(make_attempt(user, lesson))
    session.commit()
    session.delete(lesson)
    with pytest.raises(IntegrityError):
        session.commit()


def test_deleting_sign_keeps_question(session, lesson):
    sign = Sign(word="Merhaba", category="selamlasma")
    session.add(make_question(lesson, sign=sign))
    session.commit()
    session.delete(sign)
    session.commit()
    assert session.scalar(select(Question)).sign_id is None


# --- Demo verisi ----------------------------------------------------------------

def test_seed_is_repeatable_and_marked_as_demo(session):
    assert seed_demo_data() == 28  # 23 kelime, 1 ders, 3 soru, 1 etkinlik
    assert seed_demo_data() == 0
    assert all(s.description.startswith("[DEMO]") for s in session.scalars(select(Sign)))
    assert not session.scalar(select(Lesson)).is_published
    assert session.scalar(select(Event)).status == "planned"
    owner = session.scalar(select(User))
    assert owner.role == "user" and not owner.is_active


def test_dictionary_marks_exactly_the_words_of_the_model(session):
    labels = json.loads(
        (BASE_DIR / "ai/results/improved_2026-12-25/labels.json").read_text("utf-8")
    )
    seed_demo_data()
    signs = session.scalars(select(Sign).filter_by(is_recognizable=True)).all()
    assert sorted(sign.model_label for sign in signs) == sorted(labels)


def test_seed_completes_missing_model_label(session):
    session.add(Sign(word="Evet", category="genel", description="Elle yazıldı"))
    session.commit()
    seed_demo_data()
    sign = session.scalar(select(Sign).filter_by(word="Evet"))
    assert (sign.model_label, sign.description) == ("Evet", "Elle yazıldı")
