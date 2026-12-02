"""
==================================================
ESP32 MicroPython - 블루투스(BLE)로 부저 제어
==================================================

[BLE(Bluetooth Low Energy)란?]
- 저전력으로 짧은 데이터를 주고받는 블루투스 방식
- ESP32는 Peripheral(주변 장치)로 이름을 알리고(광고) 연결을 기다리고,
  스마트폰 앱(Central)이 연결해서 명령을 보냄
- BLE UART 서비스의 RX 특성에 글자를 쓰면(Write) ESP32가 받음

[부저(PWM 부저)란?]
- 전기 신호로 소리를 내는 부품
- PWM 신호의 주파수(freq)가 소리의 높낮이(음높이)를 결정
  · 주파수가 높을수록 높은 소리, 낮을수록 낮은 소리
- duty(듀티비)가 0 이면 소리 OFF, 512 면 약 50%(소리 ON)
- 도레미파솔라시도 음계의 주파수(Hz)
  도 261 / 레 293 / 미 329 / 파 349 / 솔 392 / 라 440 / 시 493 / 높은 도 523

[프로그램 설명]
- 스마트폰 BLE 앱에서 보낸 텍스트 명령으로 부저의 음을 연주
- 음 명령을 받으면 0.5초 동안 소리를 내고 자동으로 꺼짐
- 소리가 나는 동안에도 BLE 수신을 놓치지 않도록
  time.sleep 대신 시간(ticks_ms)을 비교하는 방식으로 끝나는 시점을 확인
- 받은 명령과 결과를 콘솔에 출력하고, 스마트폰에도 응답

[사용 방법]
1. ESP32 에서 이 프로그램을 실행 (장치 이름 : aloha_01)
2. 스마트폰 BLE 앱(nRF Connect, Serial Bluetooth Terminal 등)에서
   'aloha_01' 에 연결
3. UART 서비스 RX 특성에 아래 명령을 문자(Text)로 전송

[명령어] (대소문자 구분 없음)
  DO(1) 도 / RE(2) 레 / MI(3) 미 / FA(4) 파
  SOL(5) 솔 / LA(6) 라 / SI(7) 시 / DO2(8) 높은 도
  OFF : 소리 끄기

[핀 정보]
- 부저 : GPIO 6 (PWM 출력)

[필요한 파일]
- ble_simple_peripheral.py, ble_advertising.py (ESP32 에 업로드되어 있어야 함)
==================================================
"""

import bluetooth,ble_simple_peripheral,time
from machine import Pin, PWM     # GPIO 핀 및 PWM 제어 클래스

# ==========================================
# 1. 부저 설정 (PWM)
# ==========================================

# GPIO 6번 핀에 부저 연결, 초기에는 소리 OFF(duty=0)
melody_buzzer = PWM(Pin(6, Pin.OUT), freq=100, duty=0)
melody_buzzer.duty(0)

# 음 이름 → 주파수(Hz)
NOTES = {
    "DO":  261,
    "RE":  293,
    "MI":  329,
    "FA":  349,
    "SOL": 392,
    "LA":  440,
    "SI":  493,
    "DO2": 523,
}

# 숫자 명령(1 ~ 8) → 음 이름
NUMBERS = {
    "1": "DO",
    "2": "RE",
    "3": "MI",
    "4": "FA",
    "5": "SOL",
    "6": "LA",
    "7": "SI",
    "8": "DO2",
}

# 한 음을 울리는 시간(ms)
NOTE_DURATION_MS = 500

# 현재 소리가 나고 있는지 여부와, 소리를 끌 시각(ms)
playing = False
note_end = 0

# ==========================================
# 2. BLE 주변 장치 설정
# ==========================================

# ESP32 의 BLE 기능 객체 생성
ble = bluetooth.BLE()

# 'aloha_01' 이라는 이름으로 광고를 시작하는 BLE UART 주변 장치 생성
p = ble_simple_peripheral.BLESimplePeripheral(ble,name='aloha_01')

# ==========================================
# 3. 부저 제어 함수
# ==========================================

# 지정한 주파수의 소리를 내기 시작하는 함수
# - 정해진 시간(NOTE_DURATION_MS)이 지나면 메인 루프에서 자동으로 끔
def play_note(frequency):
    global playing, note_end

    melody_buzzer.freq(frequency)    # 음높이 설정
    melody_buzzer.duty(512)          # 부저 ON

    playing = True
    note_end = time.ticks_add(time.ticks_ms(), NOTE_DURATION_MS)


# 소리를 끄는 함수
def stop_note():
    global playing

    melody_buzzer.duty(0)            # 부저 OFF
    playing = False

# ==========================================
# 4. 데이터 수신 처리
# ==========================================

# 스마트폰에서 명령이 도착하면 자동으로 호출되는 콜백 함수
# - data : 수신한 데이터 (bytes)
# - 음 이름(또는 숫자)이면 소리를 내고, OFF 이면 소리를 끔
def on_rx(data):

    # bytes → 문자열 변환 (해석할 수 없는 데이터는 무시)
    try:
        command = data.decode().strip().upper()
    except Exception:
        print("[RX] 해석할 수 없는 데이터:", data)
        return

    # 숫자 명령이면 음 이름으로 변경 (예: 1 → DO)
    name = NUMBERS.get(command, command)

    if name in NOTES:
        play_note(NOTES[name])
        print("[RX]", command, "→", name, NOTES[name], "Hz")
        p.send("OK:" + name + "\n")

    elif name == "OFF":
        stop_note()
        print("[RX] OFF → 부저 끔")
        p.send("OK:OFF\n")

    else:
        print("[RX] 알 수 없는 명령:", command)
        p.send("ERR\n")

# 수신 콜백 함수 등록
p.on_write(on_rx)

# ==========================================
# 5. 메인 실행
# ==========================================

print("BLE 부저 제어 시작 : 'aloha_01' 에 연결하세요")
print("명령어 : DO RE MI FA SOL LA SI DO2 (또는 1~8), OFF")

try:
    while True:
        # 소리가 나는 중이고 정해진 시간이 지났으면 부저 끄기
        if playing and time.ticks_diff(time.ticks_ms(), note_end) >= 0:
            stop_note()

        time.sleep_ms(10)

except KeyboardInterrupt:
    print("프로그램을 종료합니다.")

finally:
    # 종료할 때 부저를 끄고 PWM 자원 해제
    melody_buzzer.duty(0)
    melody_buzzer.deinit()
