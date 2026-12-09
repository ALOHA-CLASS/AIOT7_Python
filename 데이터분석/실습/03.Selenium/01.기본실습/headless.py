from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# Chrome 옵션 설정
options = Options()

# 백그라운드 실행 설정
options.add_argument("--headless")

# Chrome 브라우저 실행
driver = webdriver.Chrome(options=options)

# 웹 페이지 접속
driver.get("https://www.naver.com")

# 페이지 제목 출력
print("페이지 제목:", driver.title)

# 현재 URL 출력
print("현재 URL:", driver.current_url)

# 브라우저 종료
driver.quit()
