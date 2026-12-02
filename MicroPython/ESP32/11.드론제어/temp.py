"""
==================================================
ESP32 MicroPython - pyDrone BLE 드론 조종 (안전 기능 강화 버전)
==================================================

[개념 설명]
- 쿼드콥터(Quadcopter) : 프로펠러(모터) 4개로 나는 드론
- 조종 입력 4축
  · Roll(롤)     : 좌우 기울기
  · Pitch(피치)  : 앞뒤 기울기
  · Yaw(요)      : 제자리 회전
  · Throttle(스로틀) : 상승 / 하강
- IMU 센서 보정(Calibration) : 기체를 수평으로 놓고 센서의 기준값을 맞추는 과정
  (보정이 끝나기 전에는 이륙을 막아 사고를 예방)
- 호버링(Hovering) : 같은 높이와 위치에서 정지해 떠 있는 것
- BLE(Bluetooth Low Energy) : 저전력 블루투스.
  ESP32 는 Peripheral(주변 장치)로 이름을 알리며(광고) 연결을 기다리고,
  스마트폰 조종 앱(Central)이 6바이트 조종 패킷을 보내(Write) 드론을 제어함
- 타임아웃(Timeout) : 정해진 시간 동안 신호가 없으면 안전 동작을 하는 기능

[BLE 조종 패킷 (최소 6바이트)]
- [0번][1번 Roll][2번 Pitch][3번 Yaw][4번 Throttle][5번 명령 코드]
- 1~4번 바이트 변환 : 100 이하는 (값 - 100), 101~154 는 0(중립), 155 이상은 (값 - 155)
- 5번 명령 코드 : 24 이륙 / 72 착륙 / 136 긴급 정지 / 40 센서 보정 / 1, 2 앱 버튼

[프로그램 설명]
- 드론제어.py 에 안전 기능을 더한 버전
  1) 시작할 때 센서 보정을 하고, 보정이 끝나지 않으면 이륙 명령을 차단
  2) 패킷 길이를 검사하여 6바이트보다 짧은 데이터는 무시
  3) 긴급 정지(136)를 받으면 모터를 멈추고 재부팅 전까지 조종을 잠금
  4) 비행 중 1초 이상 BLE 데이터가 없으면 조종축을 중립(0)으로 되돌림
  5) 동작 내용을 시간(ms)과 함께 콘솔에 로그로 출력
- drone 모듈이 없어도(일반 ESP32) BLE 통신 확인용으로 실행 가능

[주의사항]
- 처음에는 반드시 프로펠러를 분리한 상태에서 각 입력을 확인
- 실제 호버링 성능과 통신 두절 시 동작은 기체와 펌웨어에 따라 다르므로
  안전한 공간에서 충분히 테스트

[필요한 파일 / 환경]
- 01Studio pyDrone 전용 펌웨어(drone 모듈 포함)
- ble_simple_peripheral.py, ble_advertising.py
==================================================
"""

import bluetooth                         # BLE 블루투스 통신 모듈
import ble_simple_peripheral             # BLE 주변 장치 모듈
import time                              # 시간 지연 및 측정 모듈

# ============================================================
# 1. 기본 설정
# ============================================================

DEVICE_NAME = "pyDrone_알로하"            # 스마트폰에서 검색할 블루투스 이름

PACKET_MIN_LENGTH = 6                    # 수신 패킷 최소 길이(바이트)

CMD_STOP = 136                           # 비상 정지: 모든 모터 즉시 정지
CMD_TAKE_OFF = 24                        # 이륙: 지정 높이까지 상승
CMD_LANDING = 72                         # 착륙: 천천히 하강 후 모터 정지
CMD_CALIBRATION = 40                     # 센서 보정 요청
CMD_BUTTON_1 = 1                         # 스마트폰 앱 버튼 1 입력
CMD_BUTTON_2 = 2                         # 스마트폰 앱 버튼 2 입력

BLE_TIMEOUT_MS = 1000                    # 1초간 수신이 없으면 조종 입력 중립화

# ============================================================
# 2. 드론 객체 생성
# ============================================================

