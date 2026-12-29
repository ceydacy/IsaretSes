"""IsaretSes V2 private LiteRT conversion and memory probe.

Run from the Codespaces repository root. Does not change the app, database,
working-tree branch, or original V2 model. No model data is sent to GitHub.
The standalone probe is not a full Flask or real TID accuracy test.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
from hashlib import sha256
from time import perf_counter

APP = "isaretses_codespace-app-1"
EXPECTED_SHA = "ecfe7192f9f2a6b1c50e05704a0bc6ea5e58b7ee725e4377bee12fd1b1313733"
IMAGE = "isaretses-litert-probe:2.4.1"
TOL = 1e-4


def samples():
    import numpy as np
    rng = np.random.default_rng(42)
    result = [np.zeros((1, 30, 225), np.float32)]
    for _ in range(30):
        result.append(rng.normal(size=(1, 30, 225)).astype(np.float32))
    for _ in range(33):
        xy = np.clip(rng.normal(size=(1, 30, 75, 2)), -8, 8).astype(np.float32)
        mask = (rng.random((1, 30, 75, 1)) > .2).astype(np.float32)
        result.append(np.concatenate([xy * mask, mask], axis=-1).reshape(1, 30, 225))
    return np.concatenate(result, axis=0)


def compare(reference, observed, threshold):
    import numpy as np
    a, b = np.asarray(reference), np.asarray(observed)
    if a.shape != b.shape or a.ndim != 2 or a.shape[1] != 15:
        raise RuntimeError("Cikis sekli uyusmuyor.")
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise RuntimeError("Sonlu olmayan olasilik.")
    delta = float(np.max(np.abs(a-b)))
    if delta > TOL or not np.array_equal(a.argmax(1), b.argmax(1)):
        raise RuntimeError(f"Model esdegerlik kontrolu basarisiz: {delta}")
    if not np.array_equal(a.max(1) >= threshold, b.max(1) >= threshold):
        raise RuntimeError("Guven esigi karari degisti.")
    return delta


def invoke(interpreter, x):
    interpreter.set_tensor(interpreter.get_input_details()[0]["index"], x)
    interpreter.invoke()
    return interpreter.get_tensor(interpreter.get_output_details()[0]["index"]).copy()


def export_model(folder):
    import numpy as np
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.python.framework.convert_to_constants import convert_variables_to_constants_v2
    from ai.scripts.live_inference import read_package

    os.umask(0o077)
    folder = Path(folder)
    package = read_package(os.environ["MODEL_BUNDLE"])
    if package.model_sha256 != EXPECTED_SHA:
        raise RuntimeError("Dogrulanmis V2 bulunamadi.")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "model.keras"
        path.write_bytes(package.model_bytes)
        model = keras.models.load_model(path, compile=False, safe_mode=True)
        def clone_layer(layer):
            config = layer.get_config()
            if isinstance(layer, keras.layers.Bidirectional):
                config["layer"]["config"]["unroll"] = True
                config["backward_layer"]["config"]["unroll"] = True
            return layer.__class__.from_config(config)
        clone = keras.models.clone_model(model, clone_function=clone_layer)
        clone.set_weights(model.get_weights())
        @tf.function(input_signature=[tf.TensorSpec([1, 30, 225], tf.float32)], autograph=False)
        def inference(x):
            return clone(x, training=False)
        frozen = convert_variables_to_constants_v2(inference.get_concrete_function())
        converter = tf.lite.TFLiteConverter.from_concrete_functions([frozen])
        converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS]
        converted = converter.convert()
        inputs = samples()
        ref = np.concatenate([model(x[None, ...], training=False).numpy() for x in inputs])
        interpreter = tf.lite.Interpreter(model_content=converted, num_threads=1)
        interpreter.allocate_tensors()
        predictions = np.concatenate([invoke(interpreter, x[None, ...]) for x in inputs])
        delta = compare(ref, predictions, package.threshold)
    (folder / "model.tflite").write_bytes(converted)
    np.savez_compressed(folder / "synthetic_reference.npz", inputs=inputs, outputs=ref)
    meta = {"original_model_sha256": EXPECTED_SHA, "lite_sha256": sha256(converted).hexdigest(),
            "threshold": package.threshold, "synthetic_count": len(inputs),
            "export_max_diff": delta, "weight_quantization": False}
    (folder / "manifest.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Donusum: {len(converted)/1024/1024:.2f} MiB; {len(inputs)} sentetik kontrol; fark={delta:.9g}")


def benchmark(folder):
    import numpy as np
    from ai_edge_litert.interpreter import Interpreter
    folder = Path(folder)
    meta = json.loads((folder / "manifest.json").read_text())
    if meta["original_model_sha256"] != EXPECTED_SHA or sha256((folder / "model.tflite").read_bytes()).hexdigest() != meta["lite_sha256"]:
        raise RuntimeError("Model butunlugu dogrulanamadi.")
    with np.load(folder / "synthetic_reference.npz", allow_pickle=False) as f:
        inputs, outputs = f["inputs"], f["outputs"]
    interpreter = Interpreter(model_path=str(folder / "model.tflite"), num_threads=1)
    interpreter.allocate_tensors()
    observed = np.concatenate([invoke(interpreter, x[None, ...]) for x in inputs])
    delta = compare(outputs, observed, meta["threshold"])
    for x in inputs[:5]:
        invoke(interpreter, x[None, ...])
    timings = []
    for x in inputs:
        t = perf_counter()
        invoke(interpreter, x[None, ...])
        timings.append((perf_counter()-t)*1000)
    if any(n == "tensorflow" or n.startswith("tensorflow.") for n in sys.modules):
        raise RuntimeError("Agir TensorFlow calisma zamani yuklendi.")
    print(json.dumps({"litert_synthetic_count": len(inputs),
        "max_probability_difference": delta,
        "median_inference_ms": round(float(np.median(timings)), 3),
        "p95_inference_ms": round(float(np.percentile(timings, 95)), 3),
        "peak_process_rss_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, 2),
        "container_memory_limit_mib": 384,
        "tensorflow_loaded": False}, indent=2))
    print("Yalniz model calisma zamani olculdu; Flask/MySQL veya gercek isaret dogrulugu degildir.")


def run():
    source = Path(__file__).read_bytes()
    if subprocess.run(["git", "check-ignore", "-q", "--", "deploy/private/lite-probe-test/model.tflite"]).returncode != 0:
        raise RuntimeError("deploy/private Git tarafindan yok sayilmiyor; durduruldu.")
    private = Path("deploy/private").resolve()
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="lite-probe-", dir=private))
    rem = subprocess.check_output(["docker", "exec", APP, "mktemp", "-d", "/tmp/isaretses-lite.XXXXXX"], text=True).strip()
    try:
        subprocess.run(["docker", "exec", "-i", APP, "python", "-", "export", rem], input=source, check=True)
        subprocess.run(["docker", "cp", f"{APP}:{rem}/.", str(folder)], check=True)
    finally:
        subprocess.run(["docker", "exec", APP, "rm", "-rf", "--", rem], check=False)
    for f in folder.iterdir():
        f.chmod(0o600)
    dockerfile = ("FROM python:3.11-slim\n"
                  "RUN python -m pip install --no-cache-dir numpy==1.26.4 ai-edge-litert==2.4.1\n"
                  "ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1\n")
    subprocess.run(["docker", "build", "-t", IMAGE, "-"], input=dockerfile.encode(), check=True)
    subprocess.run(["docker", "run", "--rm", "-i", "--network", "none", "--memory", "384m",
        "--memory-swap", "384m", "--cpus", "1", "--read-only", "--tmpfs", "/tmp:rw,size=32m",
        "--mount", f"type=bind,src={folder},dst=/probe,readonly",
        IMAGE, "python", "-", "benchmark", "/probe"], input=source, check=True)
    print(f"Yerel ozel test klasoru: {folder.relative_to(Path.cwd())}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        run()
    elif len(sys.argv) == 3 and sys.argv[1] == "export":
        export_model(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "benchmark":
        benchmark(sys.argv[2])
    else:
        raise SystemExit("usage: lite_probe.py [export|benchmark DIRECTORY]")
