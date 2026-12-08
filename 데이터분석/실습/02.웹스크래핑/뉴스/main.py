
# ============================================
# 프로젝트명 : News Trend Analyzer
# 프로젝트 설명 :
# 네이버 뉴스에서 카테고리별 기사를 수집하고
# 한국어 키워드를 분석하여 TOP 5와
# 워드클라우드를 생성하는 프로젝트
#
# 분석 카테고리 :
# 1. 정치
# 2. 경제
# 3. 사회
# 4. IT&과학
#
# 주요 학습 내용 :
# 웹 크롤링 / 웹 스크래핑 / 데이터 수집
# 데이터 전처리 / 텍스트 마이닝
# 데이터 분석 / 데이터 시각화
#
# * 라이브러리 설치
# pip install requests beautifulsoup4 lxml pandas matplotlib wordcloud kiwipiepy
# ============================================


# ============================================
# 0. 라이브러리 불러오기
# ============================================

import os
# 운영체제와 상호작용하는 라이브러리
# 폴더 생성, 파일 경로 관리 등에 사용

import re
# 정규표현식을 사용하는 라이브러리
# 문자열에서 특정 패턴을 찾거나 제거할 때 사용

import time
# 시간 관련 기능을 제공하는 라이브러리
# 웹사이트에 요청을 보낸 후 일정 시간 대기할 때 사용

import requests
# HTTP 요청을 보내 웹페이지의 HTML을 가져오는 라이브러리

import pandas as pd
# 표 형태의 데이터를 처리하는 라이브러리
# 수집한 뉴스 데이터를 DataFrame으로 관리하고 CSV로 저장

import matplotlib.pyplot as plt
# 데이터를 그래프 형태로 시각화하는 라이브러리

from bs4 import BeautifulSoup
# HTML 문서를 분석하고 원하는 태그와 데이터를 추출하는 라이브러리

from collections import Counter
# 리스트 안에 있는 데이터의 등장 횟수를 계산하는 클래스
# 키워드별 빈도수를 분석할 때 사용

from kiwipiepy import Kiwi
# 한국어 형태소 분석 라이브러리
# 문장을 형태소 단위로 분석하고 명사를 추출할 때 사용

from wordcloud import WordCloud
# 단어의 등장 빈도를 글자 크기로 표현하는 워드클라우드 라이브러리


# ============================================
# 1. 기본 설정
# ============================================

# 웹사이트에 접속할 때 사용할 HTTP 헤더
# User-Agent는 웹 브라우저의 종류와 환경을 나타내는 정보
# 일부 웹사이트는 User-Agent가 없으면 요청을 제한할 수 있음

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


# 뉴스 카테고리별 URL을 딕셔너리로 관리
# key   : 카테고리 이름
# value : 해당 카테고리의 뉴스 페이지 주소

CATEGORIES = {
    "정치": "https://news.naver.com/section/100",
    "경제": "https://news.naver.com/section/101",
    "사회": "https://news.naver.com/section/102",
    "IT&과학": "https://news.naver.com/section/105"
}


# 수집 데이터와 분석 결과를 저장할 폴더 생성
# exist_ok=True : 폴더가 이미 존재해도 오류가 발생하지 않음

os.makedirs("data", exist_ok=True)
os.makedirs("results", exist_ok=True)


# 한국어 형태소 분석기 객체 생성
# 이후 Kiwi 객체를 이용하여 기사 제목과 내용에서 명사를 추출

kiwi = Kiwi()


# ============================================
# 2. 웹페이지 요청 함수
# ============================================

def get_soup(url):
    """
    전달받은 URL에 접속하여 HTML 문서를 가져오는 함수

    매개변수:
        url : 접속할 웹페이지 주소

    반환값:
        BeautifulSoup 객체
        HTML 문서를 분석할 수 있는 객체
    """

    # requests.get() : 지정한 URL에 GET 요청 전송
    # headers       : 브라우저 정보를 포함한 요청 헤더
    # timeout       : 최대 응답 대기 시간(초)

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=15
    )

    # HTTP 응답 상태 확인
    # 200 : 정상 응답
    # 404 : 페이지를 찾을 수 없음
    # 403 : 접근이 거부됨
    # 500 : 서버 내부 오류
    #
    # 정상적인 응답이 아니면 예외를 발생시킴

    response.raise_for_status()

    # HTML 문자열을 BeautifulSoup 객체로 변환
    # lxml : HTML을 빠르게 분석하는 파서

    soup = BeautifulSoup(response.text, "lxml")

    # 분석이 완료된 HTML 객체 반환
    return soup


# ============================================
# 3. 네이버 일반 뉴스 수집 함수
# ============================================

