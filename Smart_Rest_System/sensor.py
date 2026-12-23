"""USB 시리얼 입력. 한 줄은 SRS1,temp_c,rh_pct,lux 형식이며 ERR은 채널 오류."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SensorSample:
    timestamp: datetime
    temperature_c: float | None = None
    humidity_pct: float | None = None
    light_lux: float | None = None
    valid: bool = False  # 전체 채널 유효 여부. 개별 누락은 None
    error: str | None = None


def parse_line(line: str, received_at: datetime) -> SensorSample:
    """향후 필드 수, ERR, 유한성, 센서별 물리 범위를 검사한다."""
    reason = "시리얼 파싱 미구현" if line.strip() else "수신 데이터 없음"
    return SensorSample(received_at, error=reason)


class Sensor:
    def __init__(self, port: str | None, baud: int):
        self.port = port
        self.baud = baud

    def read(self, now: datetime) -> SensorSample:
        """이후 비차단 수신으로 완성된 줄만 parse_line에 전달한다."""
        reason = "시리얼 수신 미구현" if self.port else "시리얼 포트 미설정"
        return SensorSample(now, error=reason)

    def close(self) -> None:
        """향후 열린 포트가 있으면 닫는다."""
