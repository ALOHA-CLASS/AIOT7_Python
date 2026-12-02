from machine import Pin   # machine 모듈에서 Pin 클래스 가져오기
import time               # 시간 지연을 위한 time 모듈 가져오기


# ==========================================
# 1. 버튼 핀 설정
# ==========================================

key1 = Pin(38, Pin.IN, Pin.PULL_UP)  # GPIO 38번을 버튼1 입력 핀으로 설정
key2 = Pin(39, Pin.IN, Pin.PULL_UP)  # GPIO 39번을 버튼2 입력 핀으로 설정


# ==========================================
# 2. 버튼의 이전 상태 저장
# ==========================================

prev_state1 = key1.value()  # 버튼1의 초기 상태 저장 (1: 안 누름, 0: 누름)
prev_state2 = key2.value()  # 버튼2의 초기 상태 저장


# ==========================================
# 3. 버튼1 클릭 감지 함수
# ==========================================

def get_key1():

    # global 키워드
    # 함수 밖에서 선언한 전역 변수 prev_state1을
    # 함수 내부에서도 사용하고 값을 변경하겠다는 의미
    global prev_state1

    # 버튼1의 현재 상태 읽기
    current_state = key1.value()

    # 현재 상태와 이전 상태가 서로 다른지 확인
    # 즉, 버튼의 상태가 변경되었는지 확인
    if current_state != prev_state1:

        # 이전 상태를 현재 상태로 갱신
        # 다음 상태 변화를 비교하기 위해 필요
        prev_state1 = current_state

        # 현재 상태가 0이면 버튼을 누른 순간
        if current_state == 0:

            # 버튼 클릭이 감지되면 1 반환
            return 1

    else:
        # 버튼 상태에 변화가 없으면 0 반환
        return 0


# ==========================================
# 4. 버튼2 클릭 감지 함수
# ==========================================

def get_key2():

    # 함수 밖에 선언된 전역 변수 prev_state2 사용
    global prev_state2

    # 버튼2의 현재 상태 읽기
    current_state = key2.value()

    # 이전 상태와 현재 상태 비교
    if current_state != prev_state2:

        # 상태가 변경되었으므로 이전 상태 갱신
        prev_state2 = current_state

        # 버튼을 누른 순간인지 확인
        if current_state == 0:

            # 클릭 이벤트 발생
            return 1

    else:
        # 상태 변화가 없으면 0 반환
        return 0


# ==========================================
# 5. 버튼 입력 확인
# ==========================================

while True:

    # get_key1() 함수의 반환값이 1이면 버튼1 클릭
    if get_key1():
        print("key1 click")
        time.sleep(0.1)

    # get_key2() 함수의 반환값이 1이면 버튼2 클릭
    if get_key2():
        print("key2 click")
        time.sleep(0.1)