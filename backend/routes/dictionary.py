"""Sözlük API uçları."""
from flask import Blueprint, request
from sqlalchemy import or_

from backend.models.sign import Sign
from backend.utils.responses import success_response

dictionary_bp = Blueprint("dictionary", __name__, url_prefix="/api/dictionary")


def _serialize_sign(sign):
    return {
        "id": sign.id,
        "word": getattr(sign, "word", None) or getattr(sign, "title", ""),
        "category": getattr(sign, "category", None) or "Genel",
        "description": getattr(sign, "description", None) or "",
        "video_url": getattr(sign, "video_url", None) or getattr(sign, "media_url", None),
    }


@dictionary_bp.get("")
def list_signs():
    q = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip()

    query = Sign.query
    if category and category.lower() != "all":
        if hasattr(Sign, "category"):
            query = query.filter(Sign.category == category)

    if q:
        pattern = f"%{q}%"
        filters = []
        for field_name in ("word", "title", "description"):
            if hasattr(Sign, field_name):
                filters.append(getattr(Sign, field_name).ilike(pattern))
        if filters:
            query = query.filter(or_(*filters))

    signs = query.order_by(Sign.id.asc()).all()
    items = [_serialize_sign(sign) for sign in signs]
    return success_response({"items": items, "count": len(items)})