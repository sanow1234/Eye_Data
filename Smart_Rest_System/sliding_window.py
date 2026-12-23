"""관측 구간 [시작, 끝), 깜빡임 완료 시각 (시작, 끝]."""
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from math import isfinite
import config as c


@dataclass(frozen=True)
class WindowStats:
    timestamp: datetime
    mean_ear: float | None
    blinks_per_min: float | None
    perclos_pct: float | None
    coverage: float
    valid: bool
    delta: dict[str, float] = field(default_factory=dict)


class SlidingWindow:
    def __init__(self, size_s=c.WINDOW_SIZE_S, step_s=c.STEP_SIZE_S,
                 max_gap=c.MAX_FRAME_GAP_S, minimum=c.MIN_COVERAGE):
        if not (0 < step_s <= size_s and 0 < max_gap <= size_s and 0 < minimum <= 1):
            raise ValueError("잘못된 시간 구간 설정")
        self.size = timedelta(seconds=size_s)
        self.step = timedelta(seconds=step_s)
        self.max_gap, self.minimum = max_gap, minimum
        self.samples = deque()
        self.previous = self.next_end = None

    def add(self, t, ear, closed, blink=False):
        if self.samples and t <= self.samples[-1][0]:
            raise ValueError("시각은 증가해야 합니다")
        if ear is None or not isfinite(ear) or ear < 0 or closed is None:
            ear, closed, blink = None, None, False
        self.samples.append((t, ear, closed, blink))
        if self.next_end is None:
            self.next_end = t + self.size
        if t < self.next_end:
            return None
        # 장시간 중단 후에는 가장 최근 종료 구간만 처리한다.
        end = self.next_end + ((t - self.next_end) // self.step) * self.step
        self.next_end = end + self.step
        start = end - self.size
        while len(self.samples) > 1 and self.samples[1][0] <= start:
            self.samples.popleft()
        observed = area = shut = count = 0
        rows = iter(self.samples)
        a, value, state, _ = next(rows)
        for b, new, flag, event in rows:
            dt = (min(b, end) - max(a, start)).total_seconds()
            if value is not None and new is not None and (b-a).total_seconds() <= self.max_gap:
                observed += dt
                area += value * dt
                shut += state * dt
                count += int(event and b <= end)
            if b >= end:
                break
            a, value, state = b, new, flag
        coverage = min(1., observed / self.size.total_seconds())
        if coverage + 1e-10 < self.minimum or not observed:
            self.previous = None
            return WindowStats(end, None, None, None, coverage, False)
        values = dict(mean_ear=area/observed, blinks_per_min=count*60/observed,
                      perclos_pct=100*shut/observed)
        delta = {}
        if self.previous and self.previous.timestamp + self.step == end:
            delta = {k: v-getattr(self.previous, k) for k, v in values.items()}
        self.previous = WindowStats(end, **values, coverage=coverage, valid=True, delta=delta)
        return self.previous
