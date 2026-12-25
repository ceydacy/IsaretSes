"""Sözlük API'si."""
import pytest

from backend.extensions import db
from backend.models import Sign


@pytest.fixture
def signs(clean_app):
    with clean_app.app_context():
        db.session.add_all([
            Sign(word="Işık", category="genel"),
            Sign(word="Merhaba", category="selamlasma", model_label="merhaba",
                 is_recognizable=True),
            Sign(word="%50 indirim", category="genel"),
            Sign(word="Gizli", category="taslak", is_active=False),
        ])
        db.session.commit()


def words(response):
    assert response.status_code == 200
    return {item["word"] for item in response.json["data"]["items"]}


def test_list_hides_inactive_signs(guest, signs):
    response = guest.get("/api/signs")
    assert words(response) == {"Işık", "Merhaba", "%50 indirim"}
    assert response.json["data"]["categories"] == ["genel", "selamlasma"]


@pytest.mark.parametrize(("query", "expected"), [
    ("search=ışık", {"Işık"}),
    ("search=IŞIK", {"Işık"}),
    ("q=merh", {"Merhaba"}),
    ("search=%25", {"%50 indirim"}),  # % joker değil, aranan karakterdir
    ("search=_", set()),
    ("search=' OR 1=1 -- ", set()),
    ("category=selamlasma", {"Merhaba"}),
    ("category=all", {"Işık", "Merhaba", "%50 indirim"}),
    ("recognizable=1", {"Merhaba"}),
    ("search=gizli", set()),
])
def test_filters(guest, signs, query, expected):
    assert words(guest.get(f"/api/signs?{query}")) == expected


def test_pagination(guest, signs):
    data = guest.get("/api/signs?per_page=2&page=2").json["data"]
    assert (data["count"], data["total"], data["pages"]) == (1, 3, 2)
    for query in ("page=-1", "page=abc", "page=99999999999999999999", "per_page=0"):
        assert guest.get(f"/api/signs?{query}").status_code == 200


def test_dictionary_address_is_the_same_api(guest, signs):
    assert guest.get("/api/dictionary").json == guest.get("/api/signs").json


def test_detail(guest, signs):
    items = guest.get("/api/signs?search=Merhaba").json["data"]["items"]
    sign = guest.get(f"/api/signs/{items[0]['id']}").json["data"]["sign"]
    assert sign["word"] == "Merhaba"
    assert "model_label" not in sign


def test_missing_and_inactive_detail(clean_app, guest, signs):
    with clean_app.app_context():
        hidden = db.session.scalar(db.select(Sign.id).filter_by(word="Gizli"))
    assert guest.get(f"/api/signs/{hidden}").status_code == 404
    assert guest.get("/api/signs/999999").json["error_code"] == "NOT_FOUND"
