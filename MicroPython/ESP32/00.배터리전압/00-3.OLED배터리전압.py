
from machine import Pin, ADC, I2C
import ssd1306
import time

# =====================================
# 1. ADC 설정 (배터리 전압 측정)
# =====================================

adc = ADC(Pin(2))

# =====================================
# 2. OLED 설정
# =====================================

i2c = I2C(
    0,
    scl=Pin(44),
    sda=Pin(43),
    freq=400000
)

oled = ssd1306.SSD1306_I2C(
    128,
    64,
    i2c
)

# =====================================
# 3. 배터리 전압 설정
# =====================================

# 기존 측정에 사용한 보정 계수
VOLTAGE_FACTOR = 5.02 * 0.96

# 배터리 전압 범위
MIN_VOLTAGE = 3.0
MAX_VOLTAGE = 4.25

# =====================================
# 4. 배터리 측정 함수
# =====================================

def read_battery():

    adc_value = adc.read()

    voltage = (
        adc_value / 4095
        * VOLTAGE_FACTOR
    )

    percent = (
        (voltage - MIN_VOLTAGE)
        / (MAX_VOLTAGE - MIN_VOLTAGE)
        * 100
    )

    # 배터리 잔량 범위 제한
    percent = max(0, min(100, percent))

    return adc_value, voltage, percent


# =====================================
# 5. OLED 출력 함수
# =====================================

def display_battery(voltage, percent):

    oled.fill(0)

    oled.text("BATTERY STATUS", 0, 0)

    oled.hline(0, 13, 128, 1)

    oled.text(
        "V : {:.2f} V".format(voltage),
        0,
        22
    )

    oled.text(
        "BAT : {:.1f} %".format(percent),
        0,
        42
    )

    # 배터리 잔량 바
    bar_x = 0
    bar_y = 56
    bar_width = 120
    bar_height = 7

    oled.rect(
        bar_x,
        bar_y,
        bar_width,
        bar_height,
        1
    )

    fill_width = int(
        (bar_width - 2) * percent / 100
    )

    if fill_width > 0:
        oled.fill_rect(
            bar_x + 1,
            bar_y + 1,
            fill_width,
            bar_height - 2,
            1
        )

    oled.show()


# =====================================
# 6. 메인 실행
# =====================================

print("Battery Monitor Start")

try:

    while True:

        adc_value, voltage, percent = read_battery()

        # 시리얼 출력
        print("ADC:", adc_value)

        print(
            "Voltage: {:.2f} V".format(voltage)
        )

        print(
            "Battery: {:.2f} %".format(percent)
        )

        print("------------------------")

        # OLED 출력
        display_battery(voltage, percent)

        time.sleep(1)

except KeyboardInterrupt:

    print("프로그램을 종료합니다.")

    oled.fill(0)
    oled.text("PROGRAM STOP", 0, 25)
    oled.show()
