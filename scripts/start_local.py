"""Windows/local launcher. Does not expose the server to the network."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from time import monotonic, sleep
from urllib.error import URLError
from urllib.request import urlopen
import webbrowser

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:5000/"


def health():
    try:
        with urlopen(URL + "api/health", timeout=2) as response:
            body = json.load(response)
            data = body.get("data", {}) if isinstance(body, dict) else {}
            return isinstance(data, dict) and data.get("application") == "ok" and data.get("database") == "ok"
    except (OSError, URLError, ValueError, TypeError):
        return False


def main():
    if not (ROOT / ".env").is_file():
        print("Önce proje kökünde .env ve veritabanı kurulumu tamamlanmalı.")
        return 1
    config = {**dotenv_values(ROOT / ".env"), **os.environ}
    if health():
        webbrowser.open(URL)
        print("İşaretSes zaten çalışıyor.")
        return 0
    try:
        with socket.create_connection(("127.0.0.1", 5000), timeout=1):
            print("5000 portu kullanımda ancak İşaretSes sağlıklı görünmüyor. Önce mevcut uygulamayı kontrol edin.")
            return 1
    except OSError:
        pass
    try:
        with socket.create_connection((config.get("DB_HOST") or "127.0.0.1", int(config.get("DB_PORT") or "3306")), timeout=3):
            pass
    except (OSError, ValueError):
        print("Veritabanı bağlantı noktası hazır değil. XAMPP > MySQL > Start ile başlatıp yeniden deneyin.")
        xampp = Path("C:/xampp/xampp-control.exe")
        if xampp.is_file() and os.name == "nt":
            os.startfile(str(xampp))
        return 1
    bundle = config.get("MODEL_BUNDLE") or str(Path.home() / "Downloads" / "results_v2_20261225_161807_paket.zip")
    path = Path(bundle)
    if not path.is_absolute():
        path = ROOT / path
    if not path.is_file():
        print("V2 paket bulunamadı. .env içindeki MODEL_BUNDLE yolunu doğru yerel pakete ayarlayın.")
        return 1
    env = {**os.environ, "MODEL_BUNDLE": str(path), "APP_ENV": "development", "FLASK_DEBUG": "0"}
    print("İşaretSes başlıyor. Kapatmak için Ctrl+C. XAMPP ve bu pencere açık kalmalı.", flush=True)
    proc = subprocess.Popen([sys.executable, str(ROOT / "run.py")], cwd=ROOT, env=env)
    try:
        deadline = monotonic() + 90
        while proc.poll() is None and monotonic() < deadline:
            if health():
                webbrowser.open(URL)
                print("Web uygulaması tarayıcıda açıldı.", flush=True)
                break
            sleep(1)
        else:
            if proc.poll() is None:
                print("Otomatik açma zaman aşımına uğradı. Uygulama logunu kontrol edin.", flush=True)
        return proc.wait()
    except KeyboardInterrupt:
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
