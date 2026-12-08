import requests
import pandas as pd
import time
import re

from bs4 import BeautifulSoup
from urllib.parse import urljoin

# =====================================
# 1. 기본 설정
# =====================================

base_url = "https://books.toscrape.com/"

headers = {
    "User-Agent": "Mozilla/5.0"
}

products = []

page = 1
max_pages = 5

# =====================================
# 2. 상품 목록 수집
# =====================================

while page <= max_pages:

    if page == 1:
        url = base_url
    else:
        url = f"{base_url}catalogue/page-{page}.html"

    print(f"\n상품 목록 페이지: {page}")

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

        # 상품 카드 찾기
        book_boxes = soup.select("article.product_pod")

        if not book_boxes:
            break

        # =================================
        # 3. 상품별 데이터 추출
        # =================================

        for book in book_boxes:

            # 상품명
            title_tag = book.select_one("h3 a")

            title = title_tag.get("title", "") if title_tag else ""

            # 상품 상세 URL
            href = title_tag.get("href", "") if title_tag else ""

            product_url = urljoin(url, href)

            # 가격
            price_tag = book.select_one(".price_color")

            price_text = (
                price_tag.get_text(strip=True)
                if price_tag else ""
            )

            # 가격 숫자만 추출
            price_match = re.search(
                r"\d+(?:\.\d+)?",
                price_text
            )

            price = (
                float(price_match.group())
                if price_match else 0
            )

            # 재고 상태
            stock_tag = book.select_one(".availability")

            availability = (
                stock_tag.get_text(" ", strip=True)
                if stock_tag else ""
            )

            # 평점
            rating_tag = book.select_one(".star-rating")

            rating = (
                rating_tag.get("class", ["", ""])[1]
                if rating_tag and len(rating_tag.get("class", [])) > 1
                else ""
            )

            # =================================
            # 4. 상세 페이지의 카테고리 추출
            # =================================

            category = ""

            try:

                detail_response = requests.get(
                    product_url,
                    headers=headers,
                    timeout=10
                )

                detail_response.raise_for_status()

                detail_soup = BeautifulSoup(
                    detail_response.text,
                    "html.parser"
                )

                breadcrumb = detail_soup.select(
                    "ul.breadcrumb li a"
                )

                if len(breadcrumb) >= 3:
                    category = breadcrumb[2].get_text(strip=True)

                time.sleep(0.5)

            except requests.RequestException as e:
                print(f"상세 페이지 오류: {e}")

            # =================================
            # 5. 결과 저장
            # =================================

            products.append({
                "title": title,
                "price": price,
                "availability": availability,
                "rating": rating,
                "category": category,
                "product_url": product_url
            })

        print(f"현재까지 수집 상품: {len(products)}개")

        page += 1

        time.sleep(1)

    except requests.RequestException as e:
        print(f"[오류] {e}")
        break

# =====================================
# 6. 데이터 정리
# =====================================

df = pd.DataFrame(products)

df = df.drop_duplicates(subset=["product_url"])

# =====================================
# 7. 가격 분석
# =====================================

print("\n========== 상품 분석 ==========")

print(f"전체 상품 수: {len(df)}")

if not df.empty:

    print("\n평균 가격:")
    print(df["price"].mean())

    print("\n가장 비싼 상품:")
    print(df.loc[df["price"].idxmax()])

    print("\n가장 저렴한 상품:")
    print(df.loc[df["price"].idxmin()])

    print("\n평점별 상품 수:")
    print(df["rating"].value_counts())

# =====================================
# 8. CSV 저장
# =====================================

df.to_csv(
    "data/scraping/book_products.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n상품 데이터 수집 완료!")
