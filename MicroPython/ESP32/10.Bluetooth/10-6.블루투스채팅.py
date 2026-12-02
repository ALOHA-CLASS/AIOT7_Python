"""
==================================================
ESP32 MicroPython - 블루투스(BLE) 1:1 채팅 + OLED 표시
==================================================

[BLE(Bluetooth Low Energy)란?]
- 저전력으로 짧은 데이터를 주고받는 블루투스 방식
- ESP32는 Peripheral(주변 장치)로 이름을 알리고(광고) 연결을 기다리고,
  스마트폰 앱(Central)이 연결해서 메시지를 보냄
- BLE UART 서비스의 RX 특성에 글자를 쓰면(Write) ESP32가 받음
- 스마트폰 1대와 ESP32 1대가 연결되는 1:1 통신

[OLED(SSD1306)란?]
- 128 x 64 픽셀 크기의 흑백 디스플레이, I2C 통신(SDA, SCL)으로 연결
- 기본 폰트는 8x8 픽셀 영어/숫자 전용 (한글 출력 불가)
  → 한 줄에 16글자, 채팅 영역은 6줄
- oled.fill(0)으로 지우고 oled.text()로 그린 뒤 oled.show()로 화면에 반영

[프로그램 설명]
- 스마트폰 BLE 앱에서 보낸 텍스트 메시지를 ESP32가 받아
  1) 콘솔(시리얼)에 "[RX] 메시지" 로 출력
  2) OLED 화면에 "> 메시지" 로 표시 (최근 6줄, 오래된 줄은 위로 밀려남)
- OLED 첫 줄에 연결 상태 표시 : WAIT(연결 대기) / ONLINE(연결됨)
- 한글 메시지는 콘솔에는 그대로 출력되지만 OLED에는 "?" 로 표시됨
- OLED 가 연결되어 있지 않아도 콘솔 채팅은 정상 동작
- 받은 메시지에는 "OK" 로 응답 (앱에서 알림(Notify)을 켜면 확인 가능)

[BLE 콜백과 메인 루프를 나눈 이유]
- 수신 콜백(on_rx)은 BLE 이벤트 처리 중에 호출되므로 오래 걸리는 작업은 피해야 함
- OLED 그리기(I2C 통신)는 시간이 걸리므로 콜백에서는 메시지를 큐(리스트)에
  보관만 하고, 메인 루프에서 꺼내 출력과 화면 갱신을 수행

[사용 방법]
1. ESP32 에서 이 프로그램을 실행 (장치 이름 : aloha_01)
2. 스마트폰 BLE 앱(nRF Connect, Serial Bluetooth Terminal 등)에서
   'aloha_01' 에 연결
3. UART 서비스 RX 특성에 텍스트 메시지 전송
4. ESP32 콘솔과 OLED 화면에서 메시지 확인
   (BLE 는 한 번에 약 20바이트까지 전송되므로 긴 메시지는 나뉘어 도착할 수 있음)

[핀 정보]
- OLED SDA : GPIO 43
- OLED SCL : GPIO 44

[필요한 파일]
- ble_simple_peripheral.py, ble_advertising.py, ssd1306.py
  (ESP32 에 업로드되어 있어야 함)
==================================================
"""

import bluetooth,ble_simple_peripheral,time
from machine import Pin, SoftI2C     # OLED 연결용 핀 / 소프트웨어 I2C 통신
import ssd1306                   # OLED(SSD1306) 드라이버

# ==========================================
# 1. OLED 설정
# ==========================================

# OLED 크기 : 128 x 64 픽셀, 기본 폰트는 한 글자가 8 x 8 픽셀
OLED_WIDTH = 128
OLED_HEIGHT = 64

# 한 줄에 표시할 수 있는 글자 수 (128 / 8 = 16)
OLED_COLS = 16

# 채팅을 표시할 줄 수 (첫 줄은 제목, 나머지 6줄이 채팅 영역)
OLED_LINES = 6

# OLED 에 표시할 채팅 줄 목록 (가장 최근 6줄만 보관)
chat_lines = []

# OLED 초기화 (연결되지 않았으면 None 으로 두고 콘솔만 사용)
try:
    i2c = SoftI2C(sda=Pin(43), scl=Pin(44))

    oled = ssd1306.SSD1306_I2C(
        OLED_WIDTH,
        OLED_HEIGHT,
        i2c
    )

except Exception as e:
    oled = None
    print("OLED Not Found:", e)

# ==========================================
# 2. BLE 주변 장치 설정
# ==========================================

# ESP32 의 BLE 기능 객체 생성
ble = bluetooth.BLE()

# 'aloha_01' 이라는 이름으로 광고를 시작하는 BLE UART 주변 장치 생성
p = ble_simple_peripheral.BLESimplePeripheral(ble,name='aloha_01')

