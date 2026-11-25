from selenium import webdriver
from selenium.webdriver.common.by import By
import time

FRONTEND_URL = 'http://localhost:5173'
TEST_EMAIL = 'test@gmail.com'
TEST_PASSWORD = 'Validset'
PAGE_LOAD_WAIT = 2
ACTION_WAIT = 1

def main():
    print('Running Selenium Browser Test')
    print('-')

    test_home_and_login_form()

    print('-')
    print('Selenium browser test completed.')

def test_home_and_login_form():
    driver = webdriver.Chrome()

    try:
        driver.get(FRONTEND_URL)
        time.sleep(PAGE_LOAD_WAIT)

        assert 'Your IT team, one request away.' in driver.page_source

        sign_in_nav = driver.find_element(By.XPATH, "//button[text()='Sign in']")
        sign_in_nav.click()
        time.sleep(ACTION_WAIT)

        email_box = driver.find_element(By.NAME, 'email')
        email_box.send_keys(TEST_EMAIL)

        password_box = driver.find_element(By.NAME, 'password')
        password_box.send_keys(TEST_PASSWORD)

        submit_btn = driver.find_element(By.CLASS_NAME, 'submit-button')
        assert submit_btn.is_displayed()
        print('PASS: Home page and Sign in form verified')

    finally:
        driver.quit()

if __name__ == '__main__':
    main()
