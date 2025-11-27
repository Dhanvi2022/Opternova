import os
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from llm_manager import LLMManager


class ApplicationHandler:
    """Handles the internship application process with enhanced features and performance optimizations"""

    def __init__(self, driver, wait, llm_manager: LLMManager, resume_summary: str, resume_path: str):
        self.driver = driver
        self.wait = wait
        self.llm = llm_manager
        self.resume_summary = resume_summary
        self.resume_path = resume_path
        self.cache = {}  # Cache for repeated operations

    def start_application(self):
        """Start the application process with enhanced error handling and faster detection"""
        try:
            # Try multiple apply button selectors with faster detection
            apply_selectors = [
                "#top_easy_apply_button",
                ".btn-apply",
                "[data-action='apply']",
                "button:has-text('Apply')",
                ".btn.btn-primary:has-text('Apply')",
                "a[href*='apply']"
            ]
            
            apply_button = None
            for selector in apply_selectors:
                try:
                    apply_button = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector)))
                    if apply_button:
                        print("   ✅ Found apply button")
                        break
                except:
                    continue
            
            if not apply_button:
                raise Exception("Apply button not found")
            
            apply_button.click()
            time.sleep(0.5)  # Reduced from 2
            
            # Wait for application form to load with shorter timeout
            self.wait.until(EC.presence_of_element_located((By.CLASS_NAME, "modal-body")))
            print("   ✅ Application form loaded")
            
        except Exception as e:
            print(f"   ❌ Error starting application: {e}")
            raise

    def handle_application_questions(self, internship_details: str):
        """Handle all application questions, including those in assessment_questions_container, with AI"""
        print("   📝 Handling application questions...")
        
        # Handle availability first
        self._handle_availability()
        
        # Check for assessment_questions_container
        try:
            container = self.driver.find_elements(By.ID, "assessment_questions_container")
            if container:
                container = container[0]
                print("   🧩 Found assessment_questions_container, answering all questions inside...")
                # Find all question blocks (divs with label+input/textarea/radio)
                question_blocks = container.find_elements(By.CSS_SELECTOR, ".question-block, .form-group, .assessment_question, .input_group_section")
                seen_labels = set()
                for i, block in enumerate(question_blocks):
                    try:
                        # Try to extract label/question text
                        label = ""
                        label_selectors = [
                            "label",
                            ".question_label",
                            ".question_text",
                            ".assessment_question label",
                            ".control-label"
                        ]
                        for selector in label_selectors:
                            try:
                                label_elem = block.find_element(By.CSS_SELECTOR, selector)
                                label = label_elem.text.strip()
                                if label:
                                    break
                            except:
                                continue
                        if not label:
                            label = f"Question {i+1}"
                        if label in seen_labels:
                            print(f"   ⏭️ Skipping duplicate question: {label}")
                            continue
                        seen_labels.add(label)
                        # Determine input type
                        input_elem = None
                        input_type = None
                        # Textarea
                        try:
                            input_elem = block.find_element(By.TAG_NAME, "textarea")
                            input_type = "textarea"
                        except:
                            pass
                        # Text input
                        if not input_elem:
                            try:
                                input_elem = block.find_element(By.CSS_SELECTOR, "input[type='text'], input[type='number'], input[type='email']")
                                input_type = "input"
                            except:
                                pass
                        # Radio
                        if not input_elem:
                            try:
                                radios = block.find_elements(By.CSS_SELECTOR, "input[type='radio']")
                                if radios:
                                    input_elem = radios
                                    input_type = "radio"
                            except:
                                pass
                        # Checkbox
                        if not input_elem:
                            try:
                                checkboxes = block.find_elements(By.CSS_SELECTOR, "input[type='checkbox']")
                                if checkboxes:
                                    input_elem = checkboxes
                                    input_type = "checkbox"
                            except:
                                pass
                        # Select
                        if not input_elem:
                            try:
                                select_elem = block.find_element(By.TAG_NAME, "select")
                                input_elem = select_elem
                                input_type = "select"
                            except:
                                pass
                        # Print debug info
                        print(f"   → {label} | type: {input_type}")
                        # Generate answer
                        answer = self.llm.answer_question(label, self.resume_summary)
                        # Fill answer only if interactable
                        if input_type == "textarea" and input_elem:
                            if input_elem.is_displayed() and input_elem.is_enabled():
                                input_elem.clear()
                                input_elem.send_keys(answer)
                            else:
                                print(f"     ⚠️ Textarea not interactable for: {label}")
                        elif input_type == "input" and input_elem:
                            if input_elem.is_displayed() and input_elem.is_enabled():
                                input_elem.clear()
                                input_elem.send_keys(answer)
                            else:
                                print(f"     ⚠️ Input not interactable for: {label}")
                        elif input_type == "radio" and input_elem:
                            selected = False
                            for radio in input_elem:
                                try:
                                    if radio.is_displayed() and radio.is_enabled():
                                        value = radio.get_attribute('value') or ''
                                        if ("yes" in answer.lower() and 'yes' in value.lower()) or ("no" in answer.lower() and 'no' in value.lower()):
                                            radio.click()
                                            selected = True
                                            break
                                except Exception as e:
                                    print(f"     ⚠️ Radio not interactable: {e}")
                            if not selected and input_elem:
                                for radio in input_elem:
                                    try:
                                        if radio.is_displayed() and radio.is_enabled():
                                            radio.click()
                                            break
                                    except Exception as e:
                                        print(f"     ⚠️ Radio not interactable: {e}")
                        elif input_type == "checkbox" and input_elem:
                            for checkbox in input_elem:
                                try:
                                    if checkbox.is_displayed() and checkbox.is_enabled():
                                        if "yes" in answer.lower() or "check" in answer.lower() or "agree" in answer.lower():
                                            checkbox.click()
                                            break
                                except Exception as e:
                                    print(f"     ⚠️ Checkbox not interactable: {e}")
                        elif input_type == "select" and input_elem:
                            try:
                                if input_elem.is_displayed() and input_elem.is_enabled():
                                    from selenium.webdriver.support.ui import Select
                                    select = Select(input_elem)
                                    found = False
                                    for option in select.options:
                                        if answer.lower() in option.text.lower():
                                            select.select_by_visible_text(option.text)
                                            found = True
                                            break
                                    if not found:
                                        select.select_by_index(0)
                                else:
                                    print(f"     ⚠️ Select not interactable for: {label}")
                            except Exception as e:
                                print(f"     ⚠️ Select not interactable: {e}")
                        print(f"   ✅ Handled assessment question {i+1}: {label}")
                    except Exception as e:
                        print(f"   ⚠️ Error handling assessment question {i+1}: {e}")
                # Handle cover letter if present inside container
                try:
                    cover_letter_elem = container.find_element(By.CSS_SELECTOR, "#cover_letter, textarea#cover_letter, .ql-editor")
                    self._handle_cover_letter(internship_details)
                except:
                    pass
                return
        except Exception as e:
            print(f"   ⚠️ Error handling assessment_questions_container: {e}")
        # Fallback: old logic for additional questions
        additional_questions = self.driver.find_elements(By.CSS_SELECTOR, ".additional_question")
        for i, question in enumerate(additional_questions):
            try:
                if self._is_boolean_question(question):
                    self._handle_boolean_question(question)
                else:
                    self._handle_text_question(question)
                print(f"   ✅ Handled question {i+1}")
            except Exception as e:
                print(f"   ⚠️ Error handling question {i+1}: {e}")
        # Handle cover letter
        if self.driver.find_elements(By.CSS_SELECTOR, "#cover_letter_container"):
            self._handle_cover_letter(internship_details)

    def _handle_availability(self):
        """Handle availability question with enhanced logic and faster detection"""
        try:
            # Try multiple availability selectors with faster detection
            availability_selectors = [
                "#radio1",
                "input[value='Yes']",
                "input[id*='radio1']",
                "input[type='radio'][value*='immediately']",
                "input[name*='available']"
            ]
            
            for selector in availability_selectors:
                try:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    element.click()
                    print("   ✅ Availability question answered")
                    break
                except:
                    continue
            
            # Handle availability text area if present
            textarea_selectors = [
                "#confirm_availability_textarea",
                "textarea[name*='availability']",
                "textarea[placeholder*='availability']"
            ]
            
            for selector in textarea_selectors:
                try:
                    textarea = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if textarea and textarea[0].is_displayed():
                        textarea[0].send_keys("I am available to join immediately for this internship.")
                        print("   ✅ Availability text filled")
                        break
                except:
                    continue
                    
        except Exception as e:
            print(f"   ⚠️ Error handling availability: {e}")

    def _is_boolean_question(self, question_element):
        """Check if question is boolean type with enhanced detection"""
        boolean_indicators = [
            ".radio_group",
            ".custom_question_boolean_container",
            "input[type='radio']",
            ".yes_no_question"
        ]
        
        for indicator in boolean_indicators:
            if question_element.find_elements(By.CSS_SELECTOR, indicator):
                return True
        return False

    def _handle_boolean_question(self, question):
        """Handle boolean (yes/no) questions with AI assistance and faster processing"""
        try:
            # Extract question text with faster detection
            label_selectors = [
                ".assessment_question label",
                ".question_label",
                "label",
                ".question_text"
            ]
            
            question_text = ""
            for selector in label_selectors:
                try:
                    label = question.find_element(By.CSS_SELECTOR, selector)
                    question_text = label.text.strip()
                    break
                except:
                    continue
            
            if not question_text:
                question_text = "Yes/No question"
            
            # Get AI answer with shorter prompt for speed
            answer = self.llm.answer_question(question_text, self.resume_summary)
            
            # Find and click appropriate radio button
            radios = question.find_elements(By.CSS_SELECTOR, "input[type='radio']")
            for radio in radios:
                radio_value = radio.get_attribute('value').lower()
                if ("yes" in answer.lower() and 'yes' in radio_value) or \
                   ("no" in answer.lower() and 'no' in radio_value) or \
                   ("true" in answer.lower() and 'true' in radio_value) or \
                   ("false" in answer.lower() and 'false' in radio_value):
                    radio.click()
                    print(f"   ✅ Answered: {question_text[:50]}...")
                    break
                    
        except Exception as e:
            print(f"   ⚠️ Error handling boolean question: {e}")

    def _handle_text_question(self, question):
        """Handle text input questions with AI assistance and faster processing"""
        try:
            # Extract question text with faster detection
            label_selectors = [
                ".assessment_question label",
                ".question_label",
                "label",
                ".question_text"
            ]
            
            question_text = ""
            for selector in label_selectors:
                try:
                    label = question.find_element(By.CSS_SELECTOR, selector)
                    question_text = label.text.strip()
                    break
                except:
                    continue
            
            if not question_text:
                question_text = "Text question"
            
            # Get AI answer with shorter prompt for speed
            answer = self.llm.answer_question(question_text, self.resume_summary)
            
            # Find and fill textarea with faster detection
            textarea_selectors = [
                "textarea",
                "input[type='text']",
                ".text_input"
            ]
            
            for selector in textarea_selectors:
                try:
                    textarea = question.find_element(By.CSS_SELECTOR, selector)
                    textarea.clear()
                    textarea.send_keys(answer)
                    print(f"   ✅ Answered: {question_text[:50]}...")
                    break
                except:
                    continue
                    
        except Exception as e:
            print(f"   ⚠️ Error handling text question: {e}")

    def _handle_cover_letter(self, internship_details: str):
        """Handle cover letter generation and input with enhanced logic and faster processing"""
        try:
            # Use cached cover letter if available for speed
            cache_key = f"cover_letter_{hash(internship_details)}"
            if cache_key in self.cache:
                cover_letter = self.cache[cache_key]
                print("   ✅ Using cached cover letter")
            else:
                cover_letter = self.llm.generate_cover_letter(internship_details, self.resume_summary)
                self.cache[cache_key] = cover_letter
                print("   ✅ Cover letter generated")

            # Try multiple cover letter input methods with faster detection
            input_methods = [
                # Textarea method
                lambda: self._fill_textarea_cover_letter(cover_letter),
                # Quill editor method
                lambda: self._fill_quill_cover_letter(cover_letter),
                # Direct input method
                lambda: self._fill_direct_cover_letter(cover_letter)
            ]
            
            for method in input_methods:
                try:
                    if method():
                        print("   ✅ Cover letter filled successfully")
                        return
                except:
                    continue
            
            print("   ⚠️ Could not fill cover letter")
            
        except Exception as e:
            print(f"   ⚠️ Error handling cover letter: {e}")

    def _fill_textarea_cover_letter(self, cover_letter: str) -> bool:
        """Fill cover letter in textarea with faster detection"""
        textarea_selectors = [
            "textarea#cover_letter",
            "textarea[name*='cover']",
            "textarea[placeholder*='cover']",
            "#cover_letter_text"
        ]
        
        for selector in textarea_selectors:
            try:
                textarea = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if textarea:
                    self.driver.execute_script("arguments[0].value = arguments[1];", textarea[0], cover_letter)
                    return True
            except:
                continue
        return False

    def _fill_quill_cover_letter(self, cover_letter: str) -> bool:
        """Fill cover letter in Quill editor with faster detection"""
        quill_selectors = [
            ".ql-editor",
            ".quill-editor",
            "[contenteditable='true']"
        ]
        
        for selector in quill_selectors:
            try:
                quill = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if quill:
                    self.driver.execute_script(
                        "arguments[0].innerHTML = arguments[1]; arguments[0].dispatchEvent(new Event('input', { bubbles: true }));",
                        quill[0],
                        f"<p>{cover_letter}</p>"
                    )
                    return True
            except:
                continue
        return False

    def _fill_direct_cover_letter(self, cover_letter: str) -> bool:
        """Fill cover letter using direct input with faster detection"""
        try:
            # Try to find any input field that might be for cover letter
            inputs = self.driver.find_elements(By.CSS_SELECTOR, "input, textarea")
            for input_elem in inputs:
                placeholder = input_elem.get_attribute('placeholder', '').lower()
                name = input_elem.get_attribute('name', '').lower()
                if 'cover' in placeholder or 'cover' in name or 'why' in placeholder:
                    input_elem.clear()
                    input_elem.send_keys(cover_letter)
                    return True
        except:
            pass
        return False

    def handle_resume_upload(self):
        """Handle resume upload with enhanced error handling and faster detection"""
        try:
            file_input_selectors = [
                "input[type='file']",
                "input[accept*='pdf']",
                "input[accept*='doc']",
                ".file-upload input"
            ]
            
            for selector in file_input_selectors:
                try:
                    file_input = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if file_input and self.resume_path and os.path.exists(self.resume_path):
                        file_input[0].send_keys(self.resume_path)
                        print("   ✅ Resume uploaded successfully")
                        return True
                except Exception as e:
                    print(f"   ⚠️ Error uploading resume with {selector}: {e}")
                    continue
            
            print("   ⚠️ No file input found or resume file not available")
            return False
            
        except Exception as e:
            print(f"   ⚠️ Error handling resume upload: {e}")
            return False

    def submit_application(self, manual_review: bool = True):
        """Submit the application with enhanced verification and proper manual review handling"""
        try:
            if manual_review:
                print("   ⏸️ Manual review mode - application ready for submission")
                print("   📋 Please review the application and submit manually in the browser.")
                input("   Press Enter after you have submitted the application in the browser...")
                # Now check for the main success indicator
                return self._is_application_submitted()
            else:
                # Auto-submit with faster detection
                submit_selectors = [
                    "button[type='submit']",
                    "#submit_application",
                    ".btn-submit",
                    "input[type='submit']",
                    ".submit-btn"
                ]
                
                for selector in submit_selectors:
                    try:
                        submit_button = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if submit_button.is_enabled():
                            submit_button.click()
                            print("   ✅ Application submitted automatically")
                            time.sleep(1)  # Reduced from 3
                            return self._is_application_submitted()
                    except:
                        continue
                
                print("   ⚠️ Submit button not found")
                return False
                
        except Exception as e:
            print(f"   ❌ Error submitting application: {e}")
            return False

    def _is_application_submitted(self, timeout: int = 15):
        """Check if application was successfully submitted by waiting for the main success indicator"""
        try:
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            # Main indicator: application_submit_success class, anywhere in the DOM
            try:
                WebDriverWait(self.driver, timeout).until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, ".application_submit_success"))
                )
                return True
            except Exception:
                pass
            # Fallback: other possible indicators
            success_indicators = [
                ".success-message",
                ".application-submitted",
                "text:contains('Application submitted')",
                "text:contains('Success')"
            ]
            for indicator in success_indicators:
                try:
                    element = self.driver.find_element(By.CSS_SELECTOR, indicator)
                    if element.is_displayed():
                        return True
                except:
                    continue
            # Check URL changes
            current_url = self.driver.current_url
            if "success" in current_url.lower() or "submitted" in current_url.lower():
                return True
            return False
        except Exception as e:
            print(f"   ⚠️ Error checking submission status: {e}")
            return False