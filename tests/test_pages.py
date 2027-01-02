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


@pytest.mark.parametrize(("word", "label"), [
    ("Teşekkürler", "Teşekkür"),
    ("Merhaba", ""),  # yalnızca sözlükte
    ("Gizli", ""),  # yayında değil
    ("yok", ""),
    ("", ""),
])
def test_practice_mode_knows_the_model_label(guest, clean_app, word, label):
    from backend.extensions import db
    from backend.models import Sign
    with clean_app.app_context():
        db.session.add_all([
            Sign(word="Teşekkürler", category="nezaket", model_label="Teşekkür",
                 is_recognizable=True),
            Sign(word="Merhaba", category="selamlasma"),
            Sign(word="Gizli", category="taslak", model_label="Gizli",
                 is_recognizable=True, is_active=False),
        ])
        db.session.commit()
    response = guest.get("/recognition", query_string={"word": word})
    assert response.status_code == 200
    assert f'data-model-label="{label}"' in response.text


def test_practice_mode_opens_without_database(guest, monkeypatch):
    from sqlalchemy.exc import OperationalError

    from backend.extensions import db

    def unavailable(*args, **kwargs):
        raise OperationalError("SELECT", {}, Exception("kapalı"))

    monkeypatch.setattr(db.session, "scalar", unavailable)
    response = guest.get("/recognition?word=Evet")
    assert response.status_code == 200
    assert 'data-model-label=""' in response.text


@pytest.mark.parametrize("path", ["/", "/recognition"])
def test_recognition_page_works_in_the_local_demo(path):
    """MySQL'siz demo aynı şablonu kullanır ama main blueprint'i içermez."""
    from ai.scripts.web_demo import create_demo
    response = create_demo().test_client().get(f"{path}?word=Evet")
    assert response.status_code == 200
    assert f'<a href="{path}" class="btn btn-sm btn-outline-primary">' in response.text
