from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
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

# 검색창이 나타날 때까지 최대 10초 대기
search = WebDriverWait(driver, 10).until(
    EC.presence_of_element_located((By.ID, "query"))
)

# 검색창에 문자열 입력
search.send_keys("Selenium")

# 검색창이 클릭 가능한 상태인지 확인
print("검색창 표시 여부:", search.is_displayed())
print("검색창 활성화 여부:", search.is_enabled())

# driver.quit()
