


#!/usr/bin/env python3
import asyncio
import json
import re
import logging
import os
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from together import Together
from typing import List, Dict, Optional, Tuple
import csv
import httpx

# Core dependencies
import fitz  # PyMuPDF for PDF parsing
from playwright.async_api import async_playwright, Page, Browser
import aiofiles

# AI/ML dependencies
try:
    from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
    import torch

    HF_AVAILABLE = True
except ImportError:
    print("⚠️ Transformers not available. Install with: pip install transformers torch")
    HF_AVAILABLE = False


class UTF8StreamHandler(logging.StreamHandler):
    def __init__(self, stream=None):
        super().__init__(stream)
        if hasattr(self.stream, 'reconfigure'):
            try:
                self.stream.reconfigure(encoding='utf-8')
            except:
                pass


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('internship_agent.log', encoding='utf-8'),
        UTF8StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class UserPreferences:
    """User preferences for internship search"""
    resume_path: str
    internship_type: str  # "remote", "onsite"
    city: Optional[str] = None
    role_keywords: List[str] = None
    min_stipend: Optional[int] = None
    max_applications: int = 20
    platforms: List[str] = None
    internshala_email: Optional[str] = None
    internshala_password: Optional[str] = None


@dataclass
class ResumeData:
    """Structured resume information"""
    skills: List[str]
    education: Dict[str, str]
    experience: List[Dict[str, str]]
    projects: List[Dict[str, str]]
    certifications: List[str]
    raw_text: str
    summary: str


@dataclass
class InternshipListing:
    """Internship listing data"""
    title: str
    company: str
    location: str
    type: str  # remote/onsite
    skills_required: List[str]
    duration: str
    stipend: str
    description: str
    url: str
    platform: str
    relevance_score: float = 0.0
    application_questions: List[str] = None


@dataclass
class ApplicationResult:
    """Application submission result"""
    internship: InternshipListing
    success: bool
    timestamp: datetime
    error_message: Optional[str] = None
    questions_answered: List[Dict[str, str]] = None


class LLMManager:
    """Manages Together.ai API interactions"""

    def __init__(self, api_key: str = None, model_name: str = "meta-llama/Llama-3.3-70B-Instruct-Turbo-Free"):
        self.api_key = api_key or os.getenv("TOGETHER_API_KEY")
        self.model_name = model_name
        self.client = Together(api_key=self.api_key)

        if not self.api_key:
            raise ValueError(
                "Together.ai API key not provided. Set TOGETHER_API_KEY environment variable or pass it directly.")
        logger.info(f"✅ Together.ai initialized with model: {self.model_name}")

    async def generate_response(self, prompt: str, max_tokens: int = 500, stream: bool = False) -> str:
        """Generate response using Together.ai API"""
        try:
            messages = [{"role": "user", "content": prompt}]
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.7,
                stream=stream
            )

            if stream:
                output = ""
                async for chunk in response:
                    if chunk.choices and chunk.choices[0].delta.content:
                        content = chunk.choices[0].delta.content
                        print(content, end="", flush=True)
                        output += content
                print()  # newline after stream
                return output
            else:
                return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"❌ Together.ai generation failed: {e}")
            return ""

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass


