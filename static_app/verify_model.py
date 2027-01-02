"""Tarayıcı modelini asıl TensorFlow modeliyle karşılaştırır.

python -m static_app.verify_model --bundle <V2 paketi.zip> [--node node] [--cases 300]
"""
import argparse
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from ai.scripts.live_inference import load_engine, read_package
from ai.scripts.openhands_features import preprocess_openhands
from static_app.export_model import export_model

RUNNER = """
const fs = require("fs"), [,, source, folder] = process.argv;
const read = name => fs.readFileSync(folder + "/" + name);
const bin = read("model.bin");
const model = require(source).create(JSON.parse(read("model.json")),
    bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength));
const started = performance.now(), cases = JSON.parse(read("cases.json"));
const out = cases.map(item => {
    const x = require(source).preprocess(item.keypoints, item.confidences);
    return {result: model.predict(item), probabilities: x && model.probabilities(x), features: x && Array.from(x)};
});
fs.writeFileSync(folder + "/out.json", JSON.stringify({out, ms: (performance.now() - started) / cases.length}));
"""


def random_case(rng):
    """Omuz, el ve hareket içeren; eksik nokta ve farklı uzunluklar barındıran örnek."""
    frames = int(rng.choice([5, 10, 11, 29, 30, 31, 59, 180, rng.integers(10, 181)]))
    base = rng.normal(0.5, 0.15, (75, 3))
    base[11, :2], base[12, :2] = (0.62, 0.4), (0.38, 0.41)
    wave = np.sin(np.linspace(0, rng.uniform(1, 12), frames))[:, None, None]
    points = base + wave * rng.normal(0, 0.12, (75, 3)) + rng.normal(0, 0.005, (frames, 75, 3))
    confidence = rng.uniform(0.05, 1, (frames, 75))
    confidence[:, [11, 12]] = rng.uniform(0.3, 1, (frames, 2))
    confidence[:, 33:] = 1
    for start in (33, 54):
        confidence[rng.random(frames) < rng.choice([0, 0.2, 0.6, 1]), start:start + 21] = 0
    points[confidence == 0] = 0
    return {"keypoints": points.round(6).tolist(), "confidences": confidence.round(6).tolist()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--node", default="node")
    parser.add_argument("--cases", type=int, default=300)
    args = parser.parse_args()

    engine = load_engine(read_package(args.bundle), execution_mode="graph")
    rng = np.random.default_rng(20261225)
    cases = [random_case(rng) for _ in range(args.cases)]
    with TemporaryDirectory() as folder:
        folder = Path(folder)
        manifest, weights = export_model(args.bundle)
        (folder / "model.json").write_text(json.dumps(manifest), encoding="utf-8")
        (folder / "model.bin").write_bytes(weights)
        (folder / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
        (folder / "run.cjs").write_text(RUNNER, encoding="utf-8")
        source = Path(__file__).parent / "src" / "model.js"
        subprocess.run([args.node, folder / "run.cjs", source, folder], check=True)
        answer = json.loads((folder / "out.json").read_text(encoding="utf-8"))

    worst = worst_feature = 0.0
    words, reasons, compared = set(), {}, 0
    for case, item in zip(cases, answer["out"]):
        expected, actual = engine.predict_payload(case), item["result"]
        for field in ("status", "word", "reason", "frame_count"):
            assert expected[field] == actual[field], (field, expected, actual)
        assert abs(expected["tracked_ratio"] - actual["tracked_ratio"]) < 1e-9
        reasons[expected["reason"]] = reasons.get(expected["reason"], 0) + 1
        words.add(expected["word"])
        if item["features"] is None:
            continue
        x = preprocess_openhands(case["keypoints"], case["confidences"])
        worst_feature = max(worst_feature, float(np.abs(x.ravel() - item["features"]).max()))
        p = np.asarray(engine.predict_fn(x[None]))[0]
        worst = max(worst, float(np.abs(p - item["probabilities"]).max()))
        compared += 1
    print(f"{len(cases)} örnekte karar ve kelime aynı; {compared} örnekte olasılıklar karşılaştırıldı.")
    print(f"En büyük olasılık farkı: {worst:.2e}; en büyük özellik farkı: {worst_feature:.2e}")
    print(f"Görülen kelime: {len(words - {None})}; nedenler: {reasons}; örnek başına {answer['ms']:.1f} ms")
    assert worst < 1e-4 and worst_feature < 1e-4


if __name__ == "__main__":
    main()
