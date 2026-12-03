
"""
========================================================
ESP32 MicroPython - Wi-Fi AP + WebSocket Chat Server
========================================================

[프로그램 설명]
- ESP32를 Wi-Fi AP(Access Point) 모드로 설정
- ESP32가 직접 Wi-Fi 네트워크 생성
- 스마트폰과 PC에서 ESP32에 접속
- WebSocket을 이용한 실시간 양방향 채팅
- 여러 사용자가 동시에 접속하여 채팅 가능

[접속 정보]
- SSID : ALOHA-WiFi
- IP   : 192.168.4.1
- PORT : 80
- URL  : http://192.168.4.1

[주요 기능]
1. 닉네임 설정
2. 실시간 메시지 전송
3. 전체 사용자 메시지 공유
4. 사용자 입장 및 퇴장 알림
5. 다중 클라이언트 접속
6. 접속자 수 표시
7. OLED 화면에 채팅 메시지 출력 (최근 6줄)

[개념 설명]
- AP(Access Point) 모드 : ESP32가 직접 Wi-Fi 를 만들어 스마트폰이 접속
- HTTP      : 브라우저가 웹 페이지를 요청하고 받는 통신 (요청 → 응답 후 종료)
- WebSocket : 한 번 연결해 두면 서버와 브라우저가 서로 언제든 메시지를
              주고받을 수 있는 실시간 양방향 통신
              (처음 HTTP 로 접속한 뒤 "Upgrade" 요청으로 WebSocket 으로 전환)
- poll      : 여러 소켓(서버, 접속자들)의 이벤트를 한 번에 감시하는 기능
              → 한 개의 프로그램으로 여러 명의 접속자를 동시에 처리
- 브로드캐스트 : 받은 메시지를 접속 중인 모든 사용자에게 전달하는 것

[통신 구조]
- Wi-Fi : AP Mode
- Server : TCP Socket
- Protocol : HTTP + WebSocket
- Frontend : HTML + CSS + JavaScript

[OLED 연동]
- OLED(SSD1306, 128x64)에 채팅 내용을 한 줄에 16글자씩, 최근 6줄 표시
- 첫 줄에는 현재 접속자 수, 입장/퇴장은 "+이름", "-이름" 으로 표시
- OLED 기본 폰트는 영어/숫자만 지원하므로 한글은 "?" 로 표시됨
  (한글 전체 내용은 스마트폰 채팅 화면과 콘솔에서 확인)
- OLED 가 연결되어 있지 않아도 채팅 서버는 정상 동작
- OLED SDA : GPIO 43 / OLED SCL : GPIO 44
- 필요한 파일 : ssd1306.py (ESP32 에 업로드되어 있어야 함)

[메시지 형식 및 확인 방법]
- 전송 JSON : {"type": "message", "text": "내용"}
- 기존 예제의 "message" 필드도 수신 가능
- 수신 JSON : {"type": "message", "name": "닉네임", "text": "내용"}
- 일부 MicroPython 소켓은 해시 불가능하므로 접속자 딕셔너리는 id(socket)을 키로 사용
- 수정한 파일을 ESP32에 업로드하고 다시 실행한 뒤 웹 페이지 새로고침
- 두 브라우저에서 접속하여 발신자와 상대방 모두 메시지가 표시되는지 확인
- 연결/전송 오류는 채팅 화면, 상세 통신 로그는 브라우저 콘솔에서 확인
========================================================
"""

import network                      # Wi-Fi(AP) 설정
import socket                       # TCP 소켓 통신
import select                       # 여러 소켓 이벤트 감시(poll)
import time                         # 지연(sleep) 기능
import ujson                        # JSON 변환 (메시지 형식)
import ubinascii                    # Base64 변환 (WebSocket 인증)
import errno                        # 소켓 오류 코드
from machine import Pin, SoftI2C        # OLED 연결용 핀 / 소프트웨어 I2C 통신
import ssd1306                      # OLED(SSD1306) 드라이버

try:
    import uhashlib as hashlib
except ImportError:
    import hashlib


# ======================================================
# 1. Wi-Fi AP 설정
# ======================================================

# ESP32가 만들 Wi-Fi 이름 (스마트폰 Wi-Fi 목록에 표시됨)
AP_SSID = "ALOHA-WiFi"

# ESP32를 Wi-Fi AP 로 동작시키는 함수
# - 설정이 끝난 AP 객체를 반환
def wifi_ap_mode():

    # AP 인터페이스 생성 및 활성화
    ap = network.WLAN(network.AP_IF)

    ap.active(True)
    time.sleep(1)

    # Wi-Fi 이름 설정
    ap.config(essid=AP_SSID)

    # 네트워크 정보 출력
    print("========== Wi-Fi AP Info ==========")
    print("SSID       :", ap.config("essid"))
    print("IP Address :", ap.ifconfig()[0])
    print("===================================")

    return ap


# ======================================================
# 2. HTML 채팅 페이지
# ======================================================

# 스마트폰/PC 브라우저가 접속하면 ESP32가 보내주는 채팅 화면 (HTML + CSS + JavaScript)
# - JavaScript 가 WebSocket(/ws)으로 ESP32 에 연결하여 메시지를 주고받음
# - 접속하면 닉네임을 입력받고 "join" 메시지로 서버에 알림
HTML = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<title>ESP32 Chat Server</title>

<style>

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    padding: 20px;
    background: #eef2ff;
    font-family: Arial, sans-serif;
}

.chat-container {
    max-width: 500px;
    margin: auto;
    background: white;
    border-radius: 18px;
    overflow: hidden;
    box-shadow: 0 5px 20px #0002;
}

.header {
    background: #2563eb;
    color: white;
    padding: 20px;
}

.header h2 {
    margin: 0 0 10px;
}

.status {
    font-size: 13px;
}

.messages {
    height: 400px;
    overflow-y: auto;
    padding: 15px;
}

.message {
    background: #eff6ff;
    padding: 10px 14px;
    border-radius: 12px;
    margin-bottom: 10px;
    word-break: break-word;
}

.system {
    color: #64748b;
    text-align: center;
    font-size: 12px;
    margin: 12px 0;
}

.name {
    font-weight: bold;
    color: #2563eb;
    margin-bottom: 5px;
}

.input-area {
    display: flex;
    padding: 12px;
    gap: 8px;
    border-top: 1px solid #ddd;
}

input {
    min-width: 0;
    flex: 1;
    padding: 13px;
    border: 1px solid #ddd;
    border-radius: 8px;
    font-size: 15px;
}

button {
    padding: 12px 18px;
    border: none;
    border-radius: 8px;
    background: #2563eb;
    color: white;
    cursor: pointer;
}

</style>
</head>

<body>

<div class="chat-container">

    <div class="header">
        <h2>ESP32 실시간 채팅</h2>
        <div class="status" id="status">
            서버 연결 중...
        </div>
    </div>

    <div class="messages" id="messages"></div>

    <div class="input-area">

        <input
            type="text"
            id="message"
            placeholder="메시지를 입력하세요"
        >

        <button onclick="sendMessage()">
            전송
        </button>

    </div>

</div>

<script>

const messages = document.getElementById("messages");
const input = document.getElementById("message");
const statusText = document.getElementById("status");

// 접속하면 닉네임을 입력받음 (입력하지 않으면 "익명")
let nickname = prompt("닉네임을 입력하세요") || "익명";

// ESP32 의 WebSocket 주소(/ws)로 연결
const ws = new WebSocket(
    "ws://" + location.host + "/ws"
);

// 시스템 안내 문구(입장, 퇴장, 오류 등)를 채팅 화면에 추가
function addSystemMessage(text) {
    const div = document.createElement("div");
    div.className = "system";
    div.textContent = text;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
}

// 서버 연결
ws.onopen = function() {

    console.log("WebSocket 연결 성공");
    statusText.textContent = "서버 연결 완료";

    ws.send(JSON.stringify({
        type: "join",
        name: nickname
    }));

};

// 서버 메시지 수신
ws.onmessage = function(event) {

    console.log("서버에서 받은 메시지:", event.data);

    let data;
    try {
        data = JSON.parse(event.data);
    } catch (error) {
        console.error("메시지 해석 오류:", error);
        addSystemMessage("서버 메시지를 해석하지 못했습니다.");
        return;
    }

    if (!data || (data.type !== "system" && data.type !== "message")) {
        console.error("잘못된 서버 메시지:", data);
        addSystemMessage("잘못된 서버 메시지를 받았습니다.");
        return;
    }

    const div = document.createElement("div");

    if (data.type === "system") {

        div.className = "system";
        div.textContent = data.text;

    } else {

        div.className = "message";

        const name = document.createElement("div");
        name.className = "name";
        name.textContent = data.name;

        const text = document.createElement("div");
        text.textContent = data.text;

        div.appendChild(name);
        div.appendChild(text);

    }

    messages.appendChild(div);

    messages.scrollTop = messages.scrollHeight;

};

// 서버 연결 종료
ws.onclose = function(event) {

    console.log("WebSocket 연결 종료:", event.code, event.reason);
    statusText.textContent = "서버 연결 끊김";

};

ws.onerror = function(error) {
    console.error("WebSocket 오류:", error);
    statusText.textContent = "서버 연결 오류";
    addSystemMessage("서버 연결에 오류가 발생했습니다. Wi-Fi 연결을 확인하세요.");
};

// 메시지 전송
function sendMessage() {

    const text = input.value.trim();

    if (!text) {
        return;
    }

    if (ws.readyState !== WebSocket.OPEN) {
        addSystemMessage("서버에 연결되지 않았습니다. 연결 상태를 확인하세요.");
        return;
    }

    try {
        ws.send(JSON.stringify({
            type: "message",
            name: nickname,
            text: text
        }));
    } catch (error) {
        console.error("메시지 전송 오류:", error);
        addSystemMessage("메시지를 전송하지 못했습니다.");
        return;
    }

    console.log("메시지 전송:", text);

    input.value = "";
    input.focus();

}

// Enter 키 전송
input.addEventListener("keydown", function(event) {

    if (event.key === "Enter") {
        sendMessage();
    }

});

</script>