def collect_naver_news(category, url):
    """
    네이버 뉴스 카테고리 페이지에서
    기사 제목, 언론사, 요약, URL을 수집하는 함수

    매개변수:
        category : 뉴스 카테고리 이름
        url      : 뉴스 페이지 주소

    반환값:
        수집한 뉴스 정보를 담은 리스트
    """

    print(f"\n[{category}] 뉴스 수집 시작")

    # 전달받은 URL에 접속하여 HTML 분석 객체 생성
    soup = get_soup(url)

    # CSS 선택자를 이용하여 뉴스 기사 영역 검색
    # .sa_item : 네이버 뉴스의 기사 목록 영역

    news_list = soup.select(".sa_item")

    # 수집한 뉴스 데이터를 저장할 빈 리스트
    results = []

    # 뉴스 기사 목록을 하나씩 반복
    for news in news_list:

        # 기사 영역 내부에서 제목 태그 검색
        title_tag = news.select_one(".sa_text_strong")

        # 언론사 태그 검색
        company_tag = news.select_one(".sa_text_press")

        # 기사 요약 태그 검색
        content_tag = news.select_one(".sa_text_lede")

        # 제목이 없는 기사 영역은 건너뜀
        if not title_tag:
            continue

        # 태그 내부의 텍스트 추출
        # get_text(" ", strip=True)
        # strip=True : 앞뒤 공백 제거
        # " "        : 여러 텍스트 사이에 공백 삽입

        title = title_tag.get_text(" ", strip=True)

        # 언론사 정보가 존재하면 추출
        # 존재하지 않으면 빈 문자열 저장

        company = (
            company_tag.get_text(" ", strip=True)
            if company_tag else ""
        )

        # 기사 요약이 존재하면 추출
        # 존재하지 않으면 빈 문자열 저장

        content = (
            content_tag.get_text(" ", strip=True)
            if content_tag else ""
        )

        # 기사 제목을 포함하는 링크 태그 검색

        link_tag = news.select_one(
            "a.sa_text_title[href]"
        )

        # 제목 링크를 찾지 못한 경우
        # 기사 영역 내부의 첫 번째 링크 검색

        if not link_tag:
            link_tag = news.select_one("a[href]")

        # 링크 태그에서 href 속성 추출
        # 링크가 없으면 빈 문자열 저장

        link = (
            link_tag.get("href", "")
            if link_tag else ""
        )

        # 수집한 데이터를 딕셔너리로 구성하여 리스트에 추가

        results.append({
            "category": category,
            "title": title,
            "company": company,
            "content": content,
            "url": link
        })

    # 현재 카테고리의 수집 결과 출력

    print(f"{category}: {len(results)}건 수집")

    # 수집 결과 리스트 반환
    return results


# ============================================
# 4. IT&과학 뉴스 수집
# ============================================

def collect_it_science(url):
    """
    IT&과학 뉴스 수집 함수

    IT&과학 역시 네이버 뉴스의 일반 섹션이므로
    일반 뉴스 수집 함수를 재사용한다.
    """

    return collect_naver_news("IT&과학", url)


# ============================================
# 5. 전체 뉴스 수집 함수
# ============================================

def collect_all_news():
    """
    CATEGORIES에 등록된 모든 카테고리의
    뉴스 데이터를 수집하는 함수

    반환값:
        전체 뉴스 데이터 리스트
    """

    # 모든 카테고리의 뉴스를 저장할 리스트
    all_news = []

    # 딕셔너리의 key와 value를 함께 반복
    # category : 정치, 경제, 사회, IT&과학
    # url      : 각 카테고리의 뉴스 주소

    for category, url in CATEGORIES.items():

        try:

            # IT&과학 카테고리인 경우 전용 함수 호출
            if category == "IT&과학":

                news = collect_it_science(url)

            # 그 외 카테고리는 일반 뉴스 수집 함수 호출
            else:

                news = collect_naver_news(
                    category,
                    url
                )

            # 현재 카테고리의 수집 결과를
            # 전체 뉴스 리스트에 추가

            all_news.extend(news)

            # 서버에 과도한 요청을 보내지 않도록
            # 다음 요청 전 2초 대기

            time.sleep(2)

        # HTTP 요청 중 발생한 오류 처리
        except requests.RequestException as e:

            print(f"[{category}] 요청 오류:", e)

        # 그 외 발생할 수 있는 오류 처리
        except Exception as e:

            print(f"[{category}] 수집 오류:", e)

    # 모든 카테고리의 수집 결과 반환
    return all_news


# ============================================
# 6. 데이터 수집 및 CSV 저장
# ============================================

