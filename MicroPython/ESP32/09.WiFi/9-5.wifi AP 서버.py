
"""
==================================================
ESP32 MicroPython - Wi-Fi AP + HTTP Web Server
==================================================

[프로그램 설명]
- ESP32를 Wi-Fi AP(Access Point) 모드로 설정
- ESP32가 직접 Wi-Fi 네트워크 생성
- 스마트폰이나 PC에서 ESP32 Wi-Fi에 접속
- Socket을 이용하여 HTTP 웹 서버 실행
- 브라우저에서 ESP32의 IP 주소로 웹 페이지 접속

[접속 정보]
- SSID : ALOHA-WiFi
- IP   : 192.168.4.1
- PORT : 80
- URL  : http://192.168.4.1

[주요 활용]
- ESP32 드론 스마트폰 제어
- IoT 장치 웹 제어
- 센서 데이터 모니터링
==================================================
"""

import network
import socket
import time

# ==========================================
# 1. Wi-Fi AP 설정
# ==========================================

# ESP32가 만들 Wi-Fi 이름 (스마트폰 Wi-Fi 목록에 표시됨)
ap_ssid = "ALOHA-WiFi"

# ESP32를 Wi-Fi AP 로 동작시키는 함수
# - 설정이 끝난 AP 객체를 반환
def wifi_ap_mode():

    # AP 인터페이스 생성
    ap = network.WLAN(network.AP_IF)

    # AP 활성화
    ap.active(True)
    time.sleep(1)

    # Wi-Fi 이름 설정
    ap.config(essid=ap_ssid)

    # 네트워크 정보 출력
    print("========== Wi-Fi AP Info ==========")
    print("SSID       :", ap.config("essid"))
    print("IP Address :", ap.ifconfig()[0])
    print("===================================")

    return ap


# ==========================================
# 2. HTML 웹 페이지
# ==========================================

# 브라우저에 보여 줄 웹 페이지 (HTML + CSS)
# - 파이썬 문자열(여러 줄)로 저장해 두었다가 접속 시 그대로 전송
html = """<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ESP32 Web Server</title>

    <style>
        body {
            font-family: Arial, sans-serif;
            text-align: center;
            background: #f1f5f9;
            padding: 30px;
        }

        .container {
            background: white;
            padding: 30px;
            border-radius: 15px;
            max-width: 400px;
            margin: auto;
        }

        h1 {
            color: #2563eb;
        }

        button {
            background: #2563eb;
            color: white;
            border: none;
            padding: 15px 25px;
            border-radius: 10px;
            font-size: 18px;
        }
    </style>
</head>

<body>

    <div class="container">
        <h1>ESP32 Web Server</h1>
        <p>MicroPython HTTP Server</p>

        <h2>Wi-Fi Connected!</h2>

        <p>ESP32 IP: 192.168.4.1</p>

        <button onclick="alert('ESP32 Web Server!')">
            TEST BUTTON
        </button>
    </div>

</body>
</html>
"""


# ==========================================
# 3. HTTP 웹 서버 실행
# ==========================================

# HTTP 웹 서버를 실행하는 함수
# - 브라우저가 접속하면 위의 HTML 페이지를 응답으로 보내고 연결을 종료
# - 무한 반복하므로 한 번 실행하면 계속 접속을 기다림
def web_server():

    # 소켓 생성 (AF_INET: IPv4, SOCK_STREAM: TCP)
    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    # 포트 재사용 설정 (재실행 시 "주소가 이미 사용 중" 오류 방지)
    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    # IP와 포트 바인딩 (0.0.0.0 : 모든 접속 허용, 80 : HTTP 기본 포트)
    server.bind(("0.0.0.0", 80))

    # 클라이언트 연결 대기 (최대 5개까지 대기열에 보관)
    server.listen(5)

    print("========== Web Server ==========")
    print("Server URL: http://192.168.4.1")
    print("Waiting for connection...")
    print("================================")

    while True:

        # 클라이언트 연결 수락 (접속이 올 때까지 여기서 대기)
        client, address = server.accept()

        print("Client Connected:", address)

        try:

            # HTTP 요청 수신 (브라우저가 보낸 요청 내용, 최대 1024바이트)
            request = client.recv(1024)

            print("HTTP Request:")
            print(request.decode())

            # HTTP 응답 헤더 (200 OK, 내용은 HTML, 응답 후 연결 종료)
            response = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: text/html; charset=utf-8\r\n"
                "Connection: close\r\n"
                "\r\n"
            )

            # 응답 헤더와 HTML 페이지를 차례로 전송
            client.send(response.encode())
            client.send(html.encode())

        except Exception as e:
            print("Error:", e)

        finally:

            # 오류가 나더라도 클라이언트 연결은 반드시 종료
            client.close()


# ==========================================
# 4. 프로그램 실행
# ==========================================

# AP 모드로 Wi-Fi 를 만든 뒤 웹 서버 시작
ap = wifi_ap_mode()

web_server()

