"""Blueprint kayıtları. Yeni modüller burada uygulamaya eklenir."""
from backend.routes.auth import auth_bp
from backend.routes.main import main_bp


def register_blueprints(app):
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
