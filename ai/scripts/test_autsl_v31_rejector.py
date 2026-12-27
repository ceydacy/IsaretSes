import unittest
import numpy as np
from autsl_v31_rejector import *
class TestRejector(unittest.TestCase):
    def setUp(self):
        self.rng=np.random.default_rng(7)
        self.e=self.rng.normal(size=(90,64))
        self.y=np.repeat(np.arange(30),3)
        self.p=np.eye(30)[self.y]*.99+.01/30
    def test_partition(self):
        a=unknown_class_partition(range(30))
        self.assertEqual(a,unknown_class_partition(range(30)))
        self.assertEqual([len(a[k]) for k in ("train","val","test")],[98,49,49])
        self.assertEqual(set().union(*map(set,a.values())),set(range(30,226)))
        self.assertFalse(set(a["train"])&set(a["val"]))
        self.assertFalse(set(a["train"])&set(a["test"]))
        self.assertFalse(set(a["val"])&set(a["test"]))
    def test_reject_bad_partition(self):
        with self.assertRaises(ValueError):unknown_class_partition(range(29))
    def test_features(self):
        s=fit_aggregate_stats(self.e,self.y)
        f=rejection_features(self.e,self.p,s)
        self.assertEqual(f.shape,(90,100))
        self.assertTrue(np.isfinite(f).all())
        np.testing.assert_allclose(f[0],rejection_features(self.e[:1],self.p[:1],s)[0])
    def test_invalid_probabilities(self):
        with self.assertRaises(ValueError):
            rejection_features(self.e,self.p*2,fit_aggregate_stats(self.e,self.y))
    def test_missing_class(self):
        with self.assertRaises(ValueError):fit_aggregate_stats(self.e[:80],self.y[:80])
    def test_gate_counts(self):
        r=score_gate(self.p,self.y,self.p,np.ones(90),np.zeros(90),.5,.5)
        self.assertTrue(meets_gate(r));self.assertEqual(r["known_correct_accepted"],90)
        self.assertEqual(r["unknown_false_accepted"],0)
    def test_select_validation_only(self):
        best,rows=select_gate(self.p,self.y,self.p,{"bad":(np.ones(90),np.ones(90)),"good":(np.ones(90),np.zeros(90))})
        self.assertEqual(best["candidate"],"good")
        self.assertTrue(meets_gate(best))
        self.assertTrue(rows)
    def test_no_feasible(self):
        best,_=select_gate(self.p,self.y,self.p,{"bad":(np.ones(90),np.ones(90))})
        self.assertIsNone(best)
    def test_invalid_gate_labels(self):
        with self.assertRaises(ValueError):
            score_gate(self.p,self.y+30,self.p,np.ones(90),np.zeros(90),.5,.5)
if __name__=="__main__":unittest.main()
