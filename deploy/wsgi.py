"""Production entry point for a restricted, approved academic server."""
import os
from pathlib import Path

from werkzeug.middleware.proxy_fix import ProxyFix

from backend import create_app
from deploy.gate import AcademicDemoGate, CodespacesCanonicalHost


def required(name):
    value = os.environ.get(name, "").strip()
    if not value or value == "CHANGE_ME":
        raise RuntimeError(f"Deployment requires {name}.")
    return value


def build_application():
    if os.environ.get("APP_ENV") != "production":
        raise RuntimeError("The hosted entry point requires APP_ENV=production.")
    if os.environ.get("ACADEMIC_DEPLOYMENT_APPROVED") != "yes":
        raise RuntimeError("Confirm institutional/academic model hosting permission before deployment.")
    if len(required("SECRET_KEY")) < 32:
        raise RuntimeError("Configure a strong independent SECRET_KEY.")
    hosts = [host.strip() for host in required("ALLOWED_HOSTS").split(",")]
    if not all(host and "." in host and "*" not in host and "/" not in host for host in hosts):
        raise RuntimeError("ALLOWED_HOSTS must contain explicit approved hostnames.")
    proxy_count = os.environ.get("TRUSTED_PROXY_COUNT", "0")
    if proxy_count not in {"0", "1"}:
        raise RuntimeError("TRUSTED_PROXY_COUNT must be 0 or 1.")
    model_path = Path(required("MODEL_BUNDLE"))
    if not model_path.is_file():
        raise RuntimeError("Mount the approved V2 package read-only.")
    from ai.scripts.live_inference import read_package
    package = read_package(model_path)
    if package.model_sha256 != "ecfe7192f9f2a6b1c50e05704a0bc6ea5e58b7ee725e4377bee12fd1b1313733":
        raise RuntimeError("Only the verified 15-class V2 model may run in this demo.")
    app = create_app("production")
    app.config["TRUSTED_HOSTS"] = hosts
    # GitHub forwards Host as localhost:8000 (observed in the real Codespace).
    # Only for one explicitly configured Codespaces origin and the trusted
    # loopback reverse proxy. The HTTPS/authentication gate stays outside it.
    if proxy_count == "1" and len(hosts) == 1 and CodespacesCanonicalHost.matches(hosts[0]):
        app.wsgi_app = CodespacesCanonicalHost(app.wsgi_app, hosts[0])
    app.wsgi_app = AcademicDemoGate(
        app.wsgi_app, required("DEMO_ACCESS_USER"), required("DEMO_ACCESS_PASSWORD")
    )
    if proxy_count == "1":
        # Enable only when exactly one trusted reverse proxy normalizes these
        # headers and the application port is not externally reachable.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    return app


app = build_application()
