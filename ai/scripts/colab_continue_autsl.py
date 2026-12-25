# İşaretSes – mevcut Colab oturumundan devam (GitHub ağ hatası 503 için)
# Veri seti veya etiketleri yeniden indirmez. Mevcut doğrulanmış AUTSL oturumu gereklidir.
from IPython.display import display
assert 'records' in globals() and 'gloss' in globals(), (
    'Önceden başarıyla eşleşen AUTSL etiketleri bu oturumda yok. '
    'Çalışma zamanını sıfırlamayın; önceki oturuma dönün veya etiket hazırlama hücresini çalıştırın.')
from pathlib import Path
import hashlib, json, zipfile, io, re, csv, pickle, sys, os
from collections import defaultdict
import numpy as np
import pandas as pd
import requests
from tqdm.auto import tqdm
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix
from sklearn.utils.class_weight import compute_class_weight
import tensorflow as tf
import matplotlib.pyplot as plt
import seaborn as sns
SEED=42
tf.keras.utils.set_random_seed(SEED)
ROOT=Path('/content/isaretses_openhands')
ROOT.mkdir(parents=True, exist_ok=True)
ZIP=ROOT/'AUTSL.zip'
URL='https://zenodo.org/records/6674324/files/AUTSL.zip?download=1'
MD5='9ab967b75be4359833e7602895461ba5'
N_CLASSES=15
SEQ=30
EPOCHS=45
BATCH=32
print('TensorFlow:',tf.__version__,'GPU:',tf.config.list_physical_devices('GPU'))

assert ZIP.is_file(), 'AUTSL.zip mevcut oturumda bulunamadı.'
def md5file(path):
    h=hashlib.md5()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''): h.update(b)
    return h.hexdigest()

assert md5file(ZIP)==MD5, 'AUTSL arşivi doğrulanamadı.'
z=zipfile.ZipFile(ZIP)
df=pd.DataFrame(records,columns=['sample','signer','class_id','split','member'])
assert len(df)==36302 and df['sample'].is_unique and len(gloss)==226, 'Eksik AUTSL eşleşmesi.'
assert df.groupby('split').size().to_dict()=={'test':3742,'train':28142,'val':4418}, 'AUTSL bölme sayıları uyuşmuyor.'
assert df.groupby('split').signer.nunique().to_dict()=={'test':6,'train':31,'val':6}, 'AUTSL kişi sayıları uyuşmuyor.'
assert df.member.isin(set(z.namelist())).all(), 'Arşivde eksik örnekler var.'
print('Doğrulanmış mevcut veri seti kullanılıyor:',len(df),'örnek,',df.signer.nunique(),'kişi.')

# Aşama 3
groups={s:set(df.loc[df.split==s,'signer']) for s in ('train','val','test')}
official=all(groups.values()) and not df.split.isna().any() and all(not groups[a]&groups[b] for a,b in [('train','val'),('train','test'),('val','test')])
if official:
    protocol='AUTSL archive signer-independent split'
else:
    assert df.signer.nunique()>=7, 'Kişi bağımsız üç bölüm için yeterli katılımcı yok.'
    # Resmi test verisi mevcutsa yeni bölme için kullanmayız.
    pool=df.loc[~df.split.isin(['test'])].copy()
    if set(pool.split.dropna().unique())=={'train','val'} and groups['test'] and not (set(pool.signer)&groups['test']):
        a,b=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=SEED).split(pool,groups=pool.signer))
        df.loc[pool.index[a],'split']='train'; df.loc[pool.index[b],'split']='val'
        protocol='custom train/val signer split; original test held out'
    else:
        assert not groups['test'], 'Resmi test bölmesi karışmış; elle denetim gerekli.'
        a,t=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=SEED).split(df,groups=df.signer))
        pool=df.iloc[a]
        b,v=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=SEED+1).split(pool,groups=pool.signer))
        df.loc[pool.index[b],'split']='train'; df.loc[pool.index[v],'split']='val'; df.loc[df.index[t],'split']='test'
        protocol='custom signer-independent split'
