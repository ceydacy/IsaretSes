import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from hashlib import sha256
import unittest
import numpy as np
from .lite_inference import load_lite_engine, EXPECTED_SHA

class FakeInterpreter:
    def __init__(self, **kwargs):
        self.calls = 0
    def allocate_tensors(self): pass
    def get_input_details(self):
        return [{"shape": (1,30,225), "dtype": np.float32, "index": 0}]
    def get_output_details(self):
        return [{"shape": (1,15), "dtype": np.float32, "index": 1}]
    def set_tensor(self, idx, x): pass
    def invoke(self): self.calls += 1
    def get_tensor(self, idx):
        y = np.zeros((1,15), np.float32); y[0,0] = 1
        return y

class LiteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        data = b"fake"
        (self.path/"model.tflite").write_bytes(data)
        self.meta = {"original_model_sha256": EXPECTED_SHA,
                     "lite_sha256": sha256(data).hexdigest(), "threshold": .65,
                     "synthetic_count": 64, "export_max_diff": 0.0,
                     "weight_quantization": False}
        self.write_meta()
        y = np.zeros((64,15), np.float32); y[:,0] = 1
        np.savez_compressed(self.path/"synthetic_reference.npz",
            inputs=np.zeros((64,30,225), np.float32), outputs=y)
        self.package = SimpleNamespace(model_sha256=EXPECTED_SHA, threshold=.65)
    def write_meta(self):
        (self.path/"manifest.json").write_text(json.dumps(self.meta))
    def test_engine(self):
        engine = load_lite_engine(self.package, self.path, interpreter_factory=FakeInterpreter)
        self.assertEqual(engine.execution_mode, "litert")
        self.assertEqual(engine.threshold, .65)
    def test_bad_digest(self):
        self.meta["lite_sha256"] = "a"*64; self.write_meta()
        with self.assertRaises(ValueError):
            load_lite_engine(self.package, self.path, interpreter_factory=FakeInterpreter)
    def test_bad_source(self):
        self.package.model_sha256 = "a"*64
        with self.assertRaises(ValueError):
            load_lite_engine(self.package, self.path, interpreter_factory=FakeInterpreter)
    def test_changed_threshold(self):
        self.meta["threshold"] = .1; self.write_meta()
        with self.assertRaises(ValueError):
            load_lite_engine(self.package, self.path, interpreter_factory=FakeInterpreter)
    def test_prediction_change(self):
        y = np.zeros((64,15), np.float32); y[:,1] = 1
        np.savez_compressed(self.path/"synthetic_reference.npz",
            inputs=np.zeros((64,30,225), np.float32), outputs=y)
        with self.assertRaises(RuntimeError):
            load_lite_engine(self.package, self.path, interpreter_factory=FakeInterpreter)

if __name__ == "__main__":
    unittest.main()
