"""Doğrulanmış V2 paketindeki ağırlıkları tarayıcının okuyacağı biçime çevirir."""
import numpy as np

from ai.scripts.live_inference import MODEL_NAME, read_package


def _named_weights(model):
    """Katmanları türlerine göre, modeldeki sıralarıyla eşler."""
    def layers(kind):
        return [layer for layer in model.layers if type(layer).__name__ == kind]

    def add(prefix, layer, names):
        if len(layer.weights) != len(names):
            raise ValueError(f"Beklenmeyen ağırlık sayısı: {layer.name}")
        for name, weight in zip(names, layer.weights):
            yield f"{prefix}.{name}", weight.value.numpy()

    (conv,), (norm,) = layers("Conv1D"), layers("BatchNormalization")
    (layer_norm,), (lstm1, lstm2) = layers("LayerNormalization"), layers("Bidirectional")
    dense1, dense2 = layers("Dense")
    yield from add("conv", conv, ["kernel"])
    yield from add("norm", norm, ["gamma", "beta", "mean", "variance"])
    for prefix, layer in (("lstm1", lstm1), ("lstm2", lstm2)):
        for side in ("forward", "backward"):
            yield from add(f"{prefix}.{side}", getattr(layer, f"{side}_layer"),
                           ["kernel", "recurrent", "bias"])
        if prefix == "lstm1":
            yield from add("layernorm", layer_norm, ["gamma", "beta"])
    yield from add("dense1", dense1, ["kernel", "bias"])
    yield from add("dense2", dense2, ["kernel", "bias"])


def load_keras_model(package):
    from pathlib import Path
    from tempfile import TemporaryDirectory

    from tensorflow import keras
    with TemporaryDirectory() as folder:
        path = Path(folder) / MODEL_NAME
        path.write_bytes(package.model_bytes)
        return keras.models.load_model(path, compile=False, safe_mode=True)


def export_model(bundle):
    """(manifest sözlüğü, float32 ağırlık baytları) döndürür."""
    package = read_package(bundle)  # sınıf sırası ve mimari burada denetlenir
    tensors, chunks = [], []
    for name, value in _named_weights(load_keras_model(package)):
        tensors.append({"name": name, "shape": list(value.shape)})
        chunks.append(value.astype("<f4").tobytes())
    manifest = {
        "labels": list(package.labels),
        "threshold": package.threshold,
        "sha256": package.model_sha256,
        "tensors": tensors,
    }
    return manifest, b"".join(chunks)
