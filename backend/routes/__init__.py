"""Blueprint kayıtları. Yeni modüller burada uygulamaya eklenir."""
from backend.routes.admin import admin_bp
from backend.routes.auth import auth_bp
from backend.routes.dictionary import dictionary_bp
from backend.routes.events import events_bp
from backend.routes.feedback import feedback_bp
from backend.routes.lessons import lessons_bp
from backend.routes.main import main_bp
from backend.routes.prediction import prediction_bp
from backend.routes.quiz import quiz_bp

BLUEPRINTS = (
    main_bp,
    auth_bp,
    dictionary_bp,
    events_bp,
    feedback_bp,
    lessons_bp,
    quiz_bp,
    prediction_bp,
    admin_bp,
)


def register_blueprints(app):
    for blueprint in BLUEPRINTS:
        app.register_blueprint(blueprint)
