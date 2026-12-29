"""İşaretSes backend paketi (Application Factory)."""
from flask import Flask

from backend.config import BASE_DIR, get_config
from backend.extensions import csrf, db, limiter, login_manager, migrate
from backend.security import init_security


def create_app(config_name=None):
    """Flask uygulamasını oluşturur.

    config_name verilmezse APP_ENV ortam değişkeni kullanılır.
    """
    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "frontend" / "templates"),
        static_folder=str(BASE_DIR / "frontend" / "static"),
        static_url_path="/static",
    )
    app.config.from_mapping(get_config(config_name))
    init_security(app)

    db.init_app(app)
    migrate.init_app(app, db, directory=str(BASE_DIR / "migrations"))
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    # Modeller import edilmeden migration araçları tabloları göremez.
    from backend import models  # noqa: F401
    from backend.cli import register_commands
    from backend.errors import register_error_handlers
    from backend.routes import register_blueprints

    from ai.scripts.web_model_service import init_prediction
    init_prediction(app)
    register_blueprints(app)
    from backend.pwa import pwa_bp
    app.register_blueprint(pwa_bp)
    register_error_handlers(app)
    register_commands(app)
    return app

