"""Temporary full-stack LiteRT web smoke test. No public ports or live DB changes."""
from __future__ import annotations
import base64
import hashlib
import http.client
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from http.cookies import SimpleCookie

ROOT = Path(__file__).resolve().parents[1]
BUNDLE_SHA = "3991d6d9910c3510784e490aea6fbd57488e861c888139af7a8a707cd4d528c4"
HOST = "lite-probe.invalid"


def inside():
    """Exercise real Gunicorn HTTP app over its own loopback, with proxy simulation."""
    auth = "Basic " + base64.b64encode(("lite-probe:" + os.environ["DEMO_ACCESS_PASSWORD"]).encode()).decode()
    jar = {}
    def req(path, body=None, csrf=None, authorized=True, scheme="https"):
        headers = {"Host": HOST, "X-Forwarded-Proto": scheme, "Referer": f"https://{HOST}/recognition"}
        if authorized:
            headers["Authorization"] = auth
        if jar:
            headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in jar.items())
        if csrf:
            headers["X-CSRFToken"] = csrf
        if body is not None:
            headers["Content-Type"] = "application/json"
        conn = http.client.HTTPConnection("127.0.0.1", 8000, timeout=120)
        try:
            conn.request("POST" if body is not None else "GET", path,
                         body=None if body is None else json.dumps(body), headers=headers)
            response = conn.getresponse()
            for key, value in response.getheaders():
                if key.lower() == "set-cookie":
                    cookie = SimpleCookie(); cookie.load(value)
                    jar.update({k: v.value for k, v in cookie.items()})
            return response.status, response.read(1_000_000)
        finally:
            conn.close()
    def check(condition, label):
        if not condition:
            raise RuntimeError("Basarisiz: " + label)
    deadline = time.monotonic() + 60
    while True:
        try:
            if req("/", authorized=False)[0] == 401:
                break
        except (OSError, http.client.HTTPException):
            pass
        if time.monotonic() >= deadline:
            raise RuntimeError("Gunicorn baslatilamadi.")
        time.sleep(1)
    check(req("/", scheme="http")[0] == 403, "HTTP engeli")
    for path in ["/", "/recognition", "/api/health", "/api/model/status", "/manifest.webmanifest", "/sw.js"]:
        check(req(path, authorized=False)[0] == 401, "parolasiz erisim " + path)
    s, body = req("/api/health")
    check(s == 200 and json.loads(body)["data"]["database"] == "ok", "MySQL saglik")
    s, body = req("/api/model/status")
    state = json.loads(body)["data"]
    check(s == 200 and state.get("ready") and state.get("classes") == 15 and state.get("execution_mode") == "litert", "15 sinif LiteRT")
    for path in ["/", "/recognition", "/dictionary", "/education", "/quiz", "/events", "/feedback", "/login", "/register", "/sw.js"]:
        check(req(path)[0] == 200, "sayfa " + path)
    s, body = req("/manifest.webmanifest")
    check(s == 200 and json.loads(body).get("short_name") == "İşaretSes", "PWA manifest")
    s, body = req("/api/auth/csrf-token")
    check(s == 200, "CSRF token")
    csrf = json.loads(body)["data"]["csrf_token"]
    empty = {"keypoints": [], "confidences": []}
    check(req("/api/predict", empty)[0] == 400, "CSRF korumasi")
    # Invalid shape should be rejected, not produce a fabricated word.
    check(req("/api/predict", {"image": "no"}, csrf)[0] == 400, "gecersiz payload")
    # Deterministic, artificial landmarks; not a TID sign or a real user.
    points = [[[.25 + (j % 12)*.03 + t*.0005, .30+(j % 9)*.025] for j in range(75)] for t in range(30)]
    for frame in points:
        frame[11], frame[12] = [.35, .4], [.65, .4]
    conf = [[1.0]*75 for _ in points]
    payload = {"keypoints": points, "confidences": conf}
    times = []
    for _ in range(20):
        start = time.perf_counter()
        s, body = req("/api/predict", payload, csrf)
        pred = json.loads(body).get("data", {})
        check(s == 200 and pred.get("status") in ("accepted", "uncertain") and pred.get("inference_ms") is not None, "gercek LiteRT cikarimi")
        times.append((time.perf_counter()-start)*1000)
    print("HTTP korumasi, MySQL, sayfalar, PWA, CSRF ve 20 sentetik /api/predict istegi basarili.")
    print(f"Yerel HTTP medyan: {sorted(times)[len(times)//2]:.2f} ms (gercek kamera gecikmesi degil).")


