import os
import re
import time
import shutil
import getpass
import tkinter as tk
from datetime import datetime

from PIL import Image, ImageTk
import pytesseract

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException


# Tesseract-OCR 실행 파일 경로 지정
# (pip install pytesseract 만으로는 OCR 엔진이 설치되지 않으므로
#  https://github.com/UB-Mannheim/tesseract/wiki 에서 Tesseract-OCR을 별도 설치해야 함)
_tesseract_cmd = shutil.which("tesseract")

if not _tesseract_cmd:
    for candidate in (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ):
        if os.path.exists(candidate):
            _tesseract_cmd = candidate
            break

if _tesseract_cmd:
    pytesseract.pytesseract.tesseract_cmd = _tesseract_cmd


# ==================================================
# 1. 사용자 입력
# ==================================================

print("=" * 50)
print("CGV 영화 예매 자동화")
print("=" * 50)

user_id = input("CGV 아이디: ")
user_pw = getpass.getpass("CGV 비밀번호: ")

movie_name = input("영화 제목: ")
region_name = input("지역 (예: 서울, 경기, 인천): ")
theater_name = input("극장 지점명 (예: 대전): ")

adult_count = int(input("일반 관람 인원: "))
teen_count = int(input("청소년 관람 인원: "))
special_count = int(input("우대 관람 인원: "))
senior_count = int(input("경로 관람 인원: "))

total_count = (
    adult_count + teen_count +
    special_count + senior_count
)

if total_count < 1:
    raise ValueError("관람 인원은 최소 1명이어야 합니다.")

# 1~8명 제한 확인
if max(adult_count, teen_count, special_count, senior_count) > 8:
    raise ValueError("각 인원 유형은 최대 8명까지 선택할 수 있습니다.")


# ==================================================
# 2. Selenium 설정
# ==================================================

options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 15)


def wait_click(locator):
    """요소가 클릭 가능할 때까지 대기하고 클릭"""
    element = wait.until(
        EC.element_to_be_clickable(locator)
    )
    element.click()
    return element


def wait_element(locator):
    """요소가 나타날 때까지 대기"""
    return wait.until(
        EC.presence_of_element_located(locator)
    )


def click_text(tag, text):
    """태그 안에 특정 텍스트가 포함된 요소 클릭"""
    locator = (
        By.XPATH,
        f"//{tag}[contains(normalize-space(.), '{text}')]"
    )
    wait_click(locator)


def type_like_keyboard(element, text, delay=0.15):
    """한 번에 붙여넣지 않고 한 글자씩 실제 키 입력처럼 전송"""
    element.click()

    for char in text:
        element.send_keys(char)
        time.sleep(delay)


def click_element_js(element):
    """다른 요소에 가려져 일반 click()이 막히는 경우를 대비해 JS로 클릭"""
    driver.execute_script(
        "arguments[0].scrollIntoView({block: 'center'});",
        element
    )
    driver.execute_script("arguments[0].click();", element)


def dismiss_possible_alert(timeout=3):
    """로그인 직후 뜨는 크롬 보안 경고(얼럿)를 엔터(확인)로 닫기"""
    try:
        WebDriverWait(driver, timeout).until(EC.alert_is_present())
        driver.switch_to.alert.accept()
        print("보안 경고 확인 완료")
    except TimeoutException:
        pass


def recognize_captcha_text(image_path):
    """캡차 이미지를 전처리 후 OCR로 숫자만 추출"""
    try:
        image = Image.open(image_path).convert("L")

        # 작은 캡차 이미지를 확대하고 이진화해 OCR 인식률을 높임
        image = image.resize(
            (image.width * 3, image.height * 3),
            Image.LANCZOS
        )
        image = image.point(lambda p: 255 if p > 140 else 0)

        raw_text = pytesseract.image_to_string(
            image,
            config="--psm 7 -c tessedit_char_whitelist=0123456789"
        )

        # 이미지 닫기
        image.close()

        return re.sub(r"\D", "", raw_text)

    except Exception as e:
        print("OCR 인식 실패:", e)
        return ""


