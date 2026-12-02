"""
==================================================
ESP32 MicroPython - 블루투스(BLE)로 RGB LED 제어
==================================================

[BLE(Bluetooth Low Energy)란?]
- 저전력으로 짧은 데이터를 주고받는 블루투스 방식
- ESP32는 Peripheral(주변 장치)로 이름을 알리고(광고) 연결을 기다리고,
  스마트폰 앱(Central)이 연결해서 명령을 보냄
- BLE UART 서비스의 RX 특성에 글자를 쓰면(Write) ESP32가 받고,
  TX 특성의 알림(Notify)으로 ESP32가 스마트폰에 응답을 보낼 수 있음

[RGB LED란?]
- 빨강(Red), 초록(Green), 파랑(Blue) LED 3개가 하나로 합쳐진 부품
- 각 색을 켜고 끄는 조합으로 여러 색을 만들 수 있음
  빨강+초록 = 노랑 / 초록+파랑 = 청록 / 빨강+파랑 = 자홍 / 모두 켜기 = 흰색

[프로그램 설명]
- 스마트폰 BLE 앱에서 보낸 텍스트 명령으로 RGB LED 색을 바꿈
- 받은 명령과 결과를 콘솔에 출력하고, 스마트폰에도 "OK:색이름" 으로 응답
- 대소문자 구분 없음 (red, RED, Red 모두 가능)

[사용 방법]
1. ESP32 에서 이 프로그램을 실행 (장치 이름 : aloha_01)
2. 스마트폰 BLE 앱(nRF Connect, Serial Bluetooth Terminal 등)에서
   'aloha_01' 에 연결
3. UART 서비스 RX 특성에 아래 명령을 문자(Text)로 전송

[명령어]
  RED(R)      : 빨강        GREEN(G)   : 초록       BLUE(B)  : 파랑
  YELLOW(Y)   : 노랑        CYAN(C)    : 청록       MAGENTA(M): 자홍
  WHITE(W, ON): 흰색        OFF        : 모두 끄기

[핀 정보]
- RED LED   : GPIO 21
- GREEN LED : GPIO 47
- BLUE LED  : GPIO 48

[필요한 파일]
- ble_simple_peripheral.py, ble_advertising.py (ESP32 에 업로드되어 있어야 함)
==================================================
"""

import bluetooth,ble_simple_peripheral,time
from machine import Pin          # GPIO 핀 제어 클래스

# ==========================================
# 1. RGB LED 설정
# ==========================================

# 각 색상 LED를 디지털 출력 핀으로 설정 (on/off 제어)
LED_RED = Pin(21, Pin.OUT)
LED_GREEN = Pin(47, Pin.OUT)
LED_BLUE = Pin(48, Pin.OUT)

# 색 이름 → (빨강, 초록, 파랑) 켜짐 여부 (1: 켜기, 0: 끄기)
COLORS = {
    "RED":     (1, 0, 0),
    "GREEN":   (0, 1, 0),
    "BLUE":    (0, 0, 1),
    "YELLOW":  (1, 1, 0),
    "CYAN":    (0, 1, 1),
    "MAGENTA": (1, 0, 1),
    "WHITE":   (1, 1, 1),
    "OFF":     (0, 0, 0),
}

# 짧게 입력할 수 있는 별칭 → 정식 색 이름
ALIASES = {
    "R": "RED",
    "G": "GREEN",
    "B": "BLUE",
    "Y": "YELLOW",
    "C": "CYAN",
    "M": "MAGENTA",
    "W": "WHITE",
    "ON": "WHITE",
}

# ==========================================
# 2. BLE 주변 장치 설정
# ==========================================

# ESP32 의 BLE 기능 객체 생성
ble = bluetooth.BLE()

# 'aloha_01' 이라는 이름으로 광고를 시작하는 BLE UART 주변 장치 생성
p = ble_simple_peripheral.BLESimplePeripheral(ble,name='aloha_01')

# ==========================================
# 3. LED 제어 함수
# ==========================================

# 빨강, 초록, 파랑 LED 의 켜짐/꺼짐을 한 번에 설정하는 함수
# - red, green, blue : 1 이면 켜기, 0 이면 끄기
def set_led(red, green, blue):
    LED_RED.value(red)
    LED_GREEN.value(green)
    LED_BLUE.value(blue)

# ==========================================
# 4. 데이터 수신 처리
# ==========================================

# 스마트폰에서 명령이 도착하면 자동으로 호출되는 콜백 함수
# - data : 수신한 데이터 (bytes)
# - 글자로 바꾸고 공백 제거 + 대문자 변환 후 색 이름으로 LED 를 제어
def on_rx(data):

    # bytes → 문자열 변환 (한글 등 해석할 수 없는 데이터는 무시)
    try:
        command = data.decode().strip().upper()
    except Exception:
        print("[RX] 해석할 수 없는 데이터:", data)
        return

    # 별칭이면 정식 이름으로 변경 (예: R → RED)
    name = ALIASES.get(command, command)

    # 등록된 색 이름이면 LED 제어
    if name in COLORS:
        red, green, blue = COLORS[name]
        set_led(red, green, blue)
        print("[RX]", command, "→ LED", name)

        # 스마트폰에 처리 결과 응답 (앱에서 알림(Notify)을 켜면 확인 가능)
        p.send("OK:" + name + "\n")
    else:
        print("[RX] 알 수 없는 명령:", command)
        p.send("ERR\n")

# 수신 콜백 함수 등록
p.on_write(on_rx)

# ==========================================
# 5. 메인 실행
# ==========================================

# 시작할 때 LED 모두 끄기
set_led(0, 0, 0)

print("BLE RGB LED 제어 시작 : 'aloha_01' 에 연결하세요")
print("명령어 : RED GREEN BLUE YELLOW CYAN MAGENTA WHITE OFF")

try:
    # BLE 수신은 콜백으로 처리되므로 메인 루프는 대기만 함
    while True:
        time.sleep_ms(100)

except KeyboardInterrupt:
    # Ctrl+C 로 종료할 때 LED 끄기
    set_led(0, 0, 0)
    print("프로그램을 종료합니다.")
