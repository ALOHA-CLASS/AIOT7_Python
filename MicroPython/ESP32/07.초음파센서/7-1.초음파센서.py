"""
==================================================
ESP32 MicroPython - 초음파센서 거리 측정
==================================================

[초음파센서(HC-SR04)란?]
- 사람이 들을 수 없는 높은 주파수(약 40kHz)의 초음파를 쏘고,
  물체에 부딪혀 돌아오는 시간을 재서 거리를 계산하는 센서
- 박쥐, 돌고래, 자동차 후방 감지 센서와 같은 원리
- 측정 가능 거리 : 약 2cm ~ 400cm (이 예제는 2 ~ 200cm만 사용)
- 핀 구성
  · Trigger : ESP32가 센서에게 "초음파 발사" 신호를 보내는 핀 (출력)
  · Echo    : 반사된 초음파가 돌아온 시간만큼 HIGH 를 내보내는 핀 (입력)

[거리 계산 원리]
- 소리의 속도는 약 340m/s = 1cm 이동에 약 29.1us(마이크로초)
- Echo 핀이 HIGH 인 시간(pulse_time)은 "갔다 오는" 왕복 시간
- 편도 시간 = pulse_time / 2
- 거리(cm) = (pulse_time / 2) / 29.1

[프로그램 설명]
- Trigger 핀으로 10us 펄스를 보내 초음파를 발사
- Echo 핀의 HIGH 지속 시간을 측정하여 거리(cm)로 변환
- 2 ~ 200cm 범위 안의 값만 0.1초마다 콘솔에 출력

[핀 정보]
- Trigger : GPIO 17 (출력)
- Echo    : GPIO 1  (입력)
==================================================
"""

import machine                   # time_pulse_us() 사용을 위한 machine 모듈
import time                      # 지연(sleep) 기능 사용
from machine import Pin          # GPIO 핀 제어 클래스

# ==========================================
# 1. 초음파센서 핀 설정
# ==========================================

# Trigger : 초음파 발사 신호를 보내는 출력 핀
trigger = Pin(17, mode=Pin.OUT, pull=None)

# Echo : 반사된 초음파 신호를 받는 입력 핀
echo = Pin(1, mode=Pin.IN, pull=None)

# 처음에는 Trigger를 LOW 로 유지
trigger.value(0)

# ==========================================
# 2. 메인 실행
# ==========================================

try:
    while True:
        # --- 초음파 발사 : 5us LOW → 10us HIGH → LOW ---
        trigger.value(0)
        time.sleep_us(5)
        trigger.value(1)          # 10us 동안 HIGH 펄스를 보내면 초음파 발사
        time.sleep_us(10)
        trigger.value(0)

        # --- Echo 핀이 HIGH 인 시간(us) 측정 (최대 30000us = 30ms 대기) ---
        # 시간 안에 신호가 없으면 음수(-1, -2)를 반환
        pulse_time = machine.time_pulse_us(echo, 1, 30000)

        # --- 시간을 거리(cm)로 변환 : 왕복이므로 2로 나눔 ---
        distance_cm = (pulse_time / 2) / 29.1

        # 측정 가능 범위(2 ~ 200cm)일 때만 출력 (오류 값 제외)
        if 2 <= distance_cm <= 200:
            print(distance_cm,"cm")

        # 0.1초마다 측정
        time.sleep(0.1)

except KeyboardInterrupt:
    # Ctrl+C 로 프로그램 종료
    pass
