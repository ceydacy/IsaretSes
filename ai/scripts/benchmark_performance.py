"""Faz 6: gerçek İşaretSes modelinin sentetik landmark ile yerel performans testi.

TİD doğruluğu, gerçek tarayıcı veya gönüllü testi değildir. Kamera/video kullanmaz.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import platform
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from time import perf_counter

import numpy as np

from .live_inference import MAX_FRAMES, MIN_FRAMES, SEQUENCE_LENGTH, _probabilities, load_engine, read_package, trackable_frames
from .openhands_features import preprocess_openhands

METRICS = ("preprocess_only_ms", "model_inference_ms", "engine_total_ms",
           "engine_non_model_ms", "api_test_client_ms", "api_overhead_ms")
REPORT_SCHEMA = "isaretses-synthetic-latency-v1"


def synthetic_landmarks(frames):
    """Deterministik, geçerli şekilli, gerçek TİD olmayan yapay test dizisi."""
    if not MIN_FRAMES <= frames <= MAX_FRAMES:
        raise ValueError("Kare sayısı 10–180 arasında olmalıdır.")
    rng = np.random.default_rng(20261225 + frames)
    points = rng.uniform(.2, .8, (frames, 75, 3)).astype(np.float32)
    points[:, 11, :2] = [.35, .45]
    points[:, 12, :2] = [.65, .45]
    points[..., 2] -= .5
    conf = np.ones((frames, 75), dtype=np.float32)
    if not trackable_frames(points, conf).all():
        raise RuntimeError("Sentetik test dizisi kalite denetiminden geçmedi.")
    return points, conf


class CSRFMeta(HTMLParser):
    def __init__(self):
        super().__init__()
        self.token = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and a.get("name") == "csrf-token":
            self.token = a.get("content")


def obtain_csrf(client):
    response = client.get("/")
    if response.status_code != 200:
        raise RuntimeError("Yerel Flask sayfası açılmadı.")
    parser = CSRFMeta()
    parser.feed(response.get_data(as_text=True))
    if not parser.token:
        raise RuntimeError("CSRF token bulunamadı; güvenlik denetimi atlanmadı.")
    return parser.token


def measure_request(client, token, payload, points, conf, frames, index):
    """Bir gerçek API talebi ve ayrı bir ön işleme mikro ölçümü."""
    start = perf_counter()
    features = preprocess_openhands(points, conf, SEQUENCE_LENGTH)
    preprocess_ms = (perf_counter() - start) * 1000
    if features.shape != (30, 225) or not np.isfinite(features).all():
        raise RuntimeError("Beklenen ön işleme çıktısı üretilmedi.")

    start = perf_counter()
    response = client.post("/api/predict", json=payload, headers={"X-CSRFToken": token})
    document = response.get_json()
    elapsed_ms = (perf_counter() - start) * 1000
    if response.status_code != 200 or not isinstance(document, dict) or document.get("success") is not True:
        code = document.get("error_code", "UNKNOWN") if isinstance(document, dict) else "UNKNOWN"
        raise RuntimeError(f"API başarısız: HTTP {response.status_code}, {code}")
    data = document.get("data") or {}
    inference = data.get("inference_ms")
    processing = data.get("processing_ms")
    if (data.get("status") not in ("accepted", "uncertain")
            or data.get("frame_count") != frames
            or any(not isinstance(x, (float, int)) or not math.isfinite(x) or x < 0
                   for x in (inference, processing))
            or inference > processing or processing > elapsed_ms):
        raise RuntimeError("Geçerli gerçek model çağrısı ölçülemedi; kısa/kalitesiz girdi veya zamanlama hatası.")
    return {"frames": frames, "trial": index, "prediction_status": data["status"],
            "preprocess_only_ms": preprocess_ms, "model_inference_ms": float(inference),
            "engine_total_ms": float(processing), "engine_non_model_ms": float(processing - inference),
            "api_test_client_ms": elapsed_ms, "api_overhead_ms": elapsed_ms - processing}


def benchmark_group(client, token, frames, runs, warmup):
    points, conf = synthetic_landmarks(frames)
    # JSON boyutu tarayıcıdaki 6 basamaklı yuvarlamaya yakın tutulur.
    payload = {"keypoints": np.round(points.astype(np.float64), 6).tolist(),
               "confidences": conf.tolist()}
    for i in range(warmup):
        measure_request(client, token, payload, points, conf, frames, -(i + 1))
    return [measure_request(client, token, payload, points, conf, frames, i + 1)
            for i in range(runs)]


def summarize(values):
    a = np.asarray(values, dtype=float)
    if not a.size or not np.isfinite(a).all() or (a < 0).any():
        raise ValueError("Süreler sonlu, boş olmayan, negatif olmayan sayılar olmalıdır.")
    return {"count": int(a.size), "min": float(a.min()), "mean": float(a.mean()),
            "median": float(np.median(a)), "p95": float(np.percentile(a, 95)),
            "max": float(a.max())}


def summarize_rows(rows):
    return {str(frames): {metric: summarize([r[metric] for r in rows if r["frames"] == frames])
                          for metric in METRICS}
            for frames in sorted({r["frames"] for r in rows})}


def write_graph(rows, destination):
    """Matplotlib varsa ölçüm karşılaştırması; yoksa CSV ve JSON yeterlidir."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    groups = sorted({r["frames"] for r in rows})
    avg = summarize_rows(rows)
    x = np.arange(len(groups))
    fig, ax = plt.subplots(figsize=(10, 5.5))
    specs = [("preprocess_only_ms", "Ön işleme (ayrı mikro test)"),
             ("model_inference_ms", "Model çıkarımı"),
             ("api_test_client_ms", "Yerel Flask isteği")]
    for i, (metric, name) in enumerate(specs):
        ax.bar(x + (i-1)*.25, [avg[str(g)][metric]["median"] for g in groups],
               width=.24, label=name)
    ax.set_xticks(x, [str(g) for g in groups])
    ax.set_xlabel("Sentetik landmark kare sayısı")
    ax.set_ylabel("Medyan süre (ms)")
    ax.set_title("İşaretSes • gerçek model, sentetik yerel performans testi")
    ax.legend()
    ax.grid(axis="y", alpha=.25)
    fig.tight_layout()
    fig.savefig(destination, dpi=160)
    plt.close(fig)
    return True


