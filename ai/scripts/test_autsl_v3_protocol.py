"""Synthetic protocol checks; neither real dataset accuracy nor TF model training."""
import unittest
import numpy as np
from ai.scripts.autsl_v3_protocol import (
    VOCAB, CLASS_IDS, LABELS, N_CLASSES, augment_sequences, verify_signer_groups,
    verify_dictionary, gate_statistics, select_validation_gate, probability_parts,
)


def probabilities(indices, peak=.95):
    a=np.full((len(indices),N_CLASSES),(1-peak)/(N_CLASSES-1),np.float64)
    a[np.arange(len(indices)),indices]=peak
    return a


class TestV3Protocol(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(len(VOCAB),30)
        self.assertEqual(len(set(CLASS_IDS)),30)
        self.assertEqual(len(set(LABELS)),30)
        self.assertEqual(CLASS_IDS[:15],(173,93,196,151,65,86,186,211,136,138,30,175,217,94,200))

    def test_bad_dictionary(self):
        with self.assertRaises(ValueError): verify_dictionary({0:"test"})
        with self.assertRaises(ValueError): verify_dictionary({i:str(i) for i in range(226)})

    def test_signer_independence(self):
        groups={"train":set(range(31)),"val":set(range(31,37)),"test":set(range(37,43))}
        verify_signer_groups(groups)
        groups["test"]={0,38,39,40,41,42}
        with self.assertRaises(ValueError): verify_signer_groups(groups)

    def test_augmentation_deterministic_and_mask_safe(self):
        p=np.zeros((2,30,75,3),np.float32); p[:,:,1:,:2]=.4; p[:,:,1:,2]=1
        x=p.reshape(2,30,225)
        y=augment_sequences(x)
        self.assertEqual(y.shape,x.shape)
        self.assertTrue(np.array_equal(y,augment_sequences(x)))
        self.assertTrue(np.array_equal(y.reshape(p.shape)[...,2],p[...,2]))
        self.assertTrue(np.all(y.reshape(p.shape)[:,:,0,:]==0))
        self.assertTrue(np.all(p[:,:,1:,:2]==.4))
        self.assertFalse(np.array_equal(x,y))

    def test_invalid_probabilities(self):
        with self.assertRaises(ValueError): probability_parts(np.ones((1,30)))
        with self.assertRaises(ValueError): probability_parts(np.ones((1,15)))

    def test_gate_success(self):
        known=probabilities([0,1,2,3])
        unknown=probabilities([0,1],peak=.4)
        best, rows=select_validation_gate(known,[0,1,2,3],unknown)
        self.assertIsNotNone(best)
        self.assertEqual(best["known_coverage"],1)
        self.assertEqual(best["unknown_false_accept_rate"],0)
        self.assertEqual(len(rows),70)

    def test_gate_failure(self):
        known=probabilities([0,1,2,3])
        unknown=probabilities([0,1],peak=.95)
        best,_=select_validation_gate(known,[0,1,2,3],unknown)
        self.assertIsNone(best)

    def test_zero_accepted(self):
        a=probabilities([1,2],peak=.3)
        result=gate_statistics(a,[1,2],a,.9,.1)
        self.assertIsNone(result["known_accepted_accuracy"])
        self.assertEqual(result["known_correct_rate"],0)

    def test_top_two_margin(self):
        p=np.zeros((1,30)); p[0,:2]=[.51,.49]
        r=gate_statistics(p,[0],p,.50,.05)
        self.assertEqual(r["known_accepted"],0)

if __name__ == "__main__": unittest.main()
