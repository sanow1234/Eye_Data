"""안구 행동 지표. 시각은 영상 획득 시각이다."""
from dataclasses import dataclass, field
from datetime import datetime
from math import dist, isfinite
from statistics import median
import config as c
from eye_detection import Detection
from sliding_window import SlidingWindow, WindowStats
from wlc_analysis import calculate, Score


@dataclass(frozen=True)
class EyeMetrics:
    timestamp: datetime
    ear: float | None = None
    blink_count: int | None = None
    blinks_per_min: float | None = None
    closure_s: float | None = None
    perclos_pct: float | None = None
    valid: bool = False
    error: str | None = None
    window: WindowStats | None = None
    score: Score | None = None
    baseline: dict = field(default_factory=dict)
    threshold: float | None = None


def ear_of(points):
    if not points or len(points) != 6:
        return None
    a, b, d, e, f, g = points
    width = dist(a, e)
    if not width:
        return None
    value = (dist(b, g) + dist(d, f)) / (2*width)
    return value if isfinite(value) and isfinite(width) else None


class EyeAnalyzer:
    def __init__(self, threshold=None, window_s=c.WINDOW_SIZE_S,
                 step_s=c.STEP_SIZE_S, baseline=None):
        self.baseline = dict(c.BASELINE if baseline is None else baseline)
        self.threshold = threshold
        self.history = SlidingWindow(window_s, step_s)
        self.initial = []
        self.last = self.closed_at = self.window = self.score = None
        self.was_closed = None
        self.count = 0
        self.reference_end = None
        self.last_seen = None

    def update(self, detection: Detection) -> EyeMetrics:
        t = detection.timestamp
        if self.last and t <= self.last:
            return EyeMetrics(t, error="중복 또는 역순 시각")
        gap = self.last and (t-self.last).total_seconds() > c.MAX_FRAME_GAP_S
        self.last = t
        left, right = ear_of(detection.left), ear_of(detection.right)
        ear = (left+right)/2 if detection.valid and None not in (left, right) else None
        expired = self.last_seen is not None and (t-self.last_seen).total_seconds() > c.SCORE_GRACE_S
        if ear is not None:
            self.last_seen = t
        if gap or ear is None:
            self.initial.clear()
            self.closed_at = self.was_closed = None
        if not self.baseline.get("ear"):
            if ear is not None:
                self.initial.append((t, ear))
                if (t-self.initial[0][0]).total_seconds() >= c.OPEN_CALIBRATION_S:
                    ref = median(v for _, v in self.initial)
                    self.initial.clear()
                    if ref > 0:
                        self.baseline["ear"] = ref
            if not self.baseline.get("ear"):
                return EyeMetrics(t, ear, error=detection.error or
                                  ("눈 좌표 부족" if ear is None else "초기 측정 중 • 눈을 자연스럽게 떠 주세요"))
        if self.threshold is None:
            self.threshold = self.baseline["ear"] * c.CLOSED_RATIO
        closed = None if ear is None else ear < self.threshold
        blink = False
        duration = None
        if closed:
            if self.was_closed is False:
                self.closed_at = t
            if self.closed_at:
                duration = (t-self.closed_at).total_seconds()
        elif closed is False:
            if self.closed_at:
                elapsed = (t-self.closed_at).total_seconds()
                blink = c.BLINK_MIN_S <= elapsed <= c.BLINK_MAX_S
                self.count += int(blink)
            self.closed_at = None
            duration = 0.
        self.was_closed = closed
        stats = self.history.add(t, ear, closed, blink)
        if stats:
            self.window = stats
            self.score = calculate(stats, self.baseline)
            if stats.valid and not self.baseline.get("blinks_per_min") and stats.blinks_per_min > 0:
                self.baseline["blinks_per_min"] = stats.blinks_per_min
                # 기준 구간 자체를 평가하지 않는다.
                self.reference_end = stats.timestamp
                self.score = None
        if expired:
            self.score = None
        w = self.window
        error = None
        if ear is None:
            error = detection.error or "눈 좌표 부족"
        elif not w:
            error = "첫 구간 수집 중"
        elif not self.score and self.reference_end != w.timestamp:
            error = "관측 중단 후 다음 구간 대기"
        elif not self.score:
            error = "깜빡임 기준 확보 • 다음 구간 대기"
        else:
            error = self.score.error
        return EyeMetrics(t, ear, self.count, w and w.blinks_per_min, duration,
                          w and w.perclos_pct, error is None, error, w, self.score,
                          self.baseline.copy(), self.threshold)

