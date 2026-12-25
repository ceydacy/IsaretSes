import argparse
import json
from pathlib import Path
import joblib
import numpy as np
from ai.scripts.train import featurize

def predict_sequence(seq: np.ndarray, model_path: Path = Path('ai/models/sign_model.joblib')) -> dict:
    model = joblib.load(model_path)
    arr = np.asarray(seq, dtype=np.float32)
    if arr.ndim == 2:
        arr = arr[None, ...]
    feats = featurize(arr)
    probs = model.predict_proba(feats)[0]
    idx = int(np.argmax(probs))
    cls_id = int(model.classes_[idx])
    return {'model_index': cls_id, 'confidence': float(probs[idx]), 'source': 'ai-model'}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', type=Path, default=Path('ai/models/sign_model.joblib'))
    parser.add_argument('--sample', type=Path, default=Path('data/processed/splits/test.npz'))
    args = parser.parse_args()
    d = np.load(args.sample)
    res = predict_sequence(d['X'][0], args.model)
    print(json.dumps(res, ensure_ascii=False))

if __name__ == '__main__':
    main()
