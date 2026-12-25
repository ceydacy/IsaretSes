"""IsaretSes: consent-based LOCAL sign sequence collection and pilot evaluation.

No camera recording or audio is saved. Landmark arrays may still be personal data;
keep them private, collect only with appropriate institutional/participant permission.
Two sessions per signer, independent held-out signer for each outer fold.
"""
import argparse
import json
import re
import time
import uuid
from pathlib import Path

import numpy as np

from holistic_features import FEATURE_SIZE, SCHEMA_VERSION, HolisticExtractor

SEQ_LENGTH = 30
ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,24}$")
DEFAULT_ROOT = Path("data/raw/isaretses_pilot")
DEFAULT_OUT = Path("data/processed/isaretses_pilot_runs")


def safe_id(value):
    if not ID_RE.fullmatch(value):
        raise ValueError("ID sadece harf, rakam, tire veya alt çizgi içermeli (1–24).")
    return value


def load_labels(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if data.get("verified") is not True or not isinstance(data.get("source"), str) or not data["source"].strip():
        raise ValueError("Önce TİD işaretlerini eğitimci veya doğrulanmış sözlükle kontrol edin; labels.json içinde kaynak ve verified kaydı gerekli.")
    rows = data.get("labels")
    if not isinstance(rows, list) or not 5 <= len(rows) <= 30:
        raise ValueError("Pilot en az 5, en çok 30 doğrulanmış sınıf gerektirir.")
    result = {}
    for row in rows:
        key = safe_id(row["id"])
        word = row["word_tr"]
        if key in result or not isinstance(word, str) or not word.strip() or word.strip() in result.values():
            raise ValueError("Boş veya tekrarlanan etiket.")
        result[key] = word.strip()
    return result


def resample(frames, length=SEQ_LENGTH):
    x = np.asarray(frames, dtype=np.float32)
    if x.ndim != 2 or x.shape[1] != FEATURE_SIZE or x.shape[0] < 15:
        raise ValueError("En az 15 geçerli kamera karesi ve doğru özellik boyutu gerekli.")
    if not np.isfinite(x).all() or not np.any(x):
        raise ValueError("Geçersiz veya tamamen boş koordinatlar.")
    i = np.rint(np.linspace(0, len(x)-1, length)).astype(int)
    return x[i]


def save_sample(root, participant, session, sign, sequence):
    for v in (participant, session, sign):
        safe_id(v)
    folder = root / participant / session / sign
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{uuid.uuid4().hex}.npz"
    np.savez_compressed(path, X=sequence, schema=np.array(SCHEMA_VERSION))
    return path


def collect(args):
    import cv2

    labels = load_labels(args.labels)
    participant, session = safe_id(args.participant), safe_id(args.session)
    if args.reps < 1 or args.reps > 100:
        raise ValueError("--reps 1–100 arası olmalı.")
    root = args.root
    root.mkdir(parents=True, exist_ok=True)
    print("Kamera açıkken görüntü kaydedilmez. Örnekler özel yerel klasöre yazılır.")
    print("SPACE: kayıt başlat | Q: çıkış | Kayıt her sınıf için otomatik ilerler.")
    print("TİD doğrulama kaynağı:", args.labels)
    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        cap.release()
        raise RuntimeError("Kamera açılamadı; başka kamera uygulaması açık olabilir.")
    started = time.monotonic()
    try:
        with HolisticExtractor() as extractor:
            for sign, word in labels.items():
                folder = root / participant / session / sign
                n = len(list(folder.glob("*.npz")))
                if n >= args.reps:
                    print(f"{word}: zaten {n} örnek; atlandı.")
                    continue
                print(f"İşaret: {word} ({sign}) - {n}/{args.reps}")
                while n < args.reps:
                    state = "ready"
                    deadline = None
                    collected, valid = [], 0
                    while True:
                        ok, frame = cap.read()
                        if not ok:
                            raise RuntimeError("Kameradan görüntü alınamadı.")
                        _, features = extractor.process_bgr(frame)
                        now = time.monotonic()
                        if state == "countdown" and now >= deadline:
                            state, deadline = "record", now + args.seconds
                        if state == "record":
                            collected.append(features.vector)
                            valid += int(features.trackable)
                            if now >= deadline:
                                if len(collected) >= 15 and valid / len(collected) >= .55:
                                    sample = resample(collected)
                                    save_sample(root, participant, session, sign, sample)
                                    n += 1
                                    print(f"{word}: {n}/{args.reps} kaydedildi.")
                                else:
                                    print("Kare sayısı/takip yetersiz; bu örnek kaydedilmedi. Tekrar deneyin.")
                                break
                        preview = frame.copy()
                        msg = (f"SPACE: start | {sign} | {n}/{args.reps}" if state == "ready"
                               else f"{state.upper()}: {max(0,deadline-now):.1f}s | {sign}")
                        cv2.putText(preview, msg, (12, 30), cv2.FONT_HERSHEY_SIMPLEX,
                                    .65, (40, 230, 40), 2)
                        cv2.imshow("IsaretSes - Yalnizca yerel kamera", preview)
                        k = cv2.waitKey(1) & 0xff
                        if k == ord("q"):
                            print("Çıkıldı; tamamlanan örnekler korundu.")
                            return
                        if k == 32 and state == "ready":
                            state, deadline = "countdown", now + 1.5
    finally:
        cap.release()
        cv2.destroyAllWindows()
    print(f"Oturum tamamlandı. Süre: {(time.monotonic()-started)/60:.1f} dk.")


def load_examples(root, labels, min_reps=5):
    data = []
    sign_index = {sign: i for i, sign in enumerate(labels)}
    for path in sorted(root.glob("*/*/*/*.npz")):
        participant, session, sign, _ = path.relative_to(root).parts
        if sign not in sign_index:
            raise ValueError(f"Doğrulanmış sözlükte olmayan sınıf: {sign}")
        for item in (participant, session, sign):
            safe_id(item)
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError("Klasör dışına yönlendiren dosya.")
        with np.load(path, allow_pickle=False) as saved:
            x = saved["X"]
            if str(saved["schema"].item()) != SCHEMA_VERSION:
                raise ValueError("Özellik şeması farklı.")
        if x.shape != (SEQ_LENGTH, FEATURE_SIZE) or not np.isfinite(x).all():
            raise ValueError("Geçersiz veri biçimi.")
        data.append((participant, session, sign_index[sign], np.asarray(x, dtype=np.float32)))
    if not data:
        raise ValueError("Kayıtlı örnek yok.")
    participants = sorted({p for p, _, _, _ in data})
    if len(participants) < 3:
        raise ValueError("Kişi bağımsız pilot değerlendirmesi için en az üç katılımcı gerekli.")
    for p in participants:
        sessions = sorted({s for pp, s, _, _ in data if pp == p})
        if len(sessions) < 2:
            raise ValueError(f"{p}: en az iki farklı oturum gerekli.")
        for s in sessions:
            counts = np.bincount([y for pp, ss, y, _ in data if pp == p and ss == s], minlength=len(labels))
            if min(counts) < min_reps:
                raise ValueError(f"{p}/{s}: her sınıfta en az {min_reps} örnek gerekli.")
    return data, participants


def fold_indices(data, held_out):
    people = sorted({p for p, _, _, _ in data})
    val_sessions = {p: sorted({s for pp, s, _, _ in data if pp == p})[-1]
                    for p in people if p != held_out}
    train, val, test = [], [], []
    for i, (p, s, _, _) in enumerate(data):
        if p == held_out:
            test.append(i)
        elif s == val_sessions[p]:
            val.append(i)
        else:
            train.append(i)
    assert not set(train) & set(val) and not set(train) & set(test) and not set(val) & set(test)
    assert {data[i][0] for i in test}.isdisjoint({data[i][0] for i in train + val})
    return train, val, test


def fit(args):
    import tensorflow as tf
    from sklearn.metrics import accuracy_score, f1_score, confusion_matrix, classification_report
    from sklearn.utils.class_weight import compute_class_weight
    import csv

    labels = load_labels(args.labels)
    names = list(labels.values())
    data, people = load_examples(args.root, labels)
    X = np.stack([x for _, _, _, x in data])
    y = np.asarray([l for _, _, l, _ in data], dtype=np.int32)
    run = args.out / uuid.uuid4().hex[:12]
    run.mkdir(parents=True, exist_ok=False)
    rows = []
    for index, person in enumerate(people, 1):
        tr, va, te = fold_indices(data, person)
        all_classes = set(range(len(labels)))
        if any(set(y[ids]) != all_classes for ids in (tr, va, te)):
            raise ValueError("Her ayrımda bütün seçilen sınıflar bulunmalı.")
        tf.keras.backend.clear_session()
        tf.keras.utils.set_random_seed(42 + index)
        model = tf.keras.Sequential([
            tf.keras.layers.Input((SEQ_LENGTH, FEATURE_SIZE)),
            tf.keras.layers.LSTM(64, return_sequences=True),
            tf.keras.layers.Dropout(.25),
            tf.keras.layers.LSTM(32),
            tf.keras.layers.Dense(32, activation="relu"),
            tf.keras.layers.Dropout(.20),
            tf.keras.layers.Dense(len(labels), activation="softmax"),
        ])
        model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        weights = compute_class_weight("balanced", classes=np.arange(len(labels)), y=y[tr])
        history = model.fit(X[tr], y[tr], validation_data=(X[va], y[va]),
                            epochs=args.epochs, batch_size=16, verbose=2,
                            class_weight={i:float(w) for i,w in enumerate(weights)},
                            callbacks=[tf.keras.callbacks.EarlyStopping(
                                monitor="val_loss", mode="min", patience=5, restore_best_weights=True)])
        pred = model.predict(X[te], verbose=0).argmax(axis=1)
        metrics = {"fold": index, "n_train": len(tr), "n_val": len(va), "n_test": len(te),
                   "accuracy": float(accuracy_score(y[te], pred)),
                   "macro_f1": float(f1_score(y[te], pred, labels=np.arange(len(labels)),
                                               average="macro", zero_division=0))}
        rows.append(metrics)
        print(metrics)
        # Keep each fold separate; do not select the best model using test accuracy.
        model.save(run / f"fold_{index}.keras")
        np.savetxt(run / f"fold_{index}_confusion.csv",
                   confusion_matrix(y[te], pred, labels=np.arange(len(labels))), fmt="%d", delimiter=",")
        (run/f"fold_{index}_history.json").write_text(json.dumps(history.history), encoding="utf-8")
        report = classification_report(y[te], pred, labels=np.arange(len(labels)),
                                       target_names=names, output_dict=True, zero_division=0)
        (run/f"fold_{index}_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    result = {"protocol": "leave-one-person-out; validation by separate session of training signers",
              "participants": len(people), "samples": len(y), "classes": len(labels),
              "folds": rows, "mean_accuracy": float(np.mean([r["accuracy"] for r in rows])),
              "mean_macro_f1": float(np.mean([r["macro_f1"] for r in rows])),
              "schema": SCHEMA_VERSION, "sequence_length": SEQ_LENGTH, "feature_size": FEATURE_SIZE,
              "class_labels": names, "status": "small pilot; not general population evidence"}
    (run/"pilot_metrics.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("Özel sonuç konumu:", run)


def main():
    parser = argparse.ArgumentParser(description="İşaretSes yerel pilot veri toplama ve eğitim")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--confirm-permission", action="store_true",
                        help="Kurum ve katılımcı izinleri doğrulanmış ve yerel veri işleme yetkisi alınmış.")
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--participant", required=True, help="Takma ID; gerçek ad kullanmayın.")
    c.add_argument("--session", required=True, help="Örn. s1 veya s2; farklı çekim oturumu.")
    c.add_argument("--reps", type=int, default=10)
    c.add_argument("--seconds", type=float, default=2.5)
    c.add_argument("--camera", type=int, default=0)
    f = sub.add_parser("train")
    f.add_argument("--out", type=Path, default=DEFAULT_OUT)
    f.add_argument("--epochs", type=int, default=35)
    args = parser.parse_args()
    if not args.confirm_permission:
        parser.error("Kurum ve katılımcı izinleri olmadan çalıştırılmaz. Yerel veri işleme iznini doğrulayın.")
    if args.command == "collect":
        if not 1.5 <= args.seconds <= 5:
            parser.error("--seconds 1.5–5 arası olmalı.")
        collect(args)
    else:
        if args.epochs < 1:
            parser.error("--epochs pozitif olmalı.")
        fit(args)


if __name__ == "__main__":
    main()
