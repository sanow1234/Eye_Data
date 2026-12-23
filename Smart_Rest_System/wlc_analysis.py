"""개인 기준 대비 행동 변화의 실험용 점수."""
from dataclasses import dataclass
from math import isfinite, isclose
import config as c
from sliding_window import WindowStats


@dataclass(frozen=True)
class Score:
    parts: dict[str, float | None]
    weights: dict[str, float]
    total: float | None
    error: str | None


def normalize(ratio):
    return 100 * min(1., max(0., ratio))


def calculate(window: WindowStats, baseline, weights=None):
    w = dict(c.WEIGHTS if weights is None else weights)
    parts = dict.fromkeys(("perclos", "blink", "ear"))
    if (w.keys() != parts.keys() or any(v < 0 for v in w.values())
            or not isclose(sum(w.values()), 1.)):
        raise ValueError("안구 가중치 3개의 합은 1이어야 합니다")
    if not (c.BLINK_FULL_CHANGE > c.BLINK_DEADBAND >= 0 and
            c.EAR_FULL_DROP > 0 and c.PERCLOS_FULL_PCT > 0):
        raise ValueError("정규화 설정 오류")
    def usable(x):
        return x is not None and isfinite(x) and x >= 0

    if not window.valid or not 0 < window.coverage <= 1:
        return Score(parts, w, None, "관측 시간 부족")
    p, b, e = window.perclos_pct, window.blinks_per_min, window.mean_ear
    ref_b, ref_e = baseline.get("blinks_per_min"), baseline.get("ear")
    if usable(p) and p <= 100:
        parts["perclos"] = normalize(p / c.PERCLOS_FULL_PCT)
    if usable(b) and usable(ref_b) and ref_b:
        change = abs(b/ref_b - 1)
        parts["blink"] = normalize((change-c.BLINK_DEADBAND) /
                                   (c.BLINK_FULL_CHANGE-c.BLINK_DEADBAND))
    if usable(e) and usable(ref_e) and ref_e:
        # 시간 가중 평균을 사용해 짧은 하락보다 지속 하락을 더 크게 반영한다.
        parts["ear"] = normalize((1-e/ref_e) / c.EAR_FULL_DROP)
    if None in parts.values():
        return Score(parts, w, None, "측정값 또는 개인 기준 부족")
    return Score(parts, w, min(100., sum(w[k]*v for k, v in parts.items())), None)
