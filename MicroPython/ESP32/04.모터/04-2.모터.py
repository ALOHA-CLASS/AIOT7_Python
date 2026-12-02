from machine import Pin,PWM     # machine 모듈로부터 Pin과 PWM 클래스를 가져옴
import time                     # time 모듈을 가져옴, 지연(sleep) 기능 사용 가능

M1_motor = PWM(Pin(4), freq = 10000 ,duty=0)        # 4번 핀은 M1번 모터
M2_motor = PWM(Pin(5), freq = 10000 ,duty=0)        # 5번 핀은 M2번 모터
M3_motor = PWM(Pin(40), freq = 10000 ,duty=0)       # 40번 핀은 M3번 모터
M4_motor = PWM(Pin(41), freq = 10000 ,duty=0)       # 41번 핀은 M4번 모터

try:
    while True:
        M1_motor.duty(0)
        M2_motor.duty(0)
        M3_motor.duty(0)
        M4_motor.duty(0)
        print("0")
        time.sleep(3)
        
        M1_motor.duty(500)
        M2_motor.duty(500)
        M3_motor.duty(500)
        M4_motor.duty(500)
        print("500")
        time.sleep(1)
        
        M1_motor.duty(1023)
        M2_motor.duty(1023)
        M3_motor.duty(1023)
        M4_motor.duty(1023)
        print("1023")
        time.sleep(1)

        M1_motor.duty(0)
        M2_motor.duty(0)
        M3_motor.duty(0)
        M4_motor.duty(0)
        print("0")
        time.sleep(3)

except KeyboardInterrupt:
    M1_motor.deinit()
    M2_motor.deinit()
    M3_motor.deinit()
    M4_motor.deinit()
    print("코드를 종료합니다.")


