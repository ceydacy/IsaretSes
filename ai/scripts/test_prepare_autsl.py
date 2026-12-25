"""Sadece kurgusal dosya isimleriyle birim testi. Gerçek TİD verisi değildir."""
import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("prepare_autsl", Path(__file__).with_name("prepare_autsl.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        with (self.root / "classes.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["ClassId", "TR", "EN"])
            w.writerows((i, f"test-{i}", f"test-{i}") for i in range(15))
        for person, split in enumerate(m.SPLITS):
            (self.root / split).mkdir()
            with (self.root / f"{split}_labels.csv").open("w", newline="") as f:
                w = csv.writer(f)
                for idx in range(15):
                    name = f"signer{person}_sample{idx}"
                    w.writerow([name, idx])
                    (self.root / split / f"{name}_color.mp4").write_bytes(b"fixture")

    def tearDown(self):
        self.temp.cleanup()

    def test_manifest(self):
        classes, data = m.load_metadata(self.root)
        rows, report = m.build_manifest(self.root, classes, data, list(range(15)))
        self.assertEqual(len(rows), 45)
        self.assertEqual(report["samples_per_split"], {s: 15 for s in m.SPLITS})
        self.assertEqual(rows[0]["model_index"], rows[0]["source_class_id"])

    def test_missing_video(self):
        classes, data = m.load_metadata(self.root)
        (self.root / "train" / "signer0_sample0_color.mp4").unlink()
        with self.assertRaisesRegex(ValueError, "eksik"):
            m.build_manifest(self.root, classes, data, list(range(15)))

    def test_leakage(self):
        (self.root / "test_labels.csv").write_text("signer0_sample1,1\n")
        with self.assertRaisesRegex(ValueError, "sızıntısı"):
            m.load_metadata(self.root)

    def test_duplicate_classes(self):
        classes, data = m.load_metadata(self.root)
        with self.assertRaisesRegex(ValueError, "15 farklı"):
            m.build_manifest(self.root, classes, data, [0] * 15)


if __name__ == "__main__":
    unittest.main()
