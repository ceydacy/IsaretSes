import argparse
from pathlib import Path
import numpy as np

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', type=Path, default=Path('data/processed/dataset.npz'))
    parser.add_argument('--out-dir', type=Path, default=Path('data/processed/splits'))
    args = parser.parse_args()
    data = np.load(args.dataset, allow_pickle=True)
    X, y = data['X'], data['y']
    splits = data['splits'] if 'splits' in data else np.array(['train'] * len(y))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name in ('train', 'val', 'test'):
        mask = splits == name
        np.savez_compressed(args.out_dir / f'{name}.npz', X=X[mask], y=y[mask])
        print(f'{name}: X={X[mask].shape}, y={y[mask].shape}')

if __name__ == '__main__':
    main()
