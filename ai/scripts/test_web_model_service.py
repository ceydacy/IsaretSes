"""Model-service and Flask contract tests. No model, camera or MySQL required."""
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

from .web_model_service import ModelService, ModelUnavailable


class FakeEngine:
    threshold = .65

    def predict_payload(self, payload):
        if payload != {"keypoints": [], "confidences": []}:
            raise ValueError("bad payload")
        return {"status": "uncertain", "word": None, "confidence": None}


class ServiceTests(unittest.TestCase):
    def test_unconfigured(self):
        service = ModelService()
        self.assertEqual(service.status(), {"ready": False})
        with self.assertRaises(ModelUnavailable):
            service.predict({})

    def test_load_once(self):
        calls = []
        def loader(path):
            calls.append(path)
            return FakeEngine()
        service = ModelService("test.zip", loader)
        with ThreadPoolExecutor(max_workers=5) as pool:
            states = list(pool.map(lambda _: service.status(), range(12)))
        self.assertTrue(all(state["ready"] for state in states))
        self.assertEqual(calls, ["test.zip"])

    def test_failure_no_fake_result(self):
        calls = []
        def broken(path):
            calls.append(path)
            raise RuntimeError("private")
        service = ModelService("private.zip", broken)
        for _ in range(2):
            self.assertEqual(service.status(), {"ready": False})
        self.assertEqual(len(calls), 1)
        with self.assertRaises(ModelUnavailable):
            service.predict({})

    def test_status_reports_actual_mode(self):
        engine = FakeEngine()
        engine.execution_mode, engine.fallback_from = "eager", "graph"
        service = ModelService("bundle", lambda _: engine)
        status = service.status()
        self.assertEqual(status["execution_mode"], "eager")
        self.assertEqual(status["fallback_from"], "graph")

    @patch("ai.scripts.live_inference.read_package", return_value="package")
    @patch("ai.scripts.live_inference.load_preferred_engine")
    def test_service_default_and_override(self, load, read):
        load.return_value = FakeEngine()
        with patch.dict("os.environ", {"MODEL_EXECUTION_MODE": "graph"}):
            self.assertTrue(ModelService("bundle").status()["ready"])
            load.assert_called_with("package", preferred="graph")
            self.assertTrue(ModelService("bundle", execution_mode="eager").status()["ready"])
            load.assert_called_with("package", preferred="eager")

    def test_payload_forwarding(self):
        service = ModelService("test.zip", lambda _: FakeEngine())
        self.assertIsNone(service.predict({"keypoints": [], "confidences": []})["word"])
        with self.assertRaises(ValueError):
            service.predict({"image": "not allowed"})


try:
    from .web_demo import create_demo
except ImportError:
    create_demo = None


@unittest.skipIf(create_demo is None, "Flask / Flask-WTF unavailable")
class FlaskTests(unittest.TestCase):
    def setUp(self):
        self.app = create_demo()
        self.app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
        self.client = self.app.test_client()

    def test_missing(self):
        self.assertEqual(self.client.get("/api/model/status").json["data"], {"ready": False})
        self.assertEqual(self.client.post("/api/predict", json={}).status_code, 503)

    def test_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"captureBtn", response.data)

    def test_predictions(self):
        self.app.extensions["isaretses_model"] = ModelService("fake.zip", lambda _: FakeEngine())
        self.assertTrue(self.client.get("/api/model/status").json["data"]["ready"])
        self.assertEqual(self.client.post("/api/predict", json={"image": "x"}).status_code, 400)
        response = self.client.post("/api/predict", json={"keypoints": [], "confidences": []})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json["data"]["word"])

    def test_csrf(self):
        self.app.config["WTF_CSRF_ENABLED"] = True
        self.assertEqual(self.client.post("/api/predict", json={}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
