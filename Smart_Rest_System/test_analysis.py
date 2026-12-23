"""합성 입력 전용. 카메라와 시리얼 포트를 열지 않는다."""
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import replace
import csv

from main import SessionRecorder, Integrator, SensorSample
from eye_detection import Detection
from eye_analysis import EyeAnalyzer
from environment_analysis import analyze
from sliding_window import SlidingWindow, WindowStats
from wlc_analysis import calculate
from recommendation import recommend

START = datetime(2026, 1, 1, tzinfo=timezone.utc)


def at(t):
    return START + timedelta(seconds=t)


def sample(t, ear=.3):
    if ear is None:
        return Detection(at(t))
    points = ((0,0),(2,0),(8,0),(10,0),(8,ear*10),(2,ear*10))
    return Detection(at(t), points, points, True)


class AnalysisTests(unittest.TestCase):
    def test_irregular(self):
        w = SlidingWindow(1, .5)
        for t in (0,.1,.3,.5,.55,.6,.8,.9):
            self.assertIsNone(w.add(at(t), .1 if t < .3 else .3, t < .3))
        a = w.add(at(1), .3, False)
        self.assertAlmostEqual(a.mean_ear, .24)
        self.assertAlmostEqual(a.perclos_pct, 30)
        for i in range(11, 1001):
            b = w.add(at(i/10), .3, False)
            if i == 15:
                self.assertAlmostEqual(b.delta["perclos_pct"], -30)
        self.assertLessEqual(len(w.samples), 12)

    def test_missing(self):
        w = SlidingWindow(1, .5)
        w.add(at(0), .3, False)
        a = w.add(at(5), .3, False)
        self.assertFalse(a.valid)
        self.assertIsNone(a.perclos_pct)
        self.assertIsNone(calculate(a, {}).total)
        with self.assertRaises(ValueError):
            w.add(at(5), .3, False)

    def test_between_frames(self):
        w = SlidingWindow(1, .5)
        for t in (0,.2,.4,.6,.8,.95,1.1):
            a = w.add(at(t), .1 if t == .95 else .3, t == .95, t == 1.1)
        self.assertEqual(a.timestamp, at(1))
        self.assertAlmostEqual(a.perclos_pct, 5)
        self.assertEqual(a.blinks_per_min, 0)
        w.add(at(1.3), .3, False)
        b = w.add(at(1.5), .3, False)
        self.assertAlmostEqual(b.perclos_pct, 15)
        self.assertAlmostEqual(b.blinks_per_min, 60)

    def test_resume(self):
        eye = EyeAnalyzer(None, 1, .5, {"ear":.3, "blinks_per_min":60})
        for i in range(11):
            e = eye.update(sample(i/10))
        self.assertTrue(e.valid)
        previous = e.score
        e = eye.update(sample(1.4))
        self.assertTrue(e.valid)
        self.assertIs(e.score, previous)
        e = eye.update(sample(1.45, None))
        self.assertFalse(e.valid)
        self.assertIs(e.score, previous)
        self.assertTrue(eye.update(sample(1.48)).valid)
        e = eye.update(sample(3.6))
        self.assertFalse(e.valid)
        self.assertIsNone(e.score)
 
    def test_wlc(self):
        a = WindowStats(START, .255, 16, 15, 1, True)
        ref = dict(ear=.3, blinks_per_min=10)
        self.assertAlmostEqual(calculate(a, ref).total, 50)
        self.assertAlmostEqual(calculate(replace(a, blinks_per_min=4), ref).total, 50)
        self.assertEqual(calculate(replace(a, blinks_per_min=11), ref).parts["blink"], 0)
        self.assertIsNone(calculate(a, {}).total)
        self.assertIsNone(calculate(replace(a, mean_ear=float("nan")), ref).total)
        self.assertEqual(calculate(replace(a, mean_ear=0, blinks_per_min=30, perclos_pct=90), ref).total, 100)
        with self.assertRaises(ValueError):
            calculate(a, ref, {"temperature":1})

    def test_blink_and_dropout(self):
        eye = EyeAnalyzer(None, 1, .5, {"ear":.3, "blinks_per_min":60})
        for i in range(11):
            e = eye.update(sample(i/10, .1 if i in (2,3) else .3))
        self.assertEqual(e.blink_count, 1)
        self.assertAlmostEqual(e.blinks_per_min, 60)
        self.assertAlmostEqual(e.perclos_pct, 20)
        for i in range(11,16):
            e = eye.update(sample(i/10, {11:.1,12:None}.get(i,.3)))
        self.assertEqual(e.blink_count, 1)
        self.assertFalse(e.valid)
        self.assertIsNone(e.score.total)

    def test_initial_and_independence(self):
        eye = EyeAnalyzer()
        for i in range(751):
            e = eye.update(sample(i/10, .1 if i in (80,81) or i >= 650 else .3))
            if i == 650:
                self.assertFalse(e.valid)
        self.assertTrue(e.valid)
        self.assertEqual(e.blink_count, 1)
        self.assertAlmostEqual(e.threshold, .21)
        now = e.timestamp
        combine = Integrator(5,3,60,{})
        missing = combine.update(now, e, analyze(SensorSample(now), {}))
        ranges = dict(temperature_c=(20,25),humidity_pct=(40,60),light_lux=(100,500))
        paired = combine.update(now, e, analyze(SensorSample(now,30,50,300,True), ranges))
        self.assertFalse(missing.valid)
        self.assertTrue(paired.valid)
        self.assertEqual(paired.eyes.score, missing.eyes.score)
        self.assertEqual(paired.environment.temperature, "high")
        self.assertEqual(len(recommend(paired)), len(recommend(missing))+1)
        with TemporaryDirectory() as folder:
            path = Path(folder)/"session.csv"
            SessionRecorder(path, 5).record(missing, [])
            for file in path.parent.glob("*.csv"):
                with file.open(encoding="utf8") as stream:
                    header, row = csv.reader(stream)
                    self.assertEqual(len(header), len(row))


if __name__ == "__main__":
    unittest.main()

