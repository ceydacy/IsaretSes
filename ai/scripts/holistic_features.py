"""IsaretSes: yerel MediaPipe Holistic ozellik cikarici.

Bu surumun ornek semasi: pose, face, left_hand, right_hand.
TurkSign446 gercek dosya yapisi ile uyum henuz dogrulanmadi.
Goruntu veya koordinatlar diske yazilmaz.
"""
from collections import deque
from dataclasses import dataclass

import numpy as np

# Her grup icin: MediaPipe alan adi, nokta sayisi, nokta basina alanlar.
LAYOUT = (
    ("pose_landmarks", 33, ("x", "y", "z", "visibility")),
    ("face_landmarks", 468, ("x", "y", "z")),
    ("left_hand_landmarks", 21, ("x", "y", "z")),
    ("right_hand_landmarks", 21, ("x", "y", "z")),
)
FEATURE_SIZE = sum(count * len(fields) for _, count, fields in LAYOUT)
SCHEMA_VERSION = "holistic-1662-v1-provisional"


@dataclass(frozen=True)
class LandmarkFrame:
    vector: np.ndarray
    pose_present: bool
    face_present: bool
    left_hand_present: bool
    right_hand_present: bool

    @property
    def trackable(self) -> bool:
        """Demo icin vucut ve en az bir el gerekli; model guveni degildir."""
        return self.pose_present and (
            self.left_hand_present or self.right_hand_present
        )


def encode_landmarks(result) -> LandmarkFrame:
    """Bir Holistic sonucunu sonlu float32 vektore donustur.

    Eksik gruplar sifirdir. Yanlis nokta sayisi sessizce kabul edilmez.
    Goruntu koordinatlari korunur; yeniden olcekleme/normalizasyon yoktur.
    """
    chunks = []
    present = []
    for name, count, fields in LAYOUT:
        group = getattr(result, name, None)
        if group is None:
            chunks.append(np.zeros(count * len(fields), dtype=np.float32))
            present.append(False)
            continue
        points = group.landmark
        if len(points) != count:
            raise ValueError(f"{name}: {count} nokta bekleniyor, {len(points)} bulundu.")
        values = np.asarray(
            [[getattr(point, field) for field in fields] for point in points],
            dtype=np.float32,
        ).reshape(-1)
        if not np.isfinite(values).all():
            raise ValueError(f"{name}: sonlu olmayan koordinat.")
        chunks.append(values)
        present.append(True)
    return LandmarkFrame(np.concatenate(chunks), *present)


class SequenceBuffer:
    """Gecici kayan pencere. Model egitimi veya hareket segmentasyonu degildir."""

    def __init__(self, length: int = 30):
        if not isinstance(length, int) or length < 1:
            raise ValueError("Pencere uzunlugu pozitif bir tam sayi olmali.")
        self.length = length
        self._frames = deque(maxlen=length)

    def __len__(self):
        return len(self._frames)

    def clear(self):
        self._frames.clear()

    def append(self, frame: LandmarkFrame):
        vector = np.asarray(frame.vector, dtype=np.float32)
        if vector.shape != (FEATURE_SIZE,) or not np.isfinite(vector).all():
            self.clear()
            raise ValueError("Gecersiz ozellik vektoru.")
        # Demo: takip kayboldugunda onceki harekete ait kareleri tutma.
        if not frame.trackable:
            self.clear()
            return
        self._frames.append(vector.copy())

    def window(self):
        """Doldugunda (length, FEATURE_SIZE), aksi halde None."""
        if len(self) != self.length:
            return None
        return np.stack(self._frames).astype(np.float32, copy=False)


class HolisticExtractor:
    """BGR karelerini isler. Bir video akisi icin bir nesne kullanin."""

    def __init__(self):
        # Saf ozellik testleri icin MediaPipe kurulumu gerekmez.
        import cv2
        import mediapipe as mp

        if not hasattr(mp, "solutions"):
            raise RuntimeError("Bu modul MediaPipe 0.10.21 legacy Solutions API bekler.")
        self._cv2 = cv2
        self._holistic = mp.solutions.holistic.Holistic(
            static_image_mode=False,
            model_complexity=1,
            smooth_landmarks=True,
            refine_face_landmarks=False,
            enable_segmentation=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )

    def process_bgr(self, frame):
        if self._holistic is None:
            raise RuntimeError("Ozellik cikarici kapatildi.")
        if (
            not isinstance(frame, np.ndarray)
            or frame.ndim != 3
            or frame.shape[2] != 3
            or frame.size == 0
            or frame.dtype != np.uint8
        ):
            raise ValueError("Bos olmayan uint8 BGR kamera karesi gerekli.")
        rgb = self._cv2.cvtColor(frame, self._cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        result = self._holistic.process(rgb)
        return result, encode_landmarks(result)

    def close(self):
        if self._holistic is not None:
            holistic, self._holistic = self._holistic, None
            holistic.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()
