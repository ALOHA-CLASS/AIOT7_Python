"""
==================================================
ESP32 MicroPython - 초음파센서 + 부저 (거리 연주 악기)
==================================================

[초음파센서(HC-SR04)란?]
- 초음파(약 40kHz)를 쏘고, 물체에 반사되어 돌아오는 시간을 재서
  거리를 계산하는 센서
- 거리(cm) = (Echo HIGH 시간(us) / 2) / 29.1

[부저와 음계]
- PWM 신호의 주파수(freq)가 소리의 높낮이(음높이)를 결정
- 도레미파솔라시도 음계의 주파수(Hz)
  도 261 / 레 293 / 미 329 / 파 349 / 솔 392 / 라 440 / 시 493 / 높은 도 523
- duty 가 0 이면 소리 OFF, 512 면 약 50%(소리 ON)

[프로그램 설명]
- 센서 앞에서 손을 움직이면 거리에 따라 다른 음이 연주됨 (테레민 악기 원리)
- 2cm 간격으로 음이 바뀜
    2 ~  4cm : 도      4 ~  6cm : 레      6 ~  8cm : 미
    8 ~ 10cm : 파     10 ~ 12cm : 솔     12 ~ 14cm : 라
   14 ~ 16cm : 시     16 ~ 18cm : 높은 도
- 18cm 보다 멀거나 측정되지 않으면 부저 OFF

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

        # 거리 구간에 따라 음계 주파수를 바꿔서 연주
        if 2 <= distance_cm < 4:
            melody_buzzer.freq(261)  # 도
            melody_buzzer.duty(512)
            time.sleep_ms(200)       # 0.2초 동안 음 유지
        elif 4 <= distance_cm < 6:
            melody_buzzer.freq(293)  # 레
            melody_buzzer.duty(512)
            time.sleep_ms(200)
        elif 6 <= distance_cm < 8:
            melody_buzzer.freq(329)  # 미
            melody_buzzer.duty(512)
            time.sleep_ms(200)
        elif 8 <= distance_cm < 10:
            melody_buzzer.freq(349)  # 파
            melody_buzzer.duty(512)
            time.sleep_ms(200)
        elif 10 <= distance_cm < 12:
            melody_buzzer.freq(392)  # 솔
            melody_buzzer.duty(512)
            time.sleep_ms(200)
        elif 12 <= distance_cm < 14:
            melody_buzzer.freq(440)  # 라
            melody_buzzer.duty(512)
            time.sleep_ms(200)
        elif 14 <= distance_cm < 16:
            melody_buzzer.freq(493)  # 시
            melody_buzzer.duty(512)
            time.sleep_ms(200)
        elif 16 <= distance_cm <= 18:
            melody_buzzer.freq(523)  # 높은 도
            melody_buzzer.duty(512)
            time.sleep_ms(200)
        else:
            # 범위 밖이면 부저 OFF
            melody_buzzer.duty(0)

        time.sleep(0.1)


except KeyboardInterrupt:
    # Ctrl+C 로 종료할 때 부저를 확실히 끔
    melody_buzzer.duty(0)

