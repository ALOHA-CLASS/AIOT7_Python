
from machine import Pin, PWM
import time

# ========================================
# 1. 모터 초기화
# ========================================

M1_motor = PWM(Pin(4), freq=10000, duty=0)
M2_motor = PWM(Pin(5), freq=10000, duty=0)
M3_motor = PWM(Pin(40), freq=10000, duty=0)
M4_motor = PWM(Pin(41), freq=10000, duty=0)

# 모든 모터를 리스트로 관리
motors = (M1_motor, M2_motor, M3_motor, M4_motor)

# ========================================
# 2. LED 초기화
# ========================================

green_led = Pin(42, Pin.OUT)
green_led.value(0)

# ========================================
# 3. 버튼 초기화
# ========================================

key1 = Pin(38, Pin.IN, Pin.PULL_UP)
key2 = Pin(39, Pin.IN, Pin.PULL_UP)

prev_state1 = key1.value()
prev_state2 = key2.value()

# ========================================
# 4. 모터 제어 함수
# ========================================

def motor_on():
    # 모든 모터 동작
    for motor in motors:
        motor.duty(500)

    green_led.value(1)
    print("ALL MOTORS ON")


def motor_off():
    # 모든 모터 정지
    for motor in motors:
        motor.duty(0)

    green_led.value(0)
    print("ALL MOTORS OFF")


# ========================================
# 5. 메인 실행
# ========================================

try:
    while True:

        current_state1 = key1.value()
        current_state2 = key2.value()

        # KEY1 버튼을 누르면 모든 모터 ON
        if prev_state1 == 1 and current_state1 == 0:
            motor_on()

        # KEY2 버튼을 누르면 모든 모터 OFF
        elif prev_state2 == 1 and current_state2 == 0:
            motor_off()

        # 이전 버튼 상태 업데이트
        prev_state1 = current_state1
        prev_state2 = current_state2

        time.sleep_ms(10)

except KeyboardInterrupt:
    print("코드를 종료합니다.")

finally:
    # 모든 모터 정지 및 자원 해제
    for motor in motors:
        motor.duty(0)
        motor.deinit()

    green_led.value(0)
    print("프로그램 종료")