# 전체 뉴스 수집 함수 실행
# 반환된 결과를 news_data 변수에 저장

news_data = collect_all_news()


# 수집 결과가 하나도 없다면 프로그램 종료
# 이후 데이터 분석을 진행할 수 없기 때문

if not news_data:

    raise RuntimeError(
        "수집된 뉴스가 없습니다. "
        "웹페이지 구조 또는 접근 상태를 확인하세요."
    )


# 리스트 형태의 뉴스 데이터를
# Pandas DataFrame 형태로 변환

df = pd.DataFrame(news_data)


# 동일한 카테고리에서 제목이 중복된 뉴스 제거
# subset : 중복 여부를 판단할 컬럼 지정

df = df.drop_duplicates(
    subset=["category", "title"]
)


# 수집한 뉴스 데이터를 CSV 파일로 저장
#
# index=False : DataFrame의 인덱스는 저장하지 않음
# utf-8-sig   : 엑셀에서 한글이 깨지는 현상을 줄이는 인코딩

df.to_csv(
    "data/news_data.csv",
    index=False,
    encoding="utf-8-sig"
)


# 카테고리별 수집 건수 출력
# groupby() : 지정한 컬럼을 기준으로 그룹화
# size()    : 각 그룹에 포함된 데이터 개수 계산

print("\n전체 수집 결과")
print(df.groupby("category").size())


# ============================================
# 7. 불용어 설정
# ============================================

# 불용어(Stopwords)란?
#
# 문장에서 자주 등장하지만
# 핵심 의미를 파악하는 데 큰 도움이 되지 않는 단어
#
# 예시:
# 오늘, 이번, 관련, 대한, 통해, 위해 등
#
# 키워드 분석 시 불용어를 제거하면
# 상대적으로 의미 있는 단어를 확인하기 쉬워짐

stopwords = {
    "오늘", "어제", "내일", "이번", "지난",
    "관련", "대한", "통해", "위해", "대해",
    "기자", "단독", "종합", "공식", "사진",
    "영상", "뉴스", "보도", "이후", "당시",
    "것", "수", "등", "및", "더", "때",
    "말", "중", "후", "전", "속"
}


# ============================================
# 8. 한국어 명사 추출 함수
# ============================================

def extract_keywords(text):
    """
    전달받은 문장에서 한국어 명사를 추출하는 함수

    매개변수:
        text : 분석할 문자열

    반환값:
        불용어가 제거된 명사 리스트
    """

    # 전달받은 데이터가 문자열인지 확인
    # 문자열이 아니면 빈 리스트 반환

    if not isinstance(text, str):
        return []

    # Kiwi 형태소 분석기를 이용하여 문장 분석
    #
    # 예시:
    # "인공지능 기술 발전"
    #
    # 형태소 분석 결과:
    # 인공지능 / 기술 / 발전

    tokens = kiwi.tokenize(text)

    # 추출한 명사를 저장할 빈 리스트
    nouns = []

    # 형태소 분석 결과를 하나씩 반복

    for token in tokens:

        # 형태소의 실제 단어 추출
        word = token.form

        # 형태소 품사가 일반명사(NNG) 또는 고유명사(NNP)인지 확인
        #
        # NNG : 일반명사
        # NNP : 고유명사
        #
        # 예시:
        # 기술, 경제, 인공지능, 삼성전자 등

        if token.tag in ("NNG", "NNP"):

            # 글자 수가 2글자 이상인지 확인
            # 불용어 목록에 포함되지 않았는지 확인

            if len(word) >= 2 and word not in stopwords:

                # 조건을 만족하면 명사 리스트에 추가
                nouns.append(word)

    # 추출된 명사 리스트 반환
    return nouns


# ============================================
# 9. 카테고리별 키워드 분석 함수
# ============================================

def analyze_category(category):
    """
    특정 뉴스 카테고리의 기사 데이터를 분석하여
    키워드별 등장 횟수를 계산하는 함수

    매개변수:
        category : 분석할 뉴스 카테고리

    반환값:
        Counter 객체
        키워드와 등장 횟수로 구성된 데이터
    """

    # 전체 DataFrame에서
    # 전달받은 카테고리와 일치하는 뉴스만 추출

    category_df = df[
        df["category"] == category
    ]

    # 해당 카테고리의 기사 제목과 요약을 하나의 문자열로 결합
    #
    # fillna("") : 결측값을 빈 문자열로 변경
    # " "        : 제목과 요약 사이에 공백 삽입

    text = " ".join(
        category_df["title"].fillna("")
        + " "
        + category_df["content"].fillna("")
    )

    # 하나로 결합된 문자열에서 명사 추출
    keywords = extract_keywords(text)

    # Counter를 이용하여 명사별 등장 횟수 계산
    #
    # 예시:
    # ["경제", "경제", "정책", "기술"]
    #
    # 결과:
    # 경제: 2
    # 정책: 1
    # 기술: 1

    return Counter(keywords)


