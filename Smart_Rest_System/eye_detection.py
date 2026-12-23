"""프레임에서 MediaPipe로 양쪽 눈 좌표를 추출할 인터페이스."""

from dataclasses import dataclass
from datetime import datetime

from camera import Frame

# 각 눈은 바깥쪽부터 일정한 순서로 정렬한 6개 픽셀 좌표
EyePoints = tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class Detection:
    timestamp: datetime
    left: EyePoints | None = None
    right: EyePoints | None = None
    valid: bool = False
    error: str | None = None



class Detector:
    def __init__(self, model_path):
        self.model_path = model_path
        self.model = None

    def detect(self, frame: Frame) -> Detection:
        if not frame.valid or frame.image is None:
            return Detection(frame.timestamp, error=frame.error or "영상 없음")
        try:
            import mediapipe as mp
            import cv2
            if self.model is None:
                vision = mp.tasks.vision
                options = vision.FaceLandmarkerOptions(
                    base_options=mp.tasks.BaseOptions(model_asset_buffer=self.model_path.read_bytes()))
                self.model = vision.FaceLandmarker.create_from_options(options)
            rgb = cv2.cvtColor(frame.image, cv2.COLOR_BGR2RGB)
            faces = self.model.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)).face_landmarks
            if not faces:
                return Detection(frame.timestamp, error="얼굴 미검출")
            h, w = rgb.shape[:2]
            def points(indices):
                return tuple((faces[0][i].x*w, faces[0][i].y*h) for i in indices)
            return Detection(frame.timestamp, points((362,385,387,263,373,380)),
                             points((33,160,158,133,153,144)), True)
        except (ImportError, OSError, RuntimeError, ValueError, IndexError, AttributeError) as exc:
            return Detection(frame.timestamp, error=f"검출 실패: {exc}")

    def close(self):
        if self.model is not None:
            self.model.close()


from pathlib import Path
import config

_default = Detector(Path(__file__).with_name(config.FACE_MODEL))
detect = _default.detect
close = _default.close
