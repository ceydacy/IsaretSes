"""AUTSL (ChaLearn) RGB veri envanteri; standart kütüphaneyle çalışır.

Sınıf numaralarını uydurmaz, resmi kişi-bağımsız bölümleri korur.
Manifest ve özet özel bir klasöre yazılır; videolar kopyalanmaz.
"""
import argparse
import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

SPLITS = ("train", "validation", "test")
SAMPLE = re.compile(r"signer(\d+)_sample(\d+)$")
WORDS = ("merhaba", "teşekkürler", "evet", "hayır", "su", "yemek", "yardım",
         "günaydın", "iyi", "kötü", "tamam", "anlamadım", "lütfen", "bekle", "hoşça kal")


def normalize(word):
    word = unicodedata.normalize("NFC", word.strip()).replace("I", "ı").replace("İ", "i")
    return " ".join(word.lower().split())


def read_classes(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not {"ClassId", "TR", "EN"}.issubset(reader.fieldnames or []):
            raise ValueError("classes.csv başlıkları ClassId,TR,EN olmalı.")
        result = {}
        for row in reader:
            idx = int(row["ClassId"])
            label = row["TR"].strip()
            if idx < 0 or idx in result or not label:
                raise ValueError(f"Geçersiz/tekrarlı sınıf: {idx}")
            result[idx] = label
    if not result:
        raise ValueError("Sınıf listesi boş.")
    return result


def read_split(path, classes):
    samples = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for line, row in enumerate(csv.reader(f), 1):
            if not row or all(not x.strip() for x in row):
                continue
            if len(row) != 2:
                raise ValueError(f"{path.name}:{line} iki sütun olmalı.")
            name, label = (x.strip() for x in row)
            if line == 1 and name.lower() in {"sample_id", "sample", "video_id", "id", "name"}:
                continue
            match = SAMPLE.fullmatch(name)
            if not match or name in samples:
                raise ValueError(f"{path.name}:{line} geçersiz/tekrarlı örnek kimliği.")
            idx = int(label)
            if idx not in classes:
                raise ValueError(f"{path.name}:{line} bilinmeyen sınıf {idx}")
            samples[name] = (f"signer{int(match[1])}", idx)
    if not samples:
        raise ValueError(f"{path.name} boş.")
    return samples


def load_metadata(root):
    classes = read_classes(root / "classes.csv")
    data = {split: read_split(root / f"{split}_labels.csv", classes) for split in SPLITS}
    people = {s: {v[0] for v in data[s].values()} for s in SPLITS}
    for i, a in enumerate(SPLITS):
        for b in SPLITS[i + 1:]:
            if people[a] & people[b]:
                raise ValueError(f"Kişi sızıntısı: {a}/{b}; resmi bağımsız split dosyalarını kontrol edin.")
            if set(data[a]) & set(data[b]):
                raise ValueError(f"Örnek tekrarı: {a}/{b}")
    return classes, data


def counts(data):
    return {s: Counter(idx for _, idx in rows.values()) for s, rows in data.items()}


def inspect(classes, data):
    totals = counts(data)
    print("Sınıf ID | Türkçe | train | validation | test")
    for idx, label in sorted(classes.items()):
        print(f"{idx:3} | {label} | " + " | ".join(str(totals[s][idx]) for s in SPLITS))
    print("\nAday kelimeler (yalnızca tam metin eşleşmesi):")
    for word in WORDS:
        matches = [i for i, label in classes.items() if normalize(word) == normalize(label)]
        print(f"{word}: {matches or 'eşleşme yok; elle inceleyin'}")
    print("\nKişi grupları ayrık. Sınıf seçimini 15 farklı ID ile onaylayın.")


def build_manifest(root, classes, data, selected):
    if len(selected) != 15 or len(set(selected)) != 15 or not set(selected) <= classes.keys():
        raise ValueError("15 farklı ve geçerli sınıf ID'si girilmeli.")
    if len({normalize(classes[i]) for i in selected}) != len(selected):
        raise ValueError("Seçilen sınıflarda aynı Türkçe etiket var; tekil etiket belirleyin.")
    mapping = {idx: i for i, idx in enumerate(selected)}
    totals = counts(data)
    for idx in selected:
        for s in SPLITS:
            if totals[s][idx] == 0:
                raise ValueError(f"Sınıf {idx} {s} kümesinde yok.")
    rows, missing = [], []
    for split in SPLITS:
        for sample, (person, idx) in sorted(data[split].items()):
            if idx not in mapping:
                continue
            relative = Path(split) / f"{sample}_color.mp4"
            path = root / relative
            if not path.is_file() or path.stat().st_size == 0:
                missing.append(relative.as_posix())
                continue
            rows.append(dict(split=split, signer=person, sample_id=sample,
                             source_class_id=idx, model_index=mapping[idx],
                             label=classes[idx], video_path=relative.as_posix()))
    if missing:
        raise ValueError(f"{len(missing)} seçilmiş video eksik/boş. İlk örnekler: {missing[:5]}")
    summary = {
        "dataset": "AUTSL ChaLearn CVPR 2021 RGB",
        "class_map": [{"source_class_id": idx, "model_index": mapping[idx], "label": classes[idx]}
                      for idx in selected],
        "samples_per_split": dict(Counter(r["split"] for r in rows)),
        "signers_per_split": {s: len({r["signer"] for r in rows if r["split"] == s}) for s in SPLITS},
        "per_class": [{"source_class_id": idx, "label": classes[idx],
                       **{s: totals[s][idx] for s in SPLITS}} for idx in selected],
        "note": "Dosya varlığı kontrol edildi; video çözme ve landmark kalitesi Faz 2'de ölçülecek."
    }
    return rows, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Resmi veri setinin yerel klasörü")
    parser.add_argument("--confirm-use-terms", action="store_true", help="Kullanım koşulları kabul edildi")
    parser.add_argument("--class-ids", type=int, nargs="+", help="Onaylanan 15 ID; verilmezse envanter")
    parser.add_argument("--out", type=Path, help="Özel çıktı klasörü; veri deposuna yüklenmemeli")
    args = parser.parse_args()
    if not args.confirm_use_terms:
        parser.error("Önce veri setinin kullanım koşullarını okuyun ve izinli erişimi doğrulayın.")
    try:
        classes, data = load_metadata(args.root)
        if args.class_ids is None:
            inspect(classes, data)
            return
        if args.out is None:
            parser.error("--class-ids ile --out zorunlu.")
        rows, summary = build_manifest(args.root, classes, data, args.class_ids)
        args.out.mkdir(parents=True, exist_ok=True)
        # Var olan çalışmayı sessizce ezmeyelim.
        manifest, report = args.out / "manifest.csv", args.out / "inventory.json"
        if manifest.exists() or report.exists():
            raise ValueError("Çıktı zaten var. Yeni bir --out klasörü seçin.")
        with manifest.open("x", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        with report.open("x", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f"HATA: {exc}\n")


if __name__ == "__main__":
    main()
