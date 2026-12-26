"""Shared prediction blueprint for the full team backend."""
from ai.scripts.web_prediction import prediction_bp
from backend.extensions import limiter

# Model çıkarımı işlemciyi yorar; tek bir IP sunucuyu meşgul edemesin.
limiter.limit("120 per minute")(prediction_bp)