groups={s:set(df.loc[df.split==s,'signer']) for s in ('train','val','test')}
assert all(groups.values()) and all(not groups[a]&groups[b] for a,b in [('train','val'),('train','test'),('val','test')]), 'Kişi sızıntısı!'
# Günlük iletişim sözlüğü: resmi AUTSL ClassId ve TR anahtarları
# 'Selam' merhaba yerine kullanılabilecek kayıtlı selamlama işaretidir.
# 'su', 'lütfen' ve 'merhaba' ayrı sınıf olarak mevcut değildir.
VOCAB = [
    (173, 'selam', 'Selam'),
    (93, 'hoscakal', 'Hoşça kal'),
    (196, 'tesekkur', 'Teşekkür'),
    (151, 'ozur_dilemek', 'Özür dilemek'),
    (65, 'evet', 'Evet'),
    (86, 'hayir', 'Hayır'),
    (186, 'tamam', 'Tamam'),
    (211, 'yardim', 'Yardım'),
    (136, 'nasil', 'Nasıl'),
    (138, 'nerede', 'Nerede'),
    (30, 'ben', 'Ben'),
    (175, 'sen', 'Sen'),
    (217, 'yemek', 'Yemek'),
    (94, 'icmek', 'İçmek'),
    (200, 'tuvalet', 'Tuvalet'),
]
assert N_CLASSES == len(VOCAB), 'Sözlük boyutu uyumsuz'
for cid, token, word in VOCAB:
    assert str(gloss.get(cid,'')).strip().casefold()==token, f'Resmi sözlük uyuşmuyor: {cid} {word} {gloss.get(cid)}'
chosen=[cid for cid,_,_ in VOCAB]
class_names=[word for _,_,word in VOCAB]
counts=pd.crosstab(df.class_id,df.split).reindex(columns=['train','val','test'],fill_value=0)
assert set(chosen)<=set(counts.index), 'Seçilen sınıflardan bazıları eksik'
assert (counts.loc[chosen,'train']>=20).all() and (counts.loc[chosen,'val']>=3).all() and (counts.loc[chosen,'test']>=3).all(), 'Seçili kelimeler için örnek sayısı yetersiz'
id_to_index={c:i for i,c in enumerate(chosen)}
id_to_word={cid:word for cid,_,word in VOCAB}
df=df[df.class_id.isin(chosen)].copy()
df['target']=df.class_id.map(id_to_index)
df['word']=df.class_id.map(id_to_word)
print(protocol, 'Kişi sayıları:',{k:len(v) for k,v in groups.items()})
display(pd.crosstab(df.word,df.split))
print(class_names)


# Aşama 4
import numpy as np

def preprocess_openhands(keypoints,confidences,seq_len=30):
    p=np.asarray(keypoints,dtype=np.float32)
    c=np.asarray(confidences,dtype=np.float32)
    if p.ndim!=3 or p.shape[1]!=75 or p.shape[2] not in (2,3) or c.shape!=p.shape[:2] or len(p)<2:
        raise ValueError(f'Beklenmeyen şekil: {p.shape}, {c.shape}')
    valid=(c>0.1)&np.isfinite(p[:,:,:2]).all(axis=-1)
    p=np.nan_to_num(p[:,:,:2],nan=0.,posinf=0.,neginf=0.)
    both=valid[:,11]&valid[:,12]
    scale=np.linalg.norm(p[:,11]-p[:,12],axis=-1)
    good=both&(scale>1e-4)
    if not good.any() or not valid[:,33:].any():
        raise ValueError('Güvenilir omuz veya el noktası yok')
    center=np.median((p[good,11]+p[good,12])/2,axis=0)
    size=float(np.median(scale[good]))
    xy=np.clip((p-center)/size,-8,8)
    xy[~valid]=0
    out=np.concatenate([xy,valid[:,:,None].astype(np.float32)],axis=-1)
    idx=np.rint(np.linspace(0,len(out)-1,seq_len)).astype(int)
    result=out[idx].reshape(seq_len,225).astype(np.float32)
    if not np.isfinite(result).all(): raise ValueError('Sonsuz/NaN özellik')
    return result

