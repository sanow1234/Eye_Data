"""두 입력의 원본 시각과 분석 시각을 분리한다."""

from dataclasses import dataclass, field
from datetime import datetime

from environment_analysis import Environment
from eye_analysis import EyeMetrics


@dataclass(frozen=True)
class Integrated:
    timestamp: datetime
    eyes: EyeMetrics
    environment: Environment
    gap_s: float | None = None
    # 키는 원본 지표명, 값은 현재값에서 비교값을 뺀 차이
    trend: dict[str, float] = field(default_factory=dict)
    baseline_delta: dict[str, float] = field(default_factory=dict)
    valid: bool = False
    reason: str = "동시 비교 보류"


class Integrator:
    def __init__(self, max_age_s: float, max_gap_s: float,
                 window_s: float, baseline: dict[str, float]):
        self.max_age_s = max_age_s
        self.max_gap_s = max_gap_s
        self.window_s = window_s
        self.baseline = baseline.copy()

    def update(self, now: datetime, eyes: EyeMetrics, env: Environment) -> Integrated:
        from dataclasses import replace
        def fresh(t):
            return 0 <= (now-t).total_seconds() <= self.max_age_s
        if not fresh(eyes.timestamp):
            eyes = replace(eyes, valid=False, error="안구 입력 시각 초과")
        if not fresh(env.sample.timestamp):
            env = replace(env, valid=False, error="환경 입력 시각 초과")
        gap = abs((eyes.timestamp-env.sample.timestamp).total_seconds()) if env.sample.valid else None
        paired = bool(eyes.valid and env.valid and gap is not None and gap <= self.max_gap_s)
        w = eyes.window
        delta = {}
        if w and w.valid:
            for key, value in (("ear", w.mean_ear), ("blinks_per_min", w.blinks_per_min),
                               ("perclos_pct", w.perclos_pct)):
                if key in eyes.baseline:
                    delta[key] = value - eyes.baseline[key]
        return Integrated(now, eyes, env, gap, w.delta if w else {}, delta, paired,
                          "" if paired else "동시 비교 보류")

