import json
import os
import re
import time
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException, WebDriverException


BASE_URL = "https://www.melon.com/index.htm"
SONG_DETAIL_URL = "https://www.melon.com/song/detail.htm?songId={}"
OUTPUT_DIR = "data"

WAIT_SECONDS = 15


def create_driver():
    """Chrome 브라우저를 실행합니다. Selenium 4.6 이상은 Selenium Manager가 드라이버를 관리합니다."""
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--lang=ko-KR")
    # 브라우저 화면을 확인하면서 실습할 수 있도록 headless 모드는 사용하지 않습니다.
    return webdriver.Chrome(options=options)


def clean_text(element):
    """요소의 텍스트를 안전하게 가져옵니다."""
    if element is None:
        return ""
    return element.text.strip()


def extract_song_ids(driver):
    """
    현재 페이지 HTML에서 곡 ID를 추출합니다.
    Melon의 goSongDetail('곡ID') 형태와 data-song-no 속성을 함께 확인합니다.
    """
    html = driver.page_source
    found = set()

    # 예: melon.link.goSongDetail('603712834')
    found.update(re.findall(r"goSongDetail\(['\"](\d+)['\"]\)", html))

    # 예: data-song-no="603712834"
    found.update(re.findall(r'data-song-no=["\'](\d+)["\']', html))

    # 예: songId=603712834
    found.update(re.findall(r"songId=(\d+)", html))

    return sorted(found)


def click_artist_all_view(driver, wait):
    """검색 결과에서 '아티스트명으로 검색 전체보기' 링크를 클릭합니다."""
    candidates = driver.find_elements(
        By.XPATH,
        "//a[contains(@title, '아티스트명으로 검색 전체보기') "
        "or contains(., '아티스트명으로 검색 전체보기')]"
    )

    if not candidates:
        raise RuntimeError(
            "아티스트 전체보기 링크를 찾지 못했습니다. "
            "검색 결과 페이지의 HTML 구조나 검색어를 확인하세요."
        )

    driver.execute_script("arguments[0].click();", candidates[0])
    wait.until(lambda d: d.execute_script("return document.readyState") == "complete")
    time.sleep(1)


def collect_ids_from_artist_pages(driver, wait):
    """숫자 페이지와 다음 페이지 묶음을 차례로 이동하며 곡 ID를 모읍니다."""
    all_ids = set()
    visited_pages = set()

    while True:
        wait.until(lambda d: d.execute_script("return document.readyState") == "complete")
        time.sleep(0.8)

        pagination = driver.find_elements(By.CSS_SELECTOR, ".paginate")
        current = driver.find_elements(By.CSS_SELECTOR, ".paginate .page_num strong")
        if pagination and not current:
            raise RuntimeError("현재 페이지 번호를 찾지 못했습니다. 페이지네이션 구조를 확인하세요.")
        page_no = current[0].text.strip() if current else "1"
        if not page_no or page_no in visited_pages:
            raise RuntimeError(f"페이지 번호가 비어 있거나 반복되었습니다: {page_no!r}")
        visited_pages.add(page_no)

        page_ids = extract_song_ids(driver)
        all_ids.update(page_ids)
        print(f"[곡 목록 {page_no}페이지] 이번 페이지 {len(page_ids)}개 / 누적 {len(all_ids)}개")

        next_pages = driver.find_elements(By.CSS_SELECTOR, ".paginate .page_num strong + a")
        next_blocks = driver.find_elements(By.CSS_SELECTOR, ".paginate a.btn_next")
        next_button = next_pages[0] if next_pages else next(
            (button for button in next_blocks
             if button.is_displayed() and button.is_enabled()
             and button.get_attribute("aria-disabled") != "true"
             and "disabled" not in (button.get_attribute("class") or "").split()),
            None
        )
        if not next_button:
            last_buttons = driver.find_elements(By.CSS_SELECTOR, ".paginate a.btn_last")
            if any(button.is_displayed() and button.is_enabled()
                   and button.get_attribute("aria-disabled") != "true"
                   and "disabled" not in (button.get_attribute("class") or "").split()
                   and button.get_attribute("href") not in (None, "", "javascript:;")
                   for button in last_buttons):
                raise RuntimeError("마지막 페이지에 도달하지 못했지만 다음 페이지 링크가 없습니다.")
            break

        driver.execute_script("arguments[0].click();", next_button)

        def page_changed(d):
            try:
                pages = d.find_elements(By.CSS_SELECTOR, ".paginate .page_num strong")
                return pages and pages[0].text.strip() != page_no
            except StaleElementReferenceException:
                return False

        wait.until(page_changed, f"페이지 {page_no}에서 다음 페이지로 이동하지 못했습니다.")

    return sorted(all_ids)


