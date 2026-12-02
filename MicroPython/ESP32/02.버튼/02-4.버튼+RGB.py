from machine import Pin   # machine 모듈로부터 Pin 클래스를 가져옴
import time               # time 모듈을 가져옴, 지연(sleep) 기능 사용 가능

key1 = Pin(38, Pin.IN, Pin.PULL_UP)   # 버튼 핀 설정, 내부 풀업 저항 사용
prev_state1 = key1.value()            # 이전 버튼 상태 저장
key2 = Pin(39, Pin.IN, Pin.PULL_UP)   # 버튼 핀 설정, 내부 풀업 저항 사용
prev_state2 = key2.value()            # 이전 버튼 상태 저장

LED_RED = Pin(21, Pin.OUT)             # 빨간 LED 제어 핀 설정
LED_GREEN = Pin(47, Pin.OUT)
LED_BLUE = Pin(48, Pin.OUT)
leds = (LED_RED, LED_GREEN, LED_BLUE)
color_index = -1
for led in leds:
    led.value(0)

# 버튼1 처리 함수
def get_key1():
    global prev_state1
    current_state = key1.value() 
    if current_state != prev_state1:
        prev_state1 = current_state
        if current_state == 0:
            return 1
    else:
        return 0

# 버튼2 처리 함수
def get_key2():
    global prev_state2
    current_state = key2.value() 
    if current_state != prev_state2:
        prev_state2 = current_state
        if current_state == 0:
            return 1
    else:
        return 0

while True:
    if get_key1():
        print("key1 click")
        color_index = (color_index + 1) % 3
        for index, led in enumerate(leds):
            led.value(1 if index == color_index else 0)
        time.sleep(0.1)
    
    if get_key2():
        print("key2 click")
        for led in leds:
            led.value(0)
        color_index = -1
        time.sleep(0.1)

