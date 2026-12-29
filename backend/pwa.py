"""Installable shell; no account data or prediction results are cached."""
from pathlib import Path

from flask import Blueprint, current_app, send_from_directory

pwa_bp = Blueprint("pwa", __name__)


def _asset(name, mimetype):
    return send_from_directory(
        Path(current_app.static_folder) / "pwa", name, mimetype=mimetype
    )


@pwa_bp.get("/manifest.webmanifest")
def manifest():
    return _asset("manifest.webmanifest", "application/manifest+json")


@pwa_bp.get("/sw.js")
def service_worker():
    response = _asset("sw.js", "application/javascript")
    response.headers["Service-Worker-Allowed"] = "/"
    response.headers["Cache-Control"] = "no-store"
    return response
