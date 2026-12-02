
from machine import Pin, PWM
import time

# =====================================
# 1. 부저 설정
# =====================================
melody_buzzer = PWM(Pin(6, Pin.OUT), freq=100, duty=0)
melody_buzzer.duty(0)

# =====================================
# 2. RGB LED 설정
# =====================================
LED_RED = Pin(21, Pin.OUT)
LED_GREEN = Pin(47, Pin.OUT)
LED_BLUE = Pin(48, Pin.OUT)

leds = (LED_RED, LED_GREEN, LED_BLUE)

for led in leds:
    led.value(0)

# =====================================
# 3. 징글벨 악보
# =====================================
# 음계 주파수
C4 = 262
D4 = 294
E4 = 330
F4 = 349
G4 = 392
A4 = 440
B4 = 494
C5 = 523

# (음계, 재생 시간 ms)
# 0은 쉼표
melody = [
    (E4, 250), (E4, 250), (E4, 500),
    (E4, 250), (E4, 250), (E4, 500),

    (E4, 250), (G4, 250), (C4, 375), (D4, 125),
    (E4, 1000),

    (F4, 250), (F4, 250), (F4, 375), (F4, 125),
    (F4, 250), (E4, 250), (E4, 250), (E4, 125),
    (E4, 125),

    (E4, 250), (D4, 250), (D4, 250), (E4, 250),
    (D4, 500), (G4, 500),

    (E4, 250), (E4, 250), (E4, 500),
    (E4, 250), (E4, 250), (E4, 500),

    (E4, 250), (G4, 250), (C4, 375), (D4, 125),
    (E4, 1000),

    (F4, 250), (F4, 250), (F4, 375), (F4, 125),
    (F4, 250), (E4, 250), (E4, 250), (E4, 125),
    (E4, 125),

    (G4, 250), (G4, 250), (F4, 250), (D4, 250),
    (C4, 1000)
]

# =====================================
# 4. 버튼 설정
# =====================================
key1 = Pin(38, Pin.IN, Pin.PULL_UP)
key2 = Pin(39, Pin.IN, Pin.PULL_UP)

prev_state1 = key1.value()
prev_state2 = key2.value()

# =====================================
# 5. 재생 상태 변수
# =====================================
playing = False
note_index = 0
color_index = 0
note_started = time.ticks_ms()

# =====================================
# 6. 메인 프로그램
# =====================================
try:
    while True:

        current_state1 = key1.value()
        current_state2 = key2.value()

        # 버튼 1 : 징글벨 재생
        if prev_state1 == 1 and current_state1 == 0:
            playing = True
            note_index = 0
            color_index = 0

            melody_buzzer.freq(melody[note_index][0])
            melody_buzzer.duty(512)

            note_started = time.ticks_ms()

        # 버튼 2 : 재생 중지
        if prev_state2 == 1 and current_state2 == 0:
            playing = False
            melody_buzzer.duty(0)

        prev_state1 = current_state1
        prev_state2 = current_state2

        # 음표 재생 시간 확인
        if playing:
            note, duration = melody[note_index]

            if time.ticks_diff(time.ticks_ms(), note_started) >= duration:

                note_index += 1

                # 악보가 끝나면 처음부터 반복
                if note_index >= len(melody):
                    note_index = 0

                note, duration = melody[note_index]

                # 쉼표 처리
                if note == 0:
                    melody_buzzer.duty(0)
                else:
                    melody_buzzer.freq(note)
                    melody_buzzer.duty(512)

                # RGB LED 색상 변경
                color_index = (color_index + 1) % len(leds)

                note_started = time.ticks_ms()

        # RGB LED 출력
        for index, led in enumerate(leds):
            led.value(
                1 if playing and index == color_index else 0
            )

        time.sleep_ms(10)

finally:
    # 모든 LED 끄기
    for led in leds:
        led.value(0)

    # 부저 끄기 및 PWM 해제
    melody_buzzer.duty(0)
    melody_buzzer.deinit()
