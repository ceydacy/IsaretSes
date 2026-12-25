"""Kayıt, giriş, çıkış, yetkilendirme ve ilgili güvenlik kontrolleri."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from backend import create_app
from backend.extensions import db, limiter
from backend.models import User
from backend.services.auth_service import create_user

PASSWORD = "guvenli-test-parolasi"
FORM = {
    "full_name": "Ayşe Işık",
    "email": "ayse@example.com",
    "password": PASSWORD,
    "password_confirm": PASSWORD,
}


@pytest.fixture
def client(clean_app):
    return clean_app.test_client()


@pytest.fixture
def account(clean_app):
    with clean_app.app_context():
        create_user("Ayşe Işık", "ayse@example.com", PASSWORD)


def login(client, email="ayse@example.com", password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def change_user(app, **values):
    with app.app_context():
        user = db.session.scalar(select(User))
        for name, value in values.items():
            setattr(user, name, value)
        db.session.commit()


# --- Kayıt ---------------------------------------------------------------

def test_register_creates_user_with_hashed_password(clean_app, client):
    response = client.post("/api/auth/register", json=FORM)
    assert response.status_code == 201
    assert response.json["data"]["user"]["full_name"] == "Ayşe Işık"
    assert "password" not in response.text
    with clean_app.app_context():
        user = db.session.scalar(select(User))
        assert user.password_hash != PASSWORD and user.check_password(PASSWORD)


def test_register_ignores_role_and_status_fields(clean_app, client):
    response = client.post(
        "/api/auth/register", json={**FORM, "role": "admin", "id": 99}
    )
    assert response.status_code == 201
    assert response.json["data"]["user"]["role"] == "user"
    with clean_app.app_context():
        assert db.session.scalar(select(User.role)) == "user"


def test_register_does_not_log_in(client):
    client.post("/api/auth/register", json=FORM)
    assert client.get("/api/auth/me").status_code == 401


@pytest.mark.parametrize("email", ["ayse@example.com", " AYSE@Example.com "])
def test_register_duplicate_email(client, account, email):
    response = client.post("/api/auth/register", json={**FORM, "email": email})
    assert response.status_code == 409
    assert response.json["error_code"] == "EMAIL_ALREADY_EXISTS"


@pytest.mark.parametrize(("field", "value"), [
    ("full_name", "A"),
    ("full_name", "   "),
    ("full_name", "x" * 101),
    ("full_name", "<script>alert(1)</script>"),
    ("full_name", 123),
    ("full_name", None),
    ("email", "gecersiz"),
    ("email", "a@b"),
    ("email", "a b@example.com"),
    ("email", "a..b@example.com"),
    ("email", "a@example.com\nBcc: b@example.com"),
    ("email", "x" * 250 + "@example.com"),
    ("email", ["a@example.com"]),
    ("password", "kisa"),
    ("password", " " * 10),
    ("password", "x" * 129),
    ("password", 12345678),
    ("password_confirm", "farkli-parola"),
])
def test_register_invalid_field(client, field, value):
    response = client.post("/api/auth/register", json={**FORM, field: value})
    assert response.status_code == 400
    assert response.json["error_code"] == "VALIDATION_ERROR"
    assert list(response.json["data"]["fields"]) == [field]


def test_register_reports_all_missing_fields(client):
    response = client.post("/api/auth/register", json={})
    assert set(response.json["data"]["fields"]) == {"full_name", "email", "password"}


@pytest.mark.parametrize(("options", "status"), [
    ({"json": ["liste"]}, 400),
    ({"data": "{bozuk", "content_type": "application/json"}, 400),
    ({"data": {"email": "a@example.com"}}, 415),
])
def test_register_rejects_non_json_object(client, options, status):
    response = client.post("/api/auth/register", **options)
    assert response.status_code == status
    assert response.json["success"] is False


# --- Giriş ve çıkış ---------------------------------------------------------

def test_login_me_logout_flow(client, account):
    assert client.get("/api/auth/me").status_code == 401
    response = login(client, email=" Ayse@Example.com ")
    assert response.status_code == 200
    assert "password" not in response.text
    me = client.get("/api/auth/me")
    assert me.json["data"]["user"]["email"] == "ayse@example.com"
    assert me.headers["Cache-Control"] == "no-store"
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/logout").status_code == 401


def test_wrong_password_and_unknown_email_look_the_same(client, account):
    wrong = login(client, password="yanlis-parola")
    unknown = login(client, email="yok@example.com")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json == unknown.json
    assert wrong.json["error_code"] == "INVALID_CREDENTIALS"


def test_sql_injection_does_not_log_in(client, account):
    assert login(client, email="' OR 1=1 -- ").status_code == 401
    assert login(client, password="' OR '1'='1").status_code == 401


@pytest.mark.parametrize("body", [{}, {"email": 1, "password": 2}, {"email": "a@b.co"}])
def test_login_missing_fields(client, body):
    response = client.post("/api/auth/login", json=body)
    assert response.status_code == 400
    assert response.json["error_code"] == "VALIDATION_ERROR"


def test_inactive_account_cannot_log_in(clean_app, client, account):
    change_user(clean_app, is_active=False)
    response = login(client)
    assert response.status_code == 403
    assert response.json["error_code"] == "ACCOUNT_DISABLED"
    # Parolayı bilmeyen kişi hesabın pasif olduğunu öğrenemez.
    assert login(client, password="yanlis-parola").status_code == 401


def test_deactivation_ends_open_session(clean_app, client, account):
    login(client)
    change_user(clean_app, is_active=False)
    assert client.get("/api/auth/me").status_code == 401


def test_session_cookie_is_protected_and_expires(client, account):
    cookie = login(client).headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    expires = client.get_cookie("session").expires
    remaining = expires - datetime.now(timezone.utc)
    assert timedelta(hours=7) < remaining <= timedelta(hours=8, minutes=1)


# --- Deneme sınırı ------------------------------------------------------------

def test_login_is_limited_after_five_failures(client, account):
    for _ in range(5):
        assert login(client, password="yanlis-parola").status_code == 401
    blocked = login(client)  # doğru parola da beklemek zorundadır
    assert blocked.status_code == 429
    assert blocked.json["error_code"] == "TOO_MANY_REQUESTS"
    assert int(blocked.headers["Retry-After"]) > 0
    # Aynı ağdaki başka bir hesap etkilenmez.
    assert login(client, email="baska@example.com").status_code == 401


def test_successful_logins_are_not_limited(client, account):
    assert [login(client).status_code for _ in range(7)] == [200] * 7


# --- Yetkilendirme ve CSRF --------------------------------------------------------

@pytest.fixture
def protected_app(app, clean_app):
    """CSRF koruması açık olan ayrı bir uygulama."""
    protected = create_app("testing")
    protected.config["WTF_CSRF_ENABLED"] = True
    limiter.reset()
    return protected


def csrf_headers(client):
    token = client.get("/api/auth/csrf-token").json["data"]["csrf_token"]
    return {"X-CSRFToken": token}


@pytest.mark.parametrize(("role", "status"), [(None, 401), ("user", 403), ("admin", 200)])
def test_admin_endpoint_access(protected_app, role, status):
    client = protected_app.test_client()
    if role:
        with protected_app.app_context():
            create_user("Test Kişi", "ayse@example.com", PASSWORD, role=role)
        response = client.post(
            "/api/auth/login",
            json={"email": "ayse@example.com", "password": PASSWORD},
            headers=csrf_headers(client),
        )
        assert response.status_code == 200
    assert client.get("/api/admin/users").status_code == status


def test_csrf_token_is_required_and_renewed_on_login(protected_app, account):
    client = protected_app.test_client()
    body = {"email": "ayse@example.com", "password": PASSWORD}
    assert login(client).json["error_code"] == "CSRF_ERROR"

    old = csrf_headers(client)
    response = client.post("/api/auth/login", json=body, headers=old)
    assert response.status_code == 200
    assert client.post("/api/auth/logout", headers=old).status_code == 400

    new = {"X-CSRFToken": response.json["data"]["csrf_token"]}
    assert client.post("/api/auth/logout", headers=new).status_code == 200


# --- Hesap yönetimi -----------------------------------------------------------

def test_update_own_name_only(client, account):
    login(client)
    response = client.patch(
        "/api/auth/me", json={"full_name": " Ayşe  Yılmaz ", "role": "admin"}
    )
    assert response.status_code == 200
    user = client.get("/api/auth/me").json["data"]["user"]
    assert (user["full_name"], user["role"]) == ("Ayşe Yılmaz", "user")
    assert client.patch("/api/auth/me", json={"full_name": "<b>"}).status_code == 400


def test_change_password_closes_other_sessions(clean_app, client, account):
    other = clean_app.test_client()
    login(client)
    login(other)
    body = {"current_password": PASSWORD, "new_password": "yepyeni-parola"}
    assert client.post("/api/auth/change-password", json=body).status_code == 200
    assert client.get("/api/auth/me").status_code == 200
    assert other.get("/api/auth/me").status_code == 401
    assert login(other).status_code == 401
    assert login(other, password="yepyeni-parola").status_code == 200


@pytest.mark.parametrize(("body", "field"), [
    ({"current_password": "yanlis", "new_password": "yepyeni-parola"}, "current_password"),
    ({"current_password": PASSWORD, "new_password": "kisa"}, "new_password"),
    ({}, "current_password"),
])
def test_change_password_rejects_bad_input(client, account, body, field):
    login(client)
    response = client.post("/api/auth/change-password", json=body)
    assert response.status_code == 400
    assert list(response.json["data"]["fields"]) == [field]


@pytest.mark.parametrize(("method", "path"), [
    ("PATCH", "/api/auth/me"), ("POST", "/api/auth/change-password"),
])
def test_account_endpoints_need_login(client, method, path):
    assert client.open(path, method=method, json={}).status_code == 401


# --- Yönetici oluşturma komutu ------------------------------------------------------

def run_create_admin(app, email="yonetici@example.com", password=PASSWORD):
    return app.test_cli_runner().invoke(
        args=["create-admin", "--name", "Yönetici", "--email", email],
        input=f"{password}\n{password}\n",
    )


def test_create_admin_command(clean_app):
    result = run_create_admin(clean_app)
    assert result.exit_code == 0
    assert PASSWORD not in result.output
    with clean_app.app_context():
        assert db.session.scalar(select(User)).is_admin


def test_create_admin_rejects_bad_input(clean_app, account):
    assert "zaten kayıtlı" in run_create_admin(clean_app, email="ayse@example.com").output
    assert "Parola" in run_create_admin(clean_app, password="kisa").output
    with clean_app.app_context():
        assert db.session.scalar(select(User.role)) == "user"
