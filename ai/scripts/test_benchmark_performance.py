"""Faz 6 benchmark araç testleri; gerçek performans ölçümü değildir."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from .benchmark_performance import (
    METRICS, benchmark_group, compare_execution_outputs, measure_request, obtain_csrf,
    summarize, summarize_rows, synthetic_landmarks, write_reports
)
from .live_inference import RecognitionEngine, trackable_frames


class FakeResponse:
    def __init__(self, data=None, code=200):
        self.data, self.status_code = data, code

    def get_json(self):
        return self.data

    def get_data(self, as_text=False):
        return '<meta name="csrf-token" content="test-token">'


class FakeClient:
    def __init__(self, fail=False):
        self.calls = 0
        self.fail = fail

    def get(self, url):
        return FakeResponse()

    def post(self, url, json, headers):
        self.calls += 1
        assert url == "/api/predict"
        assert headers["X-CSRFToken"] == "test-token"
        assert set(json) == {"keypoints", "confidences"}
        # Fake timing zero intentionally, not a claim about performance.
        return FakeResponse({"success": not self.fail, "data": {
            "status": "uncertain", "frame_count": len(json["keypoints"]),
            "processing_ms": 0.0, "inference_ms": None if self.fail else 0.0
        }}, 503 if self.fail else 200)


class BenchmarkTests(unittest.TestCase):
    def test_payload_shape_quality_and_determinism(self):
        for n in (30, 85, 150):
            p, c = synthetic_landmarks(n)
            self.assertEqual(p.shape, (n, 75, 3))
            self.assertEqual(c.shape, (n, 75))
            self.assertTrue(trackable_frames(p, c).all())
            np.testing.assert_array_equal(p, synthetic_landmarks(n)[0])
        with self.assertRaises(ValueError):
            synthetic_landmarks(9)

    def test_statistics(self):
        s = summarize([10, 20, 30, 40, 50])
        self.assertEqual(s["median"], 30)
        self.assertEqual(s["mean"], 30)
        self.assertEqual(s["min"], 10)
        self.assertEqual(s["max"], 50)
        self.assertAlmostEqual(s["p95"], 48)
        with self.assertRaises(ValueError):
            summarize([])
        with self.assertRaises(ValueError):
            summarize([np.nan])

    def test_warmups_excluded_and_token_used(self):
        client = FakeClient()
        token = obtain_csrf(client)
        rows = benchmark_group(client, token, 30, runs=3, warmup=2)
        self.assertEqual(client.calls, 5)
        self.assertEqual(len(rows), 3)
        self.assertEqual([r["trial"] for r in rows], [1, 2, 3])
        self.assertEqual(summarize_rows(rows)["30"]["api_test_client_ms"]["count"], 3)
        self.assertEqual(set(rows[0]), {"frames", "trial", "prediction_status", *METRICS})

    def test_http_or_model_failure_not_counted(self):
        client = FakeClient(fail=True)
        p, c = synthetic_landmarks(30)
        with self.assertRaises(RuntimeError):
            measure_request(client, "test-token",
                            {"keypoints": p.tolist(), "confidences": c.tolist()}, p, c, 30, 1)

    def test_parity_accepts_matching_output(self):
        a = np.full((1, 15), .02, dtype=np.float32)
        a[0, 0] = .72
        ref = RecognitionEngine(lambda _: a)
        other = RecognitionEngine(lambda _: a.copy())
        result = compare_execution_outputs(ref, other, [30, 85, 85])
        self.assertEqual(result["synthetic_cases"], 2)
        self.assertEqual(result["max_probability_abs_diff"], 0)
        self.assertTrue(result["argmax_and_threshold_decision_equal"])

    def test_parity_rejects_changed_class_or_threshold(self):
        a = np.full((1, 15), .02, dtype=np.float32)
        a[0, 0] = .72
        b = np.roll(a, 1, axis=1)
        ref = RecognitionEngine(lambda _: a)
        with self.assertRaises(RuntimeError):
            compare_execution_outputs(ref, RecognitionEngine(lambda _: b), [30])
        with self.assertRaises(RuntimeError):
            compare_execution_outputs(ref, RecognitionEngine(lambda _: a, threshold=.8), [30])

    def test_new_report_written_and_existing_not_overwritten(self):
        rows = benchmark_group(FakeClient(), "test-token", 30, runs=2, warmup=0)
        with tempfile.TemporaryDirectory() as tmp, patch(
                "ai.scripts.benchmark_performance.write_graph", return_value=False):
            out = Path(tmp) / "report"
            write_reports(rows, {"protocol": "FAKE TEST ONLY"}, out)
            self.assertTrue((out / "latency_trials.csv").is_file())
            document = json.loads((out / "latency_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(document["summary_by_frame_count_ms"]["30"]["model_inference_ms"]["count"], 2)
            self.assertNotIn("keypoints", (out / "latency_trials.csv").read_text())
            with self.assertRaises(FileExistsError):
                write_reports(rows, {}, out)


if __name__ == "__main__":
    unittest.main()