def run(bundle, lite):
    if bundle.stat().st_size > 10 * 1024*1024 or hashlib.sha256(bundle.read_bytes()).hexdigest() != BUNDLE_SHA:
        raise ValueError("Orijinal V2 ZIP dogrulanamadi.")
    name = "isaretses_lite_" + secrets.token_hex(5)
    with tempfile.TemporaryDirectory(prefix="isaretses-lite-web-") as tmp:
        p = Path(tmp)
        # Host directory 0700; only read-only copies are mounted into this test.
        model = p / "v2.zip"; shutil.copyfile(bundle, model); model.chmod(0o644)
        dest = p / "lite"; dest.mkdir(mode=0o755)
        for filename in ("model.tflite", "manifest.json", "synthetic_reference.npz"):
            source = lite / filename
            if not source.is_file() or source.is_symlink() or source.stat().st_size > 8*1024*1024:
                raise ValueError("LiteRT ozel dosyasi gecersiz: " + filename)
            target = dest / filename; shutil.copyfile(source, target); target.chmod(0o644)
        cfg = {"DB_PASSWORD": secrets.token_hex(32), "MYSQL_ROOT_PASSWORD": secrets.token_hex(32),
            "SECRET_KEY": secrets.token_hex(32), "DEMO_ACCESS_PASSWORD": secrets.token_urlsafe(32),
            "PROBE_BUNDLE": str(model), "PROBE_LITE_DIR": str(dest)}
        envfile = p / "probe.env"
        fd = os.open(envfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as env:
            env.write("".join(f"{k}={v}\n" for k,v in cfg.items()))
        base = ["docker", "compose", "-p", name, "--env-file", str(envfile), "-f", str(ROOT/"deploy/compose.lite-probe.yaml")]
        env = {k:v for k,v in os.environ.items() if k not in cfg}
        def compose(*args, check=True):
            return subprocess.run(base+list(args), cwd=ROOT, env=env, check=check)
        try:
            compose("build", "app")
            compose("up", "-d", "--wait", "db")
            compose("run", "--rm", "app", "python", "-m", "flask", "--app", "run", "db", "upgrade")
            compose("run", "--rm", "-e", "APP_ENV=development", "app", "python", "-m", "flask", "--app", "run", "seed-demo")
            compose("up", "-d", "app")
            compose("exec", "-T", "app", "python", "/app/deploy/lite_web_probe.py", "inside")
            app_id = subprocess.check_output(base+["ps", "-q", "app"], cwd=ROOT, env=env, text=True).strip()
            db_id = subprocess.check_output(base+["ps", "-q", "db"], cwd=ROOT, env=env, text=True).strip()
            subprocess.run(["docker", "stats", "--no-stream", app_id, db_id], check=True)
            print("Bellek limiti: app 384 MiB. Model/Flask testi tamamlandi; fiziksel kamera testi degildir.")
        finally:
            # Only the randomly named probe project and its new DB volume are removed.
            compose("down", "-v", "--remove-orphans", check=False)
            print("Gecici test konteynerleri kapatildi. Mevcut canli demo degistirilmedi.")


if __name__ == "__main__":
    if sys.argv[1:] == ["inside"]:
        inside()
    elif len(sys.argv) == 3:
        run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    else:
        raise SystemExit("usage: lite_web_probe.py V2_ZIP LITE_PROBE_DIR")
