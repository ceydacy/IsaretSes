"""Model hazır değilken sahte tahmin üretilmediğini doğrular."""


def test_model_status(guest):
    response = guest.get("/api/model/status")
    assert response.status_code == 200
    assert response.json["data"] == {"ready": False}


def test_predict_does_not_invent_a_result(guest):
    response = guest.post("/api/predict", json={"sequence": [[0.1, 0.2]]})
    assert response.status_code == 503
    assert response.json["error_code"] == "MODEL_NOT_READY"
    assert "confidence" not in response.text
