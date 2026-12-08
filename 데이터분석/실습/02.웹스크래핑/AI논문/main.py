import requests
import pandas as pd
import time

from bs4 import BeautifulSoup
from urllib.parse import urljoin

# =====================================
# 1. 기본 설정
# =====================================

base_url = "https://arxiv.org"

# 앞선 크롤링 실습에서 생성한 URL 파일
input_file = "data/crawling/arxiv_paper_urls.csv"

headers = {
    "User-Agent": "EducationalResearchScraper/1.0 (student@example.com)"
}

papers = []

# =====================================
# 2. 논문 URL 불러오기
# =====================================

url_df = pd.read_csv(input_file)

paper_urls = (
    url_df["paper_url"]
    .dropna()
    .drop_duplicates()
    .tolist()
)

# 수업에서는 최대 10편만 수집
paper_urls = paper_urls[:10]

print(f"분석 대상 논문: {len(paper_urls)}편")

# =====================================
# 3. 논문 상세 페이지 스크래핑
# =====================================

for index, paper_url in enumerate(paper_urls, start=1):

    print(f"\n[{index}/{len(paper_urls)}] 논문 수집")

    try:

        response = requests.get(
            paper_url,
            headers=headers,
            timeout=20
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        # =================================
        # 4. 논문 제목
        # =================================

        title_tag = soup.select_one("h1.title")

        title = ""

        if title_tag:

            title = title_tag.get_text(
                " ",
                strip=True
            )

            title = title.replace("Title:", "").strip()

        # =================================
        # 5. 저자
        # =================================

        author_tag = soup.select_one("div.authors")

        authors = ""

        if author_tag:

            authors = author_tag.get_text(
                " ",
                strip=True
            )

            authors = authors.replace(
                "Authors:",
                ""
            ).strip()

        # =================================
        # 6. 논문 초록
        # =================================

        abstract_tag = soup.select_one(
            "blockquote.abstract"
        )

        abstract = ""

        if abstract_tag:

            abstract = abstract_tag.get_text(
                " ",
                strip=True
            )

            abstract = abstract.replace(
                "Abstract:",
                ""
            ).strip()

        # =================================
        # 7. 제출 이력
        # =================================

        history_tag = soup.select_one(
            "div.submission-history"
        )

        history = (
            history_tag.get_text(" ", strip=True)
            if history_tag else ""
        )

        # =================================
        # 8. 데이터 저장
        # =================================

        papers.append({
            "title": title,
            "authors": authors,
            "abstract": abstract,
            "history": history,
            "paper_url": paper_url
        })

        print(f"제목: {title[:80]}")

        # 요청 간격
        time.sleep(3)

    except requests.RequestException as e:

        print(f"[수집 오류] {e}")

# =====================================
# 9. 데이터프레임 생성
# =====================================

df = pd.DataFrame(papers)

# 제목이 없는 데이터 제거
df = df[df["title"] != ""]

# =====================================
# 10. CSV 및 JSON 저장
# =====================================

df.to_csv(
    "data/scraping/ai_research_papers.csv",
    index=False,
    encoding="utf-8-sig"
)

df.to_json(
    "data/scraping/ai_research_papers.json",
    orient="records",
    force_ascii=False,
    indent=4
)

# =====================================
# 11. 간단한 연구 데이터 분석
# =====================================

print("\n========== 논문 분석 ==========")

print(f"수집 논문 수: {len(df)}")

print("\n논문 제목 목록:")

for title in df["title"]:
    print("-", title)

print("\n초록 길이 분석:")

df["abstract_length"] = df["abstract"].str.len()

print(df["abstract_length"].describe())

print("\n논문 데이터 수집 완료!")
