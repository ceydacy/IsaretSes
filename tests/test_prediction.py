"""Tahmin API'si: model hazır değilken ve hazırken."""
import pytest


def test_model_status(guest):
    response = guest.get("/api/model/status")
    assert response.status_code == 200
    assert response.json["data"] == {"ready": False}


def test_predict_does_not_invent_a_result(guest):
    response = guest.post("/api/predict", json={"sequence": [[0.1, 0.2]]})
    assert response.status_code == 503
    assert response.json["error_code"] == "MODEL_NOT_READY"
    assert "confidence" not in response.text


# --- Hazır modelle ----------------------------------------------------------------
# Ağırlıklar depoda yoktur. Ceyda'nın gerçek çıkarım motoru, sabit olasılık döndüren
# sahte bir ağ ile çalıştırılır; doğruluk değil, API sözleşmesi sınanır.

def landmarks(frames=30):
    points = [[0.5, 0.5, 0.0] for _ in range(75)]
    points[11], points[12] = [0.3, 0.5, 0.0], [0.7, 0.5, 0.0]  # omuzlar
    return {"keypoints": [points] * frames, "confidences": [[1.0] * 75] * frames}


@pytest.fixture
def ready_model(clean_app):
    np = pytest.importorskip("numpy")
    from ai.scripts.live_inference import LABELS, RecognitionEngine
    from ai.scripts.web_model_service import ModelService

    state = {"confidence": 0.9, "loads": 0, "error": None}

    def network(_features):
        if state["error"]:
            raise state["error"]
        rest = (1 - state["confidence"]) / (len(LABELS) - 1)
        output = np.full((1, len(LABELS)), rest)
        output[0, LABELS.index("Evet")] = state["confidence"]
        return output

    def loader(_path):
        state["loads"] += 1
        return RecognitionEngine(network)

    previous = clean_app.extensions["isaretses_model"]
    clean_app.extensions["isaretses_model"] = ModelService("paket.zip", loader)
    yield state
    clean_app.extensions["isaretses_model"] = previous


def test_successful_prediction_loads_model_once(guest, ready_model):
    for _ in range(3):
        response = guest.post("/api/predict", json=landmarks())
        assert response.status_code == 200
        assert response.json["data"]["word"] == "Evet"
        assert response.json["data"]["confidence"] == pytest.approx(0.9)
    assert guest.get("/api/model/status").json["data"]["ready"] is True
    assert ready_model["loads"] == 1


def test_low_confidence_has_no_word(guest, ready_model):
    ready_model["confidence"] = 0.3
    data = guest.post("/api/predict", json=landmarks()).json["data"]
    assert (data["status"], data["word"]) == ("uncertain", None)


@pytest.mark.parametrize("body", [
    {}, [], {"keypoints": [], "confidences": "x"},
    {**landmarks(), "image": "data:image/png;base64,AAAA"},
    landmarks(181), {**landmarks(), "confidences": [[2.0] * 75] * 30},
])
def test_invalid_landmarks(guest, ready_model, body):
    response = guest.post("/api/predict", json=body)
    assert response.status_code == 400
    assert response.json["error_code"] == "INVALID_LANDMARKS"


def test_model_error_hides_details(guest, ready_model):
    ready_model["error"] = RuntimeError("gizli-yol")
    response = guest.post("/api/predict", json=landmarks())
    assert response.status_code == 503
    assert response.json["error_code"] == "MODEL_ERROR"
    assert "gizli" not in response.text


def test_largest_browser_capture_fits_the_request_limit(guest, ready_model):
    """180 kare, her sayı 6 ondalık basamaklı (landmarks.js'in ürettiği üst sınır)."""
    body = landmarks(180)
    body["keypoints"] = [[[-0.123456] * 3] * 75] * 180
    body["confidences"] = [[0.123456] * 75] * 180
    assert guest.post("/api/predict", json=body).status_code == 200
