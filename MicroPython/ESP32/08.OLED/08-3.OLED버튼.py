"""
==================================================
ESP32 MicroPython - OLED + 버튼 (화면 전환, RGB LED 제어)
==================================================

[버튼 입력이란?]
- 이 보드의 버튼은 내부 풀업(PULL_UP) 저항을 사용
  · 누르지 않으면 1(HIGH), 누르면 0(LOW)
- "누르고 있는 상태"가 아니라 "누르는 순간"을 찾으려면
  이전 상태(1)와 현재 상태(0)를 비교하는 에지(edge) 검출을 사용
- 버튼은 눌릴 때 접점이 잠깐 떨려(채터링) 여러 번 눌린 것처럼 보일 수 있으므로
  짧게(10ms) 쉬면서 반복하여 영향을 줄임

[OLED(SSD1306)란?]
- 128 x 64 픽셀 흑백 화면, I2C 통신(SDA, SCL)으로 연결
- 기본 폰트는 8x8 픽셀 영어/숫자 전용 (한 줄 16글자)
- oled.fill(0) → oled.text() 등으로 그리기 → oled.show() 로 화면 반영

[프로그램 설명]
- 버튼으로 OLED 화면을 조작하는 예제
  · KEY1 (GPIO 38) : 화면 전환 (1 조도 → 2 온습도 → 3 RGB LED → 1 ...)
  · KEY2 (GPIO 39) : RGB LED 색 변경 (OFF → RED → GREEN → BLUE → WHITE → OFF ...)
- 화면 구성
    1) LIGHT  : 조도센서 ADC 값과 막대 그래프
    2) TEMP   : 온도와 습도 (DHT11)
    3) RGB    : 현재 LED 색 이름
  맨 아랫줄에는 버튼 안내 "K1:PAGE K2:COLOR" 를 표시
- 버튼은 10ms 마다 확인하고, 센서는 1초마다 측정
  (센서 측정 중에도 버튼 입력을 놓치지 않도록 time.sleep(1) 을 쓰지 않고
   time.ticks_ms() 로 경과 시간을 비교)

[핀 정보]
- KEY1 버튼 : GPIO 38 / KEY2 버튼 : GPIO 39
- 조도센서  : GPIO 8  (ADC 입력)
- DHT11     : GPIO 18
- RED LED   : GPIO 21 / GREEN LED : GPIO 47 / BLUE LED : GPIO 48
- OLED SDA  : GPIO 43 / OLED SCL  : GPIO 44

[필요한 파일]
- ssd1306.py (ESP32 에 업로드되어 있어야 함)
==================================================
"""

from machine import Pin, ADC, SoftI2C   # GPIO 핀 / ADC / 소프트웨어 I2C 통신 클래스
import ssd1306                      # OLED(SSD1306) 드라이버
import dht                          # DHT11/DHT22 센서 드라이버
import time                         # 지연(sleep) 및 시간 측정

# ==========================================
# 1. 버튼 설정
# ==========================================

# 내부 풀업 저항 사용 : 누르면 0, 누르지 않으면 1
key1 = Pin(38, Pin.IN, Pin.PULL_UP)
key2 = Pin(39, Pin.IN, Pin.PULL_UP)

# 이전 버튼 상태 (상태가 바뀐 순간을 찾기 위해 저장)
prev_state1 = key1.value()
prev_state2 = key2.value()

# ==========================================
# 2. 센서 설정
# ==========================================

# 조도센서 : GPIO 8번 핀을 ADC 입력으로 사용, 11dB 감쇠(약 0 ~ 3.3V 측정)
cds_sensor = ADC(Pin(8))
cds_sensor.atten(ADC.ATTN_11DB)

# 온습도센서 : GPIO 18번 핀에 연결된 DHT11
dht11 = dht.DHT11(Pin(18))

# ==========================================
# 3. RGB LED 설정
# ==========================================

# 각 색상 LED를 디지털 출력 핀으로 설정 (on/off 제어)
LED_RED = Pin(21, Pin.OUT)
LED_GREEN = Pin(47, Pin.OUT)
LED_BLUE = Pin(48, Pin.OUT)

# 색 목록 : (이름, 빨강, 초록, 파랑) - KEY2 를 누를 때마다 순서대로 변경
COLORS = (
    ("OFF",   0, 0, 0),
    ("RED",   1, 0, 0),
    ("GREEN", 0, 1, 0),
    ("BLUE",  0, 0, 1),
    ("WHITE", 1, 1, 1),
)

# 현재 선택된 색 번호 (COLORS 의 인덱스)
color_index = 0

# ==========================================
# 4. OLED 설정
# ==========================================

# 소프트웨어 방식 I2C 사용 (SDA=GPIO43, SCL=GPIO44)
# - 하드웨어 I2C(0번 포트)는 이 보드에서 ETIMEDOUT 오류가 날 수 있어 SoftI2C 사용
i2c = SoftI2C(sda=Pin(43), scl=Pin(44))

# 가로 128, 세로 64 픽셀 OLED 객체 생성
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

