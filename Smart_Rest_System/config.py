"""초기 설정. None인 기준값은 확정 전까지 판정을 보류한다."""

CAMERA_INDEX = 0
SERIAL_PORT: str | None = None  # 연결 후 실제 COM 포트 지정
BAUD_RATE = 9600  # Arduino와 동일하게 유지

EAR_THRESHOLD: float | None = None
PERCLOS_WINDOW_S = 60
TREND_WINDOW_S = 60
MAX_SAMPLE_AGE_S = 5.0
MAX_TIME_GAP_S = 3.0

# 개인별 기준값. 빈도는 회/분, PERCLOS는 % 단위
BASELINE: dict[str, float] = {}
# 각 범위는 (하한, 상한) 순서
ENV_RANGES: dict[str, tuple[float, float] | None] = {
    "temperature_c": None,
    "humidity_pct": None,
    "light_lux": None,
}

SAVE_DATA = False
SAVE_INTERVAL_S = 5.0

# 실험용 설정. BASELINE 키는 ear, blinks_per_min
WINDOW_SIZE_S = PERCLOS_WINDOW_S
STEP_SIZE_S = 10
MAX_FRAME_GAP_S = 0.25
MIN_COVERAGE = 0.85
SCORE_GRACE_S = 2.0  # 짧은 검출 공백 동안 최근 구간 점수 유지
OPEN_CALIBRATION_S = 5
CLOSED_RATIO = 0.70
BLINK_MIN_S = 0.06
BLINK_MAX_S = 0.50
WEIGHTS = {"perclos": 0.5, "blink": 0.3, "ear": 0.2}
PERCLOS_FULL_PCT = 30
BLINK_DEADBAND = 0.20
BLINK_FULL_CHANGE = 1.0
EAR_FULL_DROP = 0.30
REST_SCORE = 60
FACE_MODEL = "face_landmarker.task"
