"""30-class experimental AUTSL protocol. No model, data download or training on import."""
import hashlib
import json
import numpy as np

VOCAB = (
    (173, "selam", "Selam"), (93, "hoscakal", "Hoşça kal"),
    (196, "tesekkur", "Teşekkür"), (151, "ozur_dilemek", "Özür dilemek"),
    (65, "evet", "Evet"), (86, "hayir", "Hayır"), (186, "tamam", "Tamam"),
    (211, "yardim", "Yardım"), (136, "nasil", "Nasıl"), (138, "nerede", "Nerede"),
    (30, "ben", "Ben"), (175, "sen", "Sen"), (217, "yemek", "Yemek"),
    (94, "icmek", "İçmek"), (200, "tuvalet", "Tuvalet"),
    (15, "arkadas", "Arkadaş"), (144, "okul", "Okul"), (64, "ev", "Ev"),
    (212, "yarin", "Yarın"), (100, "iyi", "İyi"), (122, "kotu", "Kötü"),
    (29, "beklemek", "Beklemek"), (111, "kim", "Kim"), (137, "neden", "Neden"),
    (164, "rica_etmek", "Rica etmek"), (34, "biz", "Biz"), (182, "siz", "Siz"),
    (193, "telefon", "Telefon"), (204, "var", "Var"), (220, "yok", "Yok"),
)
CLASS_IDS = tuple(x[0] for x in VOCAB)
LABELS = tuple(x[2] for x in VOCAB)
N_CLASSES = len(VOCAB)
SEQUENCE_LENGTH = 30
FEATURE_SIZE = 225
EXPECTED = {"train": (28142, 31), "val": (4418, 6), "test": (3742, 6)}
DICTIONARY_SHA256 = "2f69837605ef0254b063473831dfbcccaa95a6e650ff093ad6c1b7ab5022883f"
# Prespecified validation goals, not claims of achieved performance.
GATE_TARGETS = {"known_accepted_accuracy": .90, "known_coverage": .60,
                "unknown_false_accept_rate": .20}
THRESHOLDS = tuple(i/100 for i in range(50, 100, 5))
MARGINS = (0., .05, .10, .15, .20, .25, .30)
DIAGNOSTIC_GATE = {"threshold": .85, "margin": .15}


def verify_dictionary(gloss):
    if set(gloss) != set(range(226)) or any(not isinstance(x, str) or not x for x in gloss.values()):
        raise ValueError("AUTSL sözlüğü tam 226 sınıf içermiyor.")
    digest = hashlib.sha256(json.dumps(sorted(gloss.items()), ensure_ascii=False,
                                      separators=(",", ":")).encode()).hexdigest()
    if digest != DICTIONARY_SHA256:
        raise ValueError("Sözlük doğrulanmış sınıf eşlemesiyle uyuşmuyor.")
    if len(set(CLASS_IDS)) != 30 or len(set(LABELS)) != 30:
        raise ValueError("30 farklı sınıf gerekli.")
    for cid, token, label in VOCAB:
        if gloss.get(cid) != token:
            raise ValueError(f"Sınıf eşleşmiyor: {cid} {label}")
    return digest


def verify_signer_groups(groups):
    if set(groups) != set(EXPECTED):
        raise ValueError("Üç ayrı resmi bölüm gerekli.")
    for split, (_, count) in EXPECTED.items():
        if len(groups[split]) != count:
            raise ValueError("Kişi sayısı beklenenden farklı: " + split)
    if any(groups[a] & groups[b] for a,b in (("train","val"),("train","test"),("val","test"))):
        raise ValueError("Kişi sızıntısı tespit edildi.")


def augment_sequences(x, seed=42):
    """One mild variant per training sample; never mirror/change handedness."""
    x = np.asarray(x, dtype=np.float32)
    if x.ndim != 3 or x.shape[1:] != (30,225) or not np.isfinite(x).all():
        raise ValueError("30x225 sonlu eğitim dizileri gerekli.")
    rng = np.random.default_rng(seed)
    p = x.reshape(-1,30,75,3).copy()
    mask = p[...,2:3] > .5
    xy = p[...,:2]
    n = len(p)
    theta = rng.uniform(-.07,.07,n).astype(np.float32)
    cs, sn = np.cos(theta)[:,None,None], np.sin(theta)[:,None,None]
    px, py = xy[...,0].copy(), xy[...,1].copy()
    xy[...,0], xy[...,1] = cs*px-sn*py, sn*px+cs*py
    scale = rng.uniform(.94,1.06,(n,1,1,1)).astype(np.float32)
    shift = rng.normal(0,.025,(n,1,1,2)).astype(np.float32)
    jitter = rng.normal(0,.006,xy.shape).astype(np.float32)
    p[...,:2] = np.where(mask,np.clip(xy*scale+shift+jitter,-8,8),0)
    return p.reshape(-1,30,225)


def probability_parts(probabilities):
    p = np.asarray(probabilities, dtype=np.float64)
    if p.ndim != 2 or p.shape[1] != N_CLASSES or not len(p):
        raise ValueError("30 sınıflı boş olmayan olasılık dizisi gerekli.")
    if not np.isfinite(p).all() or (p < 0).any() or (p > 1.00001).any() or not np.allclose(p.sum(axis=1),1,atol=1e-4):
        raise ValueError("Geçersiz softmax olasılığı.")
    top = np.sort(p,axis=1)[:,-2:]
    return p.argmax(axis=1), top[:,1], top[:,1]-top[:,0]


def gate_statistics(known, truth, unknown, threshold, margin):
    y = np.asarray(truth)
    pred, score, gap = probability_parts(known)
    _, uscore, ugap = probability_parts(unknown)
    if y.shape != pred.shape or not np.isin(y,np.arange(N_CLASSES)).all():
        raise ValueError("Gerçek sınıf etiketleri geçersiz.")
    accept = (score >= threshold) & (gap >= margin)
    ua = (uscore >= threshold) & (ugap >= margin)
    correct = (pred == y) & accept
    return dict(threshold=float(threshold), margin=float(margin),
                known_count=int(len(y)), known_accepted=int(accept.sum()),
                known_correct_accepted=int(correct.sum()),
                known_coverage=float(accept.mean()),
                known_accepted_accuracy=float(correct.sum()/accept.sum()) if accept.any() else None,
                known_correct_rate=float(correct.mean()),
                unknown_count=int(len(ua)), unknown_false_accepted=int(ua.sum()),
                unknown_false_accept_rate=float(ua.mean()))


def meets_targets(row):
    a = row["known_accepted_accuracy"]
    return (a is not None and a >= GATE_TARGETS["known_accepted_accuracy"]
            and row["known_coverage"] >= GATE_TARGETS["known_coverage"]
            and row["unknown_false_accept_rate"] <= GATE_TARGETS["unknown_false_accept_rate"])


def select_validation_gate(val_known, val_truth, val_unknown):
    """No test input accepted. Optimize useful coverage subject to prespecified goals."""
    rows = [gate_statistics(val_known,val_truth,val_unknown,t,m)
            for t in THRESHOLDS for m in MARGINS]
    feasible = [r for r in rows if meets_targets(r)]
    # Fixed tie-breaking: correct known coverage, unknown rejection, then accepted accuracy.
    best = max(feasible,key=lambda r:(r["known_correct_rate"],-r["unknown_false_accept_rate"],
                                     r["known_accepted_accuracy"],r["threshold"],r["margin"])) if feasible else None
    return best, rows
