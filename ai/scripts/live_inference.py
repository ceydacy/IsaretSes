"""İşaretSes Faz 4: 15 izole TİD işareti için ortak çıkarım motoru.

Model ağırlıkları yalnızca yetkili, yerel Colab sonuç paketinden yüklenir.
Bu modül kamera, Flask ve TensorFlow'u import sırasında başlatmaz.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import io
import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from time import perf_counter
import zipfile

import numpy as np

from ai.scripts.openhands_features import preprocess_openhands

SCHEMA = "openhands-autsl-75-xy-mask-v1"
SEQUENCE_LENGTH = 30
FEATURE_SIZE = 225
LANDMARK_COUNT = 75
MIN_FRAMES = 10
MAX_FRAMES = 180
MIN_TRACKED_RATIO = 0.65  # Canlı giriş kalite koruması; deneysel, testte kalibre edilmedi.
LANDMARK_ORDER = ("body_33", "left_hand_21", "right_hand_21")
LABELS = (
    "Selam", "Hoşça kal", "Teşekkür", "Özür dilemek", "Evet",
    "Hayır", "Tamam", "Yardım", "Nasıl", "Nerede", "Ben", "Sen",
    "Yemek", "İçmek", "Tuvalet",
)
CLASS_IDS = (173, 93, 196, 151, 65, 86, 186, 211, 136, 138, 30, 175, 217, 94, 200)
MODEL_NAME = "isaretses_autsl_15.keras"
MAX_FILE_SIZE = 32 * 1024 * 1024


class PackageError(ValueError):
    """Model paketinin içeriği veya şeması uyumsuz."""


@dataclass(frozen=True)
class ModelPackage:
    labels: tuple[str, ...]
    config: dict
    model_bytes: bytes
    keras_version: str
    model_sha256: str

    @property
    def threshold(self) -> float:
        return float(self.config["threshold_candidate"])


def _validate_config(labels, config):
    if not isinstance(config, dict) or not isinstance(labels, list):
        raise PackageError("Model yapılandırması veya sözlük geçersiz.")
    if tuple(labels) != LABELS or tuple(config.get("class_ids", ())) != CLASS_IDS:
        raise PackageError("Modelin sınıf sırası Faz 3 seçilen sözlükle uyuşmuyor.")
    required = {
        "schema": SCHEMA, "sequence_length": SEQUENCE_LENGTH, "feature_size": FEATURE_SIZE,
        "landmarks_order": list(LANDMARK_ORDER), "face_included": False,
        "selected_model": "v2_conv_bilstm",
    }
    if any(config.get(k) != v for k, v in required.items()):
        raise PackageError("CNN + BiLSTM v2 giriş şeması/yapılandırması uyuşmuyor.")
    thr = config.get("threshold_candidate")
    if type(thr) not in (int, float) or not 0 < thr <= 1:
        raise PackageError("Geçerli doğrulama eşiği bulunamadı.")


def _safe_read(z, name, limit):
    entries = [i for i in z.infolist() if i.filename == name]
    if len(entries) != 1 or entries[0].is_dir() or entries[0].file_size > limit:
        raise PackageError(f"Paket girdisi eksik, yinelenmiş veya fazla büyük: {name}")
    return z.read(entries[0])


def read_package(bundle: str | Path) -> ModelPackage:
    """Yalnızca gerekli üç dosyayı okur; ZIP'i klasöre açmaz."""
    p = Path(bundle).expanduser()
    limits = {"labels.json": 10000, "model_config.json": 20000, MODEL_NAME: MAX_FILE_SIZE}
    try:
        if p.is_dir():
            contents = {}
            for name, limit in limits.items():
                f = p / name
                if f.stat().st_size > limit:
                    raise PackageError(f"Dosya fazla büyük: {name}")
                contents[name] = f.read_bytes()
        else:
            with zipfile.ZipFile(p) as z:
                contents = {name: _safe_read(z, name, limit) for name, limit in limits.items()}
        labels = json.loads(contents["labels.json"])
        config = json.loads(contents["model_config.json"])
        _validate_config(labels, config)
        model_bytes = contents[MODEL_NAME]
        # Keras arşivinin iç yapısı da kontrol edilir. İçeriği yürütülmez.
        with zipfile.ZipFile(io.BytesIO(model_bytes)) as k:
            metadata = json.loads(_safe_read(k, "metadata.json", 20000))
            architecture = json.loads(_safe_read(k, "config.json", 1000000))
            _safe_read(k, "model.weights.h5", MAX_FILE_SIZE)
            if architecture.get("class_name") != "Functional":
                raise PackageError("Beklenen Keras Functional modeli bulunamadı.")
            desc = architecture["config"]
            if desc.get("name") != "IsaretSes_v2":
                raise PackageError("Paket seçilen v2 modelini içermiyor.")
            layers = desc["layers"]
            if layers[0]["config"].get("batch_shape") != [None, SEQUENCE_LENGTH, FEATURE_SIZE]:
                raise PackageError("Keras giriş boyutu beklenen boyuttan farklı.")
            if layers[-1]["config"].get("units") != len(LABELS):
                raise PackageError("Keras çıkış boyutu sözlük ile uyuşmuyor.")
            if k.testzip() is not None:
                raise PackageError("Keras dosyası bütünlük denetiminden geçmedi.")
    except PackageError:
        raise
    except (KeyError, TypeError, ValueError, OSError, zipfile.BadZipFile, RuntimeError) as exc:
        raise PackageError("Model paketi okunamadı. V2 Colab ZIP dosyasını seçin.") from exc
    return ModelPackage(tuple(labels), config, model_bytes, str(metadata.get("keras_version", "")),
                        sha256(model_bytes).hexdigest())


