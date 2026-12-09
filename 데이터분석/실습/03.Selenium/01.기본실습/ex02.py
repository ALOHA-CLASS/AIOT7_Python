from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options

# Chrome 실행 파일 경로를 직접 지정 (Selenium Manager 자동탐지 실패 대비)
options = Options()
options.binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
# 스크립트 종료 후에도 브라우저 창을 닫지 않음
options.add_experimental_option("detach", True)

# Chrome 브라우저 실행
driver = webdriver.Chrome(options=options)

# 네이버 접속
driver.get("https://www.naver.com")

# 검색창 찾기
search = driver.find_element(By.ID, "query")

# 검색어 입력
search.send_keys("파이썬 Selenium")

# 엔터 입력
search.send_keys(Keys.ENTER)

# 브라우저 종료
# driver.quit()
