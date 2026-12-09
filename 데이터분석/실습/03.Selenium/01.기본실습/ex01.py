from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# Chrome 실행 파일 경로를 직접 지정 (Selenium Manager 자동탐지 실패 대비)
options = Options()
options.binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
# 스크립트 종료 후에도 브라우저 창을 닫지 않음
options.add_experimental_option("detach", True)

# Chrome 브라우저 실행
driver = webdriver.Chrome(options=options)

# 웹 페이지 접속
driver.get("https://www.naver.com")

# 페이지 제목 출력
print("페이지 제목:", driver.title)

# 현재 URL 출력
print("현재 URL:", driver.current_url)

# 브라우저 종료
# driver.quit()
