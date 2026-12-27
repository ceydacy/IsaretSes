"""Explicit local V3.1 experiment; verified numeric detector, no pickle loading."""
from dataclasses import dataclass
from hashlib import sha256
import io
import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile

import numpy as np

from .live_inference import RecognitionEngine, LABELS, CLASS_IDS, PackageError, _safe_read
from .autsl_v31_rejector import rejection_features
from .v31_portable import PortableRejector

V31_LABELS = LABELS + ("Arkadaş", "Okul", "Ev", "Yarın", "İyi", "Kötü", "Beklemek",
                       "Kim", "Neden", "Rica etmek", "Biz", "Siz", "Telefon", "Var", "Yok")
V31_CLASS_IDS = CLASS_IDS + (15,144,64,212,100,122,29,111,137,164,34,182,193,204,220)
MODEL_NAME = "isaretses_autsl_30.keras"
# Only the exact reviewed experiment package is authorized by this loader.
HASHES = {
    MODEL_NAME: "ee2013df7d08dbe91ce310a2ad203aec4c4b0fe0454fd8210c0b5a924fac0ebc",
    "rejector_trees.json": "07ec1dcf6d94f3c5c18fb28cf8acbd6debb299120c656e2f7bf15540eabd5bfa",
    "aggregate_stats.npz": "d6320f24aa5278196ff3535599e4cd0912e00c4d6792b6650e5b0c25337dd3d4",
    "labels.json": "f5abe55f685fe98fce36a746abd649848fba8c3742e0bb599194bb308183fe97",
    "model_config.json": "627c23e31729f5763e2a0e4745c5ac668def594b9bb0941bedb3994aa65089db",
    "metrics.json": "9bf0eb8193c5aa14b7c287f783e33add730c5dfbefdb4cafb251af141af22e6f",
    "validation_decision.json": "484bced4a4b2211751a0dded1e13204d1baa491422d0947de50d59962090ce57",
}
LIMITS = {MODEL_NAME: 32*1024*1024, "rejector_trees.json": 1024*1024,
          "aggregate_stats.npz": 100000}
DETECTOR_THRESHOLD = .35
SOFTMAX_THRESHOLD = .90

@dataclass(frozen=True)
class V31Package:
    model_bytes: bytes
    stats: dict
    detector: PortableRejector

def read_v31_package(path):
    try:
        with zipfile.ZipFile(path) as z:
            if set(z.namelist()) != set(HASHES) | {"portable_conversion.json", "README.txt"} or len(z.namelist()) != 9:
                raise PackageError("V3.1 deneysel paketinin dosya listesi yanlış.")
            content = {k: _safe_read(z,k,LIMITS.get(k,20000)) for k in HASHES}
        for k,v in content.items():
            if sha256(v).hexdigest() != HASHES[k]:
                raise PackageError("V3.1 bütünlük kontrolü başarısız: " + k)
        config = json.loads(content["model_config.json"])
        if (tuple(json.loads(content["labels.json"])) != V31_LABELS
            or tuple(config["base_config"]["class_ids"]) != V31_CLASS_IDS
            or config["decision"]["detector_threshold"] != DETECTOR_THRESHOLD
            or config["decision"]["softmax_threshold"] != SOFTMAX_THRESHOLD
            or config["deployment_ready"] is not False):
            raise PackageError("V3.1 sözlük/eşik uyuşmazlığı.")
        with np.load(io.BytesIO(content["aggregate_stats.npz"]), allow_pickle=False) as a:
            if set(a.files) != {"mean","scale","centers"}:
                raise PackageError("Reddetme istatistikleri yanlış.")
            stats={k: np.array(a[k],dtype=np.float64) for k in a.files}
        if any(stats[k].shape != shape or not np.isfinite(stats[k]).all()
               for k,shape in {"mean":(64,), "scale":(64,), "centers":(30,64)}.items()) or (stats["scale"]<=0).any():
            raise PackageError("Reddetme istatistikleri geçersiz.")
        return V31Package(content[MODEL_NAME],stats,PortableRejector(json.loads(content["rejector_trees.json"])))
    except PackageError:
        raise
    except (OSError,ValueError,TypeError,KeyError,zipfile.BadZipFile,RuntimeError) as exc:
        raise PackageError("V3.1 paketini okuyamadık; IsaretSes_V31_Canli_Test.zip seçilmeli.") from exc

class V31Engine(RecognitionEngine):
    variant = "v31"
    labels = V31_LABELS
    rejector_threshold = DETECTOR_THRESHOLD

    def __init__(self, predict_fn, stats, detector):
        super().__init__(predict_fn, SOFTMAX_THRESHOLD)
        self.stats, self.detector = stats, detector

    def _outputs(self, batch):
        embedding, probs = self.predict_fn(batch)
        p = np.asarray(probs,dtype=np.float64)
        features = rejection_features(embedding,p,self.stats)
        known = np.asarray(self.detector.predict_known(features),dtype=np.float64)
        if known.shape != (1,) or not np.isfinite(known).all() or not 0 <= known[0] <= 1:
            raise RuntimeError("Geçersiz reddetme skoru.")
        return p[0], float(known[0])

    def warm_up(self):
        with self._lock:
            self._outputs(np.zeros((1,30,225),np.float32))

    def _evaluate(self, batch):
        p, known = self._outputs(batch)
        i=int(np.argmax(p))
        confidence=float(p[i])
        if known < self.rejector_threshold:
            reason="unsupported_sign"
        elif confidence < self.threshold:
            reason="low_confidence"
        else:
            reason=None
        return self.labels[i], confidence, reason

def load_v31_preferred_engine(package, preferred="graph"):
    if preferred not in ("eager","graph"):
        raise ValueError("Geçersiz çıkarım modu.")
    import tensorflow as tf
    from tensorflow import keras
    with TemporaryDirectory(prefix="isaretses_v31_") as directory:
        path=Path(directory)/MODEL_NAME
        path.write_bytes(package.model_bytes)
        model=keras.models.load_model(path,compile=False,safe_mode=True)
    if (model.name != "IsaretSes_v3_30" or tuple(model.input_shape)!=(None,30,225)
        or tuple(model.output_shape)!=(None,30)):
        raise PackageError("V3.1 model giriş/çıkışı uyuşmuyor.")
    embed = model.get_layer("dense").output
    if int(embed.shape[-1]) != 64:
        raise PackageError("64 boyutlu gömme katmanı bulunamadı.")
    combined = keras.Model(model.inputs,[embed,model.output])
    def predict(batch):
        return combined(batch,training=False)
    def build(mode):
        fn=predict
        if mode=="graph":
            fn=tf.function(predict,input_signature=[tf.TensorSpec((1,30,225),tf.float32)],autograph=False)
        engine=V31Engine(fn,package.stats,package.detector)
        engine.warm_up()
        engine.execution_mode=mode
        engine.fallback_from=None
        return engine
    if preferred=="eager":
        return build("eager")
    try:
        return build("graph")
    except Exception as exc:
        logging.getLogger(__name__).warning("V3.1 graph başlangıcı başarısız (%s); eager deneniyor.",type(exc).__name__)
        engine=build("eager")
        engine.fallback_from="graph"
        return engine
