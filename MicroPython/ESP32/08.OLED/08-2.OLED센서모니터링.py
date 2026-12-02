"""
==================================================
ESP32 MicroPython - OLED 센서 모니터링 (조도, 온습도, RGB LED)
==================================================

[모니터링(Monitoring)이란?]
- 센서 값이나 장치 상태를 계속 측정해서 사람이 확인할 수 있게 보여 주는 것
- 콘솔 대신 OLED 에 표시하면 컴퓨터 없이도 현재 상태를 바로 확인 가능

[사용하는 부품]
- 조도센서(CdS) : 빛이 많을수록 저항이 낮아져 ADC 값(0 ~ 4095)이 커짐
                  (이 보드에서는 어두울수록 값이 작음)
- DHT11 온습도센서 : 온도(°C)와 습도(%RH)를 측정, 최소 1초 간격으로 측정해야 함
- RGB LED : 빨강/초록/파랑 LED 3개가 합쳐진 부품
- OLED(SSD1306) : 128 x 64 흑백 화면, 기본 폰트는 영어/숫자 전용 (한 줄 16글자)

[프로그램 설명]
- 조도, 온도, 습도를 1초마다 측정하여 OLED 와 콘솔에 표시
- 조도값이 500 미만(어두움)이면 RGB LED 를 켜서 흰색 조명으로 사용 (자동 조명)
  500 이상(밝음)이면 RGB LED 를 끔
- OLED 화면 구성
    SENSOR MONITOR    ← 제목
    ----------------
    LIGHT: 1234       ← 조도 ADC 값
    TEMP : 25 C       ← 온도
    HUMI : 40 %       ← 습도
    RGB:ON DARK       ← RGB LED 상태 (ON/OFF)와 밝기 판단(DARK/BRIGHT)
    [#######     ]    ← 조도 막대 그래프 (밝을수록 길어짐)
- DHT11 측정에 실패하면 이전 값을 유지하고 콘솔에 오류를 출력

[핀 정보]
- 조도센서  : GPIO 8  (ADC 입력)
- DHT11     : GPIO 18
- RED LED   : GPIO 21
- GREEN LED : GPIO 47
- BLUE LED  : GPIO 48
- OLED SDA  : GPIO 43
- OLED SCL  : GPIO 44

[필요한 파일]
- ssd1306.py (ESP32 에 업로드되어 있어야 함)
==================================================
"""

from machine import Pin, ADC, SoftI2C   # GPIO 핀 / ADC / 소프트웨어 I2C 통신 클래스
import ssd1306                      # OLED(SSD1306) 드라이버
import dht                          # DHT11/DHT22 센서 드라이버
import time                         # 지연(sleep) 기능 사용

# ==========================================
# 1. 센서 설정
# ==========================================

# 조도센서 : GPIO 8번 핀을 ADC 입력으로 사용, 11dB 감쇠(약 0 ~ 3.3V 측정)
cds_sensor = ADC(Pin(8))
cds_sensor.atten(ADC.ATTN_11DB)

# 온습도센서 : GPIO 18번 핀에 연결된 DHT11
dht11 = dht.DHT11(Pin(18))

# ==========================================
# 2. RGB LED 설정
# ==========================================

# 각 색상 LED를 디지털 출력 핀으로 설정 (on/off 제어)
LED_RED = Pin(21, Pin.OUT)
LED_GREEN = Pin(47, Pin.OUT)
LED_BLUE = Pin(48, Pin.OUT)

# 어두움 판단 기준값 (이 값보다 작으면 어두운 것으로 판단)
DARK_THRESHOLD = 500

# ==========================================
# 3. OLED 설정
# ==========================================

# 소프트웨어 방식 I2C 사용 (SDA=GPIO43, SCL=GPIO44)
# - 하드웨어 I2C(0번 포트)는 이 보드에서 ETIMEDOUT 오류가 날 수 있어 SoftI2C 사용
i2c = SoftI2C(sda=Pin(43), scl=Pin(44))

