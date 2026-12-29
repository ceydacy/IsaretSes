"""Run in the existing local venv. No database connection is used."""
import json
from pathlib import Path
import unittest

from flask import Flask
from backend.pwa import pwa_bp
from backend.security import init_security

ROOT = Path(__file__).resolve().parents[1]


class PWARoutes(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__, static_folder=str(ROOT / "frontend/static"), static_url_path="/static")
        app.config["ENV_NAME"] = "development"
        app.register_blueprint(pwa_bp)
        init_security(app)
        self.client = app.test_client()

    def test_manifest_and_assets(self):
        response = self.client.get("/manifest.webmanifest")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/manifest+json")
        manifest = json.loads(response.data)
        self.assertEqual(manifest["scope"], "/")
        self.assertEqual(manifest["display"], "standalone")
        for icon in manifest["icons"]:
            asset = self.client.get(icon["src"])
            self.assertEqual(asset.status_code, 200)
            self.assertEqual(asset.mimetype, "image/png")

    def test_worker_scope_and_headers(self):
        worker = self.client.get("/sw.js")
        self.assertEqual(worker.status_code, 200)
        self.assertEqual(worker.mimetype, "application/javascript")
        self.assertEqual(worker.headers["Service-Worker-Allowed"], "/")
        self.assertEqual(worker.headers["Cache-Control"], "no-store")


if __name__ == "__main__":
    unittest.main()
