"""콘솔 대시보드. Ctrl+C로 종료."""
import config
from time import monotonic

_last = 0.


def fmt(x):
    return "—" if x is None else f"{x:.3f}"


def render(frame, result, messages):
    global _last
    e, env = result.eyes, result.environment
    fatal = not frame.valid or (e.error or "").startswith("검출 실패")
    if not fatal and monotonic()-_last < .5:
        return True
    _last = monotonic()
    w, score, s = e.window, e.score, env.sample
    print("\n", e.timestamp.isoformat(), "안구 행동 지표 (실험용)", e.error or "측정 유효")
    print("EAR", fmt(e.ear), "감김 기준", fmt(e.threshold), "개인 기준", e.baseline)
    if w:
        print("최근 구간 종료", w.timestamp.isoformat(), f"관측률 {w.coverage:.1%}",
              "평균 EAR", fmt(w.mean_ear), "깜빡임/분", fmt(w.blinks_per_min),
              "PERCLOS(%)", fmt(w.perclos_pct))
    print("최근 구간 WLC", fmt(score.total if score else None),
          "현재 판단", "가능" if e.valid else "보류")
    for key, weight in config.WEIGHTS.items():
        print(key, fmt(score.parts[key] if score else None), "×", weight, end="  ")
    print("\n환경", env.error or "유효", "온도°C", fmt(s.temperature_c), env.temperature,
          "습도%", fmt(s.humidity_pct), env.humidity, "조도 lx", fmt(s.light_lux), env.light)
    for message in messages:
        print(message)
    return not fatal
