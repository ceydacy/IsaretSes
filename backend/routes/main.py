"""Sayfalar ve sistem durumu."""
from flask import Blueprint, abort, current_app, redirect, render_template, url_for
from flask_login import current_user
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.extensions import db
from backend.utils.responses import error_response, success_response

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    return render_template("index.html")


@main_bp.get("/recognition")
def recognition():
    return render_template("recognition.html")


@main_bp.get("/dictionary")
def dictionary():
    return render_template("dictionary.html")


@main_bp.get("/education")
def education():
    return render_template("education.html")


@main_bp.get("/quiz")
def quiz():
    return render_template("quiz.html")


@main_bp.get("/events")
def events():
    return render_template("events.html")


@main_bp.get("/feedback")
def feedback():
    return render_template("feedback.html")


@main_bp.get("/login")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    return render_template("login.html")


@main_bp.get("/register")
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    return render_template("register.html")


@main_bp.get("/admin")
def admin():
    if not current_user.is_authenticated:
        return redirect(url_for("main.login"))
    if not current_user.is_admin:
        abort(403)
    return render_template("admin.html")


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