# flightmode=0: 무헤드 모드(주변 환경 기준으로 방향 조종)
# debug=0: 디버그 출력 최소화
# drone 모듈은 01Studio pyDrone 전용 펌웨어에서 제공됩니다.
try:
    import drone                            # 전용 펌웨어에 포함된 비행 제어 모듈
    d = drone.DRONE(flightmode=0, debug=0)  # 비행 제어 객체 생성
    DRONE_READY = True                      # 비행 제어 사용 가능
    print("[초기화] pyDrone 비행 제어 모듈 준비 완료")
except Exception as e:
    d = None                                # 객체 생성 실패
    DRONE_READY = False                     # 비행 제어 사용 불가
    print("[오류] 비행 제어 모듈 초기화 실패:", e)
    print("[안내] 01Studio pyDrone 전용 펌웨어를 확인하세요.")

# ============================================================
# 3. BLE 주변 장치 생성
# ============================================================

ble = bluetooth.BLE()                       # ESP32 BLE 기능 활성화
peripheral = ble_simple_peripheral.BLESimplePeripheral(
    ble,
    name=DEVICE_NAME                         # BLE 광고 이름 설정
)

is_flying = False                            # 현재 비행 상태
is_emergency_stopped = False                 # 비상 정지 잠금 상태
last_rx_time = time.ticks_ms()               # 마지막 데이터 수신 시각
timeout_reported = False                     # 타임아웃 중복 로그 방지

# ============================================================
# 4. 공통 로그 함수
# ============================================================

# 로그 출력 함수 : 프로그램 시작 후 경과 시간(ms)과 메시지를 함께 출력
def log(message):
    """시간과 함께 한국어 로그를 출력하는 함수"""
    print("[{} ms] {}".format(time.ticks_ms(), message))


# ============================================================
# 5. 센서 보정 함수
# ============================================================

# 센서 보정 함수 : 보정이 끝나면 True, 시간 초과나 오류면 False 반환
# - 기체를 수평으로 놓고 움직이지 않아야 정상적으로 완료됨
def do_calibration(timeout_ms=20000):
    """기체의 IMU 센서 보정이 완료될 때까지 대기하는 함수"""

    if not DRONE_READY:
        log("비행 제어 모듈이 없어 센서 보정을 할 수 없습니다.")
        return False

    log("센서 보정을 시작합니다. 기체를 수평으로 놓아주세요.")
    start = time.ticks_ms()

    try:
        while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
            cal_data = d.read_cal_data()     # 센서 보정 진행 데이터 읽기
            log("센서 보정 데이터: {}".format(cal_data))

            if d.read_calibrated():          # 보정 완료 여부 확인
                log("센서 보정이 완료되었습니다.")
                return True

            time.sleep_ms(100)               # 0.1초 대기

        log("센서 보정 시간이 초과되었습니다.")
        return False

    except Exception as e:
        log("센서 보정 중 오류: {}".format(e))
        return False


# ============================================================
# 6. 조이스틱 데이터 변환 함수
# ============================================================

# 조이스틱 변환 함수 : 앱이 보낸 바이트(0~255)를 조종값(-100~100)으로 바꿔 반환
# - 101~154 는 손을 뗀 상태(중립)로 보고 0 으로 처리 (데드존)
def convert_stick_value(value):
    """RC 앱의 조이스틱 바이트를 -100~100 범위로 변환하는 함수"""

    # 01Studio 공식 BLE 예제의 중앙 데드존 처리
    if 100 < value < 155:
        return 0                            # 중앙 구간은 중립값

    elif value <= 100:
        return value - 100                  # 아래쪽 범위: -100~0

    else:
        return value - 155                  # 위쪽 범위: 0~100


# ============================================================
# 7. 착륙 함수
# ============================================================

# 착륙 함수 : 착륙 명령을 보내고 비행 상태(is_flying)를 해제
def do_landing():
    """공식 landing() API로 천천히 착륙시키는 함수"""

    global is_flying

    if not DRONE_READY:
        log("비행 제어 모듈이 없어 착륙할 수 없습니다.")
        return

    try:
        log("착륙을 시작합니다.")
        d.landing()                         # 완만한 착륙 명령
        is_flying = False                   # 착륙 명령 전달 후 상태 변경
        log("착륙 명령을 전달했습니다.")

    except Exception as e:
        log("착륙 처리 중 오류: {}".format(e))


