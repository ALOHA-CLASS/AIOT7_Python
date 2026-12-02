"""
==================================================
ESP32 MicroPython - 조도센서 + RGB LED (자동 조명)
==================================================

[조도센서란?]
- 주변 빛의 밝기(조도)를 측정하는 센서
- CdS(황화카드뮴) 소자는 빛을 많이 받을수록 저항값이 낮아지는
  광가변저항(포토레지스터)
- 저항 변화를 전압으로 바꿔 ESP32의 ADC(0 ~ 4095)로 읽음
- 이 보드에서는 어두울수록 값이 작고, 밝을수록 값이 커짐

[임계값(Threshold)이란?]
- 어떤 동작을 할지 말지 판단하는 기준이 되는 값
- 센서 값이 임계값보다 작으면 "어두움", 크면 "밝음"으로 판단
- 주변 환경에 따라 적절한 값이 다르므로 5-1 예제로 먼저 측정해서 조정

[프로그램 설명]
- 조도센서 값을 0.5초마다 읽어서 콘솔에 출력
- 값이 500 미만(어두움) → RGB LED 3색을 모두 켜서 흰색 조명 ON
- 값이 500 이상(밝음)  → RGB LED 모두 OFF
- 가로등, 자동 야간 조명의 기본 원리

[핀 정보]
- 조도센서 : GPIO 8  (ADC 입력)
- RED LED  : GPIO 21
- GREEN LED: GPIO 47
- BLUE LED : GPIO 48
==================================================
"""

from machine import Pin          # GPIO 핀 제어 클래스
from machine import ADC          # 아날로그 값을 읽는 ADC 클래스
import time                      # 지연(sleep) 기능 사용

# ==========================================
# 1. 조도센서(ADC) 설정
# ==========================================

# GPIO 8번 핀을 ADC 입력으로 사용
cds_sensor = ADC(Pin(8))

# 11dB 감쇠 설정 : 약 0 ~ 3.3V 범위를 측정
cds_sensor.atten(ADC.ATTN_11DB)

# ==========================================
# 2. RGB LED 설정
# ==========================================

# 각 색상 LED를 디지털 출력 핀으로 설정 (on/off 제어)
LED_RED = Pin(21, Pin.OUT)
LED_GREEN = Pin(47, Pin.OUT)
LED_BLUE = Pin(48, Pin.OUT)

# 어두움 판단 기준값 (이 값보다 작으면 어두운 것으로 판단)
DARK_THRESHOLD = 500

# ==========================================
# 3. 메인 실행
# ==========================================

while True:
    # ADC 값 읽기 (0 ~ 4095)
    cds_value = cds_sensor.read()
    print(cds_value)

    if cds_value < DARK_THRESHOLD:
        # 어두우면 RGB LED 모두 켜기 (흰색)
        LED_RED.on()
        LED_GREEN.on()
        LED_BLUE.on()
    else:
        # 밝으면 RGB LED 모두 끄기
        LED_RED.off()
        LED_GREEN.off()
        LED_BLUE.off()

    # 0.5초 대기 후 다시 측정
    time.sleep(0.5)
