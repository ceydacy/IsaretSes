"""Uzun listeler için sayfalama."""
from flask import request

from backend.extensions import db


def paginate(query, serialize, default_size=20):
    """?page=2&per_page=50 parametrelerini uygular (en fazla 100 kayıt)."""
    result = db.paginate(
        query,
        page=min(max(request.args.get("page", 1, type=int), 1), 1_000_000),
        per_page=max(request.args.get("per_page", default_size, type=int), 1),
        max_per_page=100,
        error_out=False,
    )
    return {
        "items": [serialize(item) for item in result.items],
        "count": len(result.items),
        "total": result.total,
        "page": result.page,
        "pages": result.pages,
    }
