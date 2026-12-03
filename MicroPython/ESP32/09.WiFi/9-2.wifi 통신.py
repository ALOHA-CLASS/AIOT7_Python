"""
==================================================
ESP32 MicroPython - Wi-Fi 공유기 접속 (STA 모드)
==================================================

[Wi-Fi 스테이션(STA) 모드란?]
- ESP32가 스마트폰처럼 기존 Wi-Fi 공유기에 접속하는 모드
- 접속에 성공하면 공유기(DHCP)가 IP 주소를 자동으로 할당해 줌
- 공유기를 통해 인터넷 사용 가능 (웹 요청, 메일 전송, 서버 연동 등)

[ifconfig() 정보]
- (IP 주소, 서브넷 마스크, 게이트웨이, DNS 서버) 튜플

[프로그램 설명]
- 지정한 SSID/비밀번호의 공유기에 접속
- 이미 접속되어 있으면 접속 정보만 출력
- 접속이 완료되면 할당받은 IP 정보를 콘솔에 출력

[주의사항]
- ssid, password 는 실제 사용하는 공유기 정보로 바꿔야 함
- 비밀번호가 코드에 그대로 저장되므로 외부에 공유하지 않도록 주의
==================================================
"""

import network
import time

# ==========================================
# 1. 접속할 Wi-Fi 정보
# ==========================================

ssid = "DW2F2G"
password = "00110055"

# ==========================================
# 2. Wi-Fi 접속 함수
# ==========================================

# 공유기에 접속하고 접속 정보를 출력하는 함수
# - 접속에 성공하면 True 를 반환 (연결될 때까지 계속 대기)
def wifi_connect():
    # STA 인터페이스를 만들고 활성화
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    # 아직 접속 전이면 접속 시도
    if not wlan.isconnected():
        print("Connecting to network...")
        wlan.connect(ssid, password)

        # 접속이 완료될 때까지 0.3초마다 확인
        while not wlan.isconnected():
            time.sleep_ms(300)

        print("Connected to network:", wlan.ifconfig())
        return True
    else:
        # 이미 접속되어 있으면 정보만 출력
        print("Already connected to network:", wlan.ifconfig())
        return True

# ==========================================
# 3. 메인 실행
# ==========================================

if wifi_connect():
    pass
