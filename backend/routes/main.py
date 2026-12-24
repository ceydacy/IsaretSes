"""Ana sayfa ve sistem durumu."""
from flask import Blueprint, current_app, render_template
from jinja2 import TemplateNotFound
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.extensions import db
from backend.utils.responses import error_response, success_response

main_bp = Blueprint("main", __name__)

PLACEHOLDER = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><title>İşaretSes</title></head>
<body><h1>İşaretSes backend çalışıyor</h1>
<p>Her işaret bir ses, her ses bir köprü.</p>
<p><a href="/api/health">Sistem durumu</a></p></body></html>"""


@main_bp.get("/")
def index():
    try:
        return render_template("index.html")
    except TemplateNotFound as error:
        # Frontend henüz bu branch'te değilse backend tek başına çalışabilsin.
        if error.name != "index.html":
            raise
        return PLACEHOLDER


@main_bp.get("/api/health")
def health():
    """Uygulamanın ve MySQL bağlantısının durumu."""
    try:
        db.session.execute(text("SELECT 1"))
    except (SQLAlchemyError, RuntimeError) as error:
        db.session.rollback()
        current_app.logger.error("Health kontrolü: %s", type(error).__name__)
        return error_response(
            "Uygulama çalışıyor ancak veritabanına ulaşılamıyor.",
            "DATABASE_UNAVAILABLE",
            503,
            data={"application": "ok", "database": "unavailable"},
        )
    return success_response(
        {"application": "ok", "database": "ok"}, "Sistem çalışıyor."
    )
