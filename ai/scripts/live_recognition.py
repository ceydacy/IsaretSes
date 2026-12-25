"""İşaretSes Faz 4 — yerel kamera ve izole işaret tanıma prototipi.

Kullanım: python -m ai.scripts.live_recognition --bundle <v2 ZIP>
SPACE = yakalamayı başlat/bitir; C = temizle/iptal; Q veya ESC = çık.
"""
from __future__ import annotations

import argparse
from collections import deque
import json
from pathlib import Path
from time import perf_counter
import unicodedata

import numpy as np

from ai.scripts.live_inference import (
    CaptureBuffer, MAX_FRAMES, MIN_FRAMES, PackageError, RecognitionEngine,
    load_preferred_engine, read_package, trackable_frames,
)
from ai.scripts.openhands_features import encode_mediapipe_frame

WINDOW = "IsaretSes | Faz 4"
MAX_CAPTURE_SECONDS = 8.0
MESSAGES = {
    "insufficient_frames": "İşaret çok kısa; tekrar deneyin.",
    "insufficient_tracking": "Eller ve omuzlar yeterince izlenemedi.",
    "invalid_landmarks": "Güvenilir hareket noktaları bulunamadı.",
    "low_confidence": "İşaret belirsiz; tekrar deneyin.",
}


def _summary(values):
    if not values:
        return {"count": 0, "median_ms": None, "p95_ms": None, "max_ms": None}
    a = np.asarray(values, np.float64)
    return {"count": len(a), "median_ms": float(np.median(a)),
            "p95_ms": float(np.percentile(a, 95)), "max_ms": float(np.max(a))}


class PerformanceReport:
    """Sadece sayım ve süre istatistikleri. Kelime, görüntü veya landmark kaydetmez."""

    def __init__(self):
        self.accepted = 0
        self.uncertain = 0
        self.cancelled = 0
        self.inference_ms = []
        self.processing_ms = []
        self.display_submit_ms = []
        self.accepted_display_submit_ms = []

    def add(self, prediction, display_submit_ms):
        if prediction.status == "accepted":
            self.accepted += 1
            self.accepted_display_submit_ms.append(display_submit_ms)
        else:
            self.uncertain += 1
        if prediction.inference_ms is not None:
            self.inference_ms.append(prediction.inference_ms)
        self.processing_ms.append(prediction.processing_ms)
        self.display_submit_ms.append(display_submit_ms)

    def as_dict(self):
        return {
            "accepted_count": self.accepted, "uncertain_count": self.uncertain,
            "cancelled_count": self.cancelled,
            "inference": _summary(self.inference_ms),
            "processing_after_finish": _summary(self.processing_ms),
            "finish_key_to_display_submit": _summary(self.display_submit_ms),
            "accepted_finish_key_to_display_submit": _summary(self.accepted_display_submit_ms),
            "measurement_scope": (
                "Kullanıcının bitir tuşu algılandığı an ile OpenCV ekrana sunma çağrısı "
                "arasındaki yazılım gecikmesi; fiziksel hareket bitişi, ekran donanımı, "
                "ses ve web ağı dahil değildir."
            ),
            "live_accuracy_measured": False,
        }

    def write(self, path: str | Path):
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("x", encoding="utf-8") as f:
            json.dump(self.as_dict(), f, ensure_ascii=False, indent=2)


def _ascii(text):
    text = text.replace("ı", "i").replace("İ", "I").replace("—", "-")
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


def _draw_text(image, lines, cv2):
    # OpenCV'nin kendi yazı fontları Türkçe karakterleri desteklemeyebilir.
    # Pillow + sistem fontu varsa Türkçeyi doğru çiz; aksi halde konsolda
    # orijinal Türkçe yazılı çıktı yine sunulur.
    try:
        from PIL import Image, ImageDraw, ImageFont
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        canvas = Image.fromarray(rgb)
        draw = ImageDraw.Draw(canvas)
        for font_name in ("arial.ttf", "DejaVuSans.ttf"):
            try:
                large = ImageFont.truetype(font_name, 27)
                small = ImageFont.truetype(font_name, 17)
                break
            except OSError:
                continue
        else:
            raise OSError("Türkçe font bulunamadı")
        width, height = canvas.size
        draw.rectangle((0, 0, width, 105), fill=(15, 26, 43))
        draw.rectangle((0, height-63, width, height), fill=(15, 26, 43))
        draw.text((14, 10), lines[0], font=large, fill=(114, 231, 197))
        draw.text((14, 49), lines[1], font=small, fill=(255, 255, 255))
        draw.text((14, 75), lines[2], font=small, fill=(232, 237, 246))
        draw.text((14, height-55), lines[3], font=small, fill=(255, 255, 255))
        draw.text((14, height-29), lines[4], font=small, fill=(192, 211, 226))
        return cv2.cvtColor(np.array(canvas), cv2.COLOR_RGB2BGR)
    except (ImportError, OSError, UnicodeError):
        cv2.rectangle(image, (0, 0), (image.shape[1], 111), (27, 26, 15), -1)
        cv2.rectangle(image, (0, image.shape[0]-65), (image.shape[1], image.shape[0]), (27, 26, 15), -1)
        yy = [31, 60, 85, image.shape[0]-40, image.shape[0]-15]
        for i, (line, y) in enumerate(zip(lines, yy)):
            cv2.putText(image, _ascii(line), (12, y), cv2.FONT_HERSHEY_SIMPLEX,
                        .75 if i == 0 else .49, (220, 255, 240), 1, cv2.LINE_AA)
        return image


