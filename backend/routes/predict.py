"""İşaret tanıma API uçları."""
from flask import Blueprint

from backend.utils.exceptions import ValidationError
from backend.utils.responses import success_response
from backend.utils.validators import get_json_object

predict_bp = Blueprint("predict", __name__, url_prefix="/api/predict")

DEMO_RESPONSES = {
    "Merhaba": {"word": "Merhaba", "confidence": 0.94, "source": "backend-demo"},
    "Teşekkür ederim": {
        "word": "Teşekkür ederim",
        "confidence": 0.91,
        "source": "backend-demo",
    },
    "Yardım": {"word": "Yardım", "confidence": 0.88, "source": "backend-demo"},
    "Lütfen": {"word": "Lütfen", "confidence": 0.86, "source": "backend-demo"},
}


@predict_bp.post("/demo")
def predict_demo():
    payload = get_json_object()
    sample = (payload.get("sample") or "").strip() if isinstance(payload, dict) else ""
    if not sample:
        raise ValidationError("sample alanı zorunludur.")

    result = DEMO_RESPONSES.get(
        sample,
        {"word": sample, "confidence": 0.82, "source": "backend-demo"},
    )
    return success_response(result, "Demo tahmini üretildi.")