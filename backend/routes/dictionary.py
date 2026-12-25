"""Türk İşaret Dili sözlüğü. /api/dictionary, /api/signs ile aynı yanıtı verir."""
from flask import Blueprint, request
from sqlalchemy import or_, select

from backend.extensions import db
from backend.models import Sign
from backend.utils.pagination import paginate
from backend.utils.responses import success_response
from backend.utils.serializers import sign_data

dictionary_bp = Blueprint("dictionary", __name__)


@dictionary_bp.get("/api/signs")
@dictionary_bp.get("/api/dictionary")
def list_signs():
    """?search= (veya ?q=), ?category=, ?recognizable=1, ?page=, ?per_page="""
    query = select(Sign).where(Sign.is_active.is_(True))

    category = request.args.get("category", "").strip()
    if category and category != "all":
        query = query.where(Sign.category == category)

    search = (request.args.get("search") or request.args.get("q") or "").strip()
    if search:
        # autoescape: aramadaki % ve _ karakterleri joker sayılmaz.
        query = query.where(or_(
            Sign.word.contains(search, autoescape=True),
            Sign.description.contains(search, autoescape=True),
        ))

    if request.args.get("recognizable") in {"1", "true"}:
        query = query.where(Sign.is_recognizable.is_(True))

    data = paginate(query.order_by(Sign.word, Sign.id), sign_data, default_size=100)
    data["categories"] = db.session.scalars(
        select(Sign.category)
        .where(Sign.is_active.is_(True))
        .distinct()
        .order_by(Sign.category)
    ).all()
    return success_response(data)


@dictionary_bp.get("/api/signs/<int:sign_id>")
@dictionary_bp.get("/api/dictionary/<int:sign_id>")
def get_sign(sign_id):
    sign = db.first_or_404(select(Sign).filter_by(id=sign_id, is_active=True))
    return success_response({"sign": sign_data(sign)})