def encode_mediapipe_frame(results):
    """Canlı Holistic sonucu; 75 nokta, 3 koordinat + güven."""
    ps=[]; cs=[]
    for name,count,pose in [('pose_landmarks',33,True),('left_hand_landmarks',21,False),('right_hand_landmarks',21,False)]:
        group=getattr(results,name,None)
        if group is None:
            ps.append(np.zeros((count,3),np.float32)); cs.append(np.zeros(count,np.float32))
        else:
            if len(group.landmark)!=count: raise ValueError(f'Yanlış nokta sayısı: {name}')
            ps.append(np.asarray([[p.x,p.y,p.z] for p in group.landmark],np.float32))
            cs.append(np.asarray([p.visibility if pose else 1. for p in group.landmark],np.float32))
    return np.concatenate(ps),np.concatenate(cs)

class NumpyOnlyUnpickler(pickle.Unpickler):
    def find_class(self,module,name):
        allowed={
           ('numpy','ndarray'):np.ndarray, ('numpy','dtype'):np.dtype,
           ('numpy.core.multiarray','_reconstruct'):np._core.multiarray._reconstruct,
           ('numpy._core.multiarray','_reconstruct'):np._core.multiarray._reconstruct,
           ('numpy.core.multiarray','scalar'):np._core.multiarray.scalar,
           ('numpy._core.multiarray','scalar'):np._core.multiarray.scalar,
           ('numpy.core.numeric','_frombuffer'):np._core.numeric._frombuffer,
           ('numpy._core.numeric','_frombuffer'):np._core.numeric._frombuffer,
        }
        if (module,name) not in allowed: raise pickle.UnpicklingError(f'Engellenen nesne: {module}.{name}')
        return allowed[module,name]

def poses_from_member(archive,name):
    if archive.getinfo(name).file_size>50_000_000: raise ValueError('Beklenmeyen boyut')
    with archive.open(name) as f: obj=NumpyOnlyUnpickler(f).load()
    if not isinstance(obj,dict) or not {'keypoints','confidences'}<=obj.keys():
        raise ValueError('OpenHands veri şeması uyuşmuyor')
    return obj['keypoints'],obj['confidences']
# Girdi biçimini gerçek bir eğitim örneğiyle doğrula.
# İlk örnek el/omuz görünürlüğü zayıfsa sonraki örnek denenebilir.
for first in df[df.split=='train'].itertuples(index=False):
    p,c=poses_from_member(z,first.member)
    if np.ndim(p)!=3 or np.shape(p)[1]!=75 or np.shape(p)[2] not in (2,3) or np.shape(c)!=np.shape(p)[:2]:
        raise ValueError(f'Veri şeması uyuşmuyor: {first.sample} {np.shape(p)} {np.shape(c)}')
    try:
        preview=preprocess_openhands(p,c,SEQ)
    except ValueError:
        continue
    print('Ham örnek:',first.word,np.shape(p),np.shape(c))
    print('Model girişi:',preview.shape)
    break
else:
    raise ValueError('Geçerli eğitim örneği bulunamadı.')

# Aşama 5
X={}; y={}; manifests={}; skipped=[]
for sp in ('train','val','test'):
    arrays=[]; targets=[]; accepted=[]
    subset=df.loc[df.split==sp]
    for row in tqdm(subset.itertuples(index=False),total=len(subset),desc=sp):
        p,c=poses_from_member(z,row.member)
        if np.ndim(p)!=3 or np.shape(p)[1]!=75 or np.shape(p)[2] not in (2,3) or np.shape(c)!=np.shape(p)[:2]:
            raise ValueError(f'Veri şeması uyuşmuyor: {row.sample}')
        try: arr=preprocess_openhands(p,c,SEQ)
        except ValueError as exc:
            skipped.append({'sample':row.sample,'split':sp,'reason':str(exc)}); continue
        arrays.append(arr); targets.append(row.target)
        accepted.append({'sample':row.sample,'signer':row.signer,'target':row.target,'word':row.word})
    X[sp]=np.stack(arrays); y[sp]=np.array(targets,dtype=np.int64)
    manifests[sp]=pd.DataFrame(accepted)
    assert set(y[sp])==set(range(N_CLASSES)), f'Ön işlemeden sonra eksik sınıf: {sp}'
    print(sp,X[sp].shape, 'kişi:',manifests[sp].signer.nunique())
