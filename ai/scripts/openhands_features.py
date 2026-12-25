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
