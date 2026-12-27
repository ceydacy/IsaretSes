"""Export only the exact trusted project artifact. Never load arbitrary joblib.
Usage: python -m ai.scripts.export_v31_portable --source ZIP --output ZIP
For a different sklearn version, explicitly allow export for local experimental
testing; run parity in the original 1.6.1 environment before release.
"""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
import numpy as np
from .v31_portable import PortableRejector

SOURCE_SHA="7e3c8be0c059f3879e173a4abbb121b40ad51704a9cce5a2992c40df7bcee9f2"
BASE_SHA="ee2013df7d08dbe91ce310a2ad203aec4c4b0fe0454fd8210c0b5a924fac0ebc"
STATS_SHA="d6320f24aa5278196ff3535599e4cd0912e00c4d6792b6650e5b0c25337dd3d4"
SOURCE_VERSION="1.6.1"
def digest(b):return hashlib.sha256(b).hexdigest()

def extract_trees(model):
    if (type(model).__name__!="HistGradientBoostingClassifier" or model.n_features_in_!=100
            or list(model.classes_)!=[0,1] or len(model._predictors)!=150):
        raise ValueError("Beklenmeyen reddetme modeli.")
    trees=[]
    for group in model._predictors:
        if len(group)!=1:raise ValueError("İkili sınıflandırıcı gerekli.")
        nodes=[]
        for node in group[0].nodes:
            if node["is_categorical"]:raise ValueError("Kategorik ağaç desteklenmiyor.")
            nodes.append([int(node["feature_idx"]),float(node["num_threshold"]),int(node["left"]),
                int(node["right"]),float(node["value"]),bool(node["is_leaf"])])
        trees.append(nodes)
    return {"format":"isaretses-hist-gradient-numeric-v1","n_features":100,
            "baseline":float(model._baseline_prediction.item()),"trees":trees}

def parity(model, portable):
    rng=np.random.default_rng(132)
    xs=[rng.normal(size=(512,100)).astype(np.float32),
        rng.uniform(-5,5,size=(512,100)).astype(np.float32),
        np.zeros((1,100),dtype=np.float32)]
    # Every numeric split threshold is tested immediately to both sides.
    boundaries=[]
    for tree in portable.trees:
        for feature,cut,_,_,_,leaf in tree:
            if not leaf:
                for val in (np.nextafter(np.float32(cut),np.float32(-np.inf)),np.float32(cut),np.nextafter(np.float32(cut),np.float32(np.inf))):
                    x=np.zeros(100,dtype=np.float32);x[feature]=val;boundaries.append(x)
    xs.append(np.stack(boundaries))
    maximum=0.;n=0
    for x in xs:
        ref=model.predict_proba(x)[:,1]
        out=portable.predict_known(x)
        err=float(np.max(np.abs(ref-out)))
        if not np.allclose(ref,out,rtol=1e-10,atol=1e-11) or not np.array_equal(ref>=.35,out>=.35):
            raise ValueError("Taşınabilir model eşdeğerlik kontrolü başarısız.")
        maximum=max(maximum,err);n+=len(x)
    return {"synthetic_samples":n,"maximum_abs_difference":maximum,"gate_decisions_equal":True}

def source_model(path, allow_version_mismatch=False):
    import sklearn,joblib
    if sklearn.__version__!=SOURCE_VERSION and not allow_version_mismatch:
        raise RuntimeError("Orijinal scikit-learn 1.6.1 gerekiyor; sürüm farkı yalnız deneysel dönüşümde izinlidir.")
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:raise ValueError("Kaynak ZIP bütünlüğü yanlış.")
        raw=z.read("rejector.joblib");base=z.read("isaretses_autsl_30.keras");stats=z.read("aggregate_stats.npz")
        if (digest(raw),digest(base),digest(stats))!=(SOURCE_SHA,BASE_SHA,STATS_SHA):
            raise ValueError("Yalnız doğrulanmış özgün proje sonucu kabul edilir.")
        files={name:z.read(name) for name in ["model_config.json","labels.json","metrics.json","validation_decision.json","isaretses_autsl_30.keras","aggregate_stats.npz"]}
    return joblib.load(io.BytesIO(raw)),files,sklearn.__version__

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",required=True,type=Path);parser.add_argument("--output",type=Path)
    parser.add_argument("--verify",type=Path,help="Varsa mevcut taşınabilir ZIP'i orijinal sürümde karşılaştır.")
    parser.add_argument("--allow-version-mismatch",action="store_true")
    a=parser.parse_args()
    if (a.output is None)==(a.verify is None):parser.error("Yalnız --output veya --verify kullanın.")
    model,files,version=source_model(a.source,a.allow_version_mismatch)
    if a.verify:
        with zipfile.ZipFile(a.verify) as z: data=json.loads(z.read("rejector_trees.json"))
        if data!=extract_trees(model):raise ValueError("Ağaç değerleri kaynakla birebir uyuşmuyor.")
        print(json.dumps({"source_sklearn":version,**parity(model,PortableRejector(data))},indent=2));return
    data=extract_trees(model)
    report={"original_sklearn":SOURCE_VERSION,"comparison_sklearn":version,
            "original_version_verified":version==SOURCE_VERSION,**parity(model,PortableRejector(data))}
    files["rejector_trees.json"]=(json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n").encode()
    files["portable_conversion.json"]=(json.dumps(report,indent=2)+"\n").encode()
    files["README.txt"]="İşaretSes V3.1 — yalnız yetkili yerel canlı test. Model ağırlığı halka açık GitHub'a yüklenmemeli. Bu paket joblib/pickle içermez. Canlı doğrulama yapılmadan main'e alınmaz.".encode()
    with zipfile.ZipFile(a.output,"x",zipfile.ZIP_DEFLATED) as z:
        for name,raw in files.items():z.writestr(name,raw)
    print(json.dumps(report,indent=2));print("Paket:",a.output)
if __name__=="__main__":main()