# ============================================================
# 8. 비상 정지 함수
# ============================================================

# 비상 정지 함수 : 모터를 즉시 멈추고 재부팅 전까지 조종을 잠금
def emergency_stop():
    """긴급 상황에서 모든 모터를 즉시 정지시키는 함수"""

    global is_flying, is_emergency_stopped

    if not DRONE_READY:
        log("비행 제어 모듈이 없어 비상 정지를 할 수 없습니다.")
        return

    try:
        d.stop()                            # 공식 API: 모든 모터 즉시 정지
        is_flying = False                   # 비행 상태 해제
        is_emergency_stopped = True         # 재부팅 전까지 조종 잠금
        log("비상 정지: 모든 모터 정지 명령을 전달했습니다.")

    except Exception as e:
        log("비상 정지 중 오류: {}".format(e))


# ============================================================
# 9. BLE 수신 및 드론 제어 함수
# ============================================================

# BLE 수신 콜백 함수 : 스마트폰에서 패킷이 도착하면 자동으로 호출됨
# - 패킷 길이 검사 → 조종축 변환 → 명령 코드(긴급 정지, 이륙, 착륙, 보정) 처리
# - 비행 중에는 조종축 값을 비행 제어기에 전달
def on_rx(data):
    """스마트폰에서 BLE 데이터가 수신되면 실행되는 콜백 함수"""

    global last_rx_time, timeout_reported
    global is_flying, is_emergency_stopped

    try:
        # read[5]를 사용하기 전에 데이터 길이부터 검사
        if len(data) < PACKET_MIN_LENGTH:
            log("패킷 길이 오류: {}바이트 수신".format(len(data)))
            log("최소 6바이트가 필요합니다. 원본 데이터: {}".format(data))
            return

        last_rx_time = time.ticks_ms()      # 마지막 수신 시각 갱신
        timeout_reported = False            # 타임아웃 상태 초기화

        # 수신 데이터를 16진수 문자열로 출력
        hex_data = " ".join("{:02X}".format(v) for v in data)
        log("블루투스 수신 데이터: {}".format(hex_data))

        # 바이트 1~4를 네 가지 조종축으로 변환
        rol = convert_stick_value(data[1])  # Roll: 좌우 기울기
        pit = convert_stick_value(data[2])  # Pitch: 앞뒤 기울기
        yaw = convert_stick_value(data[3])  # Yaw: 좌우 회전
        thr = convert_stick_value(data[4])  # Throttle: 상승/하강

        command = data[5]                   # 마지막 바이트에서 버튼 명령 읽기

        log("Roll(좌우): {}".format(rol))
        log("Pitch(앞뒤): {}".format(pit))
        log("Yaw(회전): {}".format(yaw))
        log("Throttle(상하): {}".format(thr))
        log("명령 코드: {} (0x{:02X})".format(command, command))

        if not DRONE_READY:
            log("비행 제어 모듈이 준비되지 않아 명령을 실행하지 않습니다.")
            return

        # 비상 정지는 가장 먼저 검사
        if command == CMD_STOP:
            emergency_stop()
            return

        # 비상 정지 후에는 재부팅 전까지 일반 조종 명령 차단
        if is_emergency_stopped:
            log("비상 정지 상태입니다. 재부팅 전까지 조종을 차단합니다.")
            return

        # 이륙 명령
        if command == CMD_TAKE_OFF:
            if not d.read_calibrated():
                log("센서 보정이 완료되지 않아 이륙을 차단합니다.")
                return

            if not is_flying:
                log("이륙 명령: 목표 높이 120cm")
                d.take_off(distance=120)    # 공식 API: 이륙 후 목표 높이 유지
                is_flying = True
            else:
                log("이미 비행 중입니다. 중복 이륙을 무시합니다.")
            return

        # 착륙 명령
        elif command == CMD_LANDING:
            do_landing()
            return

        # 센서 보정 명령
        elif command == CMD_CALIBRATION:
            if is_flying:
                log("비행 중에는 센서 보정을 실행하지 않습니다.")
            else:
                do_calibration()
            return

        # 스마트폰 앱의 버튼 1
        elif command == CMD_BUTTON_1:
            log("스마트폰 버튼 1이 눌렸습니다.")

        # 스마트폰 앱의 버튼 2
        elif command == CMD_BUTTON_2:
            log("스마트폰 버튼 2가 눌렸습니다.")

        # 지상에서는 조종축 입력을 적용하지 않음
        if not is_flying:
            log("지상 대기 상태입니다. 이륙 명령을 기다립니다.")
            return

        # 비행 중 네 축의 조종값을 비행 제어기에 전달
        d.control(rol=rol, pit=pit, yaw=yaw, thr=thr)

        if rol == 0 and pit == 0 and yaw == 0 and thr == 0:
            log("조종축 중립 입력: 비행 제어기의 호버링 유지 기능에 맡깁니다.")

    except Exception as e:
        log("BLE 데이터 처리 중 예외 발생: {}".format(e))


