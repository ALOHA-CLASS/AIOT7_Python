"""
==================================================
ESP32 MicroPython - 블루투스(BLE)로 모터 제어
==================================================

[BLE(Bluetooth Low Energy)란?]
- 저전력으로 짧은 데이터를 주고받는 블루투스 방식
- ESP32는 Peripheral(주변 장치)로 이름을 알리고(광고) 연결을 기다리고,
  스마트폰 앱(Central)이 연결해서 명령을 보냄
- BLE UART 서비스의 RX 특성에 글자를 쓰면(Write) ESP32가 받음

[PWM 모터 제어란?]
- PWM(Pulse Width Modulation)은 신호가 켜져 있는 비율(duty)을 조절하여
  모터에 공급되는 평균 전력을 바꾸는 방식
- duty 범위는 0 ~ 1023 (0 : 정지, 1023 : 최대 속도)
- 이 예제에서는 속도를 0 ~ 100(%)로 입력받아 duty 로 변환
  duty = 속도(%) x 1023 / 100
- 보드에는 모터 4개(M1 ~ M4)가 연결되어 있음 (드론의 프로펠러 모터)

[프로그램 설명]
- 스마트폰 BLE 앱에서 보낸 텍스트 명령으로 모터를 켜고 끄고 속도를 조절
- 모터가 동작하는 동안 초록 LED(GPIO 42)를 켜서 상태를 표시
- 안전을 위해 블루투스 연결이 끊어지면 모터를 자동으로 정지
- 받은 명령과 결과를 콘솔에 출력하고, 스마트폰에도 응답

[사용 방법]
1. 프로펠러가 달려 있다면 반드시 분리하고 실행
2. ESP32 에서 이 프로그램을 실행 (장치 이름 : aloha_01)
3. 스마트폰 BLE 앱(nRF Connect, Serial Bluetooth Terminal 등)에서
   'aloha_01' 에 연결
4. UART 서비스 RX 특성에 아래 명령을 문자(Text)로 전송

[명령어] (대소문자 구분 없음)
  ON         : 모터 4개 모두 현재 속도로 회전
  OFF        : 모터 모두 정지
  M1 ~ M4    : 해당 번호의 모터만 현재 속도로 회전 (나머지는 정지)
  SPEED 70   : 속도를 70%로 설정 (0 ~ 100, 동작 중이면 바로 반영)

[핀 정보]
- 모터 M1 : GPIO 4  / 모터 M2 : GPIO 5
- 모터 M3 : GPIO 40 / 모터 M4 : GPIO 41
- 초록 LED : GPIO 42

[필요한 파일]
- ble_simple_peripheral.py, ble_advertising.py (ESP32 에 업로드되어 있어야 함)
==================================================
"""

import bluetooth,ble_simple_peripheral,time
from machine import Pin, PWM     # GPIO 핀 및 PWM 제어 클래스

# ==========================================
# 1. 모터 및 LED 설정
# ==========================================

# 모터 4개를 PWM 출력으로 설정 (주파수 10kHz, 처음에는 정지)
M1_motor = PWM(Pin(4), freq=10000, duty=0)
M2_motor = PWM(Pin(5), freq=10000, duty=0)
M3_motor = PWM(Pin(40), freq=10000, duty=0)
M4_motor = PWM(Pin(41), freq=10000, duty=0)

# 모터를 리스트로 관리 (인덱스 0 ~ 3 → M1 ~ M4)
motors = (M1_motor, M2_motor, M3_motor, M4_motor)

# 모터 동작 상태를 표시하는 초록 LED
green_led = Pin(42, Pin.OUT)
green_led.value(0)

# 현재 설정된 속도(%)와 동작 중인 모터 목록(인덱스, 비어 있으면 정지)
speed = 50
running = []

# ==========================================
# 2. BLE 주변 장치 설정
# ==========================================

# ESP32 의 BLE 기능 객체 생성
ble = bluetooth.BLE()

# 'aloha_01' 이라는 이름으로 광고를 시작하는 BLE UART 주변 장치 생성
p = ble_simple_peripheral.BLESimplePeripheral(ble,name='aloha_01')

# ==========================================
# 3. 모터 제어 함수
# ==========================================

# 현재 속도(%)를 PWM duty(0 ~ 1023) 값으로 변환하는 함수
def speed_to_duty():
    return speed * 1023 // 100


# 지정한 모터들만 현재 속도로 회전시키고 나머지는 정지하는 함수
# - indexes : 회전시킬 모터 번호 목록 (0 ~ 3), 비어 있으면 모두 정지
def motor_run(indexes):
    global running

    running = list(indexes)

    for i in range(len(motors)):
        if i in running:
            motors[i].duty(speed_to_duty())
        else:
            motors[i].duty(0)

    # 하나라도 동작 중이면 초록 LED ON
    green_led.value(1 if running else 0)


# 모든 모터를 정지하는 함수
def motor_stop():
    motor_run([])

# ==========================================
# 4. 데이터 수신 처리
# ==========================================

# 스마트폰에서 명령이 도착하면 자동으로 호출되는 콜백 함수
# - data : 수신한 데이터 (bytes)
# - ON / OFF / M1~M4 / SPEED n 명령을 해석하여 모터를 제어
def on_rx(data):
    global speed

    # bytes → 문자열 변환 (해석할 수 없는 데이터는 무시)
    try:
        command = data.decode().strip().upper()
    except Exception:
        print("[RX] 해석할 수 없는 데이터:", data)
        return

    # 공백을 기준으로 나누기 (예: "SPEED 70" → ["SPEED", "70"])
    parts = command.split()

    if command == "ON":
        motor_run(range(len(motors)))
        print("[RX] ON → 모든 모터 회전, 속도 {}%".format(speed))
        p.send("OK:ON\n")

    elif command == "OFF":
        motor_stop()
        print("[RX] OFF → 모든 모터 정지")
        p.send("OK:OFF\n")

    elif command in ("M1", "M2", "M3", "M4"):
        # "M3" → 숫자 3 → 인덱스 2
        index = int(command[1]) - 1
        motor_run([index])
        print("[RX]", command, "→ 회전, 속도 {}%".format(speed))
        p.send("OK:" + command + "\n")

    elif len(parts) == 2 and parts[0] == "SPEED" and parts[1].isdigit():
        # 속도는 0 ~ 100 범위로 제한
        speed = min(100, int(parts[1]))

        # 동작 중인 모터가 있으면 새 속도를 바로 적용
        motor_run(running)

        print("[RX] 속도 →", speed, "%")
        p.send("OK:SPEED " + str(speed) + "\n")

    else:
        print("[RX] 알 수 없는 명령:", command)
        p.send("ERR\n")

# 수신 콜백 함수 등록
p.on_write(on_rx)

# ==========================================
# 5. 메인 실행
# ==========================================

print("BLE 모터 제어 시작 : 'aloha_01' 에 연결하세요")
print("명령어 : ON OFF M1 M2 M3 M4 SPEED 0~100")

try:
    while True:
        # 안전 기능 : 모터가 도는 중에 블루투스 연결이 끊어지면 정지
        if running and not p.is_connected():
            motor_stop()
            print("연결이 끊어져 모터를 정지했습니다.")

        time.sleep_ms(100)

except KeyboardInterrupt:
    print("프로그램을 종료합니다.")

finally:
    # 종료할 때 모든 모터를 정지하고 PWM 자원 해제
    for motor in motors:
        motor.duty(0)
        motor.deinit()

    green_led.value(0)
