"""Blueprint kayıtları. Yeni modüller burada uygulamaya eklenir."""
from backend.routes.auth import auth_bp
from backend.routes.dictionary import dictionary_bp
from backend.routes.events import events_bp
from backend.routes.feedback import feedback_bp
from backend.routes.lessons import lessons_bp
from backend.routes.main import main_bp
from backend.routes.predict import predict_bp
from backend.routes.quiz import quiz_bp


def register_blueprints(app):
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dictionary_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(feedback_bp)
    app.register_blueprint(lessons_bp)
    app.register_blueprint(predict_bp)
    app.register_blueprint(quiz_bp)