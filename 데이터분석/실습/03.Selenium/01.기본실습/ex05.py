from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

# Chrome 실행 파일 경로를 직접 지정 (Selenium Manager 자동탐지 실패 대비)
options = Options()
options.binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# Chrome 브라우저 실행
driver = webdriver.Chrome(options=options)

driver.get("https://www.naver.com")

# 이미지 요소 찾기
images = driver.find_elements(By.TAG_NAME, "img")

for img in images:

    # 이미지 주소 추출
    src = img.get_attribute("src")

    # 이미지 대체 텍스트 추출
    alt = img.get_attribute("alt")

    print("이미지 주소:", src)
    print("대체 텍스트:", alt)

driver.quit()
