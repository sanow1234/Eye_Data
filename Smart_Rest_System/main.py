"""실행 진입점. Ctrl+C로 종료한다.

모든 시각은 UTC 기준이다. 미구현 입력의 시각은 시도 시각이며 측정에 쓰지 않는다.
valid는 해당 단계의 유효 여부다. 누락된 수치를 0으로 대체하지 않는다.
"""

from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

import config
import dashboard
import environment_analysis
import eye_detection
import recommendation
from camera import Camera
from data_integration import Integrated, Integrator
from eye_analysis import EyeAnalyzer
from sensor import Sensor, SensorSample


class SessionRecorder:
    """프레임 EAR과 각 구간 결과를 별도 시각으로 저장한다."""
    def __init__(self, path: Path, interval_s: float):
        self.path, self.interval_s = path, interval_s
        self.last = None

    def record(self, result: Integrated, messages: list[str]) -> None:
        import csv
        import json
        from dataclasses import asdict
        e, env = result.eyes, result.environment
        s = env.sample
        def append(path, header, row):
            empty = not path.exists() or not path.stat().st_size
            with path.open("a", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                if empty:
                    writer.writerow(header)
                writer.writerow(row)
        w = e.window
        append(self.path.with_name("eye_metrics.csv"),
               ["frame_utc","ear","ear_valid","threshold","eye_valid","error","window","score","baseline"],
               [e.timestamp.isoformat(), e.ear, e.ear is not None, e.threshold, e.valid, e.error,
                json.dumps(asdict(w), default=str) if w else "",
                json.dumps(asdict(e.score)) if e.score else "", json.dumps(e.baseline)])
        if self.last and (result.timestamp-self.last).total_seconds() < self.interval_s:
            return
        self.last = result.timestamp
        append(self.path, "timestamp_utc,eye_timestamp_utc,sensor_timestamp_utc,eye_valid,ear,blink_count,blinks_per_min,closure_s,perclos_pct,sensor_valid,temperature_c,humidity_pct,light_lux,environment_valid,temperature_status,humidity_status,light_status,gap_s,integration_valid,reason,trend,baseline_delta,messages,eye_error,sensor_error,environment_error".split(","),
               [result.timestamp, e.timestamp, s.timestamp, e.valid, e.ear, e.blink_count,
                e.blinks_per_min, e.closure_s, e.perclos_pct, s.valid, s.temperature_c,
                s.humidity_pct, s.light_lux, env.valid, env.temperature, env.humidity, env.light,
                result.gap_s, result.valid, result.reason, result.trend, result.baseline_delta,
                messages, e.error, s.error, env.error])


def main():
    analyzer = EyeAnalyzer(config.EAR_THRESHOLD, config.WINDOW_SIZE_S)
    integrator = Integrator(config.MAX_SAMPLE_AGE_S, config.MAX_TIME_GAP_S,
                            config.TREND_WINDOW_S, config.BASELINE)
    recorder = SessionRecorder(Path(__file__).parent / "data" / "session_data.csv",
                               config.SAVE_INTERVAL_S)
    with ExitStack() as resources:
        camera = Camera(config.CAMERA_INDEX)
        resources.callback(camera.close)
        resources.callback(eye_detection.close)
        sensor = Sensor(config.SERIAL_PORT, config.BAUD_RATE) if config.SERIAL_PORT else None
        if sensor:
            resources.callback(sensor.close)
        while True:
            frame = camera.read(datetime.now(timezone.utc))
            eyes = analyzer.update(eye_detection.detect(frame))
            now = datetime.now(timezone.utc)
            sample = sensor.read(now) if sensor else SensorSample(now, error="센서 미연결")
            env = environment_analysis.analyze(sample, config.ENV_RANGES)
            result = integrator.update(now, eyes, env)
            messages = recommendation.recommend(result)
            if config.SAVE_DATA:
                recorder.record(result, messages)
            if not dashboard.render(frame, result, messages):
                break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass

