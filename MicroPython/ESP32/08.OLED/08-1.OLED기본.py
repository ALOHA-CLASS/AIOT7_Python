"""
==================================================
ESP32 MicroPython - OLED 기본 예제 (글자, 도형, 반전)
==================================================

[OLED(SSD1306)란?]
- OLED(Organic Light Emitting Diode)는 픽셀 하나하나가 스스로 빛을 내는 디스플레이
  (백라이트가 필요 없어 선명하고 전력 소모가 적음)
- 이 보드의 OLED는 SSD1306 컨트롤러를 사용하는 128 x 64 픽셀 흑백 화면
- I2C 통신(SDA, SCL 2개의 선)으로 ESP32와 연결, I2C 주소는 보통 0x3C

[좌표계]
- 화면 왼쪽 위가 (0, 0), 오른쪽으로 x 증가(0 ~ 127), 아래로 y 증가(0 ~ 63)
- 색상은 1비트 : 0 = 꺼짐(검정), 1 = 켜짐(밝은 점)

[그리기 방식 (프레임버퍼)]
- oled.text(), oled.rect() 등은 화면이 아니라 ESP32 메모리의 "그림 버퍼"에 먼저 그림
- 마지막에 oled.show() 를 호출해야 버퍼 내용이 실제 화면에 나타남
- 새 화면을 그릴 때는 oled.fill(0) 으로 이전 내용을 먼저 지움

[주요 함수]
- oled.fill(c)                : 화면 전체를 c(0 또는 1)로 채움
- oled.text(글자, x, y)       : 글자 출력 (8x8 픽셀 폰트, 영어/숫자만 가능)
                                → 한 줄에 16글자, 총 8줄 (y = 0, 8, 16 ... 56)
- oled.pixel(x, y, c)         : 점 하나 찍기
- oled.hline(x, y, 길이, c)   : 가로선
- oled.vline(x, y, 길이, c)   : 세로선
- oled.line(x1, y1, x2, y2, c): 두 점을 잇는 선
- oled.rect(x, y, w, h, c)    : 속이 빈 사각형
- oled.fill_rect(x, y, w, h, c): 속이 채워진 사각형
- oled.invert(1/0)            : 화면 색 반전 / 원래대로
- oled.show()                 : 버퍼 내용을 화면에 표시

[프로그램 설명]
- 4가지 화면을 2초(카운터는 약 3초)씩 순서대로 반복 출력
  1) 글자 출력        : 제목과 여러 줄 텍스트
  2) 도형 그리기      : 점, 선, 사각형
  3) 카운터 + 진행 바 : 숫자가 올라가며 막대가 채워짐
  4) 화면 반전        : 화면 색이 번갈아 반전됨
- Ctrl+C 로 종료하면 화면에 "PROGRAM STOP" 표시

[핀 정보]
- OLED SDA : GPIO 43
- OLED SCL : GPIO 44

[필요한 파일]
- ssd1306.py (ESP32 에 업로드되어 있어야 함)
==================================================
"""

from machine import Pin, SoftI2C     # GPIO 핀 / 소프트웨어 I2C 통신 클래스
import ssd1306                   # OLED(SSD1306) 드라이버
import time                      # 지연(sleep) 기능 사용

# ==========================================
# 1. OLED 설정
# ==========================================

# 소프트웨어 방식 I2C 사용 (SDA=GPIO43, SCL=GPIO44)
# - 하드웨어 I2C(0번 포트)는 이 보드에서 ETIMEDOUT 오류가 날 수 있어 SoftI2C 사용
i2c = SoftI2C(sda=Pin(43), scl=Pin(44))

# 가로 128, 세로 64 픽셀 OLED 객체 생성
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

# ==========================================
# 2. 글자 출력 화면
# ==========================================

# 제목과 여러 줄의 글자를 출력하는 함수
def show_text():
    oled.fill(0)                          # 화면 지우기

    oled.text("OLED BASIC", 0, 0)         # (x=0, y=0) 위치에 글자
    oled.hline(0, 10, 128, 1)             # 제목 아래 구분선

    oled.text("Hello ALOHA!", 0, 20)      # 한 줄은 8픽셀 높이
    oled.text("ESP32 + Python", 0, 30)    # 한 줄은 최대 16글자 (넘으면 화면 밖으로 잘림)
    oled.text("128 x 64 pixel", 0, 40)

    oled.show()                           # 화면에 반영

# ==========================================
# 3. 도형 그리기 화면
# ==========================================

# 점, 선, 사각형을 그리는 함수
def show_shapes():
    oled.fill(0)

    oled.text("SHAPES", 0, 0)

    # 점 찍기 : 가로로 점 8개
    for i in range(8):
        oled.pixel(70 + i * 4, 4, 1)

    # 선 그리기
    oled.hline(0, 14, 128, 1)             # 가로선
    oled.vline(64, 14, 50, 1)             # 세로선 (화면 가운데)
    oled.line(0, 20, 60, 60, 1)           # 대각선

    # 사각형 그리기
    oled.rect(72, 20, 50, 20, 1)          # 속이 빈 사각형
    oled.fill_rect(72, 44, 50, 16, 1)     # 속이 채워진 사각형

    oled.show()

# ==========================================
# 4. 카운터 + 진행 바 화면
# ==========================================

# 숫자가 0에서 10까지 올라가며 진행 바가 채워지는 함수
def show_counter():
    for count in range(11):
        oled.fill(0)

        oled.text("COUNTER", 0, 0)
        oled.hline(0, 10, 128, 1)

        oled.text("Count : {}".format(count), 0, 24)

        # 진행 바 : 테두리 + 안쪽을 count / 10 비율만큼 채움
        oled.rect(0, 44, 128, 12, 1)
        oled.fill_rect(2, 46, int(124 * count / 10), 8, 1)

        oled.show()

        time.sleep_ms(300)

# ==========================================
# 5. 화면 반전 화면
# ==========================================

# 글자를 표시한 뒤 화면 색을 번갈아 반전시키는 함수
def show_invert():
    oled.fill(0)
    oled.text("INVERT", 40, 28)
    oled.show()

    for i in range(4):
        oled.invert(1)                    # 화면 반전 (글자는 어둡게, 배경은 밝게)
        time.sleep_ms(300)

        oled.invert(0)                    # 원래대로
        time.sleep_ms(300)

# ==========================================
# 6. 메인 실행
# ==========================================

print("OLED Basic Example Start")

try:
    while True:
        show_text()
        time.sleep(2)

        show_shapes()
        time.sleep(2)

        show_counter()

        show_invert()

except KeyboardInterrupt:
    print("프로그램을 종료합니다.")

    # 반전 상태를 되돌리고 종료 메시지 표시
    oled.invert(0)
    oled.fill(0)
    oled.text("PROGRAM STOP", 0, 25)
    oled.show()
