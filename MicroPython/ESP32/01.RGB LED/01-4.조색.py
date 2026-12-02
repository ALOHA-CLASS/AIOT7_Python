'''
    조색(RGB LED 색상 조합)
    : RGB LED의 빨강, 초록, 파랑 LED 밝기를 조절하여 다양한 색상을 표현
      각 색상의 밝기 값은 0(꺼짐) ~ 1023(최대 밝기) 범위
'''
from machine import Pin,PWM     # machine 모듈로부터 Pin과 PWM 클래스를 가져옴     
import time                     # time 모듈로부터 sleep 기능 사용 가능

# PWM(Pin, freq, duty) : PWM 객체 생성 
# - Pin, freq, duty를 통해 PWM 객체를 생성하고 LED 밝기를 제어할 수 있음
# Pin: 제어할 핀 번호
# freq: PWM 주파수(Hz) (범위 : 1 ~ 40,000,000, 권장: 1000)
# duty: 듀티 사이클(0~1023)
LED_RED = PWM(Pin(21),freq=1000,duty=0)
LED_GREEN = PWM(Pin(47),freq=1000,duty=0)
LED_BLUE = PWM(Pin(48),freq=1000,duty=0)

# 무지개 색상 조합 리스트
rainbow_colors = [      
    (1023, 0, 0),           # 빨강
    (1023, 200, 0),         # 주황
    (1023, 400, 0),         # 노랑
    (0, 1023, 0),           # 초록
    (0, 0, 1023),           # 파랑
    (200, 0, 1023),         # 보라
    (400, 0, 1023),         # 남색
]

while True:
    # 무지개색 반복해보기
    for color in rainbow_colors:
        LED_RED.duty(color[0])
        LED_GREEN.duty(color[1])
        LED_BLUE.duty(color[2])
        time.sleep(1.0)