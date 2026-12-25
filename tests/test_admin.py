"""Yönetici API'leri."""
import pytest

SIGN = {"word": "Su", "category": "ihtiyac"}
LESSON = {"title": "Ders", "content": "Metin", "is_published": True}
QUESTION = {
    "question_text": "Soru?", "option_a": "1", "option_b": "2", "option_c": "3",
    "option_d": "4", "correct_option": "B", "explanation": "Çünkü",
}
EVENT = {"title": "Buluşma", "event_date": "2099-01-15T14:00"}


def create(admin, resource, body):
    response = admin.post(f"/api/admin/{resource}", json=body)
    assert response.status_code == 201, response.text
    return response.json["data"]["item"]


@pytest.fixture
def lesson_id(admin):
    return create(admin, "lessons", LESSON)["id"]


def test_every_admin_address_is_protected(clean_app, guest, member):
    rules = [r for r in clean_app.url_map.iter_rules() if r.rule.startswith("/api/admin/")]
    assert len(rules) >= 20
    for rule in rules:
        path = rule.rule
        for name in rule.arguments:
            path = path.replace(f"<int:{name}>", "1")
        for method in rule.methods - {"HEAD", "OPTIONS"}:
            assert guest.open(path, method=method, json={}).status_code == 401, path
            assert member.open(path, method=method, json={}).status_code == 403, path


@pytest.mark.parametrize("resource", ["users", "signs", "lessons", "questions", "events"])
def test_missing_record(admin, resource):
    method = "PATCH" if resource == "users" else "PUT"
    path = f"/api/admin/{resource}/999999"
    assert admin.open(path, method=method, json={}).status_code == 404


@pytest.mark.parametrize("resource", ["signs", "lessons", "questions", "events"])
def test_missing_fields(admin, resource):
    response = admin.post(f"/api/admin/{resource}", json={})
    assert response.status_code == 400
    assert response.json["data"]["fields"]


# --- Kullanıcılar ---------------------------------------------------------------

def test_deactivating_a_user_closes_the_account(admin, member):
    user = admin.get("/api/admin/users?search=uye@").json["data"]["items"][0]
    assert "password" not in str(user)
    path = f"/api/admin/users/{user['id']}"
    assert admin.patch(path, json={"is_active": "hayır"}).status_code == 400
    assert admin.patch(path, json={"is_active": False, "role": "admin"}).status_code == 200
    assert member.get("/api/auth/me").status_code == 401
    updated = admin.get("/api/admin/users?search=uye@").json["data"]["items"][0]
    assert (updated["is_active"], updated["role"]) == (False, "user")


def test_admin_cannot_deactivate_self(admin):
    me = admin.get("/api/auth/me").json["data"]["user"]["id"]
    response = admin.patch(f"/api/admin/users/{me}", json={"is_active": False})
    assert response.status_code == 409


# --- Sözlük ------------------------------------------------------------------------

def test_sign_lifecycle(admin, guest):
    sign = create(admin, "signs", SIGN)
    path = f"/api/admin/signs/{sign['id']}"
    assert admin.put(path, json={**SIGN, "description": "Yeni"}).status_code == 200
    public = guest.get(f"/api/signs/{sign['id']}").json["data"]["sign"]
    assert public["description"] == "Yeni"
    assert admin.delete(path).status_code == 200
    assert guest.get(f"/api/signs/{sign['id']}").status_code == 404
    items = admin.get("/api/admin/signs").json["data"]["items"]
    assert items[0]["is_active"] is False  # kayıt silinmedi, pasife alındı


def test_duplicate_sign(admin):
    create(admin, "signs", SIGN)
    response = admin.post("/api/admin/signs", json={**SIGN, "word": "SU"})
    assert response.status_code == 409
    assert response.json["error_code"] == "CONFLICT"


@pytest.mark.parametrize(("field", "value"), [
    ("word", ""), ("word", 5), ("word", "x" * 101),
    ("media_url", "javascript:alert(1)"), ("media_url", "ftp://a.com/b"),
    ("source_url", "https://a b"), ("is_active", "evet"), ("is_recognizable", 1),
])
def test_invalid_sign(admin, field, value):
    response = admin.post("/api/admin/signs", json={**SIGN, field: value})
    assert response.status_code == 400
    assert list(response.json["data"]["fields"]) == [field]


