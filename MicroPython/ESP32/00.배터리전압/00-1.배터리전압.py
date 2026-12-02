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
        adc_value = adc.read()
        
        print(adc_value)

        time.sleep(1.0)

except KeyboardInterrupt:
    print("코드를 종료합니다.")