# 가로 128, 세로 64 픽셀 OLED 객체 생성
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

# ==========================================
# 4. 센서 읽기 함수
# ==========================================

# 조도센서의 ADC 값(0 ~ 4095)을 읽는 함수
def read_light():
    return cds_sensor.read()


# DHT11 에서 온도와 습도를 읽는 함수
# - 성공하면 (온도, 습도), 측정에 실패하면 (None, None) 반환
def read_dht():
    try:
        dht11.measure()
        return dht11.temperature(), dht11.humidity()
    except OSError as e:
        print("DHT11 오류:", e)
        return None, None

# ==========================================
# 5. RGB LED 제어 함수
# ==========================================

# 조도값에 따라 RGB LED 를 켜거나 끄는 함수 (자동 조명)
# - 어두우면 3색을 모두 켜서 흰색 조명 ON, 밝으면 OFF
# - LED 가 켜졌으면 True, 꺼졌으면 False 반환
def update_rgb(light):
    if light < DARK_THRESHOLD:
        LED_RED.on()
        LED_GREEN.on()
        LED_BLUE.on()
        return True
    else:
        LED_RED.off()
        LED_GREEN.off()
        LED_BLUE.off()
        return False

# ==========================================
# 6. OLED 출력 함수
# ==========================================

# 센서 값과 LED 상태를 OLED 화면에 표시하는 함수
# - temp, humi 가 None 이면 "--" 로 표시
def display_monitor(light, temp, humi, rgb_on):
    oled.fill(0)

    # 제목과 구분선
    oled.text("SENSOR MONITOR", 0, 0)
    oled.hline(0, 10, 128, 1)

    # 조도
    oled.text("LIGHT: {}".format(light), 0, 14)

    # 온도, 습도 (측정 실패 시 "--")
    if temp is None or humi is None:
        oled.text("TEMP : --", 0, 24)
        oled.text("HUMI : --", 0, 34)
    else:
        oled.text("TEMP : {} C".format(temp), 0, 24)
        oled.text("HUMI : {} %".format(humi), 0, 34)

    # RGB LED 상태 + 어두움/밝음 판단
    oled.text(
        "RGB:{} {}".format(
            "ON" if rgb_on else "OFF",
            "DARK" if rgb_on else "BRIGHT"
        ),
        0,
        44
    )

    # 조도 막대 그래프 : 테두리 + 안쪽을 ADC 값(0 ~ 4095) 비율만큼 채움
    oled.rect(0, 54, 128, 10, 1)
    oled.fill_rect(2, 56, int(124 * light / 4095), 6, 1)

    oled.show()

# ==========================================
# 7. 메인 실행
# ==========================================

print("Sensor Monitor Start")

# DHT11 이 실패해도 이전 값을 보여 주기 위해 마지막 값을 저장
temp = None
humi = None

try:
    while True:
        # 센서 측정
        light = read_light()
        new_temp, new_humi = read_dht()

        # 측정에 성공했을 때만 값 갱신
        if new_temp is not None:
            temp = new_temp
            humi = new_humi

        # 조도에 따라 RGB LED 제어
        rgb_on = update_rgb(light)

        # 콘솔 출력
        print("조도:{}  온도:{}°C  습도:{}%  RGB:{}".format(
            light, temp, humi, "ON" if rgb_on else "OFF"
        ))

        # OLED 출력
        display_monitor(light, temp, humi, rgb_on)

        # DHT11 은 최소 1초 간격으로 측정해야 함
        time.sleep(1)

except KeyboardInterrupt:
    print("프로그램을 종료합니다.")

    # LED 끄고 OLED 에 종료 메시지 표시
    LED_RED.off()
    LED_GREEN.off()
    LED_BLUE.off()
    oled.fill(0)
    oled.text("PROGRAM STOP", 0, 25)
    oled.show()
