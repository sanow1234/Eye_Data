"""센서 측정값을 보존하면서 요소별 상태를 추가한다."""

from dataclasses import dataclass
from typing import Literal

from sensor import SensorSample

Status = Literal["unknown", "low", "normal", "high"]


@dataclass(frozen=True)
class Environment:
    sample: SensorSample  # 원본 수신 시각 포함
    temperature: Status = "unknown"
    humidity: Status = "unknown"
    light: Status = "unknown"
    valid: bool = False
    error: str | None = None


def analyze(sample: SensorSample,
            ranges: dict[str, tuple[float, float] | None]) -> Environment:
    """값 또는 범위가 없으면 해당 요소는 unknown으로 유지한다."""
    from math import isfinite
    def status(key):
        value, bounds = getattr(sample, key), ranges.get(key)
        if not sample.valid or value is None or not isfinite(value) or bounds is None:
            return "unknown"
        low, high = bounds
        return "low" if value < low else "high" if value > high else "normal"
    states = [status(k) for k in ("temperature_c", "humidity_pct", "light_lux")]
    valid = "unknown" not in states
    return Environment(sample, *states, valid, sample.error or (None if valid else "환경 값 또는 범위 부족"))
