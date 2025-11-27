import os
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class WebDriverManager:

    def __init__(self, timeout=10, headless=False, save_screenshots=False):
        self.timeout = timeout
        self.headless = headless
        self.save_screenshots = save_screenshots
        self.driver = self._setup_driver()
        self.wait = WebDriverWait(self.driver, timeout)

    def _setup_driver(self):
        options = Options()
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")

        if self.headless:
            options.add_argument("--headless")

        return webdriver.Chrome(options=options)

    def get_driver(self):
        return self.driver

    def get_wait(self):
        return self.wait

    def quit(self):
        try:
            self.driver.quit()
        except:
            pass


class LinkedInWebDriver:

    def __init__(self, driver_manager: WebDriverManager):
        self.driver_manager = driver_manager
        self.driver = driver_manager.get_driver()
        self.wait = driver_manager.get_wait()

    def login_linkedin(self, email, password):
        self.driver.get("https://www.linkedin.com/login")
        time.sleep(1)

        email_field = self.driver.find_element(By.ID, "username")
        email_field.clear()
        email_field.send_keys(email)

        password_field = self.driver.find_element(By.ID, "password")
        password_field.clear()
        password_field.send_keys(password)

        login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
        login_button.click()

        print("⬆ Solve CAPTCHA if shown, then press ENTER here.")
        input()

    def search_jobs(self, keyword: str, city: str, wfh=False):
        url = f"https://www.linkedin.com/jobs/search/?keywords={keyword}&location={city}"
        if wfh:
            url += "&f_WT=1"
        self.driver.get(url)
        time.sleep(10)
        job_cards = self.driver.find_elements("css selector", "div.jobs-search-results__list-item")
        return job_cards

    def extract_job_info(self, card):
        try:
            title = card.find_element(By.CSS_SELECTOR, ".job-card-list__title").text.strip()
        except:
            title = "Unknown"

        try:
            company = card.find_element(By.CSS_SELECTOR, ".job-card-container__company-name").text.strip()
        except:
            company = "Unknown"

        try:
            link = card.find_element(By.TAG_NAME, "a").get_attribute("href")
        except:
            link = ""

        return {
            "title": title,
            "company": company,
            "link": link
        }

    def apply_on_linkedin(self, job_url):
        try:
            self.driver.get(job_url)
            time.sleep(3)

            apply_btn = self.driver.find_element(By.CSS_SELECTOR, "button.jobs-apply-button")
            apply_btn.click()
            time.sleep(2)

            submit_btn = self.driver.find_element(
                By.CSS_SELECTOR,
                "button[aria-label='Submit application']"
            )
            submit_btn.click()
            print("Applied Successfully")
            return True

        except:
            print("Unable to apply")
            return False

    def quit(self):
        self.driver_manager.quit()