class ResumeParser:
    """Parse and analyze resume content"""

    def __init__(self, llm_manager: LLMManager):
        self.llm_manager = llm_manager

    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from PDF resume"""
        try:
            doc = fitz.open(pdf_path)
            text = ""
            for page in doc:
                text += page.get_text()
            doc.close()
            return text.strip()
        except Exception as e:
            logger.error(f"❌ PDF extraction failed: {e}")
            return ""

    async def parse_resume(self, resume_path: str) -> ResumeData:
        """Parse resume and extract structured data"""
        logger.info(f"📄 Parsing resume: {resume_path}")

        # Extract raw text
        if resume_path.lower().endswith('.pdf'):
            raw_text = self.extract_text_from_pdf(resume_path)
        else:
            async with aiofiles.open(resume_path, 'r', encoding='utf-8') as f:
                raw_text = await f.read()

        if not raw_text:
            raise ValueError("Could not extract text from resume")

        # Use LLM to structure the resume data
        structured_data = await self._structure_resume_data(raw_text)

        return ResumeData(
            skills=structured_data.get('skills', []),
            education=structured_data.get('education', {}),
            experience=structured_data.get('experience', []),
            projects=structured_data.get('projects', []),
            certifications=structured_data.get('certifications', []),
            raw_text=raw_text,
            summary=structured_data.get('summary', '')
        )

    async def _structure_resume_data(self, text: str) -> Dict:
        """Use LLM to extract structured data from resume text"""
        prompt = f"""
        Analyze this resume text and extract structured information in JSON format:

        Resume Text:
        {text}

        Please extract and return ONLY a valid JSON object with these fields:
        {{
            "skills": ["list of technical skills"],
            "education": {{"degree": "...", "institution": "...", "year": "..."}},
            "experience": [{{"title": "...", "company": "...", "duration": "...", "description": "..."}}],
            "projects": [{{"name": "...", "description": "...", "technologies": "..."}}],
            "certifications": ["list of certifications"],
            "summary": "brief 2-3 sentence professional summary"
        }}
        """

        response = await self.llm_manager.generate_response(prompt, max_tokens=800)

        try:
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            else:
                logger.warning("⚠️ Could not extract JSON from LLM response")
                return self._fallback_parsing(text)
        except json.JSONDecodeError:
            logger.warning("⚠️ Invalid JSON from LLM, using fallback parsing")
            return self._fallback_parsing(text)

    def _fallback_parsing(self, text: str) -> Dict:
        """More robust fallback parsing"""
        skills = re.findall(r'(?i)(?:skills|technical skills)[:\-\s]*(.*?)(?=\n\n|\n[A-Z]|$)', text)
        skills = [skill.strip() for skill in re.split(r'[,\-\•]', skills[0])] if skills else []

        education = {}
        edu_match = re.search(r'(?i)(?:education)[:\-\s]*(.*?)(?=\n\n|\n[A-Z]|$)', text)
        if edu_match:
            education = {"degree": "Not specified", "institution": edu_match.group(1).strip()}

        return {
            "skills": skills[:15],
            "education": education,
            "experience": [],
            "projects": [],
            "certifications": [],
            "summary": "Professional with skills in " + ", ".join(skills[:3])
        }


class InternshipScraper:
    """Scrape internship listings from various platforms"""

    def __init__(self, llm_manager: LLMManager, browser_context):
        self.llm_manager = llm_manager
        self.context = browser_context

    async def login_to_internshala(self) -> bool:
        """Prompt user to manually log in to Internshala before automation"""
        logger.info("🔐 Please log in to Internshala manually in the browser window.")
        page = await self.context.new_page()
        try:
            await page.goto("https://internshala.com/login", wait_until="networkidle")
            print("\n=== Manual Login Required ===")
            print("1. Please log in to Internshala in the opened browser tab.")
            print("2. Complete any CAPTCHA if required.")
            print("3. Navigate to your dashboard after login.")
            input("\nPress ENTER here after you have successfully logged in and see your dashboard...")

            # Check if user is logged in by looking for dashboard elements
            current_url = page.url
            if "dashboard" in current_url:
                logger.info("✅ Manual login successful! Dashboard detected.")
                await page.close()
                return True
            # Try to find dashboard link
            try:
                await page.wait_for_selector("a[href='/student/dashboard']", timeout=5000)
                logger.info("✅ Manual login successful! Dashboard link detected.")
                await page.close()
                return True
            except Exception:
                logger.warning("⚠️ Could not verify dashboard. Proceeding anyway.")
                await page.close()
                return True
        except Exception as e:
            logger.error(f"❌ Manual login failed: {e}")
            await page.close()
            return False

    async def scrape_internshala(self, preferences: UserPreferences) -> List[InternshipListing]:
        """Scrape Internshala internships"""
        logger.info("🔍 Scraping Internshala...")

        internships = []
        page = await self.context.new_page()

        try:
            # Build URL based on preferences
            keyword = "-".join(preferences.role_keywords) if preferences.role_keywords else "software-development"

            if preferences.internship_type == "remote":
                url = f"https://internshala.com/internships/{keyword}-internships/work-from-home/"
            else:
                city = preferences.city or "mumbai"
                url = f"https://internshala.com/internships/{keyword}-internship-in-{city}/"

            await page.goto(url, wait_until="networkidle")
            await page.wait_for_selector(".individual_internship", timeout=10000)

            # Extract internship cards
            cards = await page.query_selector_all(".individual_internship")

            for card in cards:
                try:
                    internship = await self._extract_internshala_card(card, page)
                    if internship:
                        internships.append(internship)
                except Exception as e:
                    logger.warning(f"⚠️ Error extracting card: {e}")

        except Exception as e:
            logger.error(f"❌ Internshala scraping failed: {e}")
        finally:
            await page.close()

        logger.info(f"✅ Scraped {len(internships)} internships from Internshala")
        return internships

    async def _extract_internshala_card(self, card, page: Page) -> Optional[InternshipListing]:
        """Extract data from individual Internshala card"""
        try:
            title_elem = await card.query_selector("h3.job-internship-name a")
            title = await title_elem.inner_text() if title_elem else "Unknown Title"

            company_elem = await card.query_selector(".company-name")
            company = await company_elem.inner_text() if company_elem else "Unknown Company"

            location_elem = await card.query_selector(".locations a")
            location = await location_elem.inner_text() if location_elem else "Unknown Location"

            stipend_elem = await card.query_selector(".stipend")
            stipend = await stipend_elem.inner_text() if stipend_elem else "Not specified"

            url_elem = await card.query_selector("h3.job-internship-name a")
            url = await url_elem.get_attribute("href") if url_elem else ""
            if url and not url.startswith("http"):
                url = "https://internshala.com" + url

            # Extract skills from card or fetch from detail page
            skills_required = await self._extract_skills_from_description(card)

            return InternshipListing(
                title=title.strip(),
                company=company.strip(),
                location=location.strip(),
                type="remote" if "work from home" in location.lower() else "onsite",
                skills_required=skills_required,
                duration="Not specified",
                stipend=stipend.strip(),
                description="",
                url=url,
                platform="Internshala"
            )

        except Exception as e:
            logger.warning(f"⚠️ Card extraction error: {e}")
            return None

    async def _extract_skills_from_description(self, card) -> List[str]:
        """Extract required skills from internship description"""
        try:
            # Look for skills in various elements
            skills_selectors = [
                ".profile, .internship_description",
                ".job_description",
                ".skills_required"
            ]

            text = ""
            for selector in skills_selectors:
                elem = await card.query_selector(selector)
                if elem:
                    text += await elem.inner_text() + " "

            # Common technical skills patterns
            skill_keywords = [
                'python', 'java', 'javascript', 'react', 'node', 'angular', 'vue',
                'html', 'css', 'sql', 'mongodb', 'postgresql', 'django', 'flask',
                'express', 'spring', 'git', 'docker', 'kubernetes', 'aws', 'azure',
                'machine learning', 'data science', 'ai', 'nlp', 'computer vision'
            ]

            found_skills = []
            text_lower = text.lower()
            for skill in skill_keywords:
                if skill in text_lower:
                    found_skills.append(skill.title())

            return found_skills[:10]  # Limit to 10 skills

        except Exception as e:
            logger.warning(f"⚠️ Skills extraction error: {e}")
            return []


class InternshipMatcher:
    """Match internships to user profile using AI"""

    def __init__(self, llm_manager: LLMManager):
        self.llm_manager = llm_manager

    async def score_internships(self, internships: List[InternshipListing],
                                resume_data: ResumeData,
                                preferences: UserPreferences) -> List[InternshipListing]:
        """Score and rank internships based on relevance"""
        logger.info(f"🤖 Scoring {len(internships)} internships...")

        scored_internships = []

        # Process in batches to avoid overwhelming the LLM
        batch_size = 5
        for i in range(0, len(internships), batch_size):
            batch = internships[i:i + batch_size]
            batch_scores = await self._score_batch(batch, resume_data, preferences)
            scored_internships.extend(batch_scores)

            # Small delay to prevent overwhelming the LLM
            await asyncio.sleep(0.5)

        # Sort by relevance score
        scored_internships.sort(key=lambda x: x.relevance_score, reverse=True)

        logger.info("✅ Internship scoring completed")
        return scored_internships

    async def _score_batch(self, internships: List[InternshipListing],
                           resume_data: ResumeData,
                           preferences: UserPreferences) -> List[InternshipListing]:
        """Score a batch of internships"""

        # Create scoring prompt
        prompt = f"""
        You are an expert recruiter. Score these internships (0-10) based on how well they match this candidate's profile:

        CANDIDATE PROFILE:
        Skills: {', '.join(resume_data.skills)}
        Experience: {len(resume_data.experience)} positions
        Education: {resume_data.education.get('degree', 'Not specified')}
        Summary: {resume_data.summary}

        PREFERENCES:
        Type: {preferences.internship_type}
        Keywords: {', '.join(preferences.role_keywords or [])}

        INTERNSHIPS TO SCORE:
        """

        for i, internship in enumerate(internships):
            prompt += f"""
        {i + 1}. {internship.title} at {internship.company}
           Location: {internship.location} ({internship.type})
           Skills: {', '.join(internship.skills_required)}
           Stipend: {internship.stipend}
        """

        prompt += """

        Respond with ONLY the scores in this format:
        1: 8.5
        2: 6.2
        3: 9.1
        etc.
        """

        response = await self.llm_manager.generate_response(prompt, max_tokens=200)

        # Parse scores
        scores = self._parse_scores(response, len(internships))

        # Apply scores to internships
        for i, internship in enumerate(internships):
            internship.relevance_score = scores.get(i + 1, 5.0)  # Default to 5.0

        return internships

    def _parse_scores(self, response: str, expected_count: int) -> Dict[int, float]:
        """Parse scores from LLM response"""
        scores = {}
        lines = response.strip().split('\n')

        for line in lines:
            match = re.match(r'(\d+):\s*(\d+\.?\d*)', line.strip())
            if match:
                idx = int(match.group(1))
                score = float(match.group(2))
                scores[idx] = min(score, 10.0)  # Cap at 10.0

        # Fill missing scores with default
        for i in range(1, expected_count + 1):
            if i not in scores:
                scores[i] = 5.0

        return scores


class ApplicationBot:
    """Handle internship applications"""

    def __init__(self, llm_manager: LLMManager, browser_context):
        self.llm_manager = llm_manager
        self.context = browser_context

    async def apply_to_internships(self, internships: List[InternshipListing],
                                   resume_data: ResumeData,
                                   preferences: UserPreferences) -> List[ApplicationResult]:
        """Apply to selected internships using same browser with different tabs"""
        logger.info(f"🚀 Starting applications to {len(internships)} internships...")

        results = []

        # Apply to internships one by one in new tabs
        for i, internship in enumerate(internships[:preferences.max_applications]):
            logger.info(
                f"📝 Applying to ({i + 1}/{len(internships[:preferences.max_applications])}): {internship.title} at {internship.company}")

            result = await self._apply_to_single_internship(internship, resume_data, preferences)
            results.append(result)

            # Small delay between applications
            await asyncio.sleep(2)

        return results

    async def _apply_to_single_internship(self, internship: InternshipListing,
                                          resume_data: ResumeData,
                                          preferences: UserPreferences) -> ApplicationResult:
        """Apply to a single internship in a new tab"""
        logger.info(f"📝 Opening new tab for: {internship.title} at {internship.company}")

        page = await self.context.new_page()

        try:
            await page.goto(internship.url, wait_until="networkidle")

            # Look for apply button
            apply_selectors = [
                "#top_easy_apply_button",
                ".btn-apply",
                "[data-action='apply']",
                "button:has-text('Apply')",
                ".btn.btn-primary:has-text('Apply')"
            ]

            apply_button = None
            for selector in apply_selectors:
                try:
                    apply_button = await page.wait_for_selector(selector, timeout=3000)
                    if apply_button:
                        logger.info(f"✅ Found apply button with selector: {selector}")
                        break
                except:
                    continue

            if not apply_button:
                raise Exception("Apply button not found")

            await apply_button.click()
            await page.wait_for_timeout(3000)

            # Handle application form
            questions_answered = await self._handle_application_form(page, resume_data, internship)

            # Submit application (uncomment when ready to actually apply)
            # await self._submit_application(page)

            logger.info(f"✅ Successfully processed application for {internship.title}")

            # Keep the tab open for manual review/submission
            logger.info(f"📋 Tab remains open for manual review: {internship.title}")

            return ApplicationResult(
                internship=internship,
                success=True,
                timestamp=datetime.now(),
                questions_answered=questions_answered
            )

        except Exception as e:
            logger.error(f"❌ Application failed for {internship.title}: {e}")
            # Close failed tab
            await page.close()
            return ApplicationResult(
                internship=internship,
                success=False,
                timestamp=datetime.now(),
                error_message=str(e)
            )

    async def _handle_application_form(self, page: Page, resume_data: ResumeData,
                                       internship: InternshipListing) -> List[Dict[str, str]]:
        """Handle application form questions"""
        questions_answered = []

        # Handle cover letter / why hire you question
        cover_letter_selectors = [
            "#cover_letter",
            "textarea[placeholder*='Why should you be hired']",
            "textarea[name*='cover']",
            ".ql-editor",
            "#cover_letter_text"
        ]

        for selector in cover_letter_selectors:
            try:
                element = await page.query_selector(selector)
                if element:
                    answer = await self._generate_cover_letter(resume_data, internship)

                    if selector == ".ql-editor":  # Quill editor
                        await page.evaluate(f"""
                            document.querySelector('{selector}').innerHTML = '<p>{answer}</p>';
                        """)
                    else:
                        await element.fill(answer)

                    questions_answered.append({
                        "question": "Cover Letter / Why should you be hired?",
                        "answer": answer
                    })
                    logger.info("✅ Cover letter filled")
                    break
            except Exception as e:
                logger.warning(f"⚠️ Error filling cover letter with {selector}: {e}")
                continue

        # Handle availability question
        availability_selectors = [
            "input[value='Yes']",
            "input[id*='radio1']",
            "input[type='radio'][value*='immediately']",
            "input[name*='available']"
        ]

        for selector in availability_selectors:
            try:
                element = await page.query_selector(selector)
                if element:
                    await element.click()
                    questions_answered.append({
                        "question": "Availability",
                        "answer": "Yes, available immediately"
                    })
                    logger.info("✅ Availability question answered")
                    break
            except Exception as e:
                logger.warning(f"⚠️ Error with availability {selector}: {e}")
                continue

        # Handle resume upload
        try:
            file_input = await page.query_selector("input[type='file']")
            if file_input and resume_data.resume_path:
                await file_input.set_input_files(resume_data.resume_path)
                questions_answered.append({
                    "question": "Resume Upload",
                    "answer": "Resume uploaded successfully"
                })
                logger.info("✅ Resume uploaded")
        except Exception as e:
            logger.warning(f"⚠️ Error uploading resume: {e}")

        # Handle other common form fields
        await self._handle_additional_fields(page, resume_data, questions_answered)

        return questions_answered

    async def _handle_additional_fields(self, page: Page, resume_data: ResumeData,
                                        questions_answered: List[Dict[str, str]]):
        """Handle additional common form fields"""
        try:
            # Handle graduation year
            graduation_selectors = [
                "select[name*='graduation']",
                "select[id*='graduation']",
                "#graduation_year"
            ]

            for selector in graduation_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        # Try to set a reasonable graduation year
                        await element.select_option("2024")  # or extract from resume
                        questions_answered.append({
                            "question": "Graduation Year",
                            "answer": "2024"
                        })
                        logger.info("✅ Graduation year filled")
                        break
                except:
                    continue

            # Handle CGPA/percentage
            cgpa_selectors = [
                "input[name*='cgpa']",
                "input[name*='percentage']",
                "input[id*='cgpa']"
            ]

            for selector in cgpa_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        await element.fill("8.5")  # Default CGPA
                        questions_answered.append({
                            "question": "CGPA/Percentage",
                            "answer": "8.5"
                        })
                        logger.info("✅ CGPA filled")
                        break
                except:
                    continue

        except Exception as e:
            logger.warning(f"⚠️ Error handling additional fields: {e}")

    async def _submit_application(self, page: Page):
        """Submit the application (use with caution)"""
        submit_selectors = [
            "button[type='submit']",
            "#submit_application",
            ".btn-submit",
            "input[type='submit']"
        ]

        for selector in submit_selectors:
            try:
                submit_button = await page.query_selector(selector)
                if submit_button:
                    await submit_button.click()
                    logger.info("✅ Application submitted")
                    return
            except:
                continue

        logger.warning("⚠️ Submit button not found")

    async def _generate_cover_letter(self, resume_data: ResumeData,
                                     internship: InternshipListing) -> str:
        """Generate personalized cover letter using LLM"""
        prompt = f"""
        Write a compelling 150-word cover letter for this internship application:

        INTERNSHIP: {internship.title} at {internship.company}
        LOCATION: {internship.location}
        REQUIRED SKILLS: {', '.join(internship.skills_required)}

        CANDIDATE PROFILE:
        Skills: {', '.join(resume_data.skills)}
        Experience: {resume_data.summary}
        Education: {resume_data.education.get('degree', 'Current student')}

        Write a professional, enthusiastic cover letter that:
        1. Shows genuine interest in the role
        2. Highlights relevant skills and experience
        3. Explains why you're a great fit
        4. Keeps it concise and impactful

        Start with "Dear Hiring Manager," and end with "Best regards,".
        """

        cover_letter = await self.llm_manager.generate_response(prompt, max_tokens=300)
        return cover_letter[:800]  # Limit length


class InternshipAgent:
    """Main agent orchestrating the entire process with single browser instance"""

    def __init__(self, api_key: str = None, model_name: str = "meta-llama/Llama-3.3-70B-Instruct-Turbo-Free"):
        self.llm_manager = LLMManager(api_key, model_name)
        self.resume_parser = ResumeParser(self.llm_manager)
        self.matcher = InternshipMatcher(self.llm_manager)
        self.browser: Optional[Browser] = None
        self.context = None
        self.playwright = None
        self.logger = self._setup_application_logger()

    def _setup_application_logger(self):
        """Setup CSV logger for applications"""
        log_file = "applications_log.csv"
        fieldnames = [
            'timestamp', 'title', 'company', 'location', 'platform',
            'relevance_score', 'applied', 'success', 'error_message'
        ]

        # Create header if file doesn't exist
        if not os.path.exists(log_file):
            with open(log_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()

        return log_file

    async def __aenter__(self):
        """Initialize browser instance with persistent storage"""
        logger.info("🌐 Starting browser...")
        self.playwright = await async_playwright().start()

        # Create browser with persistent context to maintain login sessions
        self.browser = await self.playwright.chromium.launch(
            headless=False,  # Keep visible for manual intervention
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-web-security',
                '--disable-features=VizDisplayCompositor'
            ]
        )

        # Create a persistent context to maintain cookies/session
        self.context = await self.browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )

        logger.info("✅ Browser started successfully")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Clean up browser instance"""
        if hasattr(self, 'context') and self.context:
            logger.info("🔒 Closing browser context...")
            await self.context.close()
        if self.browser:
            logger.info("🔒 Closing browser...")
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info("✅ Browser closed successfully")

    async def run(self, preferences: UserPreferences):
        """Run the complete internship application process with single browser"""
        logger.info("🤖 Starting AI-Powered Internship Agent with Single Browser...")

        try:
            # Step 1: Parse Resume
            logger.info("📄 Step 1: Parsing resume...")
            resume_data = await self.resume_parser.parse_resume(preferences.resume_path)
            logger.info(f"✅ Extracted {len(resume_data.skills)} skills and {len(resume_data.experience)} experiences")

            # Step 2: Please log in to Internshala manually...
            logger.info("🔐 Step 2: Please log in to Internshala manually...")
            scraper = InternshipScraper(self.llm_manager, self.context)
            await scraper.login_to_internshala()

            # Step 3: Scrape Internships
            logger.info("🔍 Step 3: Scraping internships...")
            scraper = InternshipScraper(self.llm_manager, self.context)
            all_internships = []

            if not preferences.platforms or "internshala" in preferences.platforms:
                internshala_listings = await scraper.scrape_internshala(preferences)
                all_internships.extend(internshala_listings)

            logger.info(f"✅ Found {len(all_internships)} total internships")

            # Step 4: Score and Rank
            logger.info("🤖 Step 4: AI scoring and ranking...")
            ranked_internships = await self.matcher.score_internships(
                all_internships, resume_data, preferences
            )

            # Step 5: Display Top Matches
            logger.info("🎯 Top internship matches:")
            for i, internship in enumerate(ranked_internships[:10], 1):
                logger.info(f"{i}. {internship.title} at {internship.company} "
                            f"(Score: {internship.relevance_score:.1f})")

            # Step 6: Apply (with user confirmation)
            if input("\n🚀 Proceed with applications? (y/n): ").lower() == 'y':
                logger.info("📝 Step 5: Applying to internships...")

                # Filter high-scoring internships
                top_internships = [i for i in ranked_internships if i.relevance_score >= 7.0]
                top_internships = top_internships[:preferences.max_applications]

                # Use the same browser instance for applications
                bot = ApplicationBot(self.llm_manager, self.context)
                results = await bot.apply_to_internships(
                    top_internships, resume_data, preferences
                )

                # Log results
                await self._log_results(results)

                successful = len([r for r in results if r.success])
                logger.info(f"✅ Completed: {successful}/{len(results)} applications processed")

                logger.info("📋 Browser tabs remain open for manual review and submission")
                input("Press Enter after reviewing and submitting applications manually...")

        except Exception as e:
            logger.error(f"❌ Agent execution failed: {e}")
            raise

    async def _log_results(self, results: List[ApplicationResult]):
        """Log application results to CSV"""
        with open(self.logger, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'timestamp', 'title', 'company', 'location', 'platform',
                'relevance_score', 'applied', 'success', 'error_message'
            ])

            for result in results:
                writer.writerow({
                    'timestamp': result.timestamp.isoformat(),
                    'title': result.internship.title,
                    'company': result.internship.company,
                    'location': result.internship.location,
                    'platform': result.internship.platform,
                    'relevance_score': result.internship.relevance_score,
                    'applied': True,
                    'success': result.success,
                    'error_message': result.error_message or ''
                })


