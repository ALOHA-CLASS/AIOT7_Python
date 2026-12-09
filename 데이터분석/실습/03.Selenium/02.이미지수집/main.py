import os
import re
import time
import requests

from io import BytesIO
from urllib.parse import quote_plus
from PIL import Image

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    WebDriverException
)


# ==========================================
# 기본 설정
# ==========================================

OUTPUT_DIR = "data"
WAIT_SECONDS = 15

GOOGLE_URL = (
    "https://www.google.com/search"
    "?tbm=isch&q={}"
)

NAVER_URL = (
    "https://search.naver.com/search.naver"
    "?where=image&query={}"
)


# ==========================================
# Chrome 드라이버 생성
# ==========================================

def create_driver():

    """Chrome 브라우저를 실행합니다."""

    options = webdriver.ChromeOptions()

    options.add_argument("--start-maximized")
    options.add_argument("--lang=ko-KR")

    # 이미지 검색 실습을 위해 브라우저 화면을 표시합니다.
    return webdriver.Chrome(options=options)


# ==========================================
# 폴더 생성
# ==========================================

def create_output_dir(keyword):

    """키워드에 해당하는 저장 폴더를 생성합니다."""

    folder = os.path.join(OUTPUT_DIR, keyword)

    os.makedirs(folder, exist_ok=True)

    return folder


# ==========================================
# 이미지 URL 수집
# ==========================================

def collect_image_urls(driver, search_url, target_count):

    """
    이미지 검색 페이지에서 이미지 URL을 수집합니다.

    페이지를 스크롤하면서 이미지 요소를 탐색합니다.
    """

    driver.get(search_url)

    wait = WebDriverWait(driver, WAIT_SECONDS)

    wait.until(
        EC.presence_of_element_located(
            (By.TAG_NAME, "img")
        )
    )

    image_urls = set()
    previous_count = 0
    no_change_count = 0

    print("[이미지 검색] 검색 페이지 로딩 완료")

    for page in range(30):

        # 페이지에 로딩된 이미지 요소 탐색
        images = driver.find_elements(
            By.TAG_NAME,
            "img"
        )

        for image in images:

            try:

                # 이미지 URL 후보 수집
                src = (
                    image.get_attribute("data-src")
                    or image.get_attribute("src")
                    or ""
                )

                # srcset이 존재하면 가장 큰 이미지 선택
                srcset = image.get_attribute("srcset")

                if srcset:
                    candidates = [
                        item.strip().split()[0]
                        for item in srcset.split(",")
                        if item.strip()
                    ]

                    if candidates:
                        src = candidates[-1]

                # 유효하지 않은 이미지 제외
                if not src:
                    continue

                if src.startswith("data:"):
                    continue

                if not src.startswith("http"):
                    continue

                image_urls.add(src)

            except WebDriverException:
                continue

        print(
            f"[스크롤 {page + 1}] "
            f"수집된 이미지 URL: {len(image_urls)}개"
        )

        if len(image_urls) >= target_count:
            break

        # 페이지 아래쪽으로 스크롤
        driver.execute_script(
            "window.scrollTo(0, document.body.scrollHeight);"
        )

        time.sleep(1.5)

        # 새로운 이미지가 추가되었는지 확인
        if len(image_urls) == previous_count:
            no_change_count += 1
        else:
            no_change_count = 0

        previous_count = len(image_urls)

        if no_change_count >= 4:
            break

    return list(image_urls)


# ==========================================
# 이미지 다운로드
# ==========================================

def download_image(url, save_path, session):

    """
    이미지 URL을 다운로드하고 JPG 파일로 저장합니다.

    Pillow를 이용하여 이미지 형식을 JPG로 변환합니다.
    """

    try:

        response = session.get(
            url,
            timeout=10
        )

        response.raise_for_status()

        # 이미지 데이터 읽기
        image = Image.open(
            BytesIO(response.content)
        )

        # RGB 형식으로 변환
        image = image.convert("RGB")

        # JPG 저장
        image.save(
            save_path,
            format="JPEG",
            quality=90
        )

        return True

    except Exception as error:

        print(f"[다운로드 실패] {error}")

        return False