def test_recognizable_sign_needs_label(admin):
    body = {**SIGN, "is_recognizable": True}
    response = admin.post("/api/admin/signs", json=body)
    assert list(response.json["data"]["fields"]) == ["model_label"]
    create(admin, "signs", {**body, "model_label": "su"})


# --- Eğitim ve sorular ----------------------------------------------------------------

def test_lesson_without_results_is_deleted(admin, lesson_id):
    create(admin, "questions", {**QUESTION, "lesson_id": lesson_id})
    response = admin.delete(f"/api/admin/lessons/{lesson_id}")
    assert response.json["data"]["deleted"] is True
    assert admin.get("/api/admin/questions").json["data"]["total"] == 0


def test_lesson_with_results_is_only_unpublished(admin, member, lesson_id):
    create(admin, "questions", {**QUESTION, "lesson_id": lesson_id})
    member.post(f"/api/lessons/{lesson_id}/submit", json={"answers": {}})
    response = admin.delete(f"/api/admin/lessons/{lesson_id}")
    assert response.json["data"]["deleted"] is False
    assert member.get(f"/api/lessons/{lesson_id}").status_code == 404
    assert member.get("/api/attempts/me").json["data"]["total"] == 1


def test_question_lifecycle(admin, lesson_id):
    body = {**QUESTION, "lesson_id": lesson_id}
    question = create(admin, "questions", body)
    path = f"/api/admin/questions/{question['id']}"
    response = admin.put(path, json={**body, "correct_option": "D"})
    assert response.json["data"]["item"]["correct_option"] == "D"
    url = f"/api/admin/questions?lesson_id={lesson_id}"
    assert admin.get(url).json["data"]["total"] == 1
    assert admin.delete(path).status_code == 200
    assert admin.get(url).json["data"]["total"] == 0


@pytest.mark.parametrize(("field", "value"), [
    ("lesson_id", 999999), ("lesson_id", "1"), ("sign_id", 999999),
    ("correct_option", "E"), ("option_d", None),
])
def test_invalid_question(admin, lesson_id, field, value):
    body = {**QUESTION, "lesson_id": lesson_id, field: value}
    response = admin.post("/api/admin/questions", json=body)
    assert response.status_code == 400
    assert list(response.json["data"]["fields"]) == [field]


# --- Etkinlikler --------------------------------------------------------------------------

def test_event_lifecycle(admin, guest):
    event = create(admin, "events", EVENT)
    assert event["event_date"] == "2099-01-15T11:00:00Z"  # Türkiye saati → UTC
    path = f"/api/admin/events/{event['id']}"
    assert admin.put(path, json={**EVENT, "status": "cancelled"}).status_code == 200
    assert guest.get("/api/events").json["data"]["events"][0]["status"] == "cancelled"
    assert admin.delete(path).status_code == 200
    assert guest.get("/api/events").json["data"]["events"] == []


def test_future_event_cannot_be_completed(admin):
    response = admin.post("/api/admin/events", json={**EVENT, "status": "completed"})
    assert list(response.json["data"]["fields"]) == ["status"]
    past = {**EVENT, "event_date": "2020-01-01T10:00:00+03:00", "status": "completed"}
    create(admin, "events", past)


@pytest.mark.parametrize("value", [None, "yarın", 5, "0001-01-01T00:00", "2027-13-01"])
def test_invalid_event_date(admin, value):
    response = admin.post("/api/admin/events", json={**EVENT, "event_date": value})
    assert response.status_code == 400


# --- Geri bildirim ----------------------------------------------------------------------------

def test_feedback_review(admin, guest):
    guest.post("/api/feedback", json={"rating": 2, "comment": "Yavaş"})
    item = admin.get("/api/admin/feedback?status=pending").json["data"]["items"][0]
    assert (item["user"], item["comment"]) == (None, "Yavaş")
    path = f"/api/admin/feedback/{item['id']}"
    assert admin.patch(path, json={"status": "silindi"}).status_code == 400
    assert admin.patch(path, json={"status": "reviewed"}).status_code == 200
    assert admin.get("/api/admin/feedback?status=pending").json["data"]["total"] == 0
