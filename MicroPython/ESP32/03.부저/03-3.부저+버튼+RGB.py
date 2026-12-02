from machine import Pin, PWM      # machine 모듈로부터 Pin과 PWM 클래스를 가져옴
import time                       # time 모듈을 가져옴, 지연(sleep) 기능 사용 가능

# PWM(Pin, freq, duty) : PWM 객체 생성 
# - freq로 음의 높이를, duty로 부저 출력을 설정
# - duty는 0~1023 범위에서 설정 가능, 0이면 부저 꺼짐
melody_buzzer = PWM(Pin(6, Pin.OUT), freq=100, duty=0)
melody_buzzer.duty(0)  

LED_RED = Pin(21, Pin.OUT)
LED_GREEN = Pin(47, Pin.OUT)
LED_BLUE = Pin(48, Pin.OUT)
leds = (LED_RED, LED_GREEN, LED_BLUE)
for led in leds:
    led.value(0)

frequency_list = [261,293,329,349,392,440,493,523]    # 도, 레, 미, 파, 솔, 라, 시, 도 음계 주파수 리스트

key1 = Pin(38, Pin.IN, Pin.PULL_UP)
key2 = Pin(39, Pin.IN, Pin.PULL_UP)
prev_state1 = key1.value()
prev_state2 = key2.value()
playing = False
note_index = 0
color_index = 0
note_started = time.ticks_ms()

# 프로그램 종료 시 RGB와 부저를 끄고 PWM 객체를 해제
try:
    while True:
        current_state1 = key1.value()
        current_state2 = key2.value()

        if prev_state1 == 1 and current_state1 == 0:
            playing = True
            note_index = 0
            color_index = 0
            melody_buzzer.freq(frequency_list[note_index])
            melody_buzzer.duty(512)
            note_started = time.ticks_ms()

        if prev_state2 == 1 and current_state2 == 0:
            playing = False
            melody_buzzer.duty(0)

        prev_state1 = current_state1
        prev_state2 = current_state2

        if playing and time.ticks_diff(time.ticks_ms(), note_started) >= 500:
            note_index = (note_index + 1) % len(frequency_list)
            color_index = (color_index + 1) % len(leds)
            melody_buzzer.freq(frequency_list[note_index])
            note_started = time.ticks_ms()

        for index, led in enumerate(leds):
            led.value(1 if playing and index == color_index else 0)

        time.sleep_ms(10)
finally:
    for led in leds:
        led.value(0)
    melody_buzzer.duty(0)                           # 부저를 끔
    melody_buzzer.deinit()                          # PWM 객체 해제
