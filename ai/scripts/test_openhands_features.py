"""Sentetik ön işleme kontrolleri — gerçek veri başarısını ölçmez."""
import unittest
import numpy as np
from openhands_features import preprocess_openhands

class TestOpenHandsFeatures(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(42)
        self.xy=rng.random((55,75,2),dtype=np.float32)
        self.conf=np.ones((55,75),dtype=np.float32)
    def test_shapes_and_equivalence(self):
        z=np.zeros((55,75,1),dtype=np.float32)
        a=preprocess_openhands(self.xy,self.conf)
        b=preprocess_openhands(np.concatenate([self.xy,z],axis=-1),self.conf)
        self.assertEqual(a.shape,(30,225))
        self.assertTrue(np.isfinite(a).all())
        np.testing.assert_array_equal(a,b)
    def test_missing_points_zero(self):
        self.conf[:,50]=0
        a=preprocess_openhands(self.xy,self.conf).reshape(30,75,3)
        self.assertTrue((a[:,50]==0).all())
    def test_no_hands_rejected(self):
        self.conf[:,33:]=0
        with self.assertRaises(ValueError):
            preprocess_openhands(self.xy,self.conf)
    def test_wrong_shape_rejected(self):
        with self.assertRaises(ValueError):
            preprocess_openhands(self.xy[:,:74],self.conf[:,:74])

if __name__=='__main__':
    unittest.main()