def get_text_by_css(driver, selector):
    elements = driver.find_elements(By.CSS_SELECTOR, selector)
    return clean_text(elements[0]) if elements else ""


def collect_song_detail(driver, song_id):
    """곡 상세 페이지에서 공개적으로 표시되는 곡 메타데이터를 수집합니다."""
    url = SONG_DETAIL_URL.format(song_id)
    driver.get(url)

    WebDriverWait(driver, WAIT_SECONDS).until(
        lambda d: d.execute_script("return document.readyState") == "complete"
    )

    # 상세 페이지의 대표적인 선택자를 우선 사용하고, 없으면 빈 문자열로 둡니다.
    title = get_text_by_css(driver, ".song_name")
    artist_elements = driver.find_elements(By.CSS_SELECTOR, ".section_info .artist .artist_name")
    artist = ", ".join([clean_text(x) for x in artist_elements if clean_text(x)])

    album = ""
    release_date = ""
    genre = ""

    meta = driver.find_elements(By.CSS_SELECTOR, ".section_info .meta .list")
    if meta:
        # dt/dd 쌍으로 구성된 메타 정보에서 항목을 추출합니다.
        dts = meta[0].find_elements(By.TAG_NAME, "dt")
        dds = meta[0].find_elements(By.TAG_NAME, "dd")
        for dt, dd in zip(dts, dds):
            key = clean_text(dt)
            value = clean_text(dd)
            if key == "앨범":
                album = value
            elif key == "발매일":
                release_date = value
            elif key == "장르":
                genre = value

    lyrics = get_text_by_css(driver, "#d_video_summary")

    return {
        "song_id": song_id,
        "title": title,
        "artist": artist,
        "album": album,
        "release_date": release_date,
        "genre": genre,
        "song_url": url,
        "lyric_available": bool(lyrics),
        "lyrics": lyrics
    }


def main():
    artist_name = input("아티스트명을 입력하세요: ").strip()
    if not artist_name:
        print("아티스트명이 입력되지 않았습니다.")
        return
    if (re.search(r'[<>:"/\\|?*\x00-\x1f]', artist_name)
            or artist_name.endswith(".")
            or re.match(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)", artist_name, re.IGNORECASE)):
        print("아티스트명을 파일명으로 사용할 수 없습니다. 특수문자와 예약된 파일명을 확인하세요.")
        return
    output_file = os.path.join(OUTPUT_DIR, f"{artist_name}.json")

    driver = create_driver()
    songs = []

    try:
        wait = WebDriverWait(driver, WAIT_SECONDS)

        print("[1] 멜론 접속")
        driver.get(BASE_URL)

        print("[2] 아티스트 검색")
        search_box = wait.until(
            EC.presence_of_element_located((By.ID, "top_search"))
        )
        search_box.clear()
        search_box.send_keys(artist_name)
        search_box.send_keys(Keys.ENTER)

        wait.until(lambda d: d.execute_script("return document.readyState") == "complete")
        time.sleep(1.5)

        print("[3] 아티스트 전체보기 클릭")
        click_artist_all_view(driver, wait)

        print("[4] 곡 ID 수집")
        song_ids = collect_ids_from_artist_pages(driver, wait)
        print(f"수집한 곡 ID: {len(song_ids)}개")

        print("[5] 곡 상세 정보 수집")
        for index, song_id in enumerate(song_ids, start=1):
            try:
                item = collect_song_detail(driver, song_id)
                songs.append(item)
                print(f"{index}/{len(song_ids)} - {item['title'] or song_id}")
                time.sleep(0.7)  # 과도한 요청 방지
            except (TimeoutException, WebDriverException) as error:
                print(f"[상세 페이지 오류] songId={song_id}: {error}")

        result = {
            "artist_query": artist_name,
            "collected_at": datetime.now().isoformat(timespec="seconds"),
            "count": len(songs),
            "songs": songs
        }

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(result, file, ensure_ascii=False, indent=4)

        print(f"\n수집 완료: {len(songs)}곡")
        print(f"JSON 저장 위치: {output_file}")

    finally:
        driver.quit()


if __name__ == "__main__":
    main()
