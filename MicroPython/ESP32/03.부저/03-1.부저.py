from machine import Pin, PWM      # machine 모듈로부터 Pin과 PWM 클래스를 가져옴
import time                       # time 모듈을 가져옴, 지연(sleep) 기능 사용 가능

# PWM(Pin, freq, duty) : PWM 객체 생성 
# - Pin, freq, duty를 통해 PWM 객체를 생성하고 LED 밝기를 제어할 수 있음
# - duty는 0~1023 범위에서 설정 가능, 0이면 LED 꺼짐, 1023이면 최대 출력
melody_buzzer = PWM(Pin(6, Pin.OUT), freq=100, duty=0)
melody_buzzer.duty(0)  

frequency_list = [261,293,329,349,392,440,493,523]    # 도, 레, 미, 파, 솔, 라, 시, 도 음계 주파수 리스트

# try-except 블록을 사용하여 예외 발생 시 부저를 안전하게 종료하도록 함
try:
    while True:
        for frequency in frequency_list:            # 주파수 리스트를 순회하며 각 음을 재생
            melody_buzzer.duty(512)                 # 부저를 켜기 위해 duty를 512로 설정
            melody_buzzer.freq(int(frequency))      # 현재 주파수로 부저를 설정
            time.sleep_ms(500)                      # 500ms 동안 음을 재생
except:
    melody_buzzer.duty(0)                           # 부저를 끔
    melody_buzzer.deinit()                          # PWM 객체 해제
