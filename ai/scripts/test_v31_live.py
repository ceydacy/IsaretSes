"""Synthetic tests; real model and webcam checks remain separate."""
import unittest
from unittest.mock import patch
import numpy as np
from .v31_live import V31Engine, V31_LABELS, read_v31_package
from .live_inference import PackageError
from .web_model_service import ModelService

class Detector:
    score = .8
    def predict_known(self,x):
        if x.shape != (1,100): raise AssertionError("feature shape")
        return np.array([self.score])

class V31Tests(unittest.TestCase):
    def setUp(self):
        self.detector=Detector()
        self.prob=.95
        self.stats={"mean":np.zeros(64),"scale":np.ones(64),"centers":np.zeros((30,64))}
        def output(_):
            p=np.full((1,30),(1-self.prob)/29)
            p[:,29]=self.prob
            return np.zeros((1,64)),p
        self.engine=V31Engine(output,self.stats,self.detector)
        self.p=np.ones((30,75,2),np.float32)*.4
        self.p[:,11,0]=.2
        self.p[:,12,0]=.7
        self.c=np.ones((30,75),np.float32)
    def test_30th_label(self):
        self.engine.warm_up()
        r=self.engine.predict(self.p,self.c)
        self.assertEqual((r.status,r.word),("accepted","Yok"))
    def test_unknown(self):
        self.detector.score=.34
        r=self.engine.predict(self.p,self.c)
        self.assertEqual((r.status,r.reason,r.word),("uncertain","unsupported_sign",None))
    def test_softmax(self):
        self.prob=.89
        r=self.engine.predict(self.p,self.c)
        self.assertEqual((r.status,r.reason,r.word),("uncertain","low_confidence",None))
    def test_tracking(self):
        self.c[:,33:]=0
        self.assertEqual(self.engine.predict(self.p,self.c).reason,"insufficient_tracking")
    def test_status(self):
        s=ModelService("fake",lambda _:self.engine).status()
        self.assertEqual(s["labels"],list(V31_LABELS))
        self.assertEqual(s["classes"],30)
        self.assertTrue(s["experimental"])
    @patch("ai.scripts.v31_live.load_v31_preferred_engine")
    @patch("ai.scripts.v31_live.read_v31_package",return_value="verified")
    def test_explicit_selection(self,read,load):
        load.return_value=self.engine
        self.assertTrue(ModelService("fake",model_variant="v31").status()["ready"])
        read.assert_called_once_with("fake")
    def test_missing_zip(self):
        with self.assertRaises(PackageError):
            read_v31_package("missing_v31.zip")

if __name__=="__main__":
    unittest.main()
