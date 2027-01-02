"""E-postayla parola yenileme."""
import re
import time

import pytest
from itsdangerous import TimestampSigner
from sqlalchemy import select

from backend import config as config_module
from backend.config import ConfigError, get_config
from backend.extensions import db
from backend.models import User
from backend.services import mail_service
from backend.services.auth_service import create_user

EMAIL = "ayse@example.com"
OLD, NEW = "guvenli-test-parolasi", "yepyeni-parola"
SETTINGS = {"host": "smtp.example.com", "port": 587, "username": "u@example.com",
            "password": "gizli-smtp", "sender": "u@example.com"}


@pytest.fixture
def account(clean_app):
    with clean_app.app_context():
        create_user("Ayşe Işık", EMAIL, OLD)


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(
        "backend.services.auth_service.send_mail",
        lambda to, subject, body: sent.append((to, body)),
    )
    return sent


def forgot(client, email=EMAIL, **options):
    return client.post("/api/auth/forgot-password", json={"email": email}, **options)


def reset(client, token, password=NEW, **extra):
    return client.post(
        "/api/auth/reset-password", json={"token": token, "password": password, **extra}
    )


def login(client, password):
    return client.post("/api/auth/login", json={"email": EMAIL, "password": password})


def get_token(client, outbox):
    assert forgot(client).status_code == 200
    return re.search(r"/reset-password#token=(\S+)", outbox[-1][1]).group(1)


def test_reset_flow_is_single_use_and_closes_other_sessions(
    clean_app, guest, account, outbox
):
    other = clean_app.test_client()
    assert login(other, OLD).status_code == 200
    token = get_token(guest, outbox)
    unused = get_token(guest, outbox)
    assert outbox[0][0] == EMAIL

    response = reset(guest, token, password_confirm=NEW)
    assert response.status_code == 200
    assert response.json["data"]["csrf_token"]
    assert guest.get("/api/auth/me").status_code == 200
    assert other.get("/api/auth/me").status_code == 401
    assert login(other, OLD).status_code == 401
    assert login(other, NEW).status_code == 200
    # Hem kullanılan hem de bekleyen diğer bağlantı artık geçersizdir.
    for spent in (token, unused):
        assert reset(guest, spent, "baska-parola").json["error_code"] == "INVALID_RESET_TOKEN"


def test_unknown_and_inactive_accounts_look_the_same(clean_app, guest, account, outbox):
    known = forgot(guest)
    unknown = forgot(guest, "yok@example.com")
    with clean_app.app_context():
        db.session.scalar(select(User)).is_active = False
        db.session.commit()
    inactive = forgot(guest)
    assert known.status_code == unknown.status_code == inactive.status_code == 200
    assert known.json == unknown.json == inactive.json
    assert len(outbox) == 1


def test_link_of_a_deactivated_account_does_not_work(clean_app, guest, account, outbox):
    token = get_token(guest, outbox)
    with clean_app.app_context():
        db.session.scalar(select(User)).is_active = False
        db.session.commit()
    assert reset(guest, token).status_code == 400


def test_link_expires_after_thirty_minutes(guest, account, outbox, monkeypatch):
    token = get_token(guest, outbox)
    now = int(time.time())
    monkeypatch.setattr(TimestampSigner, "get_timestamp", lambda self: now + 31 * 60)
    assert reset(guest, token).json["error_code"] == "INVALID_RESET_TOKEN"
    monkeypatch.setattr(TimestampSigner, "get_timestamp", lambda self: now + 29 * 60)
    assert reset(guest, token).status_code == 200


@pytest.mark.parametrize("token", [None, "", 5, ["x"], "sahte", "1:abc", "a.b.c", "é"])
def test_invalid_token(guest, account, token):
    response = reset(guest, token)
    assert (response.status_code, response.json["error_code"]) == (400, "INVALID_RESET_TOKEN")


def test_session_cookie_cannot_be_used_as_a_reset_token(guest, account):
    login(guest, OLD)
    assert reset(guest, guest.get_cookie("session").value).status_code == 400


@pytest.mark.parametrize(("body", "field"), [
    ({"password": "kisa"}, "password"),
    ({"password": NEW, "password_confirm": "farkli"}, "password_confirm"),
])
def test_bad_password_keeps_the_link_usable(guest, account, outbox, body, field):
    token = get_token(guest, outbox)
    response = reset(guest, token, **body)
    assert response.status_code == 400
    assert list(response.json["data"]["fields"]) == [field]
    assert reset(guest, token).status_code == 200


