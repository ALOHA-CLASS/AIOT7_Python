"""
==================================================
ESP32 MicroPython - Wi-Fi 주변 공유기 검색 (Scan)
==================================================

[Wi-Fi 스테이션(STA) 모드란?]
- ESP32가 스마트폰처럼 기존 Wi-Fi 공유기에 접속하는 모드
- network.WLAN(network.STA_IF) 로 STA 인터페이스를 만듦
- scan() 으로 주변에 있는 Wi-Fi 네트워크 목록을 검색할 수 있음

[검색 결과 항목]
- SSID    : Wi-Fi 이름
- BSSID   : 공유기의 MAC 주소 (고유 하드웨어 주소)
- Channel : 사용 중인 무선 채널 번호
- RSSI    : 수신 신호 세기(dBm), 0에 가까울수록(-40 > -90) 신호가 강함
- Auth    : 보안 방식 (Open, WEP, WPA-PSK, WPA2-PSK, WPA/WPA2-PSK)
- hidden  : 숨김 네트워크 여부

[프로그램 설명]
- ESP32 주변의 Wi-Fi 네트워크를 검색하여
  이름, 보안 방식, 채널, 신호 세기, BSSID를 콘솔에 출력
==================================================
"""

print("Scanning for WiFi networks, please wait...")
print("")

import network

# ==========================================
# 1. STA 인터페이스 활성화
# ==========================================

# Wi-Fi 스테이션(STA) 객체 생성 후 활성화 (검색을 하려면 먼저 켜야 함)
sta_if = network.WLAN(network.STA_IF)
sta_if.active(True)

# scan() 결과의 authmode 숫자에 대응하는 보안 방식 이름 목록
authmodes = ['Open', 'WEP', 'WPA-PSK', 'WPA2-PSK', 'WPA/WPA2-PSK']

# ==========================================
# 2. 네트워크 검색 및 출력
# ==========================================

# scan() 은 (ssid, bssid, channel, RSSI, authmode, hidden) 튜플 리스트를 반환
for (ssid, bssid, channel, RSSI, authmode, hidden) in sta_if.scan():
    print("* {:s}".format(ssid))

    # authmode 숫자를 보안 방식 이름으로 변환 (목록에 없으면 Unknown)
    if 0 <= authmode < len(authmodes):
        auth_desc = authmodes[authmode]
    else:
        auth_desc = "Unknown"

    print("   - Auth: {} {}".format(auth_desc, '(hidden)' if hidden else ''))
    print("   - Channel: {}".format(channel))
    print("   - RSSI: {}".format(RSSI))

    # BSSID(6바이트)를 xx:xx:xx:xx:xx:xx 형태로 출력
    print("   - BSSID: {:02x}:{:02x}:{:02x}:{:02x}:{:02x}:{:02x}".format(*bssid))
    print()
