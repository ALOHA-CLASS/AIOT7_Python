from machine import Pin   # machine 모듈로부터 Pin 클래스를 가져옴
import time               # time 모듈을 가져옴, 지연(sleep) 기능 사용 가능

LED_RED = Pin(21,Pin.OUT)     # 빨간 LED를 제어하기 위한 Pin 객체 생성
LED_GREEN = Pin(47,Pin.OUT)   # 초록 LED를 제어하기 위한 Pin 객체 생성
LED_BLUE = Pin(48,Pin.OUT)    # 파란 LED를 제어하기 위한 Pin 객체 생성

while True:
    LED_RED.value(1)           # 빨간 LED 켜기
    LED_GREEN.value(0)         # 초록 LED 끄기
    LED_BLUE.value(0)          # 파란 LED 끄기
    time.sleep(1.0)            # 1초 대기
    
    LED_RED.value(0)           # 빨간 LED 끄기
    LED_GREEN.value(1)         # 초록 LED 켜기
    LED_BLUE.value(0)          # 파란 LED 끄기
    time.sleep(1.0)            # 1초 대기
    
    LED_RED.value(0)           # 빨간 LED 끄기
    LED_GREEN.value(0)         # 초록 LED 끄기
    LED_BLUE.value(1)          # 파란 LED 켜기
    time.sleep(1.0)            # 1초 대기
    