# ============================================================
# 10. BLE 통신 타임아웃 감시 함수
# ============================================================

# BLE 통신 시간 초과 감시 함수 : 메인 루프에서 계속 호출됨
# - 비행 중 1초 이상 수신이 없으면 조종값을 중립으로 되돌림 (한 번만 실행)
def check_ble_timeout():
    """비행 중 BLE 조종 데이터가 끊겼는지 확인하는 함수"""

    global timeout_reported

    if not is_flying or is_emergency_stopped or timeout_reported:
        return

    elapsed = time.ticks_diff(time.ticks_ms(), last_rx_time)

    if elapsed > BLE_TIMEOUT_MS:
        timeout_reported = True
        log("BLE 데이터 수신 시간 초과: 조종축을 중립으로 변경합니다.")

        try:
            d.control(rol=0, pit=0, yaw=0, thr=0)  # 중립 조종값 전달
        except Exception as e:
            log("중립 조종값 전달 실패: {}".format(e))


# ============================================================
# 11. 프로그램 실행
# ============================================================

try:
    log("블루투스 드론 제어 프로그램을 시작합니다.")
    log("BLE 장치 이름: {}".format(DEVICE_NAME))

    if DRONE_READY:
        calibration_success = do_calibration()  # 시작 시 센서 보정
        if not calibration_success:
            log("센서 보정 실패: 이륙 명령은 실행되지 않습니다.")
    else:
        log("BLE 통신만 가능하며 실제 비행 제어는 비활성 상태입니다.")
        log("01Studio pyDrone 전용 펌웨어 설치 여부를 확인하세요.")

    peripheral.on_write(on_rx)              # BLE 수신 콜백 등록

    log("블루투스 주변 장치 준비 완료")
    log("스마트폰에서 '{}' 장치에 연결하세요.".format(DEVICE_NAME))
    log("버튼 1, 버튼 2, 이륙, 착륙, 정지 명령을 기다립니다.")

    while True:
        check_ble_timeout()                 # 통신 시간 초과 감시
        time.sleep_ms(20)                   # 짧은 대기로 CPU 점유율 완화

except KeyboardInterrupt:
    log("사용자 요청으로 프로그램을 종료합니다.")

    if DRONE_READY and is_flying:
        try:
            d.landing()                     # 일반 종료 시 정상 착륙 시도
            log("종료 전 착륙 명령을 전달했습니다.")
        except Exception as e:
            log("종료 중 착륙 명령 실패: {}".format(e))

except Exception as e:
    log("프로그램에서 치명적인 오류 발생: {}".format(e))

    if DRONE_READY:
        try:
            d.stop()                        # 예외 발생 시 공식 정지 API 실행
            log("오류 대응으로 모터 정지 명령을 전달했습니다.")
        except Exception as stop_error:
            log("모터 정지 명령도 실패했습니다: {}".format(stop_error))

finally:
    log("블루투스 드론 제어 프로그램이 종료되었습니다.")