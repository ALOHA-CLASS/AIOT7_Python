import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import ElementClickInterceptedException


naver_id = input("네이버 아이디 : ")

# ==========================================
# 1. 게시글 설정
# ==========================================

LOGIN_URL = "https://nid.naver.com/nidlogin.login"

BLOG_URL = f"https://blog.naver.com/{naver_id}?Redirect=Write"

POST_TITLE = "Selenium으로 네이버 블로그 자동화하기"

POST_CONTENT = """안녕하세요. ALOHA CLASS입니다.

오늘은 Python Selenium을 활용한
네이버 블로그 글쓰기 자동화 실습입니다.

Selenium은 웹 브라우저를 자동으로 제어하는 도구입니다.

반복적인 웹 작업을 자동화할 수 있습니다.

감사합니다.
"""


# ==========================================
# 2. Chrome 브라우저 설정
# ==========================================

options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 30)


# ==========================================
# 3. 화면에 표시되는 편집 영역 찾기
# ==========================================

def find_editor(selector, name):

    elements = driver.find_elements(
        By.CSS_SELECTOR,
        selector
    )

    for element in elements:

        if not element.is_displayed():
            continue

        if element.size["width"] <= 0:
            continue

        if element.size["height"] <= 0:
            continue

        print(f"{name} 후보 발견")
        return element

    return None


# ==========================================
# 4. 편집 영역 입력
# ==========================================

def input_text(element, text):

    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center'});",
        element
    )

    # 편집 요소 클릭
    # (최신 스마트에디터는 보이는 영역이 contenteditable이 아니라
    #  클릭 시 화면 밖의 숨겨진 입력 버퍼가 포커스를 받는 구조라서
    #  클릭 자체가 가로채어질 수 있음 -> JS 클릭으로 대체)
    try:
        ActionChains(driver).move_to_element(
            element
        ).click().perform()

    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", element)

    time.sleep(0.5)

    # 클릭 후 실제로 키 입력을 받는 요소(숨겨진 입력 버퍼)에 입력
    active_element = driver.switch_to.active_element

    active_element.send_keys(text)


# ==========================================
# 5. 실행
# ==========================================

try:

    # --------------------------------------
    # 네이버 로그인
    # --------------------------------------

    print("[1] 네이버 로그인 페이지 이동")

    driver.get(LOGIN_URL)

    print("브라우저에서 직접 로그인하세요.")

    input("로그인 완료 후 Enter: ")

    # --------------------------------------
    # 발행 모드 선택
    # --------------------------------------

    print("\n발행 모드를 선택하세요.")
    print("1. 확인 발행 (내용 확인 후 y/n으로 최종 발행)")
    print("2. 바로 발행 (확인 없이 자동으로 발행까지 진행)")

    publish_mode = input("선택 (1/2): ").strip()

    while publish_mode not in ("1", "2"):
        publish_mode = input("1 또는 2를 입력하세요: ").strip()

    auto_publish = (publish_mode == "2")

    # --------------------------------------
    # 블로그 글쓰기 이동
    # --------------------------------------

    print("\n[2] 블로그 글쓰기 이동")

    driver.get(BLOG_URL)

    # 에디터 프레임 전환
    wait.until(
        EC.frame_to_be_available_and_switch_to_it(
            (By.ID, "mainFrame")
        )
    )

    print("[3] 에디터 접속 완료")

    # 고정 sleep 대신 제목 영역 문단이 실제로 렌더링될 때까지 대기
    wait.until(
        EC.presence_of_element_located(
            (
                By.CSS_SELECTOR,
                ".se-section-documentTitle .se-text-paragraph"
            )
        )
    )

    time.sleep(1)

    # --------------------------------------
    # 편집 가능한 요소 탐색
    # --------------------------------------

    print("\n[4] 편집 영역 탐색")

    editable_elements = driver.find_elements(
        By.CSS_SELECTOR,
        "[contenteditable='true']"
    )

    print("편집 영역 개수:", len(editable_elements))

    for i, element in enumerate(editable_elements):

        print(
            i,
            element.tag_name,
            element.get_attribute("class"),
            element.size,
            element.is_displayed()
        )

    # --------------------------------------
    # 제목 영역 탐색
    # --------------------------------------

    title = find_editor(
        ".se-section-documentTitle .se-text-paragraph",
        "제목"
    )

    # 실제 제목 입력 영역을 찾지 못한 경우
    # 제목 섹션의 내부 DOM 구조를 확인
    if title is None:

        title_section = find_editor(
            ".se-section-documentTitle",
            "제목 섹션"
        )

        if title_section is not None:

            print("제목 섹션 HTML:")
            print(
                title_section.get_attribute("outerHTML")
            )

        raise Exception(
            "실제 제목 편집 요소를 찾지 못했습니다."
        )

    # 제목 입력
    input_text(title, POST_TITLE)

    print("[5] 제목 입력 완료")

    # --------------------------------------
    # 본문 영역 탐색
    # --------------------------------------

    content = find_editor(
        ".se-section-text .se-text-paragraph",
        "본문"
    )

    if content is None:

        raise Exception(
            "실제 본문 편집 요소를 찾지 못했습니다."
        )

    # 본문 입력
    input_text(content, POST_CONTENT)

    print("[6] 본문 입력 완료")

    # --------------------------------------
    # 작성 내용 확인
    # --------------------------------------

    if auto_publish:
        print("\n[바로 발행] 확인 없이 발행 설정을 엽니다.")

    else:
        input(
            "\n게시글 내용을 확인하세요. "
            "Enter를 누르면 발행 설정을 엽니다: "
        )

    # --------------------------------------
    # 발행 버튼 클릭
    # --------------------------------------

    publish = wait.until(
        EC.element_to_be_clickable(
            (
                By.XPATH,
                "//button[normalize-space(.)='발행' "
                "or .//span[normalize-space(.)='발행']]"
            )
        )
    )

    publish.click()

    print("[7] 발행 설정 열기 완료")

    time.sleep(2)

    # --------------------------------------
    # 최종 발행 확인
    # --------------------------------------

    if auto_publish:
        answer = "y"

    else:
        answer = input(
            "\n실제로 게시글을 발행할까요? (y/n): "
        )

    if answer.lower() == "y":

        buttons = [
            e for e in driver.find_elements(
                By.XPATH,
                "//button[normalize-space(.)='발행' "
                "or .//span[normalize-space(.)='발행']]"
            )
            if e.is_displayed() and e.is_enabled()
        ]

        if buttons:
            buttons[-1].click()
            print("[8] 발행 버튼 클릭 완료")

        else:
            print("최종 발행 버튼을 찾지 못했습니다.")

    else:

        print("발행 취소")

    time.sleep(3)

except Exception as e:

    print("\n오류 발생:", e)

    try:

        with open(
            "editor_error.html",
            "w",
            encoding="utf-8"
        ) as file:

            file.write(driver.page_source)

        driver.save_screenshot("editor_error.png")

        print("editor_error.html 저장 완료")
        print("editor_error.png 저장 완료")

    except Exception:
        pass

finally:

    input("\n브라우저 종료: Enter")

    driver.quit()
