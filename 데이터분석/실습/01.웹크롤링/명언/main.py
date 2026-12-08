"""
  라이브러리 설치
  pip install requests pandas beautifulsoup4
  pip install requests beautifulsoup4
"""
import requests
import pandas as pd
import time

from bs4 import BeautifulSoup
from urllib.parse import urljoin

# =====================================
# 1. 기본 설정
# =====================================

start_url = "https://quotes.toscrape.com/"

headers = {
    "User-Agent": "Mozilla/5.0 (compatible; LearningCrawler/1.0)"
}

# 방문할 페이지 목록
visited_urls = []

# 이미 방문한 페이지 확인
visited_set = set()

# 다음에 방문할 URL
url_queue = [start_url]

# =====================================
# 2. 크롤링 시작
# =====================================

while url_queue:

    # 방문할 URL 꺼내기
    current_url = url_queue.pop(0)

    # 이미 방문했다면 건너뛰기
    if current_url in visited_set:
        continue

    print(f"[방문] {current_url}")

    try:
        response = requests.get(
            current_url,
            headers=headers,
            timeout=10
        )

        response.raise_for_status()

        response.encoding = response.apparent_encoding

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        # 현재 페이지 정보
        title = soup.title.text.strip() if soup.title else ""

        visited_urls.append({
            "url": current_url,
            "title": title,
            "status": response.status_code
        })

        visited_set.add(current_url)

        # =================================
        # 3. 페이지 내 링크 탐색
        # =================================

        links = soup.find_all("a", href=True)

        for link in links:

            href = link["href"]

            # 상대경로를 절대경로로 변환
            # https://quotes.toscrape.com/
            next_url = urljoin(current_url, href)

            # 동일한 사이트의 페이지만 탐색
            if next_url.startswith(start_url):

                if next_url not in visited_set:
                    if next_url not in url_queue:
                        url_queue.append(next_url)

        print(f"현재까지 방문한 페이지: {len(visited_urls)}")

        # 서버에 부담을 주지 않도록 대기
        time.sleep(1)

    except requests.RequestException as e:
        print(f"[오류] {e}")

    # 최대 10개 페이지까지만 탐색
    if len(visited_urls) >= 20:
        break

# =====================================
# 4. 결과 저장
# =====================================

df = pd.DataFrame(visited_urls)

df.to_csv(
    "data/crawling/quote_pages.csv",
    index=False,
    encoding="utf-8-sig"
)

df.to_json(
    "data/crawling/quote_pages.json",
    orient="records",
    force_ascii=False
)

print("\n크롤링 완료!")
print(df)