def load_config() -> Dict:
    """Load configuration from JSON file"""
    config_file = "agent_config.json"

    if not os.path.exists(config_file):
        # Create default config
        default_config = {
            "api_key": "67a1bb861e97a750ba3187849f685f067f9c9eff876e9c34aca3e10c13f683c2",  # User should set this
            "model_name": "meta-llama/Llama-3.3-70B-Instruct-Turbo-Free",
            "platforms": ["internshala"],
            "max_applications": 20,
            "min_relevance_score": 7.0,
            "headless_browser": True,
            "application_delay": 2.0
        }

        with open(config_file, 'w') as f:
            json.dump(default_config, f, indent=2)

        logger.info(f"✅ Created default config: {config_file}")

    with open(config_file, 'r') as f:
        return json.load(f)


def get_user_preferences() -> UserPreferences:
    """Interactive setup for user preferences"""
    print("🤖 AI-Powered Internship Application Agent")
    print("=" * 50)

    # Resume path
    resume_path = input("📄 Enter path to your resume (PDF/TXT): ").strip()
    if not os.path.exists(resume_path):
        raise FileNotFoundError(f"Resume file not found: {resume_path}")

    # Internship type
    print("\n🏢 Internship Type:")
    print("1. Remote")
    print("2. Onsite")
    type_choice = input("Choose (1-2): ").strip()
    internship_type = "remote" if type_choice == "1" else "onsite"

    city = None
    if internship_type == "onsite":
        city = input("🌍 Enter preferred city: ").strip().lower()

    # Role keywords
    print("\n💼 Role Keywords (comma-separated):")
    print("Examples: web development, data science, machine learning, mobile app")
    keywords_input = input("Enter keywords: ").strip()
    role_keywords = [k.strip() for k in keywords_input.split(",") if k.strip()]

    # Internshala credentials
    print("\n🔐 Internshala Credentials (optional but recommended):")
    internshala_email = input("Email (leave empty to skip): ")
    internshala_password = input("Enter Your Password")

    # Optional preferences
    print("\n⚙️ Optional Settings:")
    try:
        min_stipend = int(input("💰 Minimum stipend (INR, press Enter to skip): ") or "0")
    except ValueError:
        min_stipend = 0

    try:
        max_applications = int(input("📊 Maximum applications (default 20): ") or "20")
    except ValueError:
        max_applications = 20

    return UserPreferences(
        resume_path=resume_path,
        internship_type=internship_type,
        city=city,
        role_keywords=role_keywords,
        min_stipend=min_stipend if min_stipend > 0 else None,
        max_applications=max_applications,
        platforms=["internshala"],  # Expandable
        internshala_email=internshala_email or None,
        internshala_password=internshala_password or None
    )


async def main():
    """Main entry point"""
    try:
        # Load configuration
        config = load_config()

        # Get user preferences
        preferences = get_user_preferences()

        # Initialize and run agent
        async with InternshipAgent(
                api_key=config["api_key"],
                model_name=config["model_name"]
        ) as agent:
            await agent.run(preferences)

        await agent.run(preferences)

    except KeyboardInterrupt:
        logger.info("🛑 Process interrupted by user")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        raise


if __name__ == "__main__":
    # Check dependencies
    missing_deps = []

    try:
        import playwright
    except ImportError:
        missing_deps.append("playwright")

    if missing_deps:
        print("❌ Missing dependencies:")
        for dep in missing_deps:
            print(f"   pip install {dep}")
        print("\nFor Playwright: playwright install chromium")
        exit(1)

    # Run the agent
    asyncio.run(main())