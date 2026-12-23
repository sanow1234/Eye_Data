import config


def recommend(result):
    messages = []
    e, env = result.eyes, result.environment
    if e.valid and e.score and e.score.total is not None and e.score.total >= config.REST_SCORE:
        messages.append("잠시 화면에서 시선을 떼고 쉬어 보세요.")
    if env.sample.valid and env.error != "환경 입력 시각 초과":
        for name, state in zip(("온도", "습도", "조도"), (env.temperature, env.humidity, env.light)):
            if state in ("low", "high"):
                messages.append(f"{name} 설정 범위를 확인해 주세요.")
    return messages