@pytest.mark.parametrize("email", [None, "", "gecersiz", ["a@b.co"], "a@b.co\nBcc: c@d.co"])
def test_forgot_rejects_invalid_email(guest, outbox, email):
    response = forgot(guest, email)
    assert response.status_code == 400
    assert list(response.json["data"]["fields"]) == ["email"]
    assert outbox == []


def test_requests_are_limited_for_unknown_addresses_too(guest, outbox):
    for email in ("yok@example.com", "baska@example.com"):
        assert [forgot(guest, email).status_code for _ in range(4)] == [200] * 3 + [429]


def test_user_locked_out_by_wrong_passwords_can_continue(guest, account, outbox):
    for _ in range(5):
        login(guest, "yanlis-parola")
    assert login(guest, OLD).status_code == 429
    assert reset(guest, get_token(guest, outbox)).status_code == 200
    assert guest.get("/api/auth/me").status_code == 200


# --- E-posta ------------------------------------------------------------------

def test_mail_link_ignores_the_host_header(clean_app, guest, account, outbox, monkeypatch):
    monkeypatch.setitem(clean_app.config, "MAIL", SETTINGS)
    monkeypatch.setitem(clean_app.config, "PUBLIC_URL", "https://isaretses.example")
    forgot(guest, headers={"Host": "kotu.example"})
    assert "https://isaretses.example/reset-password#token=" in outbox[0][1]
    assert "kotu.example" not in outbox[0][1]


def test_production_without_mail_says_so_for_everyone(clean_app, guest, account, outbox, monkeypatch):
    monkeypatch.setitem(clean_app.config, "ENV_NAME", "production")
    known, unknown = forgot(guest), forgot(guest, "yok@example.com")
    assert known.status_code == unknown.status_code == 503
    assert known.json == unknown.json
    assert outbox == []


def test_mail_uses_tls_before_login(monkeypatch):
    calls = []

    class FakeSMTP:
        def __init__(self, host, port, timeout): calls.append((host, port))
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def starttls(self, context): calls.append("tls")
        def login(self, username, password): calls.append("login")
        def send_message(self, message): calls.append(message["To"])

    monkeypatch.setattr(mail_service.smtplib, "SMTP", FakeSMTP)
    mail_service._deliver(SETTINGS, {"To": EMAIL})
    assert calls == [("smtp.example.com", 587), "tls", "login", EMAIL]


def test_mail_failure_does_not_log_secrets(monkeypatch):
    logs = []

    class Logger:
        def error(self, text, *args): logs.append(text % args)

    def fail(*args):
        raise OSError(f"{EMAIL} gizli-smtp")

    monkeypatch.setattr(mail_service, "_deliver", fail)
    mail_service._deliver_safely(SETTINGS, None, Logger())
    assert logs == ["E-posta gönderilemedi: OSError"]


@pytest.fixture
def mail_env(monkeypatch):
    monkeypatch.setattr(config_module, "load_dotenv", lambda path: None)
    for name, value in {
        "SECRET_KEY": "x", "DB_USER": "x", "DB_PASSWORD": "x",
        "MAIL_HOST": "smtp.example.com", "MAIL_PORT": "", "MAIL_USERNAME": "u@example.com",
        "MAIL_PASSWORD": "gizli-smtp", "MAIL_FROM": "", "PUBLIC_URL": "https://a.example/",
    }.items():
        monkeypatch.setenv(name, value)
    return monkeypatch


def test_mail_configuration(mail_env):
    config = get_config("development")
    assert config["MAIL"] == SETTINGS
    assert config["PUBLIC_URL"] == "https://a.example"
    assert get_config("testing")["MAIL"] is None
    mail_env.setenv("MAIL_HOST", "")
    mail_env.setenv("PUBLIC_URL", "")
    assert get_config("development")["MAIL"] is None


@pytest.mark.parametrize(("name", "value"), [
    ("MAIL_PASSWORD", ""), ("MAIL_PORT", "abc"), ("PUBLIC_URL", ""), ("PUBLIC_URL", "a.example"),
])
def test_incomplete_mail_configuration_is_reported(mail_env, name, value):
    mail_env.setenv(name, value)
    with pytest.raises(ConfigError, match=name):
        get_config("development")
