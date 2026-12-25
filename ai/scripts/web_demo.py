"""Local recognition screen without MySQL. Run with python -m ai.scripts.web_demo."""
import argparse
import secrets
from pathlib import Path

from flask import Flask, render_template
from flask_wtf import CSRFProtect
from jinja2 import ChoiceLoader, FileSystemLoader

from .web_model_service import init_prediction
from .web_prediction import prediction_bp, error


def create_demo(bundle=None, execution_mode=None):
    root = Path(__file__).resolve().parents[2]
    app = Flask(__name__, template_folder=str(root / "frontend/templates"),
                static_folder=str(root / "frontend/static"), static_url_path="/static")
    app.config.update(SECRET_KEY=secrets.token_hex(32), MAX_CONTENT_LENGTH=1024*1024,
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
    app.json.ensure_ascii = False
    app.jinja_loader = ChoiceLoader([FileSystemLoader(str(root / "ai/templates")), app.jinja_loader])
    CSRFProtect(app)
    init_prediction(app, bundle, execution_mode=execution_mode)
    app.register_blueprint(prediction_bp)

    @app.get("/")
    @app.get("/recognition")
    def page():
        return render_template("recognition.html")

    @app.errorhandler(413)
    def large(_):
        return error("İstek çok büyük.", "PAYLOAD_TOO_LARGE", 413)

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--port", type=int, default=5001)
    parser.add_argument("--execution-mode", choices=("graph", "eager"),
                        help="Varsayılan graph; MODEL_EXECUTION_MODE ile değiştirilebilir.")
    args = parser.parse_args()
    app = create_demo(args.bundle, execution_mode=args.execution_mode)
    status = app.extensions["isaretses_model"].status()
    if not status["ready"]:
        parser.exit(1, "Model yüklenemedi. Önce live_recognition --check çalıştırın.\n")
    print("Çıkarım modu:", status.get("execution_mode", "belirtilmedi"))
    if status.get("fallback_from"):
        print("Graph başlangıcı başarısız; eager geri dönüşü etkin.")
    print("Model hazır. Kamera testi: http://127.0.0.1:" + str(args.port))
    app.run(host="127.0.0.1", port=args.port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
