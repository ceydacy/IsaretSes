import numpy as np
from ai.scripts.holistic_features import LandmarkFrame
from ai.scripts.build_dataset import build_from_records

def test_build_from_records_shapes_and_no_nan():
    frames = [LandmarkFrame(pose=np.zeros((33, 4)), left_hand=np.ones((21, 3)), right_hand=np.zeros((21, 3))) for _ in range(10)]
    X, y = build_from_records([(2, frames), (5, frames)], seq_len=30)
    assert X.shape == (2, 30, 1662)
    assert y.tolist() == [2, 5]
    assert not np.isnan(X).any()
