"""Uygulamanın başlangıç noktası: python run.py"""
from backend import create_app

app = create_app()

if __name__ == "__main__":
    # Yalnızca bu bilgisayardan erişilebilir. Yayında WSGI sunucusu kullanılacak.
    app.run(host="127.0.0.1", port=5000, debug=app.config["DEBUG"])
