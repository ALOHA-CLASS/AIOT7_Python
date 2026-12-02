"""
==================================================
ESP32 MicroPython - 초음파센서 + 부저 (근접 경보)
==================================================

[초음파센서(HC-SR04)란?]
- 초음파(약 40kHz)를 쏘고, 물체에 반사되어 돌아오는 시간을 재서
  거리를 계산하는 센서
- 거리(cm) = (Echo HIGH 시간(us) / 2) / 29.1

[부저(PWM 부저)란?]
- 전기 신호로 소리를 내는 부품
- PWM 신호의 주파수(freq)가 소리의 높낮이(음높이)를 결정
  · 주파수가 높을수록 높은 소리, 낮을수록 낮은 소리
- duty(듀티비)는 신호의 켜짐 비율 : 0 이면 소리 OFF, 512 면 약 50%(소리 ON)

[프로그램 설명]
- 물체가 센서에 2 ~ 10cm 이내로 가까워지면
  거리를 출력하고 300Hz 경고음을 0.5초간 울림
- 그 외의 거리에서는 부저를 끔
- 자동차 후방 주차 경보 센서의 기본 원리

[핀 정보]
- Trigger : GPIO 17 (출력)
- Echo    : GPIO 1  (입력)
- 부저    : GPIO 6  (PWM 출력)
==================================================
"""

import machine                   # time_pulse_us() 사용을 위한 machine 모듈
import time                      # 지연(sleep) 기능 사용
from machine import Pin, PWM     # GPIO 핀 및 PWM 제어 클래스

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
# 2. 부저 설정 (PWM)
# ==========================================

# GPIO 6번 핀에 부저 연결, 초기에는 소리 OFF(duty=0)
melody_buzzer = PWM(Pin(6, Pin.OUT), freq=300, duty=0)
melody_buzzer.duty(0)

# ==========================================
# 3. 거리 측정 함수
# ==========================================

# 초음파를 한 번 발사하고 거리(cm)를 반환하는 함수
# - 측정 성공 : 2 ~ 200cm 사이의 거리 값
# - 측정 실패(범위 밖, 신호 없음) : 0
def get_distance_cm():
    # 초음파 발사 : 5us LOW → 10us HIGH → LOW
    trigger.value(0)
    time.sleep_us(5)
    trigger.value(1)
    time.sleep_us(10)
    trigger.value(0)

    # Echo 핀이 HIGH 인 시간(us) 측정 (최대 30ms 대기)
    pulse_time = machine.time_pulse_us(echo, 1, 30000)

    # 왕복 시간을 편도로 바꾸고 거리(cm)로 변환
    distance_cm = (pulse_time / 2) / 29.1

    # 유효한 범위일 때만 거리 반환, 아니면 0 반환
    if 2 <= distance_cm <= 200:
        return distance_cm
    else:
        return 0

# ==========================================
# 4. 메인 실행
# ==========================================

try:
    while True:
        distance_cm = get_distance_cm()

        if 2 <= distance_cm <= 10:
            # 10cm 이내로 가까워지면 거리 출력 + 경고음
            print(distance_cm,"cm")
            melody_buzzer.duty(512)       # 부저 ON
            melody_buzzer.freq(300)       # 300Hz 경고음
            time.sleep_ms(500)            # 0.5초 동안 소리 유지
        else:
            melody_buzzer.duty(0)         # 멀어지면 부저 OFF

        time.sleep(0.1)


except KeyboardInterrupt:
    # Ctrl+C 로 종료할 때 부저를 확실히 끔
    melody_buzzer.duty(0)