def open_captcha_viewer(image_path):
    """캡차 이미지를 별도 창으로 열고, 나중에 닫을 수 있도록 창 객체를 반환"""
    try:
        viewer = tk.Tk()
        viewer.title("캡차 이미지 확인")

        photo_image = ImageTk.PhotoImage(Image.open(image_path))

        label = tk.Label(viewer, image=photo_image)
        label.image = photo_image  # 가비지 컬렉션 방지
        label.pack()

        viewer.update()

        return viewer

    except Exception as e:
        print("이미지 창을 열지 못했습니다:", e)
        return None


def close_captcha_viewer(viewer):
    """열어둔 캡차 이미지 창 닫기"""
    if viewer is None:
        return

    try:
        viewer.destroy()
    except Exception:
        pass


# ==================================================
# 3. 단계별 실행 함수
# ==================================================
# 각 단계는 state 딕셔너리를 통해 서로 데이터를 주고받으며,
# 에러 발생 시 사용자가 지정한 단계부터 다시 실행할 수 있다.

def step_login(state):
    driver.get("https://cgv.co.kr/mem/login")

    # 아이디 입력 (키보드 입력 방식)
    type_like_keyboard(
        wait_element((By.ID, "loginInput1")),
        state["user_id"]
    )

    # 비밀번호 입력 (키보드 입력 방식)
    type_like_keyboard(
        wait_element((By.ID, "loginInput2")),
        state["user_pw"]
    )

    # 캡차 이미지 캡처
    print("\n캡차 이미지를 캡처합니다.")

    captcha = wait_element(
        (By.CSS_SELECTOR, "canvas[aria-label='캡차 이미지']")
    )

    os.makedirs("screenshots", exist_ok=True)

    captcha_path = os.path.abspath(
        "screenshots/captcha.png"
    )

    captcha.screenshot(captcha_path)

    print("캡차 이미지:", captcha_path)

    # 이미지 분석 라이브러리(OCR)로 캡차 숫자 인식
    recognized_number = recognize_captcha_text(captcha_path)

    captcha_viewer = None

    if recognized_number:
        print("OCR 인식 결과:", recognized_number)
    else:
        print("OCR로 숫자를 인식하지 못했습니다. 이미지를 직접 확인하세요.")
        captcha_viewer = open_captcha_viewer(captcha_path)

    # OCR 결과를 확인하고, 틀렸다면 직접 수정 입력 (Enter만 누르면 OCR 결과 사용)
    captcha_number = input(
        f"캡차 숫자 확인 (인식 결과: {recognized_number or '없음'})."
        " 맞으면 Enter, 틀리면 직접 입력: "
    ).strip()

    # 캡차 숫자 확인이 끝났으므로 열어둔 이미지 창 닫기
    close_captcha_viewer(captcha_viewer)

    if not captcha_number:
        captcha_number = recognized_number

    if not captcha_number:
        raise Exception("캡차 숫자를 입력하지 않았습니다.")

    # 캡차 숫자 입력 (키보드 입력 방식)
    type_like_keyboard(
        wait_element((By.ID, "loginInput3")),
        captcha_number
    )

    # 로그인 버튼 클릭
    wait_click((
        By.CSS_SELECTOR,
        "button[type='submit'].btn-100.fill-main"
    ))

    print("로그인 요청 완료")

    # 로그인 직후 뜨는 크롬 보안 경고(얼럿)를 확인(엔터) 처리
    dismiss_possible_alert()

    # 로그인 이후 화면 전환 대기
    wait.until(
        lambda d: "/mem/login" not in d.current_url
    )

    print("로그인 완료")


