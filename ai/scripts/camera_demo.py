"""Yerel kamera testi. Ag, dosya kaydi ve kelime tahmini yoktur.

Repo kokunden: python -m ai.scripts.camera_demo
Cikis: Q, ESC veya pencereyi kapat.
"""
import argparse
from collections import deque
from time import perf_counter

import numpy as np

from ai.scripts.holistic_features import (
    FEATURE_SIZE, HolisticExtractor, SequenceBuffer,
)

WINDOW = "IsaretSes | MediaPipe Kamera Testi"


def draw_landmarks(image, result, mp):
    draw = mp.solutions.drawing_utils
    styles = mp.solutions.drawing_styles
    holistic = mp.solutions.holistic
    # Yuzun tum 468 noktasini degil yalniz konturu ciz.
    draw.draw_landmarks(
        image, result.face_landmarks, holistic.FACEMESH_CONTOURS,
        landmark_drawing_spec=None,
        connection_drawing_spec=styles.get_default_face_mesh_contours_style(),
    )
    draw.draw_landmarks(
        image, result.pose_landmarks, holistic.POSE_CONNECTIONS,
        landmark_drawing_spec=styles.get_default_pose_landmarks_style(),
    )
    for group in (result.left_hand_landmarks, result.right_hand_landmarks):
        draw.draw_landmarks(
            image, group, holistic.HAND_CONNECTIONS,
            landmark_drawing_spec=styles.get_default_hand_landmarks_style(),
            connection_drawing_spec=styles.get_default_hand_connections_style(),
        )


def run_camera(camera: int = 0, length: int = 30):
    import cv2
    import mediapipe as mp

    buffer = SequenceBuffer(length)
    times = deque(maxlen=30)
    frames = 0
    tracked = 0
    window_created = False
    with HolisticExtractor() as extractor:
        cap = cv2.VideoCapture(camera)
        try:
            if not cap.isOpened():
                raise RuntimeError("Kamera acilamadi. Izinleri ve kamera numarasini kontrol edin.")
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
            window_created = True
            print("Kamera aktif. Q veya ESC ile kapatin. Goruntu kaydi yok.")
            while True:
                ok, image = cap.read()
                if not ok or image is None:
                    raise RuntimeError("Kamera karesi alinamadi.")
                started = perf_counter()
                try:
                    result, frame = extractor.process_bgr(image)
                    buffer.append(frame)
                except ValueError:
                    # Beklenmeyen sekil veya gecersiz koordinat: eski pencereyi kullanma.
                    buffer.clear()
                    raise
                times.append((perf_counter() - started) * 1000)
                frames += 1
                tracked += int(frame.trackable)
                draw_landmarks(image, result, mp)
                # Landmark cikarimi orijinal kamera yonunde; yalniz onizleme aynali.
                display = cv2.flip(image, 1)
                ready = len(buffer) == length
                status = "PENCERE HAZIR" if ready else (
                    "El ve vucut takip ediliyor" if frame.trackable
                    else "El veya vucut algilanmadi"
                )
                lines = [
                    f"{status} | {len(buffer)}/{length}",
                    f"Ozellik: {FEATURE_SIZE} | El L:{int(frame.left_hand_present)} R:{int(frame.right_hand_present)}",
                    f"Isleme: {np.mean(times):.1f} ms (model yok)",
                    "KAYIT YOK | Cikis: Q / ESC",
                ]
                for index, line in enumerate(lines):
                    origin = (12, 25 + 24 * index)
                    color = (80, 230, 120) if index == 0 and frame.trackable else (255, 255, 255)
                    cv2.putText(display, line, origin, cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 0, 0), 3)
                    cv2.putText(display, line, origin, cv2.FONT_HERSHEY_SIMPLEX, 0.48, color, 1)
                cv2.imshow(WINDOW, display)
                if (cv2.waitKey(1) & 0xFF) in (ord("q"), ord("Q"), 27):
                    break
                try:
                    if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                        break
                except cv2.error:
                    break
        finally:
            buffer.clear()
            cap.release()
            if window_created:
                cv2.destroyAllWindows()
    print(f"Islenen kare: {frames} | Takip uygun kare: {tracked}. Kamera kapatildi.")
    print("Bu test kelime tanima dogrulugu ya da uctan uca gecikme olcumu degildir.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0, help="Kamera numarasi")
    parser.add_argument("--frames", type=int, default=30, help="Gecici pencere uzunlugu")
    args = parser.parse_args()
    if args.camera < 0 or args.frames < 1:
        parser.error("Kamera numarasi >= 0, kare sayisi >= 1 olmali.")
    try:
        run_camera(args.camera, args.frames)
    except ImportError as exc:
        parser.exit(1, f"Kurulum eksik: {exc}. Projenin sanal ortamini etkinlestirin.\n")
    except (RuntimeError, ValueError, OSError) as exc:
        parser.exit(1, f"HATA: {exc}\n")
    except KeyboardInterrupt:
        print("\nKamera testi durduruldu.")


if __name__ == "__main__":
    main()
