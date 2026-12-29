"""Short-lived, restricted academic testing in an existing GitHub Codespace.
Never makes a port public, commits credentials, or opens the local Windows app.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / "deploy" / ".env.academic"
BUNDLE = ROOT / "deploy" / "private" / "results_v2_20261225_161807_paket.zip"
BUNDLE_SHA = "3991d6d9910c3510784e490aea6fbd57488e861c888139af7a8a707cd4d528c4"
PORT = 8000


def codespace_host(env):
    if env.get("CODESPACES") != "true":
        raise ValueError("Bu komut yalnız GitHub Codespaces bulut ortamında çalışır.")
    name = env.get("CODESPACE_NAME", "")
    domain = env.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,120}", name) or domain != "app.github.dev":
        raise ValueError("Codespaces HTTPS adresi doğrulanamadı.")
    return f"{name}-{PORT}.{domain}"


def verified_bundle(path):
    if path.is_symlink() or path.parent.is_symlink() or not path.is_file() or path.stat().st_size > 10 * 1024 * 1024:
        raise ValueError("Orijinal V2 ZIP'i deploy/private/ klasörüne yükleyin.")
    if hashlib.sha256(path.read_bytes()).hexdigest() != BUNDLE_SHA:
        raise ValueError("ZIP özeti eşleşmiyor. Yalnız doğrulanmış 15 sınıflı V2 kullanılabilir.")


def read_config(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Özel demo ayarları yok. Önce start komutunu çalıştırın.")
    if path.stat().st_mode & 0o077:
        raise ValueError("Özel ayarlar yalnız sahip tarafından okunabilir olmalıdır (chmod 600).")
    return dict(line.split("=", 1) for line in path.read_text().splitlines() if "=" in line)


def make_config(path, host, bundle):
    if path.exists() or path.is_symlink():
        config = read_config(path)
        if (config.get("ALLOWED_HOSTS") != host or
                config.get("V2_MODEL_HOST_PATH") != str(bundle) or
                config.get("ACADEMIC_DEPLOYMENT_APPROVED") != "yes"):
            raise ValueError("Mevcut özel yapılandırma farklı bir ortama ait; üzerine yazılmadı.")
        return config
    config = {
        "DB_PASSWORD": secrets.token_hex(32),
        "MYSQL_ROOT_PASSWORD": secrets.token_hex(32),
        "SECRET_KEY": secrets.token_hex(32),
        "DEMO_ACCESS_USER": "isaretses-demo",
        "DEMO_ACCESS_PASSWORD": secrets.token_urlsafe(32),
        "ALLOWED_HOSTS": host,
        "V2_MODEL_HOST_PATH": str(bundle),
        "ACADEMIC_DEPLOYMENT_APPROVED": "yes",
    }
    # Compose env syntax: safe, no whitespace or shell metacharacters in the path.
    if not re.fullmatch(r"[a-zA-Z0-9_./-]+", str(bundle)):
        raise ValueError("Beklenmeyen model yolu.")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write("".join(f"{key}={value}\n" for key, value in config.items()))
    return config


def compose(*args, check=True):
    # Avoid shell variables silently overriding the dedicated .env.academic.
    cfg = read_config(ENV_FILE)
    env = {key: value for key, value in os.environ.items() if key not in cfg}
    return subprocess.run(
        ["docker", "compose", "--project-name", "isaretses_codespace",
         "--env-file", str(ENV_FILE), "-f", str(ROOT / "deploy/compose.yaml"), *args],
        cwd=ROOT, check=check, env=env,
    )


def request(path, host, auth=None, scheme="https", timeout=15):
    # This is a local simulation of the trusted proxy, not an external TLS test.
    headers = {"Host": host, "X-Forwarded-Proto": scheme}
    if auth is not None:
        headers["Authorization"] = "Basic " + base64.b64encode(auth.encode()).decode()
    conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=timeout)
    try:
        conn.request("GET", path, headers=headers)
        response = conn.getresponse()
        return response.status, response.getheader("WWW-Authenticate", ""), response.read(1_000_000)
    finally:
        conn.close()


def verify_service(config):
    host = config["ALLOWED_HOSTS"]
    auth = config["DEMO_ACCESS_USER"] + ":" + config["DEMO_ACCESS_PASSWORD"]
    if request("/", host, auth, "http")[0] != 403:
        raise RuntimeError("HTTP koruması başarısız.")
    for path in ["/", "/api/health", "/api/model/status", "/manifest.webmanifest",
                 "/sw.js", "/static/pwa/icon-192.png"]:
        status, challenge, _ = request(path, host)
        if status != 401 or not challenge.startswith("Basic"):
            raise RuntimeError("Parolasız erişim reddedilmedi: " + path)
    if request("/", host, "invalid:invalid")[0] != 401:
        raise RuntimeError("Yanlış parola reddedilmedi.")
    s, _, body = request("/api/health", host, auth)
    health = json.loads(body).get("data", {})
    if s != 200 or health.get("application") != "ok" or health.get("database") != "ok":
        raise RuntimeError("Flask/MySQL hazır değil.")
    s, _, body = request("/api/health", "localhost:8000", auth)
    if s != 200 or json.loads(body).get("data", {}).get("database") != "ok":
        raise RuntimeError("Codespaces localhost proxy Host eşlemesi çalışmıyor.")
    if request("/api/health", "unapproved.invalid", auth)[0] != 400:
        raise RuntimeError("Onaysız Host reddedilmedi.")
    s, _, body = request("/api/model/status", host, auth, timeout=120)
    result = json.loads(body).get("data", {})
    if s != 200 or result.get("ready") is not True or result.get("classes") != 15:
        raise RuntimeError("Gerçek 15 sınıflı model hazır değil.")
    s, _, body = request("/manifest.webmanifest", host, auth)
    if s != 200 or json.loads(body).get("short_name") != "İşaretSes":
        raise RuntimeError("PWA manifesti doğrulanamadı.")
    if request("/sw.js", host, auth)[0] != 200:
        raise RuntimeError("PWA service worker hazır değil.")
    print("Yerel proxy simülasyonu: HTTP/parola koruması, Flask, MySQL, V2 (15), PWA hazır.")
    print("Gerçek HTTPS, tarayıcı kamera ve cihaz kurulumu henüz ayrıca test edilmeli.")


def start(host, approved):
    if not approved:
        raise ValueError("Yalnız izinli akademik test için --approved gerekir.")
    verified_bundle(BUNDLE)
    # The file is read by a non-root process in Docker. The parent is private.
    BUNDLE.parent.chmod(0o700)
    BUNDLE.chmod(0o644)
    config = make_config(ENV_FILE, host, BUNDLE)
    subprocess.run(["docker", "compose", "version"], check=True)
    compose("config", "--quiet")
    # Keep the port private in Codespaces. It is not made public here.
    try:
        compose("stop", "app")
        compose("build", "app")
        compose("up", "-d", "--wait", "db")
        compose("run", "--rm", "app", "python", "-m", "flask", "--app", "run", "db", "upgrade")
        compose("run", "--rm", "-e", "APP_ENV=development", "app", "python", "-m", "flask", "--app", "run", "seed-demo")
        compose("up", "-d", "app")
        deadline = time.monotonic() + 75
        while True:
            try:
                if request("/", host)[0] == 401:
                    break
            except (OSError, http.client.HTTPException):
                pass
            if time.monotonic() >= deadline:
                raise RuntimeError("Uygulama zamanında başlamadı.")
            time.sleep(2)
        verify_service(config)
    except BaseException:
        compose("stop", "app", check=False)
        raise
    print(f"Özel test adresi: https://{host}/")
    print("Ports: 8000 Private kalsın. Önce tarayıcıda doğrulayın.")
    print("Demo erişim bilgilerini kendi terminalinizde 'credentials' ile görüntüleyin.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("start", "check", "credentials", "stop"))
    parser.add_argument("--approved", action="store_true")
    arg = parser.parse_args()
    try:
        host = codespace_host(os.environ)
        if arg.action == "start":
            start(host, arg.approved)
        else:
            config = read_config(ENV_FILE)
            if config.get("ALLOWED_HOSTS") != host:
                raise ValueError("Yapılandırma bu Codespace'e ait değil.")
            if arg.action == "check":
                verify_service(config)
            elif arg.action == "credentials":
                print("Yalnız kendi ekranınızda; bu çıktıyı sohbet/GitHub'a yapıştırmayın.")
                print("Kullanıcı: " + config["DEMO_ACCESS_USER"])
                print("Parola: " + config["DEMO_ACCESS_PASSWORD"])
            else:
                compose("stop")
                print("Sunucular durduruldu. GitHub Codespace'i de Stop edin.")
        return 0
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError,
            http.client.HTTPException, KeyError) as exc:
        print("Demo hazır değil:", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