print('Atlanan örnekler:',len(skipped))

# Aşama 6
from tensorflow.keras import layers, models, callbacks
model=models.Sequential([
    layers.Input((SEQ,225)),
    layers.LSTM(128,return_sequences=True),
    layers.Dropout(.30),
    layers.LSTM(64),
    layers.Dense(64,activation='relu'),
    layers.Dropout(.25),
    layers.Dense(N_CLASSES,activation='softmax')
])
model.compile(optimizer=tf.keras.optimizers.Adam(.001),loss='sparse_categorical_crossentropy',metrics=['accuracy'])
model.summary()
cw=compute_class_weight('balanced',classes=np.arange(N_CLASSES),y=y['train'])
run=ROOT/'results'
run.mkdir(exist_ok=True)
history=model.fit(X['train'],y['train'],validation_data=(X['val'],y['val']),epochs=EPOCHS,batch_size=BATCH,
    class_weight={i:float(v) for i,v in enumerate(cw)},callbacks=[
        callbacks.EarlyStopping(monitor='val_loss',patience=8,restore_best_weights=True),
        callbacks.ReduceLROnPlateau(monitor='val_loss',factor=.5,patience=3,min_lr=1e-5)
    ])
model.save(run/'isaretses_autsl_15.keras')

# Aşama 7
pd.DataFrame(history.history).to_csv(run/'history.csv',index=False)
fig,ax=plt.subplots(1,2,figsize=(12,4))
for i,metric in enumerate(('accuracy','loss')):
    ax[i].plot(history.history[metric],label='train')
    ax[i].plot(history.history['val_'+metric],label='validation')
    ax[i].set_title(metric); ax[i].legend(); ax[i].set_xlabel('Epoch')
fig.tight_layout(); fig.savefig(run/'training.png',dpi=150); plt.show()
vp=model.predict(X['val'],verbose=0)
# Aday eşik: doğrulamada kabul edilen örneklerin doğruluğu >=90% ve kapsama >=50%.
threshold=None
for t in np.arange(.50,1.,.05):
    accepted=vp.max(1)>=t
    if accepted.mean()>=.5 and (vp.argmax(1)[accepted]==y['val'][accepted]).mean()>=.90:
        threshold=float(round(t,2)); break
if threshold is None: print('Doğrulama eşiği hedefi sağlanmadı; canlı belirsizlik kalibrasyonu gerekli.')
tp=model.predict(X['test'],verbose=0); pred=tp.argmax(1)
acc=float(accuracy_score(y['test'],pred))
macro=float(f1_score(y['test'],pred,average='macro',labels=np.arange(N_CLASSES),zero_division=0))
report=classification_report(y['test'],pred,labels=np.arange(N_CLASSES),target_names=class_names,zero_division=0,output_dict=True)
pd.DataFrame(report).T.to_csv(run/'classification_report.csv')
cm=confusion_matrix(y['test'],pred,labels=np.arange(N_CLASSES))
fig,ax=plt.subplots(figsize=(12,10))
sns.heatmap(cm,annot=True,fmt='d',cmap='Blues',xticklabels=class_names,yticklabels=class_names,ax=ax)
ax.set(xlabel='Tahmin',ylabel='Gerçek',title='Kişi bağımsız test'); fig.tight_layout(); fig.savefig(run/'confusion_matrix.png',dpi=150); plt.show()
metrics={'test_accuracy':acc,'test_macro_f1':macro,'test_samples':int(len(pred)),
         'validation_threshold_candidate':threshold,'protocol':protocol,
         'signer_counts':{s:int(manifests[s].signer.nunique()) for s in manifests},
         'sample_counts':{s:int(len(y[s])) for s in y},'skipped':len(skipped),
         'accuracy_target_met':acc>=.85,'macro_f1_target_met':macro>=.80}
