"""Only synthetic arrays — not actual sign-language training."""
import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from pilot import (FEATURE_SIZE, SEQ_LENGTH, resample, load_labels, save_sample,
                   load_examples, fold_indices)

class PilotTests(unittest.TestCase):
    def test_resample(self):
        a = np.arange(20*FEATURE_SIZE, dtype=np.float32).reshape(20, FEATURE_SIZE)
        b = resample(a)
        self.assertEqual(b.shape, (SEQ_LENGTH, FEATURE_SIZE))
        np.testing.assert_array_equal(b[0], a[0])
        np.testing.assert_array_equal(b[-1], a[-1])

    def test_reject_too_short(self):
        with self.assertRaises(ValueError):
            resample(np.ones((10, FEATURE_SIZE), dtype=np.float32))

    def test_reject_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"labels.json"
            p.write_text(json.dumps({"verified": False, "labels": []}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_labels(p)

    def test_data_and_folds(self):
        labels = {f"g{i}":f"Synthetic {i}" for i in range(5)}
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            x = np.ones((SEQ_LENGTH, FEATURE_SIZE), dtype=np.float32)
            for p in ("p1","p2","p3"):
                for s in ("s1","s2"):
                    for label in labels:
                        for _ in range(2):
                            save_sample(base,p,s,label,x)
            data, people = load_examples(base,labels,min_reps=2)
            self.assertEqual(len(data),60)
            for person in people:
                tr, va, te = fold_indices(data,person)
                self.assertEqual((len(tr),len(va),len(te)),(20,20,20))
                self.assertEqual({data[i][0] for i in te},{person})
                self.assertTrue({data[i][0] for i in tr+va}.isdisjoint({person}))
                self.assertEqual({data[i][2] for i in te},set(range(5)))

if __name__ == "__main__":
    unittest.main()
