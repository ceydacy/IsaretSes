"""Numerical HistGradientBoosting inference without sklearn/joblib at runtime."""
import math
import numpy as np

class PortableRejector:
    def __init__(self, data):
        if data.get("format")!="isaretses-hist-gradient-numeric-v1" or data.get("n_features")!=100:
            raise ValueError("Reddetme modelinin biçimi yanlış.")
        base=data.get("baseline")
        if type(base) not in (int,float) or not math.isfinite(base):
            raise ValueError("Geçersiz başlangıç değeri.")
        self.base=float(base)
        self.trees=[]
        trees=data.get("trees")
        if not isinstance(trees,list) or len(trees)!=150:
            raise ValueError("Beklenmeyen ağaç sayısı.")
        for tree in trees:
            if not isinstance(tree,list) or not 1<=len(tree)<=31:
                raise ValueError("Geçersiz ağaç.")
            validated=[]
            for i,node in enumerate(tree):
                if not isinstance(node,list) or len(node)!=6:
                    raise ValueError("Geçersiz düğüm.")
                feature,cut,left,right,value,leaf=node
                if (type(leaf) is not bool or type(feature) is not int or type(left) is not int or type(right) is not int
                        or type(cut) not in (int,float) or not math.isfinite(cut)
                        or type(value) not in (int,float) or not math.isfinite(value)):
                    raise ValueError("Geçersiz düğüm alanı.")
                if not leaf and not (0<=feature<100 and i<left<len(tree) and i<right<len(tree) and left!=right):
                    raise ValueError("Geçersiz düğüm bağlantısı.")
                validated.append((feature,float(cut),left,right,float(value),leaf))
            self.trees.append(tuple(validated))

    def predict_known(self, features):
        x=np.asarray(features,dtype=np.float64)
        if x.ndim!=2 or x.shape[1]!=100 or not len(x) or not np.isfinite(x).all():
            raise ValueError("100 sonlu özellik gerekli.")
        result=np.empty(len(x),dtype=np.float64)
        for i,row in enumerate(x):
            val=self.base
            for tree in self.trees:
                idx=0
                while True:
                    feature,cut,left,right,value,leaf=tree[idx]
                    if leaf:
                        val+=value
                        break
                    idx=left if row[feature]<=cut else right
            result[i]=1/(1+math.exp(-val)) if val>=0 else math.exp(val)/(1+math.exp(val))
        return result
