from machine import Pin,PWM     # machine 모듈로부터 Pin과 PWM 클래스를 가져옴
import time                     # time 모듈을 가져옴, 지연(sleep) 기능 사용 가능

M1_motor = PWM(Pin(4), freq = 10000 ,duty=0)        # 4번 핀은 M1번 모터
M2_motor = PWM(Pin(5), freq = 10000 ,duty=0)        # 5번 핀은 M2번 모터
M3_motor = PWM(Pin(40), freq = 10000 ,duty=0)       # 40번 핀은 M3번 모터
M4_motor = PWM(Pin(41), freq = 10000 ,duty=0)       # 41번 핀은 M4번 모터

motors = (M1_motor, M2_motor, M3_motor, M4_motor)
key1 = Pin(38, Pin.IN, Pin.PULL_UP)
key2 = Pin(39, Pin.IN, Pin.PULL_UP)
prev_state1 = key1.value()
prev_state2 = key2.value()

try:
    while True:
        current_state1 = key1.value()
        current_state2 = key2.value()

        if prev_state1 == 1 and current_state1 == 0:
            for motor in motors:
                motor.duty(500)
            print("motor ON")

        if prev_state2 == 1 and current_state2 == 0:
            for motor in motors:
                motor.duty(0)
            print("motor OFF")

        prev_state1 = current_state1
        prev_state2 = current_state2
        time.sleep_ms(10)

except KeyboardInterrupt:
    print("코드를 종료합니다.")
finally:
    for motor in motors:
        motor.duty(0)
        motor.deinit()
