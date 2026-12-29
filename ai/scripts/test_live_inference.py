"""Faz 4 otomatik testleri — sahte model yalnız testlerde, gerçek başarı ölçülmez."""
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
import sys
from contextlib import redirect_stdout
import unittest
import zipfile

import numpy as np

from ai.scripts.live_inference import (
    CaptureBuffer, CLASS_IDS, LABELS, LANDMARK_ORDER, MAX_FRAMES, MODEL_NAME,
    PackageError, RecognitionEngine, SCHEMA, read_package, load_preferred_engine,
)
from ai.scripts.live_recognition import PerformanceReport, run_camera


def coordinates(n=22):
    rng = np.random.default_rng(32)
    p = rng.uniform(.1, .9, (n, 75, 3)).astype(np.float32)
    c = np.ones((n, 75), dtype=np.float32)
    return p, c


def scores(index=0, peak=.9):
    a = np.full((1, len(LABELS)), (1-peak)/(len(LABELS)-1), np.float32)
    a[0, index] = peak
    return a


class MockModel:
    def __init__(self, p=None):
        self.output = scores() if p is None else p
        self.calls = 0
        self.last = None

    def __call__(self, x):
        self.calls += 1
        self.last = x.copy()
        return self.output


class TestPreferredEngine(unittest.TestCase):
    @patch("ai.scripts.live_inference.load_engine")
    def test_graph_preferred(self, load):
        load.return_value = SimpleNamespace(execution_mode="graph", fallback_from=None)
        self.assertEqual(load_preferred_engine("package").execution_mode, "graph")
        load.assert_called_once_with("package", execution_mode="graph")

    @patch("ai.scripts.live_inference.load_engine")
    def test_graph_startup_fallback(self, load):
        load.side_effect = [RuntimeError("failed"), SimpleNamespace(execution_mode="eager")]
        with self.assertLogs("ai.scripts.live_inference", "WARNING"):
            engine = load_preferred_engine("package")
        self.assertEqual(engine.execution_mode, "eager")
        self.assertEqual(engine.fallback_from, "graph")
        self.assertEqual([c.kwargs["execution_mode"] for c in load.call_args_list], ["graph", "eager"])

    @patch("ai.scripts.live_inference.load_engine")
    def test_eager_override(self, load):
        load.return_value = SimpleNamespace(execution_mode="eager")
        self.assertEqual(load_preferred_engine("package", preferred="eager").execution_mode, "eager")
        load.assert_called_once_with("package", execution_mode="eager")

    @patch("ai.scripts.live_inference.load_engine")
    def test_invalid_mode_rejected(self, load):
        with self.assertRaises(ValueError):
            load_preferred_engine("package", preferred="unknown")
        load.assert_not_called()

    @patch("ai.scripts.live_inference.load_engine")
    def test_both_modes_fail(self, load):
        load.side_effect = [RuntimeError("graph"), RuntimeError("eager")]
        with self.assertLogs("ai.scripts.live_inference", "WARNING"):
            with self.assertRaisesRegex(RuntimeError, "eager"):
                load_preferred_engine("package")


