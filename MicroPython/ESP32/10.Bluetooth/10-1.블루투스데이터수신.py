"""
==================================================
ESP32 MicroPython - 블루투스(BLE) 데이터 수신
==================================================

[BLE(Bluetooth Low Energy)란?]
- 저전력으로 짧은 데이터를 주고받는 블루투스 방식
- 스마트워치, 무선 이어폰 케이스, IoT 센서 등에 널리 사용
- 역할 구분
  · Central    (중앙 장치)   : 스마트폰처럼 장치를 찾아 연결하는 쪽
  · Peripheral (주변 장치)   : ESP32처럼 자기 이름을 알리고(광고) 연결을 기다리는 쪽
- 이 예제에서 ESP32는 Peripheral, 스마트폰 앱은 Central

[BLE UART 서비스(Nordic UART Service)란?]
- BLE 로 "시리얼 통신처럼" 글자/바이트를 주고받게 해 주는 표준처럼 쓰이는 서비스
- 서비스 UUID : 6E400001-B5A3-F393-E0A9-E50E24DCCA9E
  · RX 특성(6E400002...) : 스마트폰 → ESP32 로 데이터를 "쓰기(Write)"
  · TX 특성(6E400003...) : ESP32 → 스마트폰 으로 데이터를 "알림(Notify)"
- 한 번에 보낼 수 있는 데이터는 기본 약 20바이트

[사용 방법]
1. ESP32 에서 이 프로그램을 실행 (장치 이름 : aloha_01)
2. 스마트폰에서 BLE 앱 실행 (예: nRF Connect, LightBlue,
   Serial Bluetooth Terminal 의 BLE 모드)
3. 'aloha_01' 을 찾아 연결
4. UART 서비스의 RX 특성에 문자나 숫자를 전송
5. ESP32 콘솔(시리얼)에서 수신된 데이터 확인

[프로그램 설명]
- BLE 주변 장치(aloha_01)로 광고를 시작하고 연결을 기다림
- 스마트폰에서 데이터가 도착하면 on_rx() 함수가 호출되어
  받은 데이터를 콘솔에 "RX b'...'" 형태로 출력
- 받은 데이터는 문자열이 아니라 바이트(bytes) 형태 (예: b'hello')

[필요한 파일]
- ble_simple_peripheral.py, ble_advertising.py (ESP32 에 업로드되어 있어야 함)
==================================================
"""

import bluetooth,ble_simple_peripheral,time

# ==========================================
# 1. BLE 주변 장치 설정
# ==========================================

# ESP32 의 BLE 기능 객체 생성
ble = bluetooth.BLE()

# 'aloha_01' 이라는 이름으로 광고를 시작하는 BLE UART 주변 장치 생성
p = ble_simple_peripheral.BLESimplePeripheral(ble,name='aloha_01')

# ==========================================
# 2. 데이터 수신 처리
# ==========================================

# 스마트폰에서 데이터가 도착하면 자동으로 호출되는 콜백 함수
# - read : 수신한 데이터 (bytes)
def on_rx(read):
    print("RX", read)

# 수신 콜백 함수 등록 (등록 후에는 백그라운드에서 계속 동작)
p.on_write(on_rx)
