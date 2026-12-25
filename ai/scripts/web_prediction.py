"""Shared landmark-only prediction API; no database or camera storage."""
from flask import Blueprint, current_app, request
from flask import jsonify

from ai.scripts.web_model_service import ModelUnavailable

prediction_bp = Blueprint("prediction", __name__, url_prefix="/api")
NOT_READY = "Yapay zekâ modeli henüz hazır değil."


def success(data, message="İşlem başarılı."):
    return jsonify(success=True, message=message, data=data), 200


def error(message, code, status):
    return jsonify(success=False, message=message, error_code=code), status


@prediction_bp.get("/model/status")
def model_status():
    data = current_app.extensions["isaretses_model"].status()
    return success(data, "Model hazır." if data["ready"] else NOT_READY)


@prediction_bp.post("/predict")
def predict():
    service = current_app.extensions["isaretses_model"]
    try:
        service.engine()
    except ModelUnavailable:
        return error(NOT_READY, "MODEL_NOT_READY", 503)
    if not request.is_json:
        return error("JSON bekleniyor.", "INVALID_LANDMARKS", 400)
    payload = request.get_json(silent=True)
    try:
        return success(service.predict(payload))
    except (ValueError, TypeError):
        return error("Landmark dizisi geçersiz.", "INVALID_LANDMARKS", 400)
    except ModelUnavailable:
        return error(NOT_READY, "MODEL_NOT_READY", 503)
    except Exception:
        current_app.logger.error("Model çıkarımı başarısız.")
        return error("Tahmin işlemi başarısız.", "MODEL_ERROR", 503)