</body>
</html>
"""


# ======================================================
# 3. OLED 채팅 화면
# ======================================================

# OLED 크기 : 128 x 64 픽셀, 기본 폰트는 한 글자가 8 x 8 픽셀
OLED_WIDTH = 128
OLED_HEIGHT = 64

# 한 줄에 표시할 수 있는 글자 수 (128 / 8 = 16)
OLED_COLS = 16

# 채팅 내용을 표시할 줄 수 (첫 줄은 제목, 나머지 6줄이 채팅 영역)
OLED_LINES = 6

# OLED 객체 (연결되지 않았거나 초기화에 실패하면 None 으로 유지)
oled = None

# OLED 에 표시할 채팅 줄 목록 (가장 최근 6줄만 보관)
chat_lines = []


# OLED 를 초기화하는 함수
# - OLED 가 없어도 채팅 서버가 동작하도록 오류를 처리함
def oled_init():

    global oled

    try:

        i2c = SoftI2C(sda=Pin(43), scl=Pin(44))

        oled = ssd1306.SSD1306_I2C(
            OLED_WIDTH,
            OLED_HEIGHT,
            i2c
        )

        oled.fill(0)
        oled.text("ALOHA CHAT", 0, 0)
        oled.show()

    except Exception as e:

        oled = None

        print("OLED Not Found:", e)


# OLED 기본 폰트가 지원하지 않는 글자(한글 등)를 "?" 로 바꾸는 함수
# - 영어, 숫자, 기호(ASCII 32 ~ 126)만 그대로 표시
def oled_clean(text):

    return "".join(
        ch if 32 <= ord(ch) < 127 else "?"
        for ch in text
    )


# OLED 화면 전체를 다시 그리는 함수
# - 첫 줄 : 제목과 접속자 수
# - 구분선 아래 : 최근 채팅 줄
def oled_draw():

    if oled is None:
        return

    try:

        oled.fill(0)

        oled.text(
            "CHAT USERS:{}".format(len(clients)),
            0,
            0
        )

        oled.hline(0, 10, OLED_WIDTH, 1)

        for i, line in enumerate(chat_lines):
            oled.text(line, 0, 13 + i * 8)

        oled.show()

    except Exception as e:

        # OLED 오류가 채팅 서버 동작에 영향을 주지 않도록 출력만 함
        print("OLED Error:", e)


# OLED 채팅 영역에 한 줄(또는 긴 문장)을 추가하고 화면을 갱신하는 함수
# - 16글자를 넘으면 여러 줄로 나눔 (이어지는 줄은 앞에 공백 1칸)
# - 6줄을 넘으면 가장 오래된 줄부터 밀려남(스크롤)
def oled_add_line(text):

    global chat_lines

    text = oled_clean(text)

    while len(text) > OLED_COLS:

        chat_lines.append(text[:OLED_COLS])

        text = " " + text[OLED_COLS:]

    chat_lines.append(text)

    # 최근 6줄만 남김
    chat_lines = chat_lines[-OLED_LINES:]

    oled_draw()


# ======================================================
# 4. WebSocket 프레임 생성
# ======================================================

# 문자열 메시지를 WebSocket 프레임으로 만들어 한 명의 클라이언트에게 전송하는 함수
# - 프레임 구조 : [0x81(텍스트 프레임)] [길이] [내용]
def websocket_send(client, message):

    payload = message.encode("utf-8")
    length = len(payload)

    # 서버에서 클라이언트로 보내는 프레임은 마스킹하지 않음
    if length < 126:

        header = bytes([0x81, length])

    elif length < 65536:

        header = bytes([
            0x81,
            126,
            (length >> 8) & 255,
            length & 255
        ])

    else:
        raise ValueError("Message too long")

    # Non-blocking 소켓에서 안전하게 전송 시도
    client.setblocking(True)
    client.settimeout(1)

    try:
        client.sendall(header + payload)
    finally:
        client.setblocking(False)


# ======================================================
# 5. WebSocket 프레임 분석
# ======================================================

# 수신한 바이트 데이터를 WebSocket 프레임 목록으로 해석하는 함수
# - 반환값 : ([(opcode, payload), ...], 아직 완성되지 않은 나머지 데이터)
# - opcode : 1(텍스트), 8(연결 종료), 9(Ping) 등 프레임 종류
# - 브라우저가 보낸 데이터는 마스킹(XOR)되어 있으므로 mask 로 복원
# - 데이터가 도중에 끊겨 도착해도 나머지를 보관했다가 다시 이어서 처리
def websocket_parse(buffer):

    frames = []
    pos = 0

    while len(buffer) - pos >= 2:

        b1 = buffer[pos]
        b2 = buffer[pos + 1]

        opcode = b1 & 0x0F
        masked = b2 & 0x80

        length = b2 & 0x7F

        header_length = 2

        if length == 126:

            if len(buffer) - pos < 4:
                break

            length = (
                (buffer[pos + 2] << 8)
                | buffer[pos + 3]
            )

            header_length = 4

        elif length == 127:

            if len(buffer) - pos < 10:
                break

            length = 0

            for i in range(8):
                length = (
                    (length << 8)
                    | buffer[pos + 2 + i]
                )

            header_length = 10

        if not masked:
            raise ValueError("Client frame must be masked")

        if len(buffer) - pos < header_length + 4 + length:
            break

        mask = buffer[
            pos + header_length:
            pos + header_length + 4
        ]

        start = pos + header_length + 4

        payload = bytearray(
            buffer[start:start + length]
        )

        for i in range(length):
            payload[i] ^= mask[i % 4]

        frames.append((opcode, bytes(payload)))

        pos = start + length

    return frames, buffer[pos:]


# ======================================================
# 6. 전체 사용자에게 메시지 전송
# ======================================================

# 접속 중인 사용자 목록 : {id(소켓): {"socket": 소켓, "name": 닉네임, "buffer": 수신 버퍼}}
clients = {}


# 모든 접속자에게 JSON 메시지를 전송(브로드캐스트)하는 함수
# - 전송에 실패한 사용자는 접속 종료 처리
def broadcast(data):

    message = ujson.dumps(data)

    for client_id in list(clients.keys()):

        if client_id not in clients:
            continue

        client = clients[client_id]["socket"]

        try:

            websocket_send(client, message)

        except OSError as e:

            print("Send Error:", e)
            remove_client(client)


# ======================================================
# 7. 사용자 연결 종료
# ======================================================

# 사용자를 목록에서 제거하고 소켓을 닫는 함수
# - 퇴장 알림을 전체에게 보내고 OLED 에도 표시
def remove_client(client):

    client_id = id(client)

    if client_id not in clients:
        return

    name = clients[client_id]["name"]

    del clients[client_id]

    try:
        poller.unregister(client)
    except (OSError, KeyError) as e:
        print("Unregister Error:", e)

    try:
        client.close()
    except OSError as e:
        print("Close Error:", e)

    print("Client Disconnected:", name)

    broadcast({
        "type": "system",
        "text": name + "님이 퇴장했습니다."
    })

    # OLED 에 퇴장 표시 (-이름)
    oled_add_line("-" + name)


# ======================================================
# 8. HTTP 및 WebSocket 연결 처리
# ======================================================

# 새로 접속한 클라이언트의 첫 요청을 처리하는 함수
# - WebSocket 요청(Upgrade) : 인증 응답(101)을 보내고 채팅 사용자로 등록
# - 일반 HTTP 요청 : 채팅 HTML 페이지를 보내고 연결 종료
def handle_connection(client):

    client.settimeout(2)

    request = b""

    # TCP 수신 단위와 HTTP 헤더/WebSocket 프레임 경계는 일치하지 않음
    while b"\r\n\r\n" not in request:

        chunk = client.recv(1024)

        if not chunk:
            print("Incomplete HTTP Request")
            client.close()
            return

        request += chunk

        if len(request) > 8192:
            raise ValueError("HTTP headers too large")

    header_end = request.index(b"\r\n\r\n") + 4

    # 요청 헤더 분석
    header_text = request[:header_end].decode("utf-8")

    first_line = header_text.split("\r\n")[0]

    print("HTTP Request:", first_line)

    headers = {}

    for line in header_text.split("\r\n")[1:]:
        if ":" in line:
            name, value = line.split(":", 1)
            headers[name.strip().lower()] = value.strip()

    # HTTP 헤더 이름과 Upgrade 값은 대소문자를 구분하지 않음
    if headers.get("upgrade", "").lower() == "websocket":

        key = headers.get("sec-websocket-key")

        if not key:
            print("Missing Sec-WebSocket-Key")
            client.close()
            return

        # WebSocket 인증 응답 생성
        # - 브라우저가 보낸 키 + 고정 문자열을 SHA-1 해시 후 Base64 로 변환
        magic = (
            key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
        )

        accept = ubinascii.b2a_base64(
            hashlib.sha1(magic.encode()).digest()
        ).strip().decode()

        response = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            "Sec-WebSocket-Accept: " + accept + "\r\n"
            "\r\n"
        )

        client.sendall(response.encode())

        # 이후에는 poll 로 감시하므로 non-blocking 으로 전환
        client.setblocking(False)

        # 사용자 등록 (닉네임은 "join" 메시지를 받으면 변경)
        clients[id(client)] = {
            "socket": client,
            "name": "익명",
            "buffer": b""
        }

        # 데이터 수신 / 연결 끊김 / 오류 이벤트를 감시 대상에 등록
        poller.register(
            client,
            select.POLLIN | select.POLLHUP | select.POLLERR
        )

        print("WebSocket Connected!")

        # HTTP 헤더 뒤에 함께 도착한 데이터가 있으면 바로 처리
        handle_websocket_data(client, request[header_end:])

        return

    # 일반 HTTP 웹 페이지 요청
    response = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Type: text/html; charset=utf-8\r\n"
        "Content-Length: " + str(len(HTML.encode("utf-8"))) + "\r\n"
        "Connection: close\r\n"
        "\r\n"
    )

    client.sendall(
        response.encode() + HTML.encode("utf-8")
    )

    client.close()


# ======================================================
# 9. WebSocket 메시지 처리
# ======================================================

# WebSocket 프레임 하나를 종류(opcode)에 따라 처리하는 함수
# - 8 : 연결 종료 / 9 : Ping(Pong 으로 응답) / 1 : 텍스트(JSON 채팅 메시지)
# - "join"    : 닉네임 등록, 입장 알림
# - "message" : 채팅 메시지를 전체에게 전달하고 콘솔/OLED 에 표시
def handle_message(client, opcode, payload):

    # 연결 종료
    if opcode == 8:

        remove_client(client)
        return

    # Ping 요청에 Pong 응답
    if opcode == 9:

        try:
            client.setblocking(True)
            client.settimeout(1)
            client.sendall(
                bytes([0x8A, len(payload)]) + payload
            )
            client.setblocking(False)
        except OSError as e:
            print("Pong Error:", e)
            remove_client(client)

        return

    # 텍스트 메시지
    if opcode != 1:
        return

    data = ujson.loads(payload.decode("utf-8"))

    if not isinstance(data, dict):
        raise ValueError("Chat message must be a JSON object")

    if data.get("type") == "join":

        name = str(data.get("name", "익명"))[:20]

        clients[id(client)]["name"] = name

        print("Client Joined:", name)

        broadcast({
            "type": "system",
            "text": name + "님이 입장했습니다."
        })

        # OLED 에 입장 표시 (+이름)
        oled_add_line("+" + name)

    elif data.get("type") == "message":

        name = clients[id(client)]["name"]

        text = data.get("text", data.get("message"))

        if not isinstance(text, str):
            raise ValueError("Chat message requires text or message")

        text = text[:500]

        if not text:
            return

        # 콘솔에 채팅 메시지 출력
        print(name + ":", text)

        broadcast({
            "type": "message",
            "name": name,
            "text": text
        })

        # OLED 에 "닉네임: 내용" 형태로 출력
        oled_add_line(name + ": " + text)


# 클라이언트로부터 받은 데이터를 버퍼에 쌓고, 완성된 프레임을 처리하는 함수
def handle_websocket_data(client, chunk):

    client_id = id(client)

    clients[client_id]["buffer"] += chunk

    frames, remaining = websocket_parse(
        clients[client_id]["buffer"]
    )

    clients[client_id]["buffer"] = remaining

    for opcode, payload in frames:

        if client_id not in clients:
            break

        handle_message(client, opcode, payload)


# ======================================================
# 10. 채팅 서버 실행
# ======================================================

# 여러 소켓의 이벤트를 감시하는 poll 객체
poller = select.poll()


# 채팅 서버를 실행하는 함수 (무한 반복)
# - 서버 소켓에 새 접속이 오면 handle_connection() 으로 처리
# - 접속자 소켓에 데이터가 오면 읽어서 handle_websocket_data() 로 처리
# - 연결 끊김/오류가 발생하면 해당 사용자를 제거
def chat_server():

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    server.bind(("0.0.0.0", 80))

    server.listen(5)

    # 접속이 없어도 멈추지 않도록 non-blocking 설정
    server.setblocking(False)

    # 서버 소켓의 새 접속 이벤트 감시 등록
    poller.register(
        server,
        select.POLLIN
    )

    print("\n========== Chat Server ==========")
    print("URL     : http://192.168.4.1")
    print("PORT    : 80")
    print("STATUS  : Running")
    print("=================================")

    while True:

        # 0.1초 동안 이벤트 대기 (발생한 이벤트 목록을 반환)
        events = poller.poll(100)

        for sock, event in events:

            # 새로운 클라이언트 접속
            if sock is server:

                client = None

                try:

                    client, address = server.accept()

                    print("New Connection:", address)

                    handle_connection(client)

                except Exception as e:

                    print("Connection Error:", e)

                    if client is not None:
                        if id(client) in clients:
                            remove_client(client)
                        else:
                            try:
                                client.close()
                            except OSError as close_error:
                                print("Close Error:", close_error)

                continue

            # 기존 클라이언트 통신
            if event & (select.POLLHUP | select.POLLERR):

                remove_client(sock)
                continue

            if event & select.POLLIN:

                if id(sock) not in clients:
                    continue

                try:

                    chunk = sock.recv(1024)

                    if not chunk:

                        remove_client(sock)
                        continue

                    handle_websocket_data(sock, chunk)

                except OSError as e:
                    # Non-blocking 소켓의 EAGAIN만 다음 이벤트에서 재시도
                    if e.args and e.args[0] == errno.EAGAIN:
                        continue

                    print("Receive Error:", e)
                    remove_client(sock)

                except Exception as e:

                    print("Message Error:", e)
                    remove_client(sock)


# ======================================================
# 11. 프로그램 시작
# ======================================================

# OLED 초기화
oled_init()

# Wi-Fi AP 시작
ap = wifi_ap_mode()

# 접속 정보를 OLED 에 먼저 표시
oled_add_line("SSID:" + AP_SSID)
oled_add_line("IP:" + ap.ifconfig()[0])

# 채팅 서버 시작
chat_server()

