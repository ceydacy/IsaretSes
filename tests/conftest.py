"""Testler gerçek MySQL üzerinde, ayrı isaretses_test veritabanında çalışır."""
import re

import pytest
from flask_migrate import upgrade
from sqlalchemy import inspect, text

from backend import create_app
from backend.config import BASE_DIR
from backend.extensions import db, limiter
from backend.models import Lesson, User
from backend.services.auth_service import create_user


def _drop_all_tables(connection):
    connection.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
    for table in inspect(connection).get_table_names():
        connection.execute(text(f"DROP TABLE `{table}`"))
    connection.execute(text("SET FOREIGN_KEY_CHECKS = 1"))


def _table_definitions(connection):
    return {
        table: connection.execute(text(f"SHOW CREATE TABLE `{table}`")).one()[1]
        for table in inspect(connection).get_table_names()
        if table != "alembic_version"
    }


@pytest.fixture(scope="session")
def schemas():
    """schema.sql ve migration'ların ürettiği tablo tanımları."""
    return {}


@pytest.fixture(scope="session")
def app(schemas):
    app = create_app("testing")
    with app.app_context():
        sql = (BASE_DIR / "database" / "schema.sql").read_text(encoding="utf-8")
        sql = re.sub(r"^\s*--.*$", "", sql, flags=re.MULTILINE)
        with db.engine.begin() as connection:
            _drop_all_tables(connection)
            for statement in filter(None, map(str.strip, sql.split(";"))):
                if not statement.upper().startswith("USE "):
                    connection.exec_driver_sql(statement)
            schemas["schema.sql"] = _table_definitions(connection)
            _drop_all_tables(connection)
        upgrade(directory=str(BASE_DIR / "migrations"))
        with db.engine.connect() as connection:
            schemas["migrations"] = _table_definitions(connection)
    return app


@pytest.fixture
def session(app):
    """Her testten sonra bütün tabloları boşaltır."""
    with app.app_context():
        yield db.session
        _empty_tables()


def _empty_tables():
    db.session.rollback()
    for table in reversed(db.metadata.sorted_tables):
        db.session.execute(table.delete())
    db.session.commit()


@pytest.fixture
def clean_app(app):
    """Birden çok istek atan testler için.

    session fixture'ından farklı olarak app context açık kalmaz. Açık kalsaydı
    Flask-Login'in önbelleği istekler arasında taşınır, testler yanıltıcı olurdu.
    """
    limiter.reset()
    yield app
    limiter.reset()
    with app.app_context():
        _empty_tables()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def user(session):
    user = User(full_name="Test Kullanıcı", email="test@example.com")
    user.set_password("guvenli-test-parolasi")
    session.add(user)
    session.commit()
    return user


@pytest.fixture
def lesson(session, user):
    lesson = Lesson(title="Test dersi", content="İçerik", creator=user)
    session.add(lesson)
    session.commit()
    return lesson


PASSWORD = "guvenli-test-parolasi"


@pytest.fixture
def guest(clean_app):
    return clean_app.test_client()


def _logged_in_client(app, email, role):
    with app.app_context():
        create_user("Test Kişi", email, PASSWORD, role=role)
    client = app.test_client()
    response = client.post(
        "/api/auth/login", json={"email": email, "password": PASSWORD}
    )
    assert response.status_code == 200
    return client


@pytest.fixture
def member(clean_app):
    return _logged_in_client(clean_app, "uye@example.com", "user")


@pytest.fixture
def admin(clean_app):
    return _logged_in_client(clean_app, "yonetici@example.com", "admin")