def _draw_landmarks(image, results, mp):
    # Yüz noktaları eğitimde yok; canlı görselleştirme de yüzü çizmez.
    h = mp.solutions.holistic
    d = mp.solutions.drawing_utils
    s = mp.solutions.drawing_styles
    d.draw_landmarks(image, results.pose_landmarks, h.POSE_CONNECTIONS,
                     landmark_drawing_spec=s.get_default_pose_landmarks_style())
    for hand in (results.left_hand_landmarks, results.right_hand_landmarks):
        d.draw_landmarks(image, hand, h.HAND_CONNECTIONS,
                         landmark_drawing_spec=s.get_default_hand_landmarks_style(),
                         connection_drawing_spec=s.get_default_hand_connections_style())


def run_camera(engine: RecognitionEngine, camera=0, complexity=1, report_path=None):
    import cv2
    import mediapipe as mp

    if not hasattr(mp, "solutions"):
        raise RuntimeError("MediaPipe legacy Solutions API gerekli; Faz 0 sürümü (0.10.21) kullanılmalıdır.")
    if report_path is not None and Path(report_path).exists():
        raise FileExistsError("Rapor dosyası zaten mevcut. Başka bir dosya adı seçin.")
    cap = cv2.VideoCapture(camera)
    buf = CaptureBuffer()
    report = PerformanceReport()
    frame_times = deque(maxlen=20)
    window_created = False
    last = None
    last_submit = None
    status = "Hazır — tek işaret yakalamaya başlayın."
    capture_started = None

    def render(frame, tracked):
        if buf.active:
            heading = "İşaret yakalanıyor"
            detail = f"Toplanan kare: {len(buf)} / {MAX_FRAMES} | Bitirmek için SPACE"
        elif last and last.status == "accepted":
            heading = last.word
            detail = f"Model skoru: %{last.confidence*100:.1f} | Aday eşik: %{last.threshold*100:.0f}"
        elif last:
            heading = "Belirsiz"
            detail = MESSAGES.get(last.reason, "Hareketi tekrar deneyin.")
        else:
            heading = "İşaretSes"
            detail = status
        tracking = "El + omuz izlendi" if tracked else "Ellerinizi ve omuzlarınızı kadraja alın"
        fps = len(frame_times) / sum(frame_times) if frame_times and sum(frame_times) > 0 else 0.0
        footer = f"Kamera işleme: {fps:.1f} FPS | Ham görüntü kaydı yok"
        if last is not None and not buf.active and last_submit is not None:
            footer = f"Bitir tuşu → sonuç: {last_submit:.0f} ms (yazılım)"
        return _draw_text(frame, [
            heading, detail, tracking,
            "SPACE: Başlat / Bitir    C: Temizle    Q / ESC: Çık",
            footer,
        ], cv2)

    try:
        if not cap.isOpened():
            raise RuntimeError("Kamera açılamadı. İzinleri veya --camera 1 seçeneğini kontrol edin.")
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        # Yalnız kamera önizlemesi çevrilir. Eğitime uygun noktalar orijinal RGB kareden alınır.
        with mp.solutions.holistic.Holistic(
            static_image_mode=False, model_complexity=complexity,
            smooth_landmarks=True, refine_face_landmarks=False, enable_segmentation=False,
            min_detection_confidence=0.5, min_tracking_confidence=0.5,
        ) as holistic:
            cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
            window_created = True
            cv2.resizeWindow(WINDOW, 800, 600)
            print("Kamera açık. SPACE ile başlatın, tek işareti yapın, tekrar SPACE ile bitirin.")
            print("C: temizle/iptal | Q veya ESC: çık | Ham görüntü ve landmark kaydı yapılmaz.")
            while True:
                t0 = perf_counter()
                ok, raw = cap.read()
                if not ok or raw is None:
                    raise RuntimeError("Kamera karesi alınamadı.")
                rgb = cv2.cvtColor(raw, cv2.COLOR_BGR2RGB)
                rgb.flags.writeable = False
                results = holistic.process(rgb)
                points, confidence = encode_mediapipe_frame(results)
                tracked = bool(trackable_frames(points[None, ...], confidence[None, ...])[0])
                if buf.active:
                    more = buf.append(points, confidence)
                    if not more or perf_counter()-capture_started >= MAX_CAPTURE_SECONDS:
                        # Süresi dolan/eksik işareti otomatik tanınmış sayma.
                        buf.reset()
                        report.cancelled += 1
                        last = None
                        status = "Süre doldu; kısa bir işaretle tekrar başlayın."
                        print(status)
                _draw_landmarks(raw, results, mp)
                mirrored = cv2.flip(raw, 1)
                cv2.imshow(WINDOW, render(mirrored.copy(), tracked))
                key = cv2.waitKey(1) & 0xFF
                frame_times.append(perf_counter()-t0)
                if key in (ord("q"), ord("Q"), 27):
                    break
                try:
                    if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                        break
                except cv2.error:
                    break
                if key in (ord("c"), ord("C")):
                    if buf.active:
                        report.cancelled += 1
                    buf.reset()
                    last = None
                    last_submit = None
                    status = "Temizlendi — SPACE ile başlayın."
                    continue
                if key != 32:
                    continue
                if not buf.active:
                    buf.start()
                    capture_started = perf_counter()
                    last = None
                    last_submit = None
                    status = "Hazırlanıyor"
                    print("İşaret yakalama başladı.")
                    continue

                # Bitir komutunun algılandığı andan itibaren ölçüm.
                finish_at = perf_counter()
                p, c = buf.finish()
                last = engine.predict(p, c)
                del p, c
                # Sonucu aynı kamera karesinde sun; yeni MediaPipe karesini bekleme.
                cv2.imshow(WINDOW, render(mirrored.copy(), tracked))
                # OpenCV GUI olaylarını işle. Fiziksel ekran tepki süresi ölçülmez.
                ignored_key = cv2.waitKey(1) & 0xFF
                last_submit = (perf_counter()-finish_at)*1000
                report.add(last, last_submit)
                if last.status == "accepted":
                    print(f"SONUÇ: {last.word} | Model skoru %{last.confidence*100:.1f}")
                else:
                    print("BELİRSİZ:", MESSAGES.get(last.reason, last.reason))
                print(f"Bitir tuşu → ekrana sunma: {last_submit:.1f} ms | "
                      f"Model: {last.inference_ms if last.inference_ms is not None else 'çalıştırılmadı'} ms")
                if ignored_key in (ord("q"), ord("Q"), 27):
                    break
    finally:
        if buf.active:
            report.cancelled += 1
        buf.reset()
        cap.release()
        if window_created:
            cv2.destroyAllWindows()
        print(json.dumps(report.as_dict(), ensure_ascii=False, indent=2))
        if report_path is not None:
            report.write(report_path)
            print("Anonim toplu süre raporu:", report_path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, help="V2 Colab ZIP paketi veya açılmış klasörü.")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--execution-mode", choices=("graph", "eager"), default="graph",
                        help="Graph (varsayılan); gerekirse eager geri dönüşü.")
    parser.add_argument("--complexity", type=int, choices=(0, 1, 2), default=1,
                        help="MediaPipe model complexity; 2, OpenHands çıkarım kodundaki değerdir.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--inspect", action="store_true", help="Yalnız paket ve şema kontrolü; TensorFlow gerekmez.")
    modes.add_argument("--check", action="store_true", help="Gerçek Keras yükleme ve sentetik girdi denemesi; kamera açılmaz.")
    parser.add_argument("--report", help="İsteğe bağlı yalnız toplu anonim süre JSON raporu; üzerine yazılmaz.")
    args = parser.parse_args(argv)
    if args.camera < 0:
        parser.error("Kamera numarası negatif olamaz.")
    try:
        package = read_package(args.bundle)
        print("V2 paket doğrulandı | 30x225 giriş | 15 çıkış | Eşik:", package.threshold)
        print("Keras kaydetme sürümü:", package.keras_version)
        print("Model SHA-256:", package.model_sha256)
        if args.inspect:
            print("Dosya/şema kontrolü başarılı. Model henüz çalıştırılmadı.")
            return
        engine = load_preferred_engine(package, preferred=args.execution_mode)
        print("Çıkarım modu:", engine.execution_mode)
        if engine.fallback_from:
            print("Graph başlangıcı başarısız; eager geri dönüşü etkin.")
        print("Model yükleme ve gerçek sentetik girdi kontrolü başarılı.")
        if args.check:
            print("Bu kontrol gerçek işaret doğruluğu testi değildir.")
            return
        run_camera(engine, args.camera, args.complexity, args.report)
    except (PackageError, ImportError, RuntimeError, ValueError, OSError) as exc:
        parser.exit(1, f"HATA: {exc}\n")
    except KeyboardInterrupt:
        print("\nDurduruldu.")


if __name__ == "__main__":
    main()
