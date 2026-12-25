# İşaretSes – Faz 3 / ikinci model denemesi.
# Aynı Colab çalışma zamanında çalıştırın. Veri seti ve önceki model değişmez.
import json
import shutil
from pathlib import Path
import numpy as np
import pandas as pd
import tensorflow as tf
import matplotlib.pyplot as plt
import seaborn as sns
from tensorflow.keras import layers, callbacks, regularizers
from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix
from sklearn.utils.class_weight import compute_class_weight

def augment_sequences(x, seed=42):
    """Yalnızca eğitim örnekleri için, tüm karelerde aynı küçük geometrik dönüşüm."""
    rng = np.random.default_rng(seed)
    p = np.asarray(x, dtype=np.float32).reshape(-1, 30, 75, 3).copy()
    mask = p[..., 2:3] > .5
    xy = p[..., :2]
    n = len(p)
    # İşaretleri aynalamadan küçük dönüşümler; el/vücut ilişkisi korunur.
    theta = rng.uniform(-.07, .07, n).astype(np.float32)
    cs = np.cos(theta)[:, None, None]
    sn = np.sin(theta)[:, None, None]
    px, py = xy[..., 0].copy(), xy[..., 1].copy()
    xy[..., 0] = cs * px - sn * py
    xy[..., 1] = sn * px + cs * py
    scale = rng.uniform(.94, 1.06, (n, 1, 1, 1)).astype(np.float32)
    shift = rng.normal(0, .025, (n, 1, 1, 2)).astype(np.float32)
    jitter = rng.normal(0, .006, xy.shape).astype(np.float32)
    p[..., :2] = np.where(mask, np.clip(xy * scale + shift + jitter, -8, 8), 0)
    return p.reshape(-1, 30, 225)

class ValidationMacroF1(callbacks.Callback):
    def __init__(self, xv, yv):
        super().__init__()
        self.xv, self.yv = xv, yv
    def on_epoch_end(self, epoch, logs=None):
        pred = self.model.predict(self.xv, batch_size=64, verbose=0).argmax(axis=1)
        score = float(f1_score(self.yv, pred, labels=np.arange(15), average='macro', zero_division=0))
        logs['val_macro_f1'] = score
        print(f' | val_macro_f1: {score:.4f}')

