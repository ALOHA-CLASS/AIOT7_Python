from machine import Pin,ADC     # machine 모듈로부터 Pin과 ADC 클래스를 가져옴
import time                     # time 모듈을 가져옴, 지연(sleep) 기능 사용 가능

# ADC(Pin) : 아날로그 입력 핀 객체 생성
# - read() 메서드로 0~4095 범위의 아날로그 값을 읽음
# 배터리 전압 측정을 위해 ADC를 사용함
adc = ADC(Pin(2))

try:
    while True:
        # ADC 값을 읽어 배터리 전압을 계산
        # adc.read() 가 반환하는 값은 0~4095 범위의 아날로그 값임
        # 이를 전압으로 변환하기 위해 5.02V 기준으로 스케일링하고 0.96을 곱함
        # 이유? ADC 값은 0~4095 범위이므로 5.02V 기준으로 나누어 실제 전압으로 변환하고,
        # 0.96을 곱하는 것은 회로의 전압 강하나 분압 비율을 보정하기 위함
        # 장착한 배터리가 5.02V 배터리라서 이를 기준으로 계산함
        voltage = adc.read() / 4095 * 5.02 * 0.96

        # 배터리 전압을 기준으로 잔량 퍼센트를 계산
        # 3.0V를 최소 전압, 4.25V를 최대 전압으로 가정하여 퍼센트 계산
        # * 수식 설명
        #   (voltage - 3.0) : 현재 전압에서 최소 전압을 뺌
        #   (4.25 - 3.0) : 최대 전압과 최소 전압의 차이
        #   * 100 : 퍼센트로 변환
        percent = (voltage - 3.0) / (4.25 - 3.0) * 100

        # 전압 (%) 형식으로 출력
        print("Voltage: {:.2f} V, Battery: {:.2f} %".format(voltage, percent))
        time.sleep(1.0)

except KeyboardInterrupt:
    print("코드를 종료합니다.")
