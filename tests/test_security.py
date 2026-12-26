"""Faz 6 güvenlik kontrolleri: başlıklar, kötü niyetli istekler, istek sınırları."""
import json
import re

import pytest

from backend import create_app
from backend.config import BASE_DIR
from tests.conftest import PASSWORD


def post(client, path, body):
    return client.post(path, data=body, content_type="application/json")


# --- Güvenlik başlıkları --------------------------------------------------------

@pytest.mark.parametrize("path", ["/", "/api/signs", "/olmayan-sayfa", "/static/js/api.js"])
def test_security_headers(guest, path):
    headers = guest.get(path).headers
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert "camera=(self)" in headers["Permissions-Policy"]
    assert "Strict-Transport-Security" not in headers  # yerelde HTTPS yok


def test_eval_is_allowed_only_on_the_camera_page(guest):
    assert "unsafe-eval" not in guest.get("/").headers["Content-Security-Policy"]
    policy = guest.get("/recognition").headers["Content-Security-Policy"]
    assert "'unsafe-eval'" in policy
    assert "script-src 'self' 'unsafe-inline'" not in policy


def test_pages_are_not_cached_but_static_files_are(guest):
    assert guest.get("/").headers["Cache-Control"] == "no-store"
    assert "no-store" not in guest.get("/static/js/api.js").headers["Cache-Control"]


def test_production_forces_https(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "x" * 64)
    response = create_app("production").test_client().get("/static/js/api.js")
    assert "max-age" in response.headers["Strict-Transport-Security"]


def test_templates_follow_the_content_policy():
    """Satır içi kod CSP'ye takılır; CDN dosyaları bütünlük özeti taşımalıdır."""
    for path in (BASE_DIR / "frontend" / "templates").glob("*.html"):
        html = path.read_text(encoding="utf-8")
        assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>|\son\w+\s*=", html), path.name
        for tag in re.findall(r"<(?:link|script)[^>]*cdn\.jsdelivr[^>]*>", html):
            assert "integrity=" in tag, path.name


# --- Kötü niyetli istekler ------------------------------------------------------

@pytest.mark.parametrize("path", ["/api/auth/login", "/api/feedback"])
@pytest.mark.parametrize("body", [
    "[" * 100_000,
    "{",
    b'{"email": "\xff"}',
    r'{"email": "a\ud800@example.com", "password": "x", "rating": 5, "comment": "\ud800"}',
])
def test_malformed_json_is_a_client_error(guest, path, body):
    response = post(guest, path, body)
    assert response.status_code == 400
    assert response.json["error_code"] == "BAD_REQUEST"


def test_emoji_escape_is_still_accepted(guest):
    body = json.dumps({"rating": 5, "comment": "🤟"})
    assert "\\ud83e" in body
    assert post(guest, "/api/feedback", body).status_code == 201


@pytest.mark.parametrize("rating", ["NaN", "1e999", "9" * 5000, "true", "null"])
def test_strange_numbers(guest, rating):
    response = post(guest, "/api/feedback", '{"rating": %s}' % rating)
    assert response.status_code == 400


def test_too_large_request(guest):
    response = post(guest, "/api/feedback", b"x" * 2_000_000)
    assert response.status_code == 413
    assert response.json["error_code"] == "PAYLOAD_TOO_LARGE"


@pytest.mark.parametrize("query", [
    "search=' OR 1=1 -- ", "category=' UNION SELECT password_hash FROM users -- ",
    "search=%ff%00", "page=99999999999999999999999&per_page=-5", "page=abc",
])
def test_hostile_search(clean_app, admin, guest, query):
    admin.post("/api/admin/signs", json={"word": "Merhaba", "category": "genel"})
    response = guest.get(f"/api/signs?{query}")
    assert response.status_code == 200
    if "page" not in query:
        assert response.json["data"]["items"] == []


def test_member_cannot_become_admin(member):
    member.patch("/api/auth/me", json={"full_name": "Yeni Ad", "role": "admin"})
    assert member.get("/api/auth/me").json["data"]["user"]["role"] == "user"
    assert member.get("/api/admin/users").status_code == 403


def test_forged_session_cookie(guest):
    guest.set_cookie("session", "eyJfdXNlcl9pZCI6IjE6YWJjIn0.aaaaaa.sahte-imza")
    assert guest.get("/api/auth/me").status_code == 401


# --- Gizli bilgiler ---------------------------------------------------------------

def test_login_does_not_write_personal_data_to_logs(guest, member, caplog):
    caplog.set_level("DEBUG")
    guest.post("/api/auth/login", json={"email": "uye@example.com", "password": PASSWORD})
    guest.post("/api/auth/login", json={"email": "uye@example.com", "password": "yanlis"})
    post(guest, "/api/auth/login", "[" * 100_000)
    assert PASSWORD not in caplog.text
    assert "uye@example.com" not in caplog.text


def test_admin_user_list_has_no_password(admin):
    text = admin.get("/api/admin/users").text
    assert "password" not in text and "scrypt" not in text


# --- İstek sınırı -------------------------------------------------------------------

def test_prediction_is_rate_limited(guest):
    statuses = [guest.post("/api/predict", json={}).status_code for _ in range(121)]
    assert set(statuses[:120]) == {503}
    assert statuses[120] == 429
