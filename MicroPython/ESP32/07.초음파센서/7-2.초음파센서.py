"""
==================================================
ESP32 MicroPython - 초음파센서 거리 측정 (함수화)
==================================================

[초음파센서(HC-SR04)란?]
- 초음파(약 40kHz)를 쏘고, 물체에 반사되어 돌아오는 시간을 재서
  거리를 계산하는 센서
- 핀 구성
  · Trigger : 초음파 발사 신호를 보내는 핀 (출력)
  · Echo    : 반사된 초음파가 돌아온 시간만큼 HIGH 를 내보내는 핀 (입력)

[거리 계산 원리]
- 소리의 속도는 약 340m/s = 1cm 이동에 약 29.1us(마이크로초)
- Echo 의 HIGH 시간은 왕복 시간이므로
  거리(cm) = (pulse_time / 2) / 29.1

[프로그램 설명]
- 7-1 예제의 거리 측정 코드를 get_distance_cm() 함수로 분리
- 함수는 측정 가능 범위(2 ~ 200cm)이면 거리를, 범위 밖이면 0을 반환
- 0이 아닌 값만 0.1초마다 콘솔에 출력
- 함수로 만들어 두면 다른 예제에서 재사용하기 쉬움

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
# 2. 거리 측정 함수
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
# 3. 메인 실행
# ==========================================

try:
    while True:
        distance_cm = get_distance_cm()

        # 0이 아니면(측정 성공) 거리 출력
        if(distance_cm !=0):
            print(distance_cm,"cm")

        # 0.1초마다 측정
        time.sleep(0.1)

except KeyboardInterrupt:
    # Ctrl+C 로 프로그램 종료
    pass

