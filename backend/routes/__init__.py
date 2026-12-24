"""Blueprint kayıtları. Yeni modüller burada uygulamaya eklenir."""
from backend.routes.main import main_bp


def register_blueprints(app):
    app.register_blueprint(main_bp)
