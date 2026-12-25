"""Gercek kisi, kamera veya veri seti gerektirmeyen kurgusal birim testleri."""
import unittest
from types import SimpleNamespace

import numpy as np

from ai.scripts.holistic_features import (
    FEATURE_SIZE, LAYOUT, LandmarkFrame, SequenceBuffer, encode_landmarks,
)


def fake_result(missing=()):
    groups = {}
    for index, (name, count, _) in enumerate(LAYOUT, start=1):
        if name in missing:
            groups[name] = None
        else:
            groups[name] = SimpleNamespace(landmark=[
                SimpleNamespace(x=float(index), y=float(i), z=-0.25, visibility=0.9)
                for i in range(count)
            ])
    return SimpleNamespace(**groups)


def fake_frame(value=1):
    return LandmarkFrame(np.full(FEATURE_SIZE, value, dtype=np.float32), True, True, True, False)


class FeatureTests(unittest.TestCase):
    def test_full_layout(self):
        frame = encode_landmarks(fake_result())
        self.assertEqual(frame.vector.shape, (1662,))
        self.assertEqual(frame.vector.dtype, np.float32)
        np.testing.assert_allclose(frame.vector[:4], [1, 0, -0.25, 0.9])
        np.testing.assert_allclose(frame.vector[132:135], [2, 0, -0.25])
        np.testing.assert_allclose(frame.vector[1536:1539], [3, 0, -0.25])
        np.testing.assert_allclose(frame.vector[1599:1602], [4, 0, -0.25])
        self.assertTrue(frame.trackable)

    def test_missing_left_hand(self):
        frame = encode_landmarks(fake_result(("left_hand_landmarks",)))
        self.assertFalse(frame.left_hand_present)
        self.assertTrue(frame.right_hand_present)
        self.assertTrue(frame.trackable)
        np.testing.assert_array_equal(frame.vector[1536:1599], np.zeros(63))
        self.assertEqual(frame.vector[1599], 4)

    def test_all_missing(self):
        frame = encode_landmarks(SimpleNamespace())
        np.testing.assert_array_equal(frame.vector, np.zeros(1662))
        self.assertFalse(frame.trackable)

    def test_invalid_count(self):
        result = fake_result()
        result.face_landmarks.landmark.append(result.face_landmarks.landmark[0])
        with self.assertRaisesRegex(ValueError, "468"):
            encode_landmarks(result)

    def test_nonfinite_rejected(self):
        result = fake_result()
        result.pose_landmarks.landmark[0].x = float("nan")
        with self.assertRaisesRegex(ValueError, "sonlu olmayan"):
            encode_landmarks(result)

    def test_pose_and_hand_required(self):
        self.assertFalse(encode_landmarks(fake_result(("pose_landmarks",))).trackable)
        self.assertFalse(encode_landmarks(fake_result(
            ("left_hand_landmarks", "right_hand_landmarks")
        )).trackable)


class BufferTests(unittest.TestCase):
    def test_rolling_window(self):
        buf = SequenceBuffer(30)
        for i in range(29):
            buf.append(fake_frame(i))
        self.assertIsNone(buf.window())
        buf.append(fake_frame(29))
        self.assertEqual(buf.window().shape, (30, 1662))
        buf.append(fake_frame(30))
        self.assertEqual(buf.window()[0, 0], 1)
        self.assertEqual(buf.window()[-1, 0], 30)

    def test_tracking_lost_clears(self):
        buf = SequenceBuffer(2)
        buf.append(fake_frame())
        buf.append(encode_landmarks(SimpleNamespace()))
        self.assertEqual(len(buf), 0)
        self.assertIsNone(buf.window())

    def test_invalid_vector_clears(self):
        buf = SequenceBuffer(2)
        buf.append(fake_frame())
        with self.assertRaises(ValueError):
            buf.append(LandmarkFrame(np.zeros(3), True, True, True, True))
        self.assertEqual(len(buf), 0)

    def test_buffer_copies(self):
        buf = SequenceBuffer(1)
        frame = fake_frame(5)
        buf.append(frame)
        frame.vector[:] = 0
        self.assertEqual(buf.window()[0, 0], 5)
        out = buf.window()
        out[:] = 0
        self.assertEqual(buf.window()[0, 0], 5)

    def test_invalid_window_length(self):
        for length in (0, -1, 2.5):
            with self.assertRaises(ValueError):
                SequenceBuffer(length)


if __name__ == "__main__":
    unittest.main()