def step_search_movie(state):
    driver.get("https://cgv.co.kr/tme/itgrSrch")

    # 검색어 입력 (키보드 입력 방식)
    search_input = wait_element((By.ID, "swrd"))

    type_like_keyboard(search_input, state["movie_name"])

    # 검색 버튼 클릭
    wait_click((
        By.CSS_SELECTOR,
        "button.btn-sch[title='검색하기']"
    ))

    wait_element((
        By.CSS_SELECTOR,
        "[class*='tmes01040_infoWrap']"
    ))

    movie_cards = driver.find_elements(
        By.CSS_SELECTOR,
        "[class*='tmes01040_infoWrap']"
    )

    selected_movie = None

    for card in movie_cards:

        try:
            title = card.find_element(
                By.CSS_SELECTOR,
                "[class*='tmes01040_movieTitle'] b"
            ).text.strip()

            print("검색된 영화:", title)

            if state["movie_name"] in title:
                selected_movie = card
                break

        except StaleElementReferenceException:
            continue

    if selected_movie is None:
        raise Exception(f"영화를 찾을 수 없습니다: {state['movie_name']}")

    print("선택 영화:", state["movie_name"])

    movie_reserve_button = selected_movie.find_element(
        By.XPATH,
        ".//button[contains(normalize-space(.), '예매하기')]"
    )

    driver.execute_script(
        "arguments[0].click();",
        movie_reserve_button
    )


def step_select_region(state):
    # 지역 버튼에서 입력한 지역 찾기
    region_button = wait.until(
        EC.element_to_be_clickable((
            By.XPATH,
            f"//li/button[contains(normalize-space(.), '{state['region_name']}')]"
        ))
    )

    region_button.click()

    time.sleep(1)


def step_select_theater(state):
    theater_button = wait.until(
        EC.element_to_be_clickable((
            By.XPATH,
            f"//button[.//p[normalize-space()='{state['theater_name']}']]"
        ))
    )

    theater_button.click()

    time.sleep(1)

    # 극장 선택 버튼
    wait_click((
        By.XPATH,
        "//button[normalize-space()='극장선택']"
    ))

    print("극장 선택 완료")


def step_select_time(state):
    time_buttons = wait.until(
        EC.presence_of_all_elements_located((
            By.CSS_SELECTOR,
            "button.screenInfo_timeLink__45VfR"
            "[aria-disabled='false']"
        ))
    )

    now = datetime.now()

    available_times = []

    for button in time_buttons:

        try:
            time_text = button.find_element(
                By.CSS_SELECTOR,
                ".screenInfo_start__6BZbu"
            ).text.strip()

            show_time = datetime.strptime(
                time_text,
                "%H:%M"
            ).replace(
                year=now.year,
                month=now.month,
                day=now.day
            )

            # 현재 시각 이후의 상영 시간만 선택
            if show_time >= now:
                available_times.append(
                    (show_time, time_text)
                )

        except (ValueError, StaleElementReferenceException):
            continue

    if not available_times:
        raise Exception(
            "현재 시각 이후에 예매 가능한 상영 시간이 없습니다."
        )

    # 가장 가까운 미래 상영 시간
    selected_time = min(
        available_times,
        key=lambda item: item[0]
    )

    print("선택 상영 시간:", selected_time[1])

    state["selected_time"] = selected_time[1]

    time_button = wait.until(
        EC.element_to_be_clickable((
            By.XPATH,
            "//button[contains(@class, 'screenInfo_timeLink')"
            "][.//span[contains(@class, 'screenInfo_start')"
            f" and normalize-space()='{selected_time[1]}']]"
        ))
    )

    time_button.click()