# ==========================================
# 이미지 수집 및 저장
# ==========================================

def save_images(image_urls, keyword, target_count, folder, session):

    """수집한 이미지 URL을 실제 파일로 저장합니다."""

    success_count = 0

    for url in image_urls:

        if success_count >= target_count:
            break

        # 파일명 생성
        filename = f"{keyword}{success_count + 1}.jpg"

        save_path = os.path.join(
            folder,
            filename
        )

        print(
            f"[다운로드] "
            f"{success_count + 1}/{target_count}"
        )

        if download_image(url, save_path, session):

            success_count += 1

            print(f"[저장 완료] {save_path}")

        time.sleep(0.3)

    return success_count


# ==========================================
# 메인 함수
# ==========================================

def main():

    print("=" * 45)
    print("       이미지 검색 및 수집 프로그램")
    print("=" * 45)

    # 1. 검색엔진 선택
    print("\n[1] 검색엔진 선택")
    print("1. Google 이미지 검색")
    print("2. Naver 이미지 검색")
    print("3. Google + Naver")

    engine = input("선택하세요: ").strip()

    engines = {
        "1": ["google"],
        "2": ["naver"],
        "3": ["google", "naver"]
    }

    if engine not in engines:
        print("잘못된 선택입니다.")
        return

    # 2. 검색 키워드 입력
    keyword = input("\n검색 키워드: ").strip()

    if not keyword:
        print("검색 키워드를 입력하세요.")
        return

    if re.search(r'[<>:"/\\|?*\x00-\x1f]', keyword):
        print("키워드에 파일명으로 사용할 수 없는 문자가 있습니다.")
        return

    # 3. 이미지 개수 입력
    try:

        target_count = int(
            input("수집할 이미지 개수: ").strip()
        )

        if target_count <= 0:
            print("이미지 개수는 1개 이상이어야 합니다.")
            return

    except ValueError:

        print("숫자를 입력하세요.")
        return

    # 저장 폴더 생성
    folder = create_output_dir(keyword)

    # 브라우저 실행
    driver = create_driver()

    # 이미지 다운로드 세션
    session = requests.Session()

    session.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
        )
    })

    try:

        all_image_urls = []

        encoded_keyword = quote_plus(keyword)

        # 4. 검색엔진별 이미지 URL 수집
        for selected_engine in engines[engine]:

            print("\n" + "=" * 45)

            if selected_engine == "google":

                print("[Google 이미지 검색]")

                search_url = GOOGLE_URL.format(
                    encoded_keyword
                )

            else:

                print("[Naver 이미지 검색]")

                search_url = NAVER_URL.format(
                    encoded_keyword
                )

            image_urls = collect_image_urls(
                driver,
                search_url,
                target_count
            )

            print(
                f"[검색 완료] "
                f"{selected_engine}: {len(image_urls)}개"
            )

            all_image_urls.extend(image_urls)

        # 5. 중복 URL 제거
        all_image_urls = list(
            dict.fromkeys(all_image_urls)
        )

        print("\n" + "=" * 45)
        print(f"전체 이미지 URL: {len(all_image_urls)}개")
        print("[이미지 다운로드 시작]")

        # 6. 이미지 다운로드
        success_count = save_images(
            all_image_urls,
            keyword,
            target_count,
            folder,
            session
        )

        # 7. 결과 출력
        print("\n" + "=" * 45)
        print("이미지 수집 완료")
        print("=" * 45)

        print(f"검색 키워드: {keyword}")
        print(f"요청 이미지: {target_count}개")
        print(f"저장 이미지: {success_count}개")
        print(f"저장 위치: {folder}")

    finally:

        driver.quit()
        session.close()


# ==========================================
# 프로그램 시작
# ==========================================

if __name__ == "__main__":
    main()