@dataclass(frozen=True)
class Prediction:
    status: str
    word: str | None
    confidence: float | None
    reason: str | None
    threshold: float
    frame_count: int
    tracked_ratio: float
    processing_ms: float
    inference_ms: float | None

    def as_dict(self):
        return asdict(self)


def _valid_landmarks(p: np.ndarray, c: np.ndarray):
    return (c > 0.1) & np.isfinite(p[..., :2]).all(axis=-1)


def trackable_frames(p: np.ndarray, c: np.ndarray):
    """Her karede iki omuz ve en az bir görünür el kontrolü."""
    valid = _valid_landmarks(p, c)
    scale = np.linalg.norm(p[:, 11, :2]-p[:, 12, :2], axis=-1)
    shoulders = valid[:, 11] & valid[:, 12] & np.isfinite(scale) & (scale > 1e-4)
    hands = (valid[:, 33:54].sum(axis=1) >= 5) | (valid[:, 54:75].sum(axis=1) >= 5)
    return shoulders & hands


def _arrays(keypoints, confidences):
    try:
        p = np.asarray(keypoints, dtype=np.float32)
        c = np.asarray(confidences, dtype=np.float32)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError("Koordinat ve güven dizileri sayısal olmalıdır.") from exc
    if (p.ndim != 3 or p.shape[1] != LANDMARK_COUNT or p.shape[2] not in (2, 3)
            or c.shape != p.shape[:2] or len(p) > MAX_FRAMES):
        raise ValueError("Beklenen şekil: (kare,75,2 veya 3) ve (kare,75); en fazla 180 kare.")
    if not np.isfinite(c).all() or ((c < 0) | (c > 1)).any():
        raise ValueError("Landmark güven değerleri 0 ile 1 arasında sonlu olmalıdır.")
    return p, c


def _probabilities(pred):
    p = np.asarray(pred, dtype=np.float64)
    if (p.shape != (1, len(LABELS)) or not np.isfinite(p).all()
            or (p < 0).any() or (p > 1).any()
            or not np.isclose(p.sum(), 1.0, rtol=1e-4, atol=1e-5)):
        raise RuntimeError("Model beklenen 15 sınıflı olasılık çıktısını üretmedi.")
    return p[0]


class RecognitionEngine:
    """Model çağrısını bağımlılık olarak alır; sentetik testlerde TF gerekmez."""

    labels = LABELS
    variant = "v2"

    def __init__(self, predict_fn, threshold: float = 0.65,
                 min_tracked_ratio: float = MIN_TRACKED_RATIO):
        if not 0 < threshold <= 1 or not 0 < min_tracked_ratio <= 1:
            raise ValueError("Eşikler (0,1] aralığında olmalıdır.")
        self.predict_fn = predict_fn
        self.threshold = float(threshold)
        self.min_tracked_ratio = float(min_tracked_ratio)
        self._lock = Lock()

    def warm_up(self):
        """Sentetik sıfır girdi yalnızca model boyut/çalışma denetimidir; tahmin sunmaz."""
        with self._lock:
            _probabilities(self.predict_fn(np.zeros((1, SEQUENCE_LENGTH, FEATURE_SIZE), np.float32)))

    def _evaluate(self, batch):
        pred = _probabilities(self.predict_fn(batch))
        i = int(np.argmax(pred))
        confidence = float(pred[i])
        return LABELS[i], confidence, "low_confidence" if confidence < self.threshold else None

    def predict(self, keypoints, confidences) -> Prediction:
        started = perf_counter()
        p, c = _arrays(keypoints, confidences)
        n = len(p)
        ratio = float(trackable_frames(p, c).mean()) if n else 0.0

        def result(status, word=None, confidence=None, reason=None, inference_ms=None):
            return Prediction(status, word, confidence, reason, self.threshold, n, ratio,
                              (perf_counter()-started)*1000, inference_ms)

        if n < MIN_FRAMES:
            return result("uncertain", reason="insufficient_frames")
        if ratio < self.min_tracked_ratio:
            return result("uncertain", reason="insufficient_tracking")
        try:
            x = preprocess_openhands(p, c, SEQUENCE_LENGTH)
        except ValueError:
            return result("uncertain", reason="invalid_landmarks")
        if x.shape != (SEQUENCE_LENGTH, FEATURE_SIZE):
            raise RuntimeError("Model ön işleme şeması bozulmuş.")
        with self._lock:
            inf_start = perf_counter()
            word, confidence, reason = self._evaluate(x[None, ...])
            inference_ms = (perf_counter()-inf_start)*1000
        if reason:
            return result("uncertain", confidence=confidence, reason=reason, inference_ms=inference_ms)
        return result("accepted", word, confidence, inference_ms=inference_ms)

    def predict_payload(self, payload: dict) -> dict:
        """Faz 5 API adaptörü: ham resim/video değil, yalnız landmark dizileri."""
        if not isinstance(payload, dict) or set(payload) != {"keypoints", "confidences"}:
            raise ValueError("Yalnız keypoints ve confidences alanları kabul edilir.")
        p, c = _arrays(payload["keypoints"], payload["confidences"])
        if not np.isfinite(p).all():
            raise ValueError("API koordinatları sonlu olmalıdır.")
        return self.predict(p, c).as_dict()


