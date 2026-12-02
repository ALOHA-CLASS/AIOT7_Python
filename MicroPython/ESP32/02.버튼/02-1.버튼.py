from machine import Pin   # machine 모듈로부터 Pin 클래스를 가져옴
import time               # time 모듈을 가져옴, 지연(sleep) 기능 사용 가능

key1 = Pin(38, Pin.IN, Pin.PULL_UP)   # 버튼 핀 설정, 내부 풀업 저항 사용
prev_state = key1.value()             # 이전 버튼 상태 저장

while True:                             # 무한 루프 시작
    current_state = key1.value()        # 현재 버튼 상태 읽기
    if current_state != prev_state:     # 상태 변화 감지
        prev_state = current_state
        if current_state == 0:    # 버튼 눌림 감지
            print("click")        # 버튼 클릭 시 메시지 출력
        time.sleep(0.1)           # 디바운스 처리 위해 잠시 대기
                                  # * 디바운스?
                                  # 버튼을 누를 때 발생할 수 있는 잡음을 제거하기 위해 잠시 대기하는 것