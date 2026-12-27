"""Thread-safe, lazy model loading for the local web application."""
import os
from threading import Lock

def _load(path, execution_mode=None, model_variant="v2"):
    # Keep the backend usable without TensorFlow or NumPy when no model is set.
    from .live_inference import read_package, load_preferred_engine
    preferred = execution_mode if execution_mode is not None else os.getenv("MODEL_EXECUTION_MODE", "graph")
    preferred = preferred.strip().lower()
    if model_variant == "v31":
        from .v31_live import read_v31_package, load_v31_preferred_engine
        return load_v31_preferred_engine(read_v31_package(path), preferred=preferred)
    if model_variant != "v2":
        raise ValueError("Geçersiz model seçimi.")
    return load_preferred_engine(read_package(path), preferred=preferred)


class ModelUnavailable(RuntimeError):
    pass


class ModelService:
    def __init__(self, bundle=None, loader=None, execution_mode=None, model_variant="v2"):
        self.bundle = bundle
        self.loader = loader or (lambda path: _load(path, execution_mode, model_variant))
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
        data = {"ready": True, "threshold": engine.threshold, "classes": 15,
                "min_frames": 10, "max_frames": 180}
        if hasattr(engine, "labels"):
            data.update(labels=list(engine.labels), classes=len(engine.labels),
                        variant=engine.variant, experimental=engine.variant=="v31")
        if engine_variant := getattr(engine, "variant", None):
            if engine_variant == "v31":
                data["rejector_threshold"] = engine.rejector_threshold
        if getattr(engine, "execution_mode", None) in ("graph", "eager"):
            data["execution_mode"] = engine.execution_mode
            data["fallback_from"] = getattr(engine, "fallback_from", None)
        return data

    def predict(self, payload):
        return self.engine().predict_payload(payload)


def init_prediction(app, bundle=None, execution_mode=None, model_variant="v2"):
    if bundle is None and not app.testing:
        bundle = os.getenv("MODEL_BUNDLE")
    app.extensions["isaretses_model"] = ModelService(bundle, execution_mode=execution_mode, model_variant=model_variant)