# ==========================================
# 5. 화면 상태 변수
# ==========================================

# 화면 이름 목록과 현재 화면 번호 (KEY1 로 변경)
PAGES = ("LIGHT", "TEMP", "RGB")
page = 0

# 최근 측정값 (DHT11 이 실패해도 이전 값을 보여 주기 위해 저장)
light = 0
temp = None
humi = None

# 센서 측정 간격(ms)과 마지막 측정 시각
SENSOR_INTERVAL_MS = 1000
last_sensor = time.ticks_ms()

# ==========================================
# 6. 버튼 처리 함수
# ==========================================

# 버튼 1 을 "누른 순간"에만 True 를 반환하는 함수
def get_key1():
    global prev_state1

    current_state = key1.value()

    # 이전 상태가 1(안 누름)이고 현재 상태가 0(누름)이면 누른 순간
    pressed = (prev_state1 == 1 and current_state == 0)

    # 다음 비교를 위해 현재 상태 저장
    prev_state1 = current_state

    return pressed


# 버튼 2 를 "누른 순간"에만 True 를 반환하는 함수
def get_key2():
    global prev_state2

    current_state = key2.value()

    pressed = (prev_state2 == 1 and current_state == 0)

    prev_state2 = current_state

    return pressed

# ==========================================
# 7. 센서 / LED 함수
# ==========================================

# 조도센서, 온습도센서를 측정하여 최근 측정값(light, temp, humi)을 갱신하는 함수
# - DHT11 측정에 실패하면 이전 온습도 값을 유지
def read_sensors():
    global light, temp, humi

    light = cds_sensor.read()

    try:
        dht11.measure()
        temp = dht11.temperature()
        humi = dht11.humidity()
    except OSError as e:
        print("DHT11 오류:", e)


# 현재 선택된 색(color_index)을 RGB LED 에 적용하는 함수
def apply_color():
    name, red, green, blue = COLORS[color_index]

    LED_RED.value(red)
    LED_GREEN.value(green)
    LED_BLUE.value(blue)

# ==========================================
# 8. OLED 출력 함수
# ==========================================

# 현재 화면 번호(page)에 맞는 내용을 OLED 에 그리는 함수
# - 제목 줄에는 화면 이름과 번호, 맨 아랫줄에는 버튼 안내를 표시
def draw_screen():
    oled.fill(0)

    # 제목과 구분선 (예: "LIGHT        1/3")
    oled.text("{:<12}{}/{}".format(PAGES[page], page + 1, len(PAGES)), 0, 0)
    oled.hline(0, 10, 128, 1)

    if page == 0:
        # 1) 조도 화면 : ADC 값과 막대 그래프
        oled.text("VALUE: {}".format(light), 0, 18)

        oled.rect(0, 34, 128, 10, 1)
        oled.fill_rect(2, 36, int(124 * light / 4095), 6, 1)

    elif page == 1:
        # 2) 온습도 화면 : 측정 실패 시 "--" 로 표시
        if temp is None or humi is None:
            oled.text("TEMP : --", 0, 18)
            oled.text("HUMI : --", 0, 30)
        else:
            oled.text("TEMP : {} C".format(temp), 0, 18)
            oled.text("HUMI : {} %".format(humi), 0, 30)

    else:
        # 3) RGB LED 화면 : 현재 선택된 색 이름
        oled.text("COLOR:", 0, 18)
        oled.text(COLORS[color_index][0], 0, 30)

    # 맨 아랫줄 버튼 안내 (16글자)
    oled.text("K1:PAGE K2:COLOR", 0, 56)

    oled.show()

# ==========================================
# 9. 메인 실행
# ==========================================

print("OLED Button Example Start")

# 처음 측정과 화면 출력
read_sensors()
apply_color()
draw_screen()

try:
    while True:
        redraw = False

        # KEY1 : 다음 화면으로 전환 (마지막 화면 다음에는 처음으로)
        if get_key1():
            page = (page + 1) % len(PAGES)
            print("KEY1 → 화면:", PAGES[page])
            redraw = True

        # KEY2 : 다음 색으로 변경하고 LED 에 적용
        if get_key2():
            color_index = (color_index + 1) % len(COLORS)
            apply_color()
            print("KEY2 → RGB LED:", COLORS[color_index][0])
            redraw = True

        # 1초마다 센서 다시 측정
        if time.ticks_diff(time.ticks_ms(), last_sensor) >= SENSOR_INTERVAL_MS:
            last_sensor = time.ticks_ms()
            read_sensors()
            redraw = True

        # 변경된 내용이 있을 때만 OLED 갱신
        if redraw:
            draw_screen()

        # 10ms 대기 (버튼 채터링 완화, CPU 점유율 감소)
        time.sleep_ms(10)

except KeyboardInterrupt:
    print("프로그램을 종료합니다.")

    # LED 끄고 OLED 에 종료 메시지 표시
    LED_RED.off()
    LED_GREEN.off()
    LED_BLUE.off()

    oled.fill(0)
    oled.text("PROGRAM STOP", 0, 25)
    oled.show()