def step_select_personnel(state):
    wait_element((
        By.CSS_SELECTOR,
        "section[class*='cnms01520_personnel']"
    ))

    personnel_section = driver.find_element(
        By.CSS_SELECTOR,
        "section[class*='cnms01520_personnel']"
    )

    personnel = {
        "일반": state["adult_count"],
        "청소년": state["teen_count"],
        "우대": state["special_count"],
        "경로": state["senior_count"]
    }

    groups = personnel_section.find_elements(
        By.CSS_SELECTOR,
        "div[class*='numberChoice_NumberWrap']"
    )

    for group in groups:

        label = group.find_element(
            By.CSS_SELECTOR,
            "div[class*='numberChoice_label']"
        ).text.strip()

        # 라벨에 부가 안내 문구가 포함될 수 있으므로
        # 앞부분을 기준으로 유형 판별
        for category, count in personnel.items():

            if label.startswith(category):

                if count == 0:
                    break

                button = group.find_element(
                    By.XPATH,
                    f".//button[@aria-label='{count} 선택']"
                )

                button.click()

                print(f"{category}: {count}명")

                break

    # 인원 선택 버튼
    wait_click((
        By.CSS_SELECTOR,
        "button[class*='cnms01520_btnBgAnimation']"
    ))

    print("관람 인원 설정 완료")


def step_select_seat(state):
    wait.until(
        EC.presence_of_element_located((
            By.CSS_SELECTOR,
            "div.seatMap_seatPositionWrap__v5y_3"
        ))
    )

    # 현재 선택 가능한 좌석 추출
    seats = driver.find_elements(
        By.CSS_SELECTOR,
        "button.seatMap_seatNumber__JHck5"
    )

    available_seats = []

    for seat in seats:

        try:
            seat_class = seat.get_attribute("class")

            if (
                seat.is_enabled()
                and "seatMap_seatDisabled__II0B_" not in seat_class
            ):
                seat_name = seat.find_element(
                    By.TAG_NAME,
                    "span"
                ).text.strip()

                available_seats.append(seat_name)

        except StaleElementReferenceException:
            continue

    total_count = state["total_count"]

    print("선택 가능한 좌석:", len(available_seats))
    print("필요한 좌석:", total_count)

    if len(available_seats) < total_count:
        raise Exception("선택 가능한 좌석이 부족합니다.")

    # 좌석 목록을 사용자에게 보여주기
    print("\n좌석 목록")

    for seat_name in available_seats:
        print(seat_name, end=" ")

    print()

    # 좌석은 화면에서 확인하고 직접 선택
    # 좌석 상태와 연석 여부를 확인하기 위한 단계
    seat_input = input(
        f"\n선택할 좌석 {total_count}개를 입력하세요."
        "\n예: A6,A7\n좌석 번호: "
    )

    selected_seats = [
        seat.strip().upper()
        for seat in seat_input.split(",")
        if seat.strip()
    ]

    if len(selected_seats) != total_count:
        raise ValueError("입력한 좌석 수가 관람 인원과 다릅니다.")

    if len(set(selected_seats)) != total_count:
        raise ValueError("중복된 좌석이 있습니다.")

    if not set(selected_seats).issubset(set(available_seats)):
        raise ValueError("선택할 수 없는 좌석이 포함되어 있습니다.")

    # 좌석 선택
    for seat_name in selected_seats:

        seat_button = wait.until(
            EC.presence_of_element_located((
                By.XPATH,
                "//button[contains(@class, 'seatMap_seatNumber')"
                f"][.//span[normalize-space()='{seat_name}']]"
            ))
        )

        click_element_js(seat_button)

        print("좌석 선택:", seat_name)

    state["selected_seats"] = selected_seats

    # 선택된 좌석 확인
    print("\n선택 좌석:", selected_seats)


def step_confirm_seat(state):
    wait_click((
        By.XPATH,
        "//button[normalize-space()='선택완료']"
    ))

    print("좌석 선택 완료 버튼 클릭")


def step_go_to_payment(state):
    """결제 금액 확인 화면의 결제하기 버튼 클릭"""
    wait_click((
        By.XPATH,
        "//button[contains(@class, 'fill-main')"
        " and not(contains(@class, 'c-white'))]"
        "[contains(normalize-space(.), '결제하기')]"
    ))

    print("결제하기 버튼 클릭 (결제 금액 확인)")


