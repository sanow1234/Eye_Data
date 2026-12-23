// 향후 라이브러리: OneWire, DallasTemperature, DHT sensor library
// (Adafruit Unified Sensor 의존), Wire, BH1750.
// 핀 배치와 I2C 주소는 배선 확인 후 지정한다.
const unsigned long BAUD_RATE = 9600;
const unsigned long SAMPLE_INTERVAL_MS = 2500;

void setup() {
  // TODO: USB 시리얼 및 센서 초기화, 센서별 연결 상태 확인
}

void loop() {
  // TODO: millis() 기반 주기 관리 및 DS18B20 변환 완료 확인
  // DS18B20 온도, DHT22 상대습도만, BH1750 조도 순으로 읽는다.
  // ASCII 한 줄: SRS1,<temperature_c>,<humidity_pct>,<light_lux> + LF
  // 실패한 필드만 ERR로 전송한다. 현재 단계에서는 아무 값도 전송하지 않는다.
}