def load_engine(package: ModelPackage, *, execution_mode: str = "eager") -> RecognitionEngine:
    """Keras modelini güvenli yükle; isteğe bağlı deneysel TF grafik çıkarımı."""
    if execution_mode not in ("eager", "graph"):
        raise ValueError("Çıkarım modu eager veya graph olmalıdır.")
    try:
        import tensorflow as tf
        from tensorflow import keras
    except ImportError as exc:
        raise RuntimeError("TensorFlow bulunamadı; proje sanal ortamını etkinleştirin.") from exc
    try:
        with TemporaryDirectory(prefix="isaretses_model_") as tmp:
            path = Path(tmp) / MODEL_NAME
            path.write_bytes(package.model_bytes)
            model = keras.models.load_model(path, compile=False, safe_mode=True)
    except Exception as exc:
        raise RuntimeError(
            f"Keras modeli yüklenemedi. Paket Keras sürümü: {package.keras_version}. "
            "Ayrıntı: " + str(exc)
        ) from exc
    if tuple(model.input_shape) != (None, SEQUENCE_LENGTH, FEATURE_SIZE):
        raise RuntimeError("Yüklenen modelin giriş boyutu uyuşmuyor.")
    if tuple(model.output_shape) != (None, len(LABELS)):
        raise RuntimeError("Yüklenen modelin çıkış boyutu uyuşmuyor.")
    def predict_fn(x):
        return model(x, training=False)

    if execution_mode == "graph":
        # Fixed batch/sequence shape avoids retracing. No training, weight changes,
        # conversion, XLA or quantization.
        predict_fn = tf.function(
            predict_fn,
            input_signature=[tf.TensorSpec((1, SEQUENCE_LENGTH, FEATURE_SIZE), tf.float32)],
            autograph=False,
        )
    engine = RecognitionEngine(predict_fn, package.threshold)
    engine.warm_up()
    engine.execution_mode = execution_mode
    engine.fallback_from = None
    return engine


def load_preferred_engine(package: ModelPackage, *, preferred: str = "graph") -> RecognitionEngine:
    """Canlı kullanım için graph tercih edilir; başlangıçta başarısızsa eager denenir."""
    if preferred not in ("eager", "graph"):
        raise ValueError("Çıkarım modu eager veya graph olmalıdır.")
    if preferred == "eager":
        return load_engine(package, execution_mode="eager")
    try:
        return load_engine(package, execution_mode="graph")
    except Exception as exc:
        # Do not log personal paths, input landmarks or predictions.
        logging.getLogger(__name__).warning(
            "Graph başlangıç kontrolü başarısız (%s); eager deneniyor.", type(exc).__name__
        )
    engine = load_engine(package, execution_mode="eager")
    engine.fallback_from = "graph"
    return engine


class CaptureBuffer:
    """Bir izole işaretin geçici landmark belleği. Ham kamera karesi saklanmaz."""

    def __init__(self):
        self.reset()

    def reset(self):
        self._points = []
        self._confidences = []
        self.active = False

    def start(self):
        self.reset()
        self.active = True

    def append(self, points, confidences):
        if not self.active:
            raise RuntimeError("Yakalama başlatılmadı.")
        p, c = _arrays(np.asarray(points)[None, ...], np.asarray(confidences)[None, ...])
        if len(p) != 1 or p.shape[2] != 3:
            raise ValueError("Canlı kamera için tek karede 75 × 3 nokta beklenir.")
        if len(self._points) >= MAX_FRAMES:
            return False
        self._points.append(p[0].copy())
        self._confidences.append(c[0].copy())
        return len(self._points) < MAX_FRAMES

    def __len__(self):
        return len(self._points)

    def finish(self):
        p = np.asarray(self._points, np.float32).reshape(-1, LANDMARK_COUNT, 3)
        c = np.asarray(self._confidences, np.float32).reshape(-1, LANDMARK_COUNT)
        self.reset()
        return p, c