def step_finalize_payment(state):
    """최종 결제 화면의 결제하기 버튼 클릭 (실제 결제 확정)"""
    wait_click((
        By.XPATH,
        "//button[contains(@class, 'fill-main')"
        " and contains(@class, 'c-white')]"
        "[normalize-space()='결제하기']"
    ))

    print("결제하기 버튼 클릭 (최종 결제 확정)")


def step_show_summary(state):
    print("\n" + "=" * 50)
    print("예매 완료")
    print("=" * 50)

    print("영화:", state["movie_name"])
    print("지역:", state["region_name"])
    print("극장:", state["theater_name"])
    print("상영 시간:", state.get("selected_time"))
    print("관람 인원:", state["total_count"])
    print("선택 좌석:", ", ".join(state.get("selected_seats", [])))

    print("\n결제 및 예매가 완료되었습니다.")

    input("\n화면 확인 후 Enter를 누르면 브라우저를 종료합니다.")


STEPS = [
    (1, "CGV 로그인", step_login),
    (2, "영화 검색", step_search_movie),
    (3, "지역 선택", step_select_region),
    (4, "극장 지점 선택", step_select_theater),
    (5, "상영 시간 선택", step_select_time),
    (6, "관람 인원 선택", step_select_personnel),
    (7, "좌석 선택", step_select_seat),
    (8, "좌석 선택 완료", step_confirm_seat),
    (9, "결제 금액 확인", step_go_to_payment),
    (10, "최종 결제 확정", step_finalize_payment),
    (11, "예매 완료 확인", step_show_summary),
]


def choose_restart_step(failed_step_num):
    """에러 발생 시 다시 시작할 단계를 메뉴로 선택"""

    print("\n" + "-" * 50)
    print("오류가 발생하여 처리가 중단되었습니다.")
    print("다시 시작할 단계를 선택하세요.")
    print("-" * 50)

    for step_num, step_name, _ in STEPS:
        marker = " <- 실패 지점" if step_num == failed_step_num else ""
        print(f"  {step_num}. {step_name}{marker}")

    print("  0. 종료")

    while True:
        choice = input("\n단계 번호 입력: ").strip()

        if choice == "0":
            return None

        if choice.isdigit() and 1 <= int(choice) <= len(STEPS):
            return int(choice)

        print("올바른 번호를 입력하세요.")


# ==================================================
# 4. 단계 실행 (에러 발생 시 지정 단계부터 재시작)
# ==================================================

state = {
    "user_id": user_id,
    "user_pw": user_pw,
    "movie_name": movie_name,
    "region_name": region_name,
    "theater_name": theater_name,
    "adult_count": adult_count,
    "teen_count": teen_count,
    "special_count": special_count,
    "senior_count": senior_count,
    "total_count": total_count,
}

def run_steps(start_step, state):
    """start_step부터 끝까지 단계 실행.

    모든 단계가 성공하면 None, 실패하면 실패한 단계 번호를 반환한다.
    """

    try:
        for step_num, step_name, step_func in STEPS:

            if step_num < start_step:
                continue

            print(f"\n[{step_num}] {step_name}")
            step_func(state)

        return None

    except TimeoutException as e:
        print("\n요소를 찾지 못했거나 페이지 전환 시간이 초과되었습니다.")
        print("현재 URL:", driver.current_url)
        print("오류:", e)
        return step_num

    except Exception as e:
        print("\n자동화 오류:", e)
        return step_num


start_step = 1

try:
    while True:

        failed_step = run_steps(start_step, state)

        if failed_step is None:
            break  # 모든 단계 정상 완료

        print(f"\n[{failed_step}단계] 실패 - 자동으로 한 번 더 재시도합니다...")

        failed_step = run_steps(failed_step, state)

        if failed_step is None:
            break  # 재시도 성공, 모든 단계 완료

        restart_step = choose_restart_step(failed_step)

        if restart_step is None:
            print("자동화를 종료합니다.")
            break

        start_step = restart_step

finally:
    input("\n브라우저를 종료하려면 Enter를 누르세요.")
    driver.quit()
