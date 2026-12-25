"""Thread-safe, lazy model loading for the local web application."""
import os
from threading import Lock

def _load(path):
    # Keep the backend usable without TensorFlow or NumPy when no model is set.
    from .live_inference import read_package, load_engine
    return load_engine(read_package(path))


class ModelUnavailable(RuntimeError):
    pass


class ModelService:
    def __init__(self, bundle=None, loader=None):
        self.bundle = bundle
        self.loader = loader or _load
        self._engine = None
        self._attempted = False
        self._lock = Lock()

    def engine(self):
        with self._lock:
            if not self._attempted:
                self._attempted = True
                if self.bundle:
                    try:
                        self._engine = self.loader(self.bundle)
                    except Exception:
                        # Do not expose private paths or package details to the client.
                        self._engine = None
            if self._engine is None:
                raise ModelUnavailable("Model hazır değil. Yerel paket ve kurulum kontrol edilmeli.")
            return self._engine

    def status(self):
        try:
            engine = self.engine()
        except ModelUnavailable:
            return {"ready": False}
        return {"ready": True, "threshold": engine.threshold, "classes": 15,
                "min_frames": 10, "max_frames": 180}

    def predict(self, payload):
        return self.engine().predict_payload(payload)


def init_prediction(app, bundle=None):
    if bundle is None and not app.testing:
        bundle = os.getenv("MODEL_BUNDLE")
    app.extensions["isaretses_model"] = ModelService(bundle)