# 수신한 메시지를 메인 루프로 전달하기 위한 큐(리스트)
rx_queue = []

# 큐에 보관할 수 있는 최대 메시지 수 (메모리 부족 방지)
RX_QUEUE_MAX = 20

# ==========================================
# 3. OLED 출력 함수
# ==========================================

# OLED 기본 폰트가 지원하지 않는 글자(한글 등)를 "?" 로 바꾸는 함수
# - 영어, 숫자, 기호(ASCII 32 ~ 126)만 그대로 표시
def oled_clean(text):
    return "".join(
        ch if 32 <= ord(ch) < 127 else "?"
        for ch in text
    )


# 채팅 영역에 한 줄(또는 긴 문장)을 추가하는 함수 (화면은 oled_draw()에서 갱신)
# - 16글자를 넘으면 여러 줄로 나눔 (이어지는 줄은 앞에 공백 1칸)
# - 6줄을 넘으면 가장 오래된 줄부터 밀려남(스크롤)
def add_chat_line(text):
    global chat_lines

    text = oled_clean(text)

    while len(text) > OLED_COLS:
        chat_lines.append(text[:OLED_COLS])
        text = " " + text[OLED_COLS:]

    chat_lines.append(text)

    # 최근 6줄만 남김
    chat_lines = chat_lines[-OLED_LINES:]


# OLED 화면 전체를 다시 그리는 함수
# - 첫 줄 : 제목과 연결 상태 (WAIT / ONLINE)
# - 구분선 아래 : 최근 채팅 줄
def oled_draw():
    if oled is None:
        return

    try:
        oled.fill(0)

        # 연결 상태에 따라 제목 줄 표시
        if p.is_connected():
            oled.text("BLE CHAT ONLINE", 0, 0)
        else:
            oled.text("BLE CHAT WAIT", 0, 0)

        # 제목과 채팅 영역 구분선
        oled.hline(0, 10, OLED_WIDTH, 1)

        # 채팅 줄을 위에서부터 8픽셀 간격으로 출력
        for i, line in enumerate(chat_lines):
            oled.text(line, 0, 13 + i * 8)

        oled.show()

    except Exception as e:
        # OLED 오류가 채팅에 영향을 주지 않도록 출력만 함
        print("OLED Error:", e)

# ==========================================
# 4. 데이터 수신 처리
# ==========================================

# 스마트폰에서 메시지가 도착하면 자동으로 호출되는 콜백 함수
# - data : 수신한 데이터 (bytes)
# - 시간이 걸리는 출력 작업은 하지 않고 큐에 보관만 함
def on_rx(data):
    if len(rx_queue) < RX_QUEUE_MAX:
        rx_queue.append(data)

    # 스마트폰에 수신 확인 응답
    p.send("OK\n")

# 수신 콜백 함수 등록
p.on_write(on_rx)

# ==========================================
# 5. 메인 실행
# ==========================================

print("BLE 채팅 시작 : 'aloha_01' 에 연결하여 메시지를 보내세요")

# 이전 연결 상태 (상태가 바뀌었을 때만 화면을 갱신하기 위해 저장)
# - 시작 화면을 그리기 전에 먼저 저장해야 상태 변화를 놓치지 않음
last_connected = p.is_connected()

# 시작 안내를 OLED 에 표시
add_chat_line("Name:aloha_01")
add_chat_line("Send a message")
oled_draw()

try:
    while True:
        changed = False

        # 큐에 쌓인 메시지를 모두 꺼내서 처리
        while rx_queue:
            data = rx_queue.pop(0)

            # bytes → 문자열 변환 (해석할 수 없으면 원본 bytes 를 문자열로 표시)
            try:
                message = data.decode().strip()
            except Exception:
                message = str(data)

            # 빈 메시지(줄바꿈만 온 경우)는 무시
            if not message:
                continue

            # 콘솔에 수신 메시지 출력
            print("[RX]", message)

            # OLED 채팅 영역에 추가
            add_chat_line("> " + message)
            changed = True

        # 연결 상태가 바뀌었으면 제목 줄 갱신
        connected = p.is_connected()
        if connected != last_connected:
            last_connected = connected
            changed = True

            if connected:
                print("[연결됨]")
            else:
                print("[연결 끊김]")

        # 변경된 내용이 있을 때만 OLED 갱신 (I2C 통신 횟수 절약)
        if changed:
            oled_draw()

        time.sleep_ms(50)

except KeyboardInterrupt:
    print("프로그램을 종료합니다.")

    # OLED 에 종료 표시
    if oled is not None:
        oled.fill(0)
        oled.text("PROGRAM STOP", 0, 25)
        oled.show()
