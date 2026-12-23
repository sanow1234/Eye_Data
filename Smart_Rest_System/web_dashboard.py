"""Loopback dashboard. No camera access from Python."""
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import secrets
import threading

import config as c
from eye_analysis import EyeAnalyzer
from eye_detection import Detection, Detector
from camera import Frame

ROOT = Path(__file__).parent
MODEL = ROOT / c.FACE_MODEL
import os
PORT = int(os.environ.get('SMART_REST_PORT', 8765))
lock = threading.Lock()
detector = Detector(MODEL)
session = None
analyzer = None


def demo():
    engine = EyeAnalyzer(c.EAR_THRESHOLD, baseline={"ear": .3, "blinks_per_min": 15})
    start = datetime.now(timezone.utc) - timedelta(seconds=c.WINDOW_SIZE_S)
    for i in range(int(c.WINDOW_SIZE_S*10)+1):
        y = 1 if i % 30 in (6,7,8) else 2.8
        pts = ((0,0),(2,0),(8,0),(10,0),(8,y),(2,y))
        result = engine.update(Detection(start+timedelta(milliseconds=i*100), pts, pts, True))
    return asdict(result)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, obj, code=200):
        html = isinstance(obj, bytes)
        body = obj if html else json.dumps(obj, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", ("text/html" if html else "application/json")+"; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            return self.reply((ROOT/"dashboard.html").read_text(encoding="utf-8-sig").encode())
        if self.path == "/settings":
            return self.reply(dict(model=MODEL.is_file(), weights=c.WEIGHTS,
                                   size=c.WINDOW_SIZE_S, step=c.STEP_SIZE_S, rest=c.REST_SCORE))
        self.reply({}, 404)

    def do_POST(self):
        global analyzer, session
        host = self.headers.get("Host")
        if host not in (f"localhost:{PORT}", f"127.0.0.1:{PORT}") or self.headers.get("Origin") != "http://"+host:
            return self.reply({}, 403)
        if self.path == "/demo":
            return self.reply(demo())
        with lock:
            if self.path == "/start" and MODEL.is_file():
                analyzer = EyeAnalyzer(c.EAR_THRESHOLD)
                session = secrets.token_hex()
                return self.reply(dict(token=session))
            if not session or self.headers.get("X-Session") != session:
                return self.reply(dict(message="측정 세션이 없습니다. 모델 파일을 확인하세요."), 409)
            if self.path == "/stop":
                session = analyzer = None
                detector.close()
                return self.reply({})
            if self.path != "/frame":
                return self.reply({}, 404)
            try:
                import cv2
                import numpy as np
                n = int(self.headers.get("Content-Length", 0))
                if not 0 < n <= 1500000:
                    return self.reply({}, 400)
                data = self.rfile.read(n)
                now = datetime.now(timezone.utc)
                img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
                detection = detector.detect(Frame(now, img, img is not None))
                if detection.error and detection.error.startswith("검출 실패"):
                    return self.reply(dict(message=detection.error), 422)
                metrics = analyzer.update(detection)
                points = detection.left + detection.right if metrics.ear is not None else ()
                return self.reply(dict(asdict(metrics), landmarks=points))
            except Exception as exc:
                return self.reply(dict(message=str(exc)), 422)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