def write_reports(rows, metadata, destination):
    out = Path(destination)
    out.mkdir(parents=True, exist_ok=False)
    rows_path = out / "latency_trials.csv"
    with rows_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["frames", "trial", "prediction_status", *METRICS])
        writer.writeheader()
        writer.writerows(rows)

    summary = {"schema": REPORT_SCHEMA, "metadata": metadata, "summary_by_frame_count_ms": summarize_rows(rows)}
    try:
        summary["graph_created"] = write_graph(rows, out / "latency_medians.png")
    except Exception as exc:
        # A plot failure must not prevent returning truthful measurements.
        print(f"Grafik oluşturulamadı ({type(exc).__name__}); CSV ve JSON korunuyor.")
        summary["graph_created"] = False
    (out / "latency_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def compare_execution_outputs(reference, candidate, frames_list):
    """Experimental numerical parity guard, not a real TİD accuracy test."""
    if reference.threshold != candidate.threshold:
        raise RuntimeError("Çıkarım modlarının güven eşikleri farklı.")
    worst = 0.0
    cases = 0
    for frames in sorted(set(frames_list)):
        p, c = synthetic_landmarks(frames)
        x = preprocess_openhands(p, c, SEQUENCE_LENGTH)[None, ...]
        a = _probabilities(reference.predict_fn(x))
        b = _probabilities(candidate.predict_fn(x))
        diff = float(np.max(np.abs(a - b)))
        worst = max(worst, diff)
        if (not np.allclose(a, b, rtol=1e-4, atol=1e-5)
                or int(np.argmax(a)) != int(np.argmax(b))
                or (float(a.max()) >= reference.threshold) != (float(b.max()) >= candidate.threshold)):
            raise RuntimeError(f"Grafik/eager sonuç eşdeğerliği geçmedi ({frames} kare, fark={diff:.8g}). Eager ayarını koruyun.")
        cases += 1
    return {"synthetic_cases": cases, "max_probability_abs_diff": worst,
            "rtol": 1e-4, "atol": 1e-5, "argmax_and_threshold_decision_equal": True,
            "limitation": "synthetic inputs only; not field accuracy equivalence"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--runs", type=int, default=20, help="Her kare grubunda ölçülen deneme")
    parser.add_argument("--warmup", type=int, default=3, help="Her grup için ölçüm dışı ısınma")
    parser.add_argument("--frames", type=int, nargs="+", default=[30, 85, 150])
    parser.add_argument("--execution-mode", choices=["eager", "graph"], default="eager",
                        help="Graph: deneysel tf.function; sentetik eşdeğerlik kontrolü zorunlu")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if (not 1 <= args.runs <= 200 or not 0 <= args.warmup <= 20
            or len(set(args.frames)) != len(args.frames) or len(args.frames) > 10
            or any(not MIN_FRAMES <= f <= MAX_FRAMES for f in args.frames)):
        parser.error("1–200 deneme, 0–20 ısınma, 1–10 farklı kare grubu (10–180).")
    try:
        from .web_demo import create_demo
        from .web_model_service import ModelService
        import tensorflow as tf
    except ImportError:
        parser.exit(1, "Flask, Flask-WTF veya TensorFlow eksik; mevcut çalışan sanal ortamınızı kullanın.\n")
    start = perf_counter()
    package = read_package(args.bundle)
    engine = load_engine(package, execution_mode=args.execution_mode)
    load_ms = (perf_counter() - start) * 1000
    parity = None
    if args.execution_mode == "graph":
        print("Eager ve grafik modları aynı paketle karşılaştırılıyor...", flush=True)
        reference = load_engine(package, execution_mode="eager")
        parity = compare_execution_outputs(reference, engine, [10, 15, 30, 45, 60, 75, 85, 100, 130, 150, 180, *args.frames])
        del reference
        print(f"Eşdeğerlik kontrolü: {parity['synthetic_cases']} sentetik örnek başarılı; en büyük olasılık farkı={parity['max_probability_abs_diff']:.8g}")
    app = create_demo(args.bundle)
    app.extensions["isaretses_model"] = ModelService(args.bundle, loader=lambda _: engine)
    rows = []
    with app.test_client() as client:
        token = obtain_csrf(client)
        ready = client.get("/api/model/status")
        if ready.status_code != 200 or ready.get_json()["data"]["ready"] is not True:
            raise RuntimeError("Gerçek model hazır değil.")
        print("Gerçek model doğrulandı. Kamera açılmayacak; sentetik performans deneyi.")
        print(f"Model SHA-256: {package.model_sha256}")
        print(f"Çıkarım modu: {args.execution_mode}")
        for frames in args.frames:
            print(f"{frames} kare: {args.warmup} ısınma + {args.runs} ölçüm...", flush=True)
            rows.extend(benchmark_group(client, token, frames, args.runs, args.warmup))
    stamp = datetime.now(timezone.utc)
    out = args.out or Path("ai/models/local") / stamp.strftime("benchmark_%Y%m%d_%H%M%S_%f")
    metadata = {
        "recorded_utc": stamp.isoformat(), "model_sha256": package.model_sha256,
        "model_name": "v2_conv_bilstm", "keras_saved_version": package.keras_version,
        "execution_mode": args.execution_mode, "numerical_parity": parity,
        "tensorflow_version": tf.__version__, "python_version": platform.python_version(),
        "platform": platform.system(), "cpu_logical_count": os.cpu_count(),
        "gpu_visible_count": len(tf.config.list_physical_devices("GPU")),
        "runs_per_group": args.runs, "warmup_per_group_excluded": args.warmup,
        "bundle_load_and_engine_warmup_ms": load_ms, "frames": args.frames,
        "protocol": "real_model_synthetic_landmarks_flask_test_client_no_network",
        "limitation": "No real camera gesture, no browser/network/MediaPipe/audio latency or recognition accuracy. Preprocess-only measured separately. API time includes JSON encoding/decoding, in-process Flask/CSRF/route and inference; cannot establish 500 ms physical-sign target."
    }
    report = write_reports(rows, metadata, out)
    for frames, stats in report["summary_by_frame_count_ms"].items():
        print(f"\n--- {frames} kare ({stats['api_test_client_ms']['count']} deneme) ---")
        for metric in ("preprocess_only_ms", "model_inference_ms", "engine_total_ms", "api_test_client_ms"):
            s = stats[metric]
            print(f"{metric:22s} ort={s['mean']:.2f} ms | medyan={s['median']:.2f} ms | p95={s['p95']:.2f} ms | min={s['min']:.2f} | max={s['max']:.2f}")
    print("\nRapor klasörü:", out.resolve())
    print("Bu sonuç gerçek TİD doğruluğu ya da fiziksel işaret-sonuç gecikmesi değildir.")


if __name__ == "__main__":
    main()
