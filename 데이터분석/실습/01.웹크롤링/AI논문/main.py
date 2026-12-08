"""
  pip install requests pandas beautifulsoup4
"""
import requests
import pandas as pd
import time

from bs4 import BeautifulSoup
from urllib.parse import urljoin

# =====================================
# 1. 기본 설정
# =====================================

base_url = "https://arxiv.org"

category = "cs.AI"

headers = {
    "User-Agent": "EducationalResearchCrawler/1.0 (student@example.com)"
}

paper_urls = []

visited = set()

# 한 번에 탐색할 논문 수
page_size = 100

# 탐색 시작 위치
skip = 0

# 최대 3페이지 탐색
max_pages = 3

# =====================================
# 2. 논문 목록 크롤링
# =====================================

for page in range(max_pages):

    list_url = (
        f"{base_url}/list/{category}/recent"
        f"?skip={skip}&show={page_size}"
    )

    print(f"\n[페이지 탐색] {list_url}")

    try:
        response = requests.get(
            list_url,
            headers=headers,
            timeout=20
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        # =================================
        # 3. 논문 상세 페이지 링크 추출
        # =================================

        links = soup.select('a[href^="/abs/"]')

        new_count = 0

        for link in links:

            href = link.get("href")

            paper_url = urljoin(base_url, href)

            if paper_url not in visited:

                visited.add(paper_url)

                paper_urls.append({
                    "category": category,
                    "paper_url": paper_url
                })

                new_count += 1

        print(f"새롭게 발견한 논문: {new_count}")

        # 더 이상 새로운 논문이 없다면 종료
        if new_count == 0:
            break

        skip += page_size

        time.sleep(3)

    except requests.RequestException as e:
        print(f"[오류] {e}")
        break

# =====================================
# 4. 결과 저장
# =====================================

df = pd.DataFrame(paper_urls)

df.to_csv(
    "data/crawling/arxiv_paper_urls.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n논문 탐색 완료!")
print(f"총 수집 논문 URL: {len(df)}")

print(df.head(10))
