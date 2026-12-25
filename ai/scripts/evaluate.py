import argparse
import json
from pathlib import Path
import joblib
import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from ai.scripts.train import featurize

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', type=Path, default=Path('ai/models/sign_model.joblib'))
    parser.add_argument('--test-split', type=Path, default=Path('data/processed/splits/test.npz'))
    parser.add_argument('--out', type=Path, default=Path('ai/models/eval_report.json'))
    args = parser.parse_args()
    model = joblib.load(args.model)
    d = np.load(args.test_split)
    X_te, y_te = featurize(d['X']), d['y']
    preds = model.predict(X_te)
    report = {'test_accuracy': float(accuracy_score(y_te, preds)), 'test_macro_f1': float(f1_score(y_te, preds, average='macro', zero_division=0)), 'confusion_matrix': confusion_matrix(y_te, preds).tolist()}
    args.out.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
