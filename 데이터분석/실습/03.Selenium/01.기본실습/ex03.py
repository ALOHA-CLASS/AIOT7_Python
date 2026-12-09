from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

# Chrome 실행 파일 경로를 직접 지정 (Selenium Manager 자동탐지 실패 대비)
options = Options()
options.binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# Chrome 브라우저 실행
driver = webdriver.Chrome(options=options)

# 네이버 접속
driver.get("https://www.naver.com")

# 페이지 제목 출력
print("페이지 제목:", driver.title)

# 모든 링크 요소 찾기
links = driver.find_elements(By.TAG_NAME, "a")

# 링크 텍스트 출력
for link in links:
    text = link.text

    if text:
        print(text)

# 브라우저 종료
driver.quit()
