"""
ESP32 MicroPython - OLED 심플 예제
- OLED(SSD1306, 128x64)에 "ALOHA" 글자를 출력
- 기본 폰트는 영어/숫자만 가능 (한글 불가)
- SDA : GPIO 43 / SCL : GPIO 44
"""

from machine import Pin, SoftI2C     # GPIO 핀 / 소프트웨어 I2C 통신 클래스
import ssd1306                       # OLED(SSD1306) 드라이버

# 소프트웨어 I2C 설정 (SDA=GPIO43, SCL=GPIO44)
i2c = SoftI2C(sda=Pin(43), scl=Pin(44))

# 가로 128, 세로 64 픽셀 OLED 객체 생성
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

oled.fill(0)                         # 화면 지우기
oled.text("ALOHA", 0, 0)             # (x=0, y=0) 위치에 글자 출력
oled.show()                          # 화면에 반영
