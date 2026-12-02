from machine import Pin,PWM     # machine 모듈로부터 Pin과 PWM 클래스를 가져옴
import time                     # time 모듈을 가져옴, 지연(sleep) 기능 사용 가능

# PWM(Pin, freq, duty) : PWM 출력 핀 객체 생성
# - Pin, freq, duty를 통해 PWM 객체를 생성하고 출력을 제어할 수 있음
# Pin: 제어할 핀 번호
# freq: PWM 주파수(Hz) (범위 : 1 ~ 40,000,000, 권장: 1000)
# duty: 듀티 사이클(0~1023)
M1_motor = PWM(Pin(4), freq = 10000 ,duty=0)  # 4번 핀은 M1번 모터

try:
    while True:
        time.sleep(1)
        M1_motor.duty(800)
        time.sleep(1)
        M1_motor.duty(1023)
        print("Duty set to 1023")
        M1_motor.duty(0)
        print("Duty set to 0")
        time.sleep(1)

except KeyboardInterrupt:
    M1_motor.deinit()
    print("코드를 종료합니다.")