# ============================================
# 10. 한글 폰트 설정
# ============================================

# Matplotlib에서 한글이 정상적으로 출력되도록
# Windows의 맑은 고딕 폰트 지정

FONT_PATH = "C:/Windows/Fonts/malgun.ttf"

# Matplotlib 그래프의 기본 폰트 설정

plt.rcParams["font.family"] = "Malgun Gothic"

# 그래프에서 음수 기호가 깨지는 현상 방지

plt.rcParams["axes.unicode_minus"] = False


# ============================================
# 11. 카테고리별 TOP 5 및 워드클라우드 생성
# ============================================

# CATEGORIES에 등록된 모든 카테고리를 반복

for category in CATEGORIES.keys():

    # 현재 카테고리의 키워드 빈도 분석
    counter = analyze_category(category)

    # 분석할 키워드가 없는 경우 다음 카테고리로 이동

    if not counter:

        print(f"{category}: 분석할 키워드가 없습니다.")
        continue

    # most_common(5)
    # 등장 횟수가 많은 상위 5개 키워드 추출

    top5 = counter.most_common(5)

    # 그래프에 사용할 키워드와 빈도수 분리
    #
    # 예시:
    # words  = ["경제", "정책", "기업"]
    # counts = [15, 10, 8]

    words = [item[0] for item in top5]
    counts = [item[1] for item in top5]


    # ----------------------------------------
    # 11-1. TOP 5 키워드 출력
    # ----------------------------------------

    print(f"\n[{category}] 키워드 TOP 5")

    # 키워드와 등장 횟수 출력

    for word, count in top5:

        print(f"{word}: {count}회")


    # ----------------------------------------
    # 11-2. TOP 5 막대그래프 생성
    # ----------------------------------------

    # 그래프 크기 설정
    # 가로 9인치, 세로 5인치

    plt.figure(figsize=(9, 5))

    # 막대그래프 생성
    # X축 : 키워드
    # Y축 : 등장 횟수

    plt.bar(words, counts)

    # 그래프 제목 설정

    plt.title(
        f"{category} 뉴스 키워드 TOP 5"
    )

    # X축 이름 설정

    plt.xlabel("키워드")

    # Y축 이름 설정

    plt.ylabel("등장 횟수")

    # 그래프 요소들이 겹치지 않도록 여백 자동 조정

    plt.tight_layout()

    # 그래프를 이미지 파일로 저장
    # dpi=150 : 이미지 해상도 설정

    plt.savefig(
        f"results/{category}_top5.png",
        dpi=150
    )

    # 현재 그래프 창 닫기
    # 여러 그래프를 생성할 때 메모리 사용량 관리

    plt.close()


    # ----------------------------------------
    # 11-3. 워드클라우드 생성
    # ----------------------------------------

    # 키워드별 등장 횟수를 이용하여
    # 워드클라우드 객체 생성
    #
    # font_path       : 한글 폰트 경로
    # width           : 이미지 가로 크기
    # height          : 이미지 세로 크기
    # background_color: 배경색
    # max_words       : 최대 표시 단어 수

    wordcloud = WordCloud(
        font_path=FONT_PATH,
        width=1000,
        height=600,
        background_color="white",
        max_words=100
    ).generate_from_frequencies(counter)


    # 워드클라우드 이미지 출력 준비

    plt.figure(figsize=(12, 7))

    # 워드클라우드 이미지 표시
    # interpolation="bilinear" : 부드러운 이미지 보간

    plt.imshow(
        wordcloud,
        interpolation="bilinear"
    )

    # X축과 Y축 눈금 제거

    plt.axis("off")

    # 워드클라우드 제목 설정

    plt.title(
        f"{category} 뉴스 워드클라우드"
    )

    # 여백 자동 조정

    plt.tight_layout()

    # 워드클라우드 이미지 파일 저장

    plt.savefig(
        f"results/{category}_wordcloud.png",
        dpi=150
    )

    # 그래프 닫기

    plt.close()


# ============================================
# 12. 프로그램 종료
# ============================================

print("\n모든 분석 및 시각화 완료!")

# 최종 생성 파일:
#
# data/
#   news_data.csv
#
# results/
#   정치_top5.png
#   정치_wordcloud.png
#   경제_top5.png
#   경제_wordcloud.png
#   사회_top5.png
#   사회_wordcloud.png
#   IT&과학_top5.png
#   IT&과학_wordcloud.png
# ============================================
