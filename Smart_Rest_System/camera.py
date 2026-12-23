"""OpenCV 웹캠 입력. 단독 실행 시 한 프레임만 확인하고 해제한다."""

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class Frame:
    timestamp: datetime
    image: object | None = None  # OpenCV BGR 배열
    valid: bool = False
    error: str | None = None


class Camera:
    def __init__(self, index: int):
        self.index = index
        self.capture = None

    def read(self, now: datetime) -> Frame:
        """첫 요청에 연결하며 성공 시 프레임 획득 시각을 반환한다."""
        try:
            import cv2
        except (ImportError, OSError) as exc:
            return Frame(now, error=f"OpenCV 로드 실패: {exc}")
        try:
            if self.capture is None:
                self.capture = cv2.VideoCapture(self.index)
            if not self.capture.isOpened():
                self.close()
                return Frame(now, error=f"카메라 {self.index} 연결 실패. 권한과 사용 중인 앱 확인")
            ok, image = self.capture.read()
            if not ok or image is None or not image.size:
                return Frame(now, error="웹캠 프레임 수신 실패")
            return Frame(datetime.now(timezone.utc), image, True)
        except cv2.error as exc:
            return Frame(now, error=str(exc))

    def close(self) -> None:
        if self.capture is not None:
            self.capture.release()
            self.capture = None


if __name__ == "__main__":
    from config import CAMERA_INDEX

    camera = Camera(CAMERA_INDEX)
    try:
        frame = camera.read(datetime.now(timezone.utc))
        if not frame.valid:
            raise SystemExit(frame.error)
        height, width = frame.image.shape[:2]
        print(f"Camera OK ({width} x {height})")
    finally:
        camera.close()
