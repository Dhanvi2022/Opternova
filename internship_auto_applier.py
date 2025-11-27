import time
from itertools import product
from typing import Dict
from datetime import datetime
from config import ConfigManager
from llm_manager import LLMManager
from resume_analyzer import ResumeAnalyzer
from web_driver import WebDriverManager, LinkedInWebDriver
from logger import ApplicationLogger


class InternshipAutoApplier:

    def __init__(self, config_path: str = "intern_genius_config.json"):

        # Load configuration
        self.config = ConfigManager(config_path)

        # Initialize LLM
        self.llm = LLMManager(
            api_key=self.config.api_key,
            model_name=self.config.ai_model_name
        )

        # Resume data
        self.resume_analyzer = ResumeAnalyzer(self.llm)
        self.resume_data = self.resume_analyzer.parse_resume(self.config.resume_path)
        self.resume_summary = self.llm.generate_resume_summary(self.resume_data.raw_text)

        print("💼 Resume Loaded Successfully")

        # WebDriver setup
        self.driver_manager = WebDriverManager(
            timeout=self.config.browser_timeout,
            headless=self.config.headless,
            save_screenshots=self.config.save_screenshots
        )

        # Use LinkedIn driver
        self.web_driver = LinkedInWebDriver(self.driver_manager)

        # Logger
        self.logger = ApplicationLogger(
            log_file=self.config.log_file,
        ) if self.config.log_applied else None

        # Counters
        self.applied_count = 0
        self.successful = 0
        self.failed = 0

    def run(self):
        """Main execution for LinkedIn auto applying"""

        start_time = datetime.now()
        print("🚀 Starting LinkedIn Auto Job Applier...\n")

        # LOGIN
        print("🔐 Logging into LinkedIn...")
        self.web_driver.login_linkedin(
            self.config.linkedin_email,
            self.config.linkedin_password
        )

        # Search parameters
        keywords = self.config.keywords
        cities = self.config.cities

        print("\n🔎 Search Parameters:")
        print("Keywords:", ", ".join(keywords))
        print("Cities:", ", ".join(cities))
        print("Limit:", self.config.application_limit)

        for keyword, city in product(keywords, cities):

            if self.applied_count >= self.config.application_limit:
                break

            print(f"\n🌍 Searching Jobs for: {keyword} | {city}")

            job_cards = self.web_driver.search_jobs(keyword, city, wfh=False)

            if not job_cards:
                print("No jobs found for this search.")
                continue

            print(f"📝 Found {len(job_cards)} jobs.")

            for index, job in enumerate(job_cards, 1):

                if self.applied_count >= self.config.application_limit:
                    break

                print(f"\n📌 Processing Job {index}/{len(job_cards)}")

                job_data = self.web_driver.extract_job_info(job)
                if not job_data:
                    print("❌ Failed to extract job details")
                    continue

                self._process_job(job_data)

        self._cleanup(start_time)

    def _process_job(self, job: Dict) -> bool:
        """Apply to job"""

        print(f"🏢 {job['title']} at {job['company']}")

        if self.web_driver.apply_on_linkedin(job['link']):
            self.applied_count += 1
            self.successful += 1
            print("🎯 Application Submitted")

            if self.logger:
                self.logger.log_application({
                    "title": job['title'],
                    "company": job['company'],
                    "url": job['link'],
                    "success": True
                })

        else:
            print("⚠️ Application Failed")
            self.applied_count += 1
            self.failed += 1

        return True

    def _cleanup(self, start_time):

        total_time = (datetime.now() - start_time).total_seconds()

        print("\n==============================")
        print("📊 FINAL REPORT")
        print(f"Total Sent: {self.applied_count}")
        print(f"Success:   {self.successful}")
        print(f"Failed:    {self.failed}")
        print(f"Total Time: {total_time:.2f} seconds")

        self.web_driver.quit()

        if self.logger:
            self.logger.print_statistics()
