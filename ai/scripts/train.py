import argparse
import json
from pathlib import Path
import joblib
import numpy as np
from sklearn.metrics import accuracy_score, f1_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

def featurize(X: np.ndarray) -> np.ndarray:
    mean = X.mean(axis=1)
    std = X.std(axis=1)
    delta = np.diff(X, axis=1, prepend=X[:, :1]).mean(axis=1)
    return np.concatenate([mean, std, delta], axis=1).astype(np.float32)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--splits-dir', type=Path, default=Path('data/processed/splits'))
    parser.add_argument('--out-model', type=Path, default=Path('ai/models/sign_model.joblib'))
    parser.add_argument('--out-metrics', type=Path, default=Path('ai/models/metrics.json'))
    args = parser.parse_args()
    train_d = np.load(args.splits_dir / 'train.npz')
    val_d = np.load(args.splits_dir / 'val.npz')
    X_tr, y_tr = featurize(train_d['X']), train_d['y']
    X_va, y_va = featurize(val_d['X']), val_d['y']
    model = make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(128, 64), max_iter=200, random_state=42))
    model.fit(X_tr, y_tr)
    val_pred = model.predict(X_va)
    metrics = {'val_accuracy': float(accuracy_score(y_va, val_pred)), 'val_macro_f1': float(f1_score(y_va, val_pred, average='macro', zero_division=0)), 'classes': [int(c) for c in np.unique(y_tr)]}
    args.out_model.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, args.out_model)
    args.out_metrics.write_text(json.dumps(metrics, indent=2), encoding='utf-8')
    print('Saved model:', args.out_model, metrics)

if __name__ == '__main__':
    main()
