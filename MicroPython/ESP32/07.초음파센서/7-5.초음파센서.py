"""
==================================================
ESP32 MicroPython - 초음파센서 + OLED 거리 표시
==================================================

[초음파센서(HC-SR04)란?]
- 초음파(약 40kHz)를 쏘고, 물체에 반사되어 돌아오는 시간을 재서
  거리를 계산하는 센서
- 거리(cm) = (Echo HIGH 시간(us) / 2) / 29.1

[OLED(SSD1306)란?]
- 128 x 64 픽셀 크기의 흑백 디스플레이, I2C 통신(SDA, SCL)으로 연결
- 기본 폰트는 8x8 픽셀 영어/숫자 전용 (한글 출력 불가)
- oled.fill(0)으로 지우고 oled.text()로 그린 뒤 oled.show()로 화면에 반영

[프로그램 설명]
- 초음파센서로 거리를 0.1초마다 측정
- 측정에 성공하면 OLED 화면에 "distance:거리" 를 정수(cm)로 표시
- 측정 실패(0) 시에는 화면을 갱신하지 않고 마지막 값을 유지
- 간이 거리 측정기, 주차 보조 디스플레이의 기본 원리

[핀 정보]
- Trigger  : GPIO 17 (출력)
- Echo     : GPIO 1  (입력)
- OLED SDA : GPIO 43
- OLED SCL : GPIO 44
==================================================
"""

import machine                   # time_pulse_us() 사용을 위한 machine 모듈
import time                      # 지연(sleep) 기능 사용
from machine import Pin          # GPIO 핀 제어 클래스
from machine import SoftI2C      # 소프트웨어 방식 I2C 통신
from ssd1306 import SSD1306_I2C  # OLED(SSD1306) 드라이버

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
# 2. OLED 설정
# ==========================================

# OLED는 I2C로 연결 (SDA=GPIO43, SCL=GPIO44)
i2c = SoftI2C(sda=Pin(43), scl=Pin(44))

# 가로 128, 세로 64 픽셀 OLED 객체 생성
oled = SSD1306_I2C(128, 64, i2c)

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

        # 측정에 성공했을 때만 OLED 갱신
        if distance_cm!=0:
            oled.fill(0)                                              # 화면 지우기
            oled.text("distance:"+str(round(distance_cm)),10,30)      # 반올림한 거리 표시
            oled.show()                                               # 화면에 반영

        time.sleep(0.1)


except KeyboardInterrupt:
    # Ctrl+C 로 프로그램 종료
    pass