if threshold is not None:
    mask=tp.max(1)>=threshold
    metrics['test_coverage']=float(mask.mean())
    metrics['test_accepted_accuracy']=float((pred[mask]==y['test'][mask]).mean()) if mask.any() else None
print(json.dumps(metrics,ensure_ascii=False,indent=2))
(run/'metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf-8')
(run/'labels.json').write_text(json.dumps(class_names,ensure_ascii=False,indent=2),encoding='utf-8')
(run/'model_config.json').write_text(json.dumps({'schema':'openhands-autsl-75-xy-mask-v1','sequence_length':SEQ,
    'feature_size':225,'landmarks_order':['body_33','left_hand_21','right_hand_21'],'class_ids':chosen,
    'threshold_candidate':threshold,'face_included':False,'data_source':'10.5281/zenodo.6674324',
    'usage':'academic_noncommercial'},ensure_ascii=False,indent=2),encoding='utf-8')

# Aşama 8
from pathlib import Path
import shutil
(run/'openhands_features.py').write_text('import numpy as np\n\ndef preprocess_openhands(keypoints,confidences,seq_len=30):\n    p=np.asarray(keypoints,dtype=np.float32)\n    c=np.asarray(confidences,dtype=np.float32)\n    if p.ndim!=3 or p.shape[1]!=75 or p.shape[2] not in (2,3) or c.shape!=p.shape[:2] or len(p)<2:\n        raise ValueError(f\'Beklenmeyen şekil: {p.shape}, {c.shape}\')\n    valid=(c>0.1)&np.isfinite(p[:,:,:2]).all(axis=-1)\n    p=np.nan_to_num(p[:,:,:2],nan=0.,posinf=0.,neginf=0.)\n    both=valid[:,11]&valid[:,12]\n    scale=np.linalg.norm(p[:,11]-p[:,12],axis=-1)\n    good=both&(scale>1e-4)\n    if not good.any() or not valid[:,33:].any():\n        raise ValueError(\'Güvenilir omuz veya el noktası yok\')\n    center=np.median((p[good,11]+p[good,12])/2,axis=0)\n    size=float(np.median(scale[good]))\n    xy=np.clip((p-center)/size,-8,8)\n    xy[~valid]=0\n    out=np.concatenate([xy,valid[:,:,None].astype(np.float32)],axis=-1)\n    idx=np.rint(np.linspace(0,len(out)-1,seq_len)).astype(int)\n    result=out[idx].reshape(seq_len,225).astype(np.float32)\n    if not np.isfinite(result).all(): raise ValueError(\'Sonsuz/NaN özellik\')\n    return result\n\ndef encode_mediapipe_frame(results):\n    """Canlı Holistic sonucu; 75 nokta, 3 koordinat + güven."""\n    ps=[]; cs=[]\n    for name,count,pose in [(\'pose_landmarks\',33,True),(\'left_hand_landmarks\',21,False),(\'right_hand_landmarks\',21,False)]:\n        group=getattr(results,name,None)\n        if group is None:\n            ps.append(np.zeros((count,3),np.float32)); cs.append(np.zeros(count,np.float32))\n        else:\n            if len(group.landmark)!=count: raise ValueError(f\'Yanlış nokta sayısı: {name}\')\n            ps.append(np.asarray([[p.x,p.y,p.z] for p in group.landmark],np.float32))\n            cs.append(np.asarray([p.visibility if pose else 1. for p in group.landmark],np.float32))\n    return np.concatenate(ps),np.concatenate(cs)\n' ,encoding='utf-8')
if (ROOT/'label_sources.json').exists(): shutil.copy2(ROOT/'label_sources.json',run/'label_sources.json')
# Ham koordinatlar veya kişi kimlikleri bu çıktıya eklenmez.
bundle=shutil.make_archive(str(ROOT/'isaretses_model_results'),'zip',run)
print('Sonuç paketi:',bundle)
from google.colab import files
files.download(bundle)

