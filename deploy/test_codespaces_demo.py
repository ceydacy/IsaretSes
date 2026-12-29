"""Offline tests of the setup helper; no actual Codespaces or Docker."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main, mock

from deploy import codespaces_demo as demo


class CodespacesDemoTests(TestCase):
    def test_host_restricts_environment(self):
        with self.assertRaises(ValueError):
            demo.codespace_host({})
        env = {"CODESPACES": "true", "CODESPACE_NAME": "demo123",
               "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN": "app.github.dev"}
        self.assertEqual(demo.codespace_host(env), "demo123-8000.app.github.dev")
        with self.assertRaises(ValueError):
            demo.codespace_host({**env, "CODESPACE_NAME": "evil/path"})
        with self.assertRaises(ValueError):
            demo.codespace_host({**env, "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN": "elsewhere.invalid"})

    def test_private_config_is_stable(self):
        with TemporaryDirectory() as d:
            path = Path(d) / ".env.academic"
            bundle = Path(d) / "demo.zip"
            host = "demo123-8000.app.github.dev"
            cfg = demo.make_config(path, host, bundle)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(cfg, demo.make_config(path, host, bundle))
            self.assertNotEqual(cfg["DB_PASSWORD"], cfg["MYSQL_ROOT_PASSWORD"])
            self.assertNotEqual(cfg["SECRET_KEY"], cfg["DEMO_ACCESS_PASSWORD"])
            with self.assertRaises(ValueError):
                demo.make_config(path, "other-8000.app.github.dev", bundle)
            path.chmod(0o644)
            with self.assertRaises(ValueError):
                demo.read_config(path)

    def test_bad_bundle_rejected(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "demo.zip"
            with self.assertRaises(ValueError):
                demo.verified_bundle(path)
            path.write_bytes(b"not the approved ZIP")
            with self.assertRaises(ValueError):
                demo.verified_bundle(path)

    def test_check_requires_protection_and_model(self):
        cfg = {"ALLOWED_HOSTS": "demo-8000.app.github.dev",
               "DEMO_ACCESS_USER": "demo", "DEMO_ACCESS_PASSWORD": "test-only"}
        def reply(path, host, auth=None, scheme="https", timeout=15):
            if scheme == "http":
                return 403, "", b""
            if auth != "demo:test-only":
                return 401, "Basic realm=test", b""
            if host not in {cfg["ALLOWED_HOSTS"], "localhost:8000"}:
                return 400, "", b""
            payload = {"/api/health": b'{"data":{"application":"ok","database":"ok"}}',
                       "/api/model/status": b'{"data":{"ready":true,"classes":15}}',
                       "/manifest.webmanifest": '{"short_name":"İşaretSes"}'.encode()}
            return 200, "", payload.get(path, b"")
        with mock.patch.object(demo, "request", side_effect=reply):
            demo.verify_service(cfg)
        with mock.patch.object(demo, "request", return_value=(200, "", b"")):
            with self.assertRaises(RuntimeError):
                demo.verify_service(cfg)
        def not_ready(*args, **kwargs):
            if args[0] == "/api/model/status" and len(args) > 2 and args[2] is not None:
                return 200, "", b'{"data":{"ready":false}}'
            return reply(*args, **kwargs)
        with mock.patch.object(demo, "request", side_effect=not_ready):
            with self.assertRaises(RuntimeError):
                demo.verify_service(cfg)


if __name__ == "__main__":
    main()
