"""Uygulama iskeleti, yapılandırma ve hata yönetimi."""
import pytest
from sqlalchemy.engine import make_url

from backend import config, create_app
from backend.extensions import db


def test_health_reports_database(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json["success"] is True
    assert response.json["data"] == {"application": "ok", "database": "ok"}


def test_home_page_opens(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "İşaretSes" in response.text


def test_unknown_api_address_returns_json(client):
    response = client.get("/api/yok")
    assert response.status_code == 404
    assert response.json["error_code"] == "NOT_FOUND"
    assert "Kayıt bulunamadı." in response.text  # Türkçe karakter kaçışsız


def test_wrong_method_returns_json(client):
    response = client.post("/api/health")
    assert response.status_code == 405
    assert response.json["error_code"] == "METHOD_NOT_ALLOWED"


@pytest.fixture
def offline_app(monkeypatch):
    """MySQL'in dinlemediği bir porta bağlanan uygulama."""
    monkeypatch.setenv("DB_PORT", "1")
    return create_app("testing")


def test_health_when_database_is_down(offline_app):
    response = offline_app.test_client().get("/api/health")
    assert response.status_code == 503
    assert response.json["error_code"] == "DATABASE_UNAVAILABLE"
    password = make_url(offline_app.config["SQLALCHEMY_DATABASE_URI"]).password
    assert password not in response.text


def test_database_error_inside_a_route(offline_app):
    @offline_app.get("/api/deneme")
    def route():
        db.session.execute(db.text("SELECT 1"))

    response = offline_app.test_client().get("/api/deneme")
    assert response.status_code == 503
    assert response.json["error_code"] == "DATABASE_UNAVAILABLE"


def test_unexpected_error_hides_details():
    app = create_app("testing")

    @app.get("/api/deneme")
    def route():
        raise ValueError("gizli-bilgi")

    response = app.test_client().get("/api/deneme")
    assert response.status_code == 500
    assert "gizli-bilgi" not in response.text


def test_csrf_blocks_post_without_token():
    app = create_app("testing")
    app.config["WTF_CSRF_ENABLED"] = True

    @app.post("/api/deneme")
    def route():
        return "ok"

    response = app.test_client().post("/api/deneme")
    assert response.status_code == 400
    assert response.json["error_code"] == "CSRF_ERROR"


def test_missing_secret_key_is_rejected(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "CHANGE_ME")
    with pytest.raises(config.ConfigError, match="SECRET_KEY"):
        create_app("development")


def test_tests_cannot_use_the_real_database(monkeypatch):
    monkeypatch.setenv("TEST_DB_NAME", "isaretses_db")
    with pytest.raises(config.ConfigError, match="_test"):
        create_app("testing")


def test_production_settings(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "x" * 64)
    monkeypatch.setenv("FLASK_DEBUG", "1")
    settings = config.get_config("production")
    assert settings["DEBUG"] is False
    assert settings["SESSION_COOKIE_SECURE"] is True