class TestEngine(unittest.TestCase):
    def test_accepted_output_shape_and_label_order(self):
        p,c = coordinates()
        mock = MockModel(scores(7))
        out = RecognitionEngine(mock).predict(p,c)
        self.assertEqual(out.status, "accepted")
        self.assertEqual(out.word, "Yardım")
        self.assertEqual(mock.last.shape, (1,30,225))
        self.assertTrue(np.isfinite(mock.last).all())
        self.assertEqual(mock.calls, 1)

    def test_low_confidence_no_word(self):
        p,c = coordinates()
        out = RecognitionEngine(MockModel(scores(0, .4))).predict(p,c)
        self.assertEqual(out.reason, "low_confidence")
        self.assertIsNone(out.word)

    def test_empty_capture_never_predicts(self):
        p,c = coordinates(0)
        mock = MockModel()
        out = RecognitionEngine(mock).predict(p,c)
        self.assertEqual(out.reason, "insufficient_frames")
        self.assertEqual(mock.calls, 0)

    def test_short_capture_no_prediction(self):
        p,c = coordinates(5)
        mock = MockModel()
        self.assertEqual(RecognitionEngine(mock).predict(p,c).reason, "insufficient_frames")
        self.assertEqual(mock.calls, 0)

    def test_no_hand_rejection(self):
        p,c = coordinates()
        c[:,33:] = 0
        mock = MockModel()
        self.assertEqual(RecognitionEngine(mock).predict(p,c).reason, "insufficient_tracking")
        self.assertEqual(mock.calls, 0)

    def test_missing_shoulders_rejection(self):
        p,c = coordinates()
        c[:,11:13] = 0
        mock = MockModel()
        self.assertEqual(RecognitionEngine(mock).predict(p,c).reason, "insufficient_tracking")
        self.assertEqual(mock.calls, 0)

    def test_partial_tracking_rejection(self):
        p,c = coordinates(20)
        c[:10,33:] = 0
        self.assertEqual(RecognitionEngine(MockModel()).predict(p,c).reason, "insufficient_tracking")

    def test_2d_and_3d_same_features(self):
        p,c = coordinates()
        m = MockModel()
        e = RecognitionEngine(m)
        e.predict(p,c)
        ref = m.last.copy()
        e.predict(p[:,:,:2],c)
        np.testing.assert_array_equal(m.last,ref)

    def test_invalid_shape_or_confidence(self):
        p,c = coordinates()
        e = RecognitionEngine(MockModel())
        with self.assertRaises(ValueError):
            e.predict(p[:,:74],c)
        c[0,0] = np.nan
        with self.assertRaises(ValueError):
            e.predict(p,c)

    def test_wrong_model_output_rejected(self):
        p,c = coordinates()
        with self.assertRaises(RuntimeError):
            RecognitionEngine(MockModel(np.ones((1,14)))).predict(p,c)

    def test_api_only_landmarks(self):
        p,c = coordinates()
        engine = RecognitionEngine(MockModel())
        out = engine.predict_payload({"keypoints":p.tolist(),"confidences":c.tolist()})
        self.assertEqual(out["word"],"Selam")
        with self.assertRaises(ValueError):
            engine.predict_payload({"image":"raw pixels"})
        p[0,0,0] = np.inf
        with self.assertRaises(ValueError):
            engine.predict_payload({"keypoints":p.tolist(),"confidences":c.tolist()})

    def test_warm_up_is_shape_only(self):
        m = MockModel()
        RecognitionEngine(m).warm_up()
        self.assertEqual(m.last.shape,(1,30,225))
        self.assertTrue(np.all(m.last == 0))


class TestCapture(unittest.TestCase):
    def test_capture_reset_and_data_copy(self):
        b = CaptureBuffer()
        p,c=coordinates(1)
        b.start()
        b.append(p[0],c[0])
        p[:] = 0
        seq,conf=b.finish()
        self.assertEqual(seq.shape,(1,75,3))
        self.assertTrue(np.any(seq))
        self.assertFalse(b.active)
        self.assertEqual(len(b),0)
        self.assertEqual(conf.shape,(1,75))

    def test_empty_finish(self):
        b=CaptureBuffer()
        b.start()
        p,c=b.finish()
        self.assertEqual(p.shape,(0,75,3))
        self.assertEqual(c.shape,(0,75))

    def test_limit(self):
        b=CaptureBuffer()
        p,c=coordinates(1)
        b.start()
        for i in range(MAX_FRAMES):
            more=b.append(p[0],c[0])
        self.assertFalse(more)
        self.assertFalse(b.append(p[0],c[0]))
        self.assertEqual(len(b), MAX_FRAMES)


class TestReport(unittest.TestCase):
    def test_aggregate_report_no_words_or_landmarks(self):
        p,c=coordinates()
        out=RecognitionEngine(MockModel(scores(0))).predict(p,c)
        r=PerformanceReport()
        r.add(out, 100)
        d=r.as_dict()
        self.assertEqual(d["accepted_count"],1)
        self.assertEqual(d["finish_key_to_display_submit"]["p95_ms"],100)
        self.assertNotIn("Selam",json.dumps(d))
        self.assertFalse(d["live_accuracy_measured"])
        with tempfile.TemporaryDirectory() as tmp:
            report=Path(tmp)/"report.json"
            r.write(report)
            with self.assertRaises(FileExistsError):
                r.write(report)



