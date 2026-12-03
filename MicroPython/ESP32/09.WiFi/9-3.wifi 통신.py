"""
==================================================
ESP32 MicroPython - Wi-Fi 고정 IP 접속 (STA 모드)
==================================================

[고정 IP(Static IP)란?]
- 보통 공유기가 DHCP로 IP를 자동 할당하지만, 접속할 때마다 IP가 바뀔 수 있음
- 고정 IP는 사용자가 직접 지정한 IP 주소를 항상 사용하는 방식
- 서버처럼 "항상 같은 주소로 접속"해야 하는 장치에 유용

[네트워크 설정 항목]
- IP 주소      : 장치의 주소 (공유기 대역 안에서 다른 장치와 겹치면 안 됨)
- 서브넷 마스크: 같은 네트워크로 묶이는 범위를 정하는 값
- 게이트웨이   : 외부 네트워크(인터넷)로 나가는 출입구, 보통 공유기 주소
- DNS 서버     : 도메인 이름(예: google.com)을 IP로 바꿔 주는 서버
                 (8.8.8.8 은 구글 공개 DNS)

[프로그램 설명]
- 고정 IP(192.168.0.150)를 먼저 설정한 뒤 공유기에 접속
- 접속이 완료되면 SSID, IP, 서브넷, 게이트웨이, DNS 정보를 출력

[주의사항]
- ssid, password, IP 정보는 사용하는 네트워크에 맞게 수정해야 함
- 공유기 안의 다른 장치와 IP 가 충돌하지 않도록 주의
==================================================
"""

import network
import time

# ==========================================
# 1. Wi-Fi 접속 정보
# ==========================================

# Wi-Fi 접속 정보
ssid = "DW2F2G"
password = "00110055"

# ==========================================
# 2. 고정 IP 정보
# ==========================================

# 고정 IP 설정
static_ip = "192.168.0.150"
subnet_mask = "255.255.254.0"
gateway = "192.168.0.1"
dns_server = "8.8.8.8"

# ==========================================
# 3. Wi-Fi 연결
# ==========================================

# Wi-Fi Station 객체 생성
wlan = network.WLAN(network.STA_IF)
wlan.active(True)

# 기존 연결 해제
if wlan.isconnected():
    wlan.disconnect()
    time.sleep(1)

# 고정 IP 설정 : (IP, 서브넷 마스크, 게이트웨이, DNS)
wlan.ifconfig((
    static_ip,
    subnet_mask,
    gateway,
    dns_server
))

# Wi-Fi 연결
print("Connecting to Wi-Fi...")

wlan.connect(ssid, password)

# 연결이 완료될 때까지 1초마다 확인
while not wlan.isconnected():
    print("Connecting...")
    time.sleep(1)

# 연결 완료
print("\nWi-Fi Connected!")

# ==========================================
# 4. 네트워크 정보 출력
# ==========================================

# 실제로 적용된 네트워크 정보 가져오기
ip, subnet, gateway, dns = wlan.ifconfig()

# 네트워크 정보 출력
print("\n========== Wi-Fi Network Info ==========")

print("SSID           :", ssid)
print("IP Address     :", ip)
print("Subnet Mask    :", subnet)
print("Gateway        :", gateway)
print("DNS Server     :", dns)

print("========================================")

