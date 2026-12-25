"""Yapay zekâ modeli. Model entegrasyonu Faz 5'te yapılacak.

Kullanılabilir bir model olmadan tahmin üretilmez; uydurma kelime veya güven
skoru döndürülmez.
"""
from flask import Blueprint

from backend.utils.responses import error_response, success_response

prediction_bp = Blueprint("prediction", __name__, url_prefix="/api")

NOT_READY = "Yapay zekâ modeli henüz hazır değil."


@prediction_bp.get("/model/status")
def model_status():
    return success_response({"ready": False}, NOT_READY)


@prediction_bp.post("/predict")
def predict():
    return error_response(NOT_READY, "MODEL_NOT_READY", 503)