def improve(data, targets, manifests, skipped):
    tf.keras.utils.set_random_seed(42)
    root = Path('/content/isaretses_openhands')
    baseline_dir = root / 'results'
    required = ['isaretses_autsl_15.keras','labels.json','model_config.json',
                'metrics.json','history.csv','openhands_features.py','label_sources.json']
    assert all((baseline_dir / f).is_file() for f in required), 'İlk sonuç paketi eksik; önceki oturumu koruyun.'
    labels = json.loads((baseline_dir/'labels.json').read_text(encoding='utf-8'))
    config = json.loads((baseline_dir/'model_config.json').read_text(encoding='utf-8'))
    assert len(labels) == 15 and config['feature_size'] == 225 and config['sequence_length'] == 30
    for s, count in [('train',1857),('val',296),('test',248)]:
        assert data[s].shape == (count,30,225) and targets[s].shape == (count,), f'{s} veri boyutu farklı'
        assert set(targets[s]) == set(range(15))
        assert np.isfinite(data[s]).all()
    people = {s:set(manifests[s].signer) for s in ('train','val','test')}
    assert all(not people[a]&people[b] for a,b in [('train','val'),('train','test'),('val','test')])

    from datetime import datetime
    run = root / ('results_v2_' + datetime.now().strftime('%Y%m%d_%H%M%S'))
    run.mkdir(parents=True, exist_ok=False)
    base = tf.keras.models.load_model(baseline_dir/'isaretses_autsl_15.keras', compile=False)
    def validation_scores(m):
        p = m.predict(data['val'], batch_size=64, verbose=0).argmax(axis=1)
        return {'accuracy': float(accuracy_score(targets['val'],p)),
                'macro_f1': float(f1_score(targets['val'],p,labels=np.arange(15),average='macro',zero_division=0))}
    baseline_validation = validation_scores(base)
    print('İlk model, doğrulama:', baseline_validation)

    xt = np.concatenate([data['train'], augment_sequences(data['train'])], axis=0)
    yt = np.concatenate([targets['train'], targets['train']], axis=0)
    print('Yalnızca eğitim verisi artırıldı:', xt.shape)

    # Standart Keras katmanları: canlı uygulama için aynı (30,225) giriş ve 15 sınıf.
    inp = layers.Input((30,225), name='landmarks')
    x = layers.Conv1D(96, 3, padding='same', use_bias=False,
                      kernel_regularizer=regularizers.l2(1e-4))(inp)
    x = layers.BatchNormalization()(x)
    x = layers.Activation('relu')(x)
    x = layers.SpatialDropout1D(.20)(x)
    x = layers.Bidirectional(layers.LSTM(64,return_sequences=True,
                            kernel_regularizer=regularizers.l2(1e-4)))(x)
    x = layers.LayerNormalization()(x)
    x = layers.Dropout(.25)(x)
    x = layers.Bidirectional(layers.LSTM(32,return_sequences=True,
                            kernel_regularizer=regularizers.l2(1e-4)))(x)
    x = layers.Concatenate()([layers.GlobalAveragePooling1D()(x),
                              layers.GlobalMaxPooling1D()(x)])
    x = layers.Dense(64,activation='relu',kernel_regularizer=regularizers.l2(1e-4))(x)
    x = layers.Dropout(.35)(x)
    candidate = tf.keras.Model(inp,layers.Dense(15,activation='softmax')(x),name='IsaretSes_v2')
    candidate.compile(optimizer=tf.keras.optimizers.Adam(learning_rate=.001,clipnorm=1.0),
                      loss='sparse_categorical_crossentropy',metrics=['accuracy'])
    candidate.summary()
    cw = compute_class_weight('balanced',classes=np.arange(15),y=yt)
    best = run / 'candidate_best.keras'
    h = candidate.fit(xt,yt,validation_data=(data['val'],targets['val']),
                      epochs=35,batch_size=64,class_weight={i:float(v) for i,v in enumerate(cw)},
                      callbacks=[
                          ValidationMacroF1(data['val'],targets['val']),
                          callbacks.ModelCheckpoint(best,monitor='val_macro_f1',mode='max',save_best_only=True),
                          callbacks.ReduceLROnPlateau(monitor='val_macro_f1',mode='max',factor=.5,patience=3,min_lr=1e-5),
                          callbacks.EarlyStopping(monitor='val_macro_f1',mode='max',patience=8)
                      ],verbose=1)
    pd.DataFrame(h.history).to_csv(run/'candidate_history.csv',index=False)
    candidate = tf.keras.models.load_model(best,compile=False)
    candidate_validation = validation_scores(candidate)
    print('Yeni model, doğrulama:', candidate_validation)
    # TEST skorları model seçimi için kullanılmaz.
    if candidate_validation['macro_f1'] > baseline_validation['macro_f1']:
        selected = candidate
        selected_name = 'v2_conv_bilstm'
        selected_history = pd.DataFrame(h.history)
    else:
        selected = base
        selected_name = 'v1_lstm'
        selected_history = pd.read_csv(baseline_dir/'history.csv')
    print('Doğrulama Macro F1 ile seçilen model:', selected_name)
    selected.save(run/'isaretses_autsl_15.keras')
    selected_history.to_csv(run/'history.csv',index=False)
    best.unlink()

    vp = selected.predict(data['val'],verbose=0,batch_size=64)
    threshold = None
    for t in np.arange(.50,1.,.05):
        accepted = vp.max(axis=1)>=t
        if accepted.mean()>=.5 and (vp.argmax(axis=1)[accepted]==targets['val'][accepted]).mean()>=.90:
            threshold=float(round(t,2))
            break
    # İlk deneyin test sonucu daha önce görüldüğü için bu yeni test sonucu
    # keşifsel/karşılaştırmalı raporlanmalıdır, tamamen yeni bir test değildir.
    tp = selected.predict(data['test'],verbose=0,batch_size=64)
    pred = tp.argmax(axis=1)
    acc = float(accuracy_score(targets['test'],pred))
    macro = float(f1_score(targets['test'],pred,average='macro',labels=np.arange(15),zero_division=0))
    metrics = {
        'selected_model':selected_name,
        'selection_metric':'validation_macro_f1',
        'validation_baseline':baseline_validation,
        'validation_candidate':candidate_validation,
        'test_accuracy':acc,'test_macro_f1':macro,'test_samples':len(pred),
        'validation_threshold_candidate':threshold,
        'protocol':'AUTSL archive signer-independent split',
        'test_interpretation':'exploratory; same test partition previously evaluated by baseline',
        'signer_counts':{s:len(v) for s,v in people.items()},
        'sample_counts':{s:int(len(targets[s])) for s in targets},
        'skipped':len(skipped),'accuracy_target_met':acc>=.85,'macro_f1_target_met':macro>=.80,
        'training_augmentation':'one mild geometric variant per original training sample; val/test unchanged'
    }
    if threshold is not None:
        mask=tp.max(axis=1)>=threshold
        metrics['test_coverage']=float(mask.mean())
        metrics['test_accepted_accuracy']=float((pred[mask]==targets['test'][mask]).mean()) if mask.any() else None
    report=classification_report(targets['test'],pred,labels=np.arange(15),target_names=labels,
                                 zero_division=0,output_dict=True)
    pd.DataFrame(report).T.to_csv(run/'classification_report.csv')
    cm=confusion_matrix(targets['test'],pred,labels=np.arange(15))
    fig,ax=plt.subplots(figsize=(12,10))
    sns.heatmap(cm,annot=True,fmt='d',cmap='Blues',xticklabels=labels,yticklabels=labels,ax=ax)
    ax.set(xlabel='Tahmin',ylabel='Gerçek',title='Kişi bağımsız test | '+selected_name)
    fig.tight_layout(); fig.savefig(run/'confusion_matrix.png',dpi=150); plt.show()
    fig,ax=plt.subplots(1,2,figsize=(12,4))
    for i,key in enumerate(['accuracy','loss']):
        ax[i].plot(selected_history[key],label='train')
        ax[i].plot(selected_history['val_'+key],label='validation')
        ax[i].set_title(key); ax[i].set_xlabel('Epoch'); ax[i].legend()
    fig.tight_layout(); fig.savefig(run/'training.png',dpi=150); plt.show()
    for name in ['labels.json','openhands_features.py','label_sources.json']:
        shutil.copy2(baseline_dir/name,run/name)
    config.update(threshold_candidate=threshold,selected_model=selected_name)
    (run/'model_config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf-8')
    (run/'metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(metrics,ensure_ascii=False,indent=2))
    bundle=shutil.make_archive(str(run)+'_paket','zip',run)
    print('Sonuç paketi:',bundle)
    from google.colab import files
    files.download(bundle)

if not all(k in globals() for k in ('X','y','manifests','skipped')):
    raise RuntimeError('Önceki eğitimin veri dizileri bu oturumda bulunamadı. Colab çalışma zamanını sıfırlamayın.')
improve(X,y,manifests,skipped)