class TestCameraLoop(unittest.TestCase):
    def test_manual_capture_result_and_release(self):
        # Fake kamera ve model: gerçek kamera veya model doğruluğu testi değildir.
        class Camera:
            released=False
            def isOpened(self): return True
            def set(self,*args): return True
            def read(self):
                frame=np.zeros((480,640,3),np.uint8)
                frame[0,0,0]=123  # asymmetric marker: preview must not flip
                return True,frame
            def release(self): self.released=True
        cam=Camera()
        keys=iter([32]+[0]*10+[32,0,ord("q")])
        calls={"destroy":False,"display":0}
        def show(_window,frame):
            self.assertEqual(frame[0,0,0],123)
            self.assertEqual(frame[0,-1,0],0)
            calls["display"]+=1
        def destroy(): calls["destroy"]=True
        cv=SimpleNamespace(
            VideoCapture=lambda _index:cam, CAP_PROP_FRAME_WIDTH=1,CAP_PROP_FRAME_HEIGHT=2,
            WINDOW_NORMAL=0,COLOR_BGR2RGB=0,WND_PROP_VISIBLE=0,error=Exception,
            namedWindow=lambda *args:None,resizeWindow=lambda *args:None,
            imshow=show,waitKey=lambda _ms:next(keys),getWindowProperty=lambda *args:1,
            cvtColor=lambda frame,*args:frame.copy(),
            destroyAllWindows=destroy,
        )
        class Holistic:
            def __init__(self,**kwargs): pass
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def process(self,frame): return object()
        mp=SimpleNamespace(solutions=SimpleNamespace(holistic=SimpleNamespace(Holistic=Holistic)))
        p,c=coordinates(1)
        mock=MockModel(scores(0))
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules,{"cv2":cv,"mediapipe":mp}), \
             patch("ai.scripts.live_recognition.encode_mediapipe_frame",return_value=(p[0],c[0])), \
             patch("ai.scripts.live_recognition._draw_landmarks"), \
             patch("ai.scripts.live_recognition._draw_text",side_effect=lambda im,*_:im), \
             redirect_stdout(io.StringIO()):
            file=Path(tmp)/"report.json"
            run_camera(RecognitionEngine(mock),report_path=file)
            result=json.loads(file.read_text(encoding="utf-8"))
        self.assertTrue(cam.released)
        self.assertTrue(calls["destroy"])
        self.assertGreater(calls["display"],0)
        self.assertEqual(mock.calls,1)
        self.assertEqual(result["accepted_count"],1)
        self.assertFalse(result["live_accuracy_measured"])

class TestPackage(unittest.TestCase):
    def create_bundle(self, path, labels=LABELS, model_selected="v2_conv_bilstm"):
        # Yapay arşiv metadata denetimini test eder; sahte ağırlık Keras ile yüklenmez.
        fake=io.BytesIO()
        with zipfile.ZipFile(fake,"w") as k:
            k.writestr("metadata.json",json.dumps({"keras_version":"test"}))
            k.writestr("config.json",json.dumps({"class_name":"Functional","config":{
                "name":"IsaretSes_v2","layers":[
                    {"config":{"batch_shape":[None,30,225]}},{"config":{"units":15}}]}}))
            k.writestr("model.weights.h5",b"not a real trained model")
        config={"schema":SCHEMA,"sequence_length":30,"feature_size":225,
                "landmarks_order":list(LANDMARK_ORDER),"class_ids":list(CLASS_IDS),
                "face_included":False,"selected_model":model_selected,"threshold_candidate":.65}
        with zipfile.ZipFile(path,"w") as z:
            z.writestr("labels.json",json.dumps(list(labels)))
            z.writestr("model_config.json",json.dumps(config))
            z.writestr(MODEL_NAME,fake.getvalue())

    def test_bundle_metadata_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"package.zip"
            self.create_bundle(p)
            bundle=read_package(p)
            self.assertEqual(bundle.labels,LABELS)
            self.assertEqual(bundle.threshold,.65)

    def test_swapped_labels_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"package.zip"
            self.create_bundle(p,tuple(reversed(LABELS)))
            with self.assertRaises(PackageError):
                read_package(p)

    def test_old_model_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"package.zip"
            self.create_bundle(p,model_selected="v1_lstm")
            with self.assertRaises(PackageError):
                read_package(p)


if __name__=="__main__":
    unittest.main()
