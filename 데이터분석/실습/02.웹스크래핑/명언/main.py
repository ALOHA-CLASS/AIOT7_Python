
import requests
import pandas as pd
import time

from bs4 import BeautifulSoup
from urllib.parse import urljoin

# =====================================
# 1. 기본 설정
# =====================================

base_url = "https://quotes.toscrape.com/"

headers = {
    "User-Agent": "Mozilla/5.0"
}

quotes_data = []

page = 1

# 최대 5페이지 수집
max_pages = 5

# =====================================
# 2. 페이지별 명언 수집
# =====================================

while page <= max_pages:

    url = f"{base_url}page/{page}/"

    print(f"\n{page}페이지 수집 중...")

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=10
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        # =================================
        # 3. 명언 요소 찾기
        # =================================

        quote_boxes = soup.select(".quote")

        if not quote_boxes:
            break

        for box in quote_boxes:

            # 명언 내용
            quote_tag = box.select_one(".text")

            # 작가 이름
            author_tag = box.select_one(".author")

            # 태그 목록
            tag_elements = box.select(".tags .tag")

            quote_text = (
                quote_tag.get_text(strip=True)
                if quote_tag else ""
            )

            author = (
                author_tag.get_text(strip=True)
                if author_tag else ""
            )

            tags = [
                tag.get_text(strip=True)
                for tag in tag_elements
            ]

            # =================================
            # 4. 데이터 저장
            # =================================

            quotes_data.append({
                "quote": quote_text,
                "author": author,
                "tags": ", ".join(tags),
                "page": page
            })

        print(f"수집 명언: {len(quote_boxes)}개")

        page += 1

        time.sleep(1)

    except requests.RequestException as e:
        print(f"[오류] {e}")
        break

# =====================================
# 5. 데이터프레임 생성
# =====================================

df = pd.DataFrame(quotes_data)

# 중복 명언 제거
df = df.drop_duplicates(subset=["quote"])

# =====================================
# 6. CSV 및 JSON 저장
# =====================================

df.to_csv(
    "data/scraping/quotes.csv",
    index=False,
    encoding="utf-8-sig"
)

df.to_json(
    "data/scraping/quotes.json",
    orient="records",
    force_ascii=False,
    indent=4
)

# =====================================
# 7. 간단한 데이터 분석
# =====================================

print("\n========== 수집 결과 ==========")

print(f"총 명언 수: {len(df)}")

print("\n작가별 명언 수")

print(
    df["author"]
    .value_counts()
    .head(10)
)

print("\n태그별 명언 수")

tag_counts = (
    df["tags"]
    .str.split(", ")
    .explode()
    .value_counts()
)

print(tag_counts.head(10))

print("\n데이터 수집 및 분석 완료!")
