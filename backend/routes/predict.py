"""Isaret tanima API uclari."""
from pathlib import Path
from flask import Blueprint
import numpy as np

from backend.utils.exceptions import ValidationError
from backend.utils.responses import success_response
from backend.utils.validators import get_json_object

predict_bp = Blueprint("predict", __name__, url_prefix="/api/predict")

MODEL_PATH = Path(__file__).resolve().parents[2] / "ai" / "models" / "sign_model.joblib"

DEMO_RESPONSES = {
    "Merhaba": {"word": "Merhaba", "confidence": 0.94, "source": "backend-demo"},
    "Tesekkur ederim": {"word": "Tesekkur ederim", "confidence": 0.91, "source": "backend-demo"},
    "Yardim": {"word": "Yardim", "confidence": 0.88, "source": "backend-demo"},
    "Lutfen": {"word": "Lutfen", "confidence": 0.86, "source": "backend-demo"},
}


def _predict_from_sequence(sequence):
    arr = np.asarray(sequence, dtype=np.float32)
    if arr.ndim != 2 or arr.shape[0] == 0 or arr.shape[1] == 0:
        raise ValidationError("sequence alani 2 boyutlu (T, F) dizi olmalidir.")
    if not MODEL_PATH.exists():
        return None
    from ai.scripts.predict import predict_sequence
    return predict_sequence(arr, model_path=MODEL_PATH)


@predict_bp.post("/demo")
def predict_demo():
    payload = get_json_object()
    if not isinstance(payload, dict):
        raise ValidationError("Gecerli bir JSON nesnesi gonderilmelidir.")

    sequence = payload.get("sequence")
    if sequence is not None:
        model_result = _predict_from_sequence(sequence)
        if model_result is not None:
            return success_response(model_result, "Model tahmini uretildi.")

    sample = (payload.get("sample") or "").strip()
    if not sample:
        raise ValidationError("sample veya sequence alani zorunludur.")

    result = DEMO_RESPONSES.get(
        sample,
        {"word": sample, "confidence": 0.82, "source": "backend-demo"},
    )
    return success_response(result, "Demo tahmini uretildi.")
