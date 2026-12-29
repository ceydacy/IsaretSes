"""Verified, server-side V2 LiteRT inference; no TensorFlow import."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import zipfile
import numpy as np

from .live_inference import RecognitionEngine, _probabilities

EXPECTED_SHA = "ecfe7192f9f2a6b1c50e05704a0bc6ea5e58b7ee725e4377bee12fd1b1313733"
TOL = 1e-4


def _read(directory, name, max_bytes):
    path = directory / name
    if not path.is_file() or path.is_symlink() or path.stat().st_size > max_bytes:
        raise ValueError("LiteRT dosyasi eksik veya gecersiz: " + name)
    return path.read_bytes()


def load_lite_engine(package, directory, *, interpreter_factory=None):
    """Bind the locally derived artifact to the original V2; fail closed."""
    if package.model_sha256 != EXPECTED_SHA or not directory:
        raise ValueError("Dogrulanmis V2 / LiteRT dizini gerekli.")
    directory = Path(directory)
    meta = json.loads(_read(directory, "manifest.json", 16000))
    data = _read(directory, "model.tflite", 8 * 1024 * 1024)
    if (meta.get("original_model_sha256") != EXPECTED_SHA or
            meta.get("lite_sha256") != sha256(data).hexdigest() or
            meta.get("threshold") != package.threshold or
            meta.get("synthetic_count") != 64 or meta.get("weight_quantization") is not False or
            type(meta.get("export_max_diff")) not in (float, int) or
            not 0 <= meta["export_max_diff"] <= TOL):
        raise ValueError("LiteRT kaynak/ozet/esik dogrulamasi basarisiz.")
    # Synthetic references are not personal data. Their contents are checked before use.
    ref_bytes = _read(directory, "synthetic_reference.npz", 4 * 1024 * 1024)
    import io
    with zipfile.ZipFile(io.BytesIO(ref_bytes)) as z:
        if set(z.namelist()) != {"inputs.npy", "outputs.npy"} or len(z.namelist()) != 2 or sum(x.file_size for x in z.infolist()) > 4 * 1024 * 1024:
            raise ValueError("Referans arsivi gecersiz.")
    with np.load(io.BytesIO(ref_bytes), allow_pickle=False) as f:
        inputs, outputs = f["inputs"], f["outputs"]
    if (inputs.shape != (64, 30, 225) or outputs.shape != (64, 15) or
            inputs.dtype != np.float32 or not np.isfinite(inputs).all()):
        raise ValueError("Sentetik referans semasi uyusmuyor.")
    for row in outputs:
        _probabilities(row[None, :])

    if interpreter_factory is None:
        from ai_edge_litert.interpreter import Interpreter
        interpreter_factory = Interpreter
    interpreter = interpreter_factory(model_content=data, num_threads=1)
    interpreter.allocate_tensors()
    inp, out = interpreter.get_input_details(), interpreter.get_output_details()
    if (len(inp) != 1 or len(out) != 1 or tuple(inp[0]["shape"]) != (1, 30, 225) or
            tuple(out[0]["shape"]) != (1, 15) or inp[0]["dtype"] != np.float32 or
            out[0]["dtype"] != np.float32):
        raise ValueError("LiteRT tensör semasi uyusmuyor.")

    def predict(x):
        interpreter.set_tensor(inp[0]["index"], x)
        interpreter.invoke()
        return interpreter.get_tensor(out[0]["index"]).copy()

    # The engine serializes access to the interpreter.
    for x, ref in zip(inputs, outputs):
        y = _probabilities(predict(x[None, ...]))
        if (np.max(np.abs(y-ref)) > TOL or y.argmax() != ref.argmax() or
                (y.max() >= package.threshold) != (ref.max() >= package.threshold)):
            raise RuntimeError("LiteRT sentetik kaynak esdegerligi basarisiz.")
    engine = RecognitionEngine(predict, package.threshold)
    engine.warm_up()
    engine.execution_mode = "litert"
    engine.fallback_from = None
    return engine
