from machine import Pin,PWM     # machine 모듈로부터 Pin과 PWM 클래스를 가져옴
# PWM(Pulse Width Modulation)으로 LED 밝기 제어 가능
'''
    PMW이란?
    : PWM(Pulse Width Modulation)은 펄스 신호의 듀티 사이클을 조절하여 전력 공급을 제어하는 방식입니다. 
      이를 통해 LED의 밝기나 모터의 속도 등을 제어할 수 있습니다.
'''
import time                     # time 모듈로부터 sleep 기능 사용 가능

# PWM(Pin, freq, duty) : PWM 객체 생성 
# - Pin, freq, duty를 통해 PWM 객체를 생성하고 LED 밝기를 제어할 수 있음
# Pin: 제어할 핀 번호
# freq: PWM 주파수(Hz) (범위 : 1 ~ 40,000,000, 권장: 1000)
# duty: 듀티 사이클(0~1023)
LED_RED = PWM(Pin(21),freq=1000,duty=0)
LED_GREEN = PWM(Pin(47),freq=1000,duty=0)
LED_BLUE = PWM(Pin(48),freq=1000,duty=0)

while True:
    # duty(값)으로 LED 밝기 조절, 값 범위: 0(꺼짐) ~ 1023(최대 밝기)
    # 0~1023 범위인 이유 : ESP32의 PWM은 10비트 해상도를 가지므로 2^10 = 1024 단계로 밝기 조절 가능
    LED_RED.duty(0)              # 빨간 LED 끄기
    time.sleep(1.0)              # 1초 대기
    
    LED_RED.duty(400)            # 빨간 LED 밝기 400으로 설정
    time.sleep(1.0)              # 1초 대기
    
    LED_RED.duty(800)            # 빨간 LED 밝기 800으로 설정
    time.sleep(1.0)              # 1초 대기
    
    LED_RED.duty(1023)           # 빨간 LED 밝기 최대(1023)로 설정
    time.sleep(1.0)              # 1초 대기

