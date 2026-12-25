import argparse
import json
from pathlib import Path
import numpy as np
from ai.scripts.holistic_features import LandmarkFrame, SequenceBuffer

def frame_to_vector(frame: LandmarkFrame, expected_dim: int = 1662) -> np.ndarray:
    vec = np.asarray(getattr(frame, 'vector', []), dtype=np.float32).reshape(-1)
    if vec.size < expected_dim:
        vec = np.pad(vec, (0, expected_dim - vec.size))
    return vec[:expected_dim]

def build_from_records(records, seq_len: int = 30, expected_dim: int = 1662):
    X, y = [], []
    for label_idx, frames in records:
        buf = SequenceBuffer(length=seq_len)
        for f in frames:
            buf.append(f)
        win = buf.window() if hasattr(buf, 'window') else None
        if win is None:
            win = list(frames)[-seq_len:]
        vecs = [frame_to_vector(f, expected_dim) for f in win]
        while len(vecs) < seq_len:
            vecs.insert(0, np.zeros(expected_dim, dtype=np.float32))
        X.append(np.stack(vecs[-seq_len:], axis=0))
        y.append(int(label_idx))
    if not X:
        return np.zeros((0, seq_len, expected_dim), dtype=np.float32), np.zeros((0,), dtype=np.int64)
    return np.stack(X, axis=0).astype(np.float32), np.asarray(y, dtype=np.int64)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--out', type=Path, default=Path('data/processed/dataset.npz'))
    parser.add_argument('--seq-len', type=int, default=30)
    parser.add_argument('--synthetic-samples', type=int, default=0)
    parser.add_argument('--num-classes', type=int, default=15)
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.synthetic_samples > 0:
        rng = np.random.default_rng(42)
        records = []
        for i in range(args.synthetic_samples):
            cls = i % args.num_classes
            frames = [LandmarkFrame(vector=rng.normal(cls * 0.01, 0.05, (1662,)).astype(np.float32), pose_present=True, face_present=False, left_hand_present=True, right_hand_present=True) for _ in range(args.seq_len)]
            records.append((cls, frames))
        X, y = build_from_records(records, seq_len=args.seq_len)
        splits = np.array(['train' if i % 5 < 3 else ('val' if i % 5 == 3 else 'test') for i in range(len(y))])
        np.savez_compressed(args.out, X=X, y=y, splits=splits)
        print(f'Saved {args.out}: X={X.shape}, y={y.shape}')
        return
    if args.manifest is None:
        parser.error('--manifest veya --synthetic-samples gerekli.')
    data = json.loads(args.manifest.read_text(encoding='utf-8'))
    rows = data.get('rows', data if isinstance(data, list) else [])
    print(f'Manifest loaded with {len(rows)} rows. Video extraction hook ready.')

if __name__ == '__main__':
    main()
