"""V3.1 frozen-model rejection: data-independent protocol and aggregate features."""
import numpy as np

SPLIT_SEED = 20261227
UNKNOWN_CLASS_COUNTS = (98, 49, 49)
UNKNOWN_PER_SPLIT = {"train": 35, "val": 10, "test": 10}
GATE_TARGETS = {"accepted_accuracy": .90, "coverage": .60, "unknown_false_accept": .20}
DETECTOR_THRESHOLDS = tuple(i / 100 for i in range(10, 100, 5)) + (.97, .99)
SOFTMAX_THRESHOLDS = (.50, .65, .80, .85, .90, .95)


def unknown_class_partition(known_ids):
    known = set(known_ids)
    if len(known) != 30 or not known <= set(range(226)):
        raise ValueError("Expected 30 valid AUTSL classes.")
    ids = np.array(sorted(set(range(226)) - known))
    shuffled = np.random.default_rng(SPLIT_SEED).permutation(ids)
    a, b, c = UNKNOWN_CLASS_COUNTS
    result = {"train": tuple(sorted(map(int, shuffled[:a]))),
              "val": tuple(sorted(map(int, shuffled[a:a+b]))),
              "test": tuple(sorted(map(int, shuffled[a+b:a+b+c])))}
    assert all(not set(result[x]) & set(result[y]) for x, y in
               (("train", "val"), ("train", "test"), ("val", "test")))
    return result


def fit_aggregate_stats(embedding, labels):
    e = np.asarray(embedding, dtype=np.float64)
    y = np.asarray(labels)
    if e.ndim != 2 or e.shape[1] != 64 or len(e) != len(y) or not np.isfinite(e).all():
        raise ValueError("Invalid training embedding.")
    if set(y) != set(range(30)):
        raise ValueError("All 30 classes must be present.")
    mean = e.mean(axis=0)
    scale = np.maximum(e.std(axis=0), 1e-4)
    norm = (e-mean)/scale
    centers = np.stack([norm[y == cid].mean(axis=0) for cid in range(30)])
    return {"mean":mean, "scale":scale, "centers":centers}


def rejection_features(embedding, probabilities, stats):
    e, p = np.asarray(embedding,dtype=np.float64), np.asarray(probabilities,dtype=np.float64)
    if e.ndim != 2 or e.shape[1] != 64 or p.shape != (len(e),30) or not len(e):
        raise ValueError("Invalid model outputs.")
    if not np.isfinite(e).all() or not np.isfinite(p).all() or (p < 0).any() or (p > 1.00001).any() or not np.allclose(p.sum(1),1,atol=1e-4):
        raise ValueError("Invalid probabilities or embedding.")
    mean, scale, centers = (np.asarray(stats[k],dtype=np.float64) for k in ("mean","scale","centers"))
    if mean.shape != (64,) or scale.shape != (64,) or centers.shape != (30,64) or (scale <= 0).any():
        raise ValueError("Invalid aggregate statistics.")
    n = (e-mean)/scale
    d = np.sqrt(np.mean((n[:,None,:]-centers[None,:,:])**2,axis=2))
    top = np.sort(p,axis=1)[:,-2:]
    ds = np.sort(d,axis=1)[:,:2]
    predicted = d[np.arange(len(p)),p.argmax(axis=1)]
    entropy = -np.sum(p*np.log(np.clip(p,1e-12,1)),axis=1)/np.log(30)
    extra = np.column_stack([top[:,1],top[:,1]-top[:,0],entropy,ds[:,0],ds[:,1]-ds[:,0],predicted])
    f=np.column_stack([n,p,extra]).astype(np.float32)
    if not np.isfinite(f).all() or f.shape[1]!=100:
        raise ValueError("Invalid detector feature vector.")
    return f


def score_gate(k_probs, truth, u_probs, k_scores, u_scores, detector_threshold, softmax_threshold):
    k,u=np.asarray(k_probs),np.asarray(u_probs)
    y=np.asarray(truth)
    ks,us=np.asarray(k_scores),np.asarray(u_scores)
    if k.shape!=(len(y),30) or ks.shape!=(len(y),) or u.ndim!=2 or u.shape[1]!=30 or us.shape!=(len(u),) or not len(y) or not len(u):
        raise ValueError("Invalid evaluation arrays.")
    if (not all(np.isfinite(a).all() for a in (k,u,ks,us)) or
        any((a < 0).any() or (a > 1.00001).any() for a in (k,u,ks,us)) or
        not np.allclose(k.sum(1),1,atol=1e-4) or not np.allclose(u.sum(1),1,atol=1e-4) or
        not np.isin(y,np.arange(30)).all()):
        raise ValueError("Invalid evaluation probabilities or labels.")
    ka=(ks>=detector_threshold)&(k.max(1)>=softmax_threshold)
    ua=(us>=detector_threshold)&(u.max(1)>=softmax_threshold)
    correct=ka&(k.argmax(1)==y)
    return {"detector_threshold":float(detector_threshold), "softmax_threshold":float(softmax_threshold),
            "known_count":len(y),"known_accepted":int(ka.sum()),"known_correct_accepted":int(correct.sum()),
            "coverage":float(ka.mean()),"accepted_accuracy":float(correct.sum()/ka.sum()) if ka.any() else None,
            "correct_known_rate":float(correct.mean()),"unknown_count":len(u),
            "unknown_false_accepted":int(ua.sum()),"unknown_false_accept":float(ua.mean())}


def meets_gate(row):
    return (row["accepted_accuracy"] is not None and row["accepted_accuracy"]>=GATE_TARGETS["accepted_accuracy"]
            and row["coverage"]>=GATE_TARGETS["coverage"] and row["unknown_false_accept"]<=GATE_TARGETS["unknown_false_accept"])


def select_gate(val_known_probs,val_truth,val_unknown_probs,val_detector_scores):
    rows=[]
    for name,(k_scores,u_scores) in sorted(val_detector_scores.items()):
        for dt in DETECTOR_THRESHOLDS:
            for st in SOFTMAX_THRESHOLDS:
                r=score_gate(val_known_probs,val_truth,val_unknown_probs,k_scores,u_scores,dt,st)
                rows.append({"candidate":name,**r})
    feasible=[r for r in rows if meets_gate(r)]
    best=max(feasible,key=lambda r:(r["correct_known_rate"],-r["unknown_false_accept"],r["accepted_accuracy"],r["candidate"],r["detector_threshold"],r["softmax_threshold"])) if feasible else None
    return best, rows
