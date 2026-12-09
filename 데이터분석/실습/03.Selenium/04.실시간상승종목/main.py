import os
import time
import pandas as pd

from datetime import datetime
from bs4 import BeautifulSoup

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager


# =========================================
# 1. 기본 설정
# =========================================

URL = "https://stock.naver.com/market/stock/kr/stocklist/upper"

# 데이터 저장 폴더
DATA_DIR = "data"

# 폴더가 없으면 자동 생성
os.makedirs(DATA_DIR, exist_ok=True)


# =========================================
# 2. Chrome 백그라운드 설정
# =========================================

options = Options()

# 브라우저 화면 없이 실행
options.add_argument("--headless=new")

# 브라우저 실행 최적화
options.add_argument("--disable-gpu")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--window-size=1920,1080")

# 불필요한 로그 최소화
options.add_argument("--log-level=3")


# =========================================
# 3. Selenium 실행
# =========================================

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)

try:

    print("네이버 증권 접속 중...")

    driver.get(URL)

    # =====================================
    # 4. CSR 데이터 렌더링 대기
    # =====================================

    wait = WebDriverWait(driver, 30)

    # HTML 문서 로딩 완료 대기
    wait.until(
        lambda d: d.execute_script(
            "return document.readyState"
        ) == "complete"
    )

    # 실제 종목 데이터가 나타날 때까지 대기
    wait.until(
        lambda d: len(
            d.find_elements(
                By.CSS_SELECTOR,
                "table tbody tr"
            )
        ) > 0
        or len(
            d.find_elements(
                By.CSS_SELECTOR,
                "[class*='StockList']"
            )
        ) > 0
    )

    # JavaScript 추가 렌더링 대기
    time.sleep(2)

    print("HTML 렌더링 완료!")

    # =====================================
    # 5. HTML 가져오기
    # =====================================

    html = driver.page_source

    soup = BeautifulSoup(html, "lxml")

    # HTML 저장
    html_path = os.path.join(
        DATA_DIR,
        "naver_stock.html"
    )

    with open(
        html_path,
        "w",
        encoding="utf-8"
    ) as f:
        f.write(soup.prettify())

    print(f"HTML 저장 완료: {html_path}")

    # =====================================
    # 6. 주식 데이터 파싱
    # =====================================

    rows = soup.select("table tbody tr")

    stock_data = []

    for row in rows:

        cols = row.select("td")

        if len(cols) < 2:
            continue

        # 각 셀의 텍스트 추출
        values = [
            col.get_text(" ", strip=True)
            for col in cols
        ]

        print(values)

        stock_data.append(values)

    # =====================================
    # 7. CSV 저장
    # =====================================

    if stock_data:

        # 테이블 구조에 맞춰 DataFrame 생성
        df = pd.DataFrame(stock_data)

        # 현재 날짜 및 시간
        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        filename = f"naver_stock_{timestamp}.csv"

        csv_path = os.path.join(
            DATA_DIR,
            filename
        )

        # CSV 파일 저장
        df.to_csv(
            csv_path,
            index=False,
            encoding="utf-8-sig"
        )

        print("\nCSV 저장 완료!")
        print(f"파일 경로: {csv_path}")

        # 데이터 확인
        print("\n수집 데이터 미리보기")
        print(df.head())

        print(f"\n총 수집 데이터: {len(df)}건")

    else:

        print("수집된 데이터가 없습니다.")

        print("data/naver_stock.html 파일에서")
        print("실제 HTML 구조를 확인하세요.")

    # =====================================
    # 8. 수집 결과 확인
    # =====================================

    print("\n========== 수집 결과 ==========")
    print(f"HTML 파일: {html_path}")

    if stock_data:
        print(f"CSV 파일: {csv_path}")

    print("================================")

finally:

    # =====================================
    # 9. 브라우저 종료
    # =====================================

    driver.quit()

    print("\nSelenium 브라우저 종료!")
