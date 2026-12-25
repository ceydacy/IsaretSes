"""Sayfa bağlantıları ve sayfa yetkileri."""
import re

import pytest

PAGES = [
    "/", "/recognition", "/dictionary", "/education", "/quiz", "/events",
    "/login", "/register", "/feedback",
]


@pytest.mark.parametrize("path", PAGES)
def test_page_opens_and_its_links_work(guest, path):
    response = guest.get(path)
    assert response.status_code == 200
    assert 'name="csrf-token"' in response.text
    links = set(re.findall(r'(?:href|src)="(/[^"#]*)', response.text))
    assert "/dictionary" in links
    for link in links:
        assert guest.get(link).status_code == 200, link


def test_navigation_follows_login_state(guest, member, admin):
    assert "Giriş Yap" in guest.get("/").text
    member_page = member.get("/").text
    assert "Çıkış Yap" in member_page and ">Yönetim</a>" not in member_page
    assert ">Yönetim</a>" in admin.get("/").text


def test_admin_page_access(guest, member, admin):
    response = guest.get("/admin")
    assert (response.status_code, response.location) == (302, "/login")
    assert member.get("/admin").status_code == 403
    assert admin.get("/admin").status_code == 200


def test_quiz_page_asks_guest_to_log_in(guest, member):
    assert 'id="quizForm"' not in guest.get("/quiz").text
    assert 'id="quizForm"' in member.get("/quiz").text


@pytest.mark.parametrize("path", ["/login", "/register"])
def test_logged_in_user_skips_login_pages(member, path):
    assert member.get(path).location == "/"


def test_name_is_escaped_in_html(member, clean_app):
    # Doğrulama < ve > karakterlerini zaten reddeder; şablon da kaçışlamalıdır.
    from backend.extensions import db
    with clean_app.app_context():
        db.session.execute(db.text("UPDATE users SET full_name = '<b>x</b>'"))
        db.session.commit()
    assert "&lt;b&gt;x&lt;/b&gt;" in member.get("/").text


def test_missing_page_is_html(guest):
    response = guest.get("/yok")
    assert response.status_code == 404
    assert "Sayfa bulunamadı." in response.text and response.mimetype == "text/html"
