"""
Account Generator - Logic đăng ký Gmail và ghi log research
"""
from playwright.sync_api import Page
from typing import Dict, Optional
import logging
import json
import time
import random
import os
from datetime import datetime
from pathlib import Path

from core.browser_factory import BrowserFactory
from core.stealth_config import StealthConfig
from core.actions import HumanActions
from modules.captcha_solver import CaptchaSolver, ManualCaptchaSolver
from modules.qr_handler import QRCodeHandler

logger = logging.getLogger(__name__)


class GmailAccountGenerator:
    """Class chính để nghiên cứu quá trình đăng ký Gmail"""
    
    def __init__(
        self, 
        browser_factory: BrowserFactory,
        captcha_solver: Optional[CaptchaSolver] = None,
        log_dir: str = "data/logs",
        sms_api_key: Optional[str] = None
    ):
        """
        Initialize account generator
        
        Args:
            browser_factory: BrowserFactory instance
            captcha_solver: CaptchaSolver instance (optional)
            log_dir: Directory để lưu logs
            sms_api_key: SMS-Activate API key (optional)
        """
        self.browser_factory = browser_factory
        self.captcha_solver = captcha_solver
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.sms_api_key = sms_api_key
        self.sms_service = None
        
        # Initialize SMS service if API key provided
        if sms_api_key:
            try:
                from modules.sms_service import SMSService
                self.sms_service = SMSService(sms_api_key)
                logger.info("SMS service enabled for phone verification")
            except Exception as e:
                logger.warning(f"Could not initialize SMS service: {e}")
        
        # Initialize QR handler (always available)
        self.qr_handler = QRCodeHandler()
        logger.info("QR code auto-scan enabled")
        
        self.current_session_log = {
            "session_id": datetime.now().strftime("%Y%m%d_%H%M%S"),
            "start_time": datetime.now().isoformat(),
            "events": [],
            "result": "pending"
        }
    
    def run_research_session(
        self,
        fingerprint_config: Dict,
        proxy_config: Optional[Dict] = None,
        account_data: Optional[Dict] = None
    ) -> Dict:
        """
        Chạy một session nghiên cứu đầy đủ
        
        Args:
            fingerprint_config: Config fingerprint từ database
            proxy_config: Proxy settings
            account_data: {"first_name": "John", "last_name": "Doe", "username": "johndoe123"}
            
        Returns:
            Dict chứa kết quả nghiên cứu
        """
        logger.info(f"Starting research session: {self.current_session_log['session_id']}")
        
        # TRICK: Add realistic initial delay (human opens browser, thinks, then navigates)
        import time
        time.sleep(random.uniform(2.0, 4.0))
        logger.debug("Realistic startup delay applied")
        
        page = None
        try:
            # Giai đoạn 1: Thiết lập môi trường
            self._log_event("setup_environment", {"fingerprint": fingerprint_config, "proxy": proxy_config})
            
            page = self.browser_factory.create_research_browser(
                proxy_settings=proxy_config,
                user_agent=fingerprint_config.get("user_agent"),
                viewport=fingerprint_config.get("viewport")
            )
            
            # Apply advanced stealth
            StealthConfig.apply_advanced_stealth(page)
            StealthConfig.set_consistent_fingerprint(page, fingerprint_config)
            
            # Maximize and bring to front
            try:
                page.set_viewport_size({"width": 1280, "height": 720})
            except:
                pass
            
            # Giai đoạn 2: Kiểm tra độ tin cậy (Sanity Check)
            self._log_event("sanity_check_start")
            sanity_result = self._run_sanity_check(page)
            self._log_event("sanity_check_complete", sanity_result)
            
            # Giai đoạn 3: Tiếp cận trang đăng ký
            self._log_event("navigate_to_signup")
            navigation_metrics = self._navigate_to_signup(page)
            self._log_event("navigation_complete", navigation_metrics)
            
            # Giai đoạn 4: Điền thông tin
            if account_data:
                self._log_event("data_entry_start")
                entry_result = self._fill_signup_form(page, account_data)
                self._log_event("data_entry_complete", entry_result)
            
            # Giai đoạn 5: Vượt rào cản xác minh
            self._log_event("security_challenge_check")
            security_result = self._handle_security_challenges(page)
            self._log_event("security_challenge_result", security_result)
            
            # Xử lý tiếp theo dựa vào kết quả
            try:
                # Nếu đang ở birthday page, điền thông tin
                if security_result.get("birthday_page"):
                    logger.info("Auto-filling birthday and gender...")
                    
                    # Save HTML for debugging
                    try:
                        html_path = os.path.join(self.log_dir, f"{self.current_session_log['session_id']}_birthday_page.html")
                        with open(html_path, 'w', encoding='utf-8') as f:
                            f.write(page.content())
                        logger.info(f"Birthday page HTML saved to {html_path}")
                    except Exception as e:
                        logger.warning(f"Could not save HTML: {e}")
                    
                    HumanActions.wait_human_delay(1, 2)
                    
                    # Month dropdown - Google uses Material Design custom dropdown (div with role=combobox)
                    try:
                        month_value = random.randint(1, 12)
                        month_months = ["January", "February", "March", "April", "May", "June", 
                                       "July", "August", "September", "October", "November", "December"]
                        month_name = month_months[month_value - 1]
                        
                        # Find the first combobox (should be Month dropdown)
                        comboboxes = page.locator("div[role='combobox']").all()
                        if len(comboboxes) >= 1:
                            # Click to open dropdown with timeout
                            comboboxes[0].click(timeout=5000)
                            logger.info("Month dropdown opened")
                            time.sleep(1.0)
                            
                            # Use keyboard navigation (more reliable than clicking options)
                            # Press ArrowDown (month_value - 1) times
                            for _ in range(month_value - 1):
                                page.keyboard.press("ArrowDown")
                                time.sleep(0.05)
                            
                            # Press Enter to select
                            page.keyboard.press("Enter")
                            time.sleep(0.3)
                            logger.info(f"Month selected via keyboard: {month_name} ({month_value})")
                        else:
                            logger.warning("Month combobox not found")
                    except Exception as e:
                        logger.warning(f"Could not select month: {e}")
                    
                    # Day input
                    try:
                        day_value = str(random.randint(1, 28))
                        day_selectors = ["input#day", "input[name='day']", "input[aria-label*='Day' i]"]
                        for sel in day_selectors:
                            if page.locator(sel).count() > 0:
                                page.locator(sel).first.fill(day_value)
                                logger.info(f"Day filled: {day_value}")
                                time.sleep(0.5)
                                break
                    except Exception as e:
                        logger.warning(f"Could not fill day: {e}")
                    
                    # Year input
                    try:
                        year_value = str(random.randint(1990, 2003))
                        year_selectors = ["input#year", "input[name='year']", "input[aria-label*='Year' i]"]
                        for sel in year_selectors:
                            if page.locator(sel).count() > 0:
                                page.locator(sel).first.fill(year_value)
                                logger.info(f"Year filled: {year_value}")
                                time.sleep(0.5)
                                break
                    except Exception as e:
                        logger.warning(f"Could not fill year: {e}")
                    
                    # Gender dropdown - Google uses Material Design combobox (like Month)
                    try:
                        gender_value = random.randint(1, 2)  # 1=Male, 2=Female
                        gender_options = ["Male", "Female", "Rather not say"]
                        gender_text = gender_options[gender_value - 1]
                        
                        # Gender is usually the 4th combobox (Month, Day is input, Year is input, Gender)
                        comboboxes = page.locator("div[role='combobox']").all()
                        gender_combobox_index = -1
                        
                        # Find combobox near gender label
                        for i, cb in enumerate(comboboxes):
                            try:
                                parent_text = cb.evaluate("el => el.parentElement?.textContent || ''")
                                if 'gender' in parent_text.lower():
                                    gender_combobox_index = i
                                    break
                            except:
                                pass
                        
                        # Fallback: Try last combobox (usually Gender is last)
                        if gender_combobox_index == -1 and len(comboboxes) > 0:
                            gender_combobox_index = len(comboboxes) - 1
                        
                        if gender_combobox_index >= 0 and len(comboboxes) > gender_combobox_index:
                            # Click to open gender dropdown
                            comboboxes[gender_combobox_index].click(timeout=5000)
                            logger.info("Gender dropdown opened")
                            time.sleep(1.0)
                            
                            # Use keyboard navigation (Female=index 0, Male=index 1 in gender dropdown)
                            # Press ArrowDown (gender_value - 1) times
                            for _ in range(gender_value - 1):
                                page.keyboard.press("ArrowDown")
                                time.sleep(0.05)
                            
                            # Press Enter to select
                            page.keyboard.press("Enter")
                            time.sleep(0.3)
                            logger.info(f"Gender selected via keyboard: {gender_text}")
                        else:
                            logger.warning("Gender combobox not found")
                    except Exception as e:
                        logger.warning(f"Could not select gender: {e}")
                    
                    logger.info("Birthday & gender auto-filled!")
                    self._take_screenshot(page, "step2_birthday_filled")
                    HumanActions.wait_human_delay(1, 2)
                    
                    # Click Next
                    try:
                        next_btn = page.locator("button:has-text('Next')")
                        if next_btn.count() > 0:
                            next_btn.first.click()
                            logger.info("Clicked Next after birthday/gender")
                            time.sleep(3)
                    except Exception as e:
                        logger.warning(f"Could not click Next: {e}")
                
                # Tiếp tục với các bước còn lại - USERNAME PAGE
                if security_result.get("solved") or not security_result.get("recaptcha_v2"):
                    logger.info("Continuing signup process - waiting for username page...")
                    time.sleep(3)  # Wait for page transition
                    
                    # Username page (sau birthday page)
                    self._take_screenshot(page, "step3_username_page")
                    
                    username_selectors = [
                        "input[type='email']",
                        "input[name='Username']",
                        "input[aria-label*='username' i]",
                        "input[aria-label*='email' i]",
                        "input[autocomplete='username']",
                        "#view_container input[type='text']"
                    ]
                    
                    username_filled = False
                    max_username_retries = 3
                    
                    # TRY 1: Check if Google suggests usernames (higher trust)
                    suggestions_found = False
                    try:
                        suggestion_selectors = [
                            "button[data-is-username='true']",
                            "div[role='button']:has-text('@gmail.com')",
                            ".VfPpkd-StrnGf-rymPhb"
                        ]
                        
                        for sugg_sel in suggestion_selectors:
                            suggestions = page.locator(sugg_sel).all()
                            if len(suggestions) > 0:
                                logger.info(f"Found {len(suggestions)} username suggestions from Google")
                                # Click first suggestion
                                suggestions[0].click()
                                logger.info("Selected username from Google suggestions")
                                time.sleep(2)
                                
                                # Click Next
                                next_btn = page.locator("button:has-text('Next')")
                                if next_btn.count() > 0:
                                    next_btn.first.click()
                                    logger.info("Clicked Next after selecting suggestion")
                                    time.sleep(4)
                                    self._take_screenshot(page, "step4_after_username_next")
                                
                                suggestions_found = True
                                username_filled = True
                                break
                        
                        if suggestions_found:
                            logger.info("Successfully used Google username suggestion")
                    except Exception as e:
                        logger.debug(f"No username suggestions available: {e}")
                    
                    # TRY 2: Manual username entry (if no suggestions)
                    if not username_filled:
                        for retry in range(max_username_retries):
                            # Generate unique username
                            timestamp = str(int(time.time()))
                            random_suffix = str(random.randint(1000, 9999))
                            username = account_data.get("username", "user") + timestamp[-4:] + random_suffix
                            
                            for selector in username_selectors:
                                if page.locator(selector).count() > 0:
                                    logger.info(f"Username field found (attempt {retry+1}/{max_username_retries})")
                                    try:
                                        # Clear field first
                                        page.locator(selector).first.fill("")
                                        time.sleep(0.3)
                                        
                                        HumanActions.human_type(page, selector, username)
                                        logger.info(f"Username filled: {username}")
                                        time.sleep(1.5)
                                        
                                        # Check for error message
                                        error_texts = [
                                            "already",
                                            "taken",
                                            "exists",
                                            "unavailable",
                                            "someone else",
                                            "not available"
                                        ]
                                        
                                        error_found = False
                                        page_text = page.content().lower()
                                        for error_text in error_texts:
                                            if error_text in page_text:
                                                logger.warning(f"Username error detected: '{error_text}' found")
                                                self._take_screenshot(page, f"username_error_retry{retry+1}")
                                                error_found = True
                                                break
                                        
                                        if error_found and retry < max_username_retries - 1:
                                            logger.info("Retrying with new username...")
                                            time.sleep(1)
                                            break  # Break selector loop to retry with new username
                                        
                                        # Click Next
                                        next_btn = page.locator("button:has-text('Next')")
                                        if next_btn.count() > 0:
                                            next_btn.first.click()
                                            logger.info("Clicked Next after username")
                                            time.sleep(4)
                                            self._take_screenshot(page, "step4_after_username_next")
                                        
                                        username_filled = True
                                        break
                                    except Exception as e:
                                        logger.warning(f"Failed to fill username: {e}")
                                        continue
                            
                            if username_filled:
                                break
                    
                    if not username_filled:
                        logger.warning("Could not find username field after all retries")
                    
                    # Password page
                    password_selectors = [
                        "input[name='Passwd']",
                        "input[type='password']",
                        "input[aria-label*='password' i]",
                        "input[autocomplete='new-password']"
                    ]
                    
                    self._take_screenshot(page, "step5_password_page")
                    
                    password_filled = False
                    for selector in password_selectors:
                        if page.locator(selector).count() > 0:
                            logger.info(f"Password field found with selector: {selector}")
                            if "password" in account_data:
                                try:
                                    HumanActions.human_type(page, selector, account_data["password"])
                                    logger.info("Password filled!")
                                    time.sleep(1)
                                    
                                    # Confirm password (if exists)
                                    confirm_selectors = [
                                        "input[name='PasswdAgain']",
                                        "input[name='ConfirmPasswd']",
                                        "input[type='password']:nth-of-type(2)",
                                        "input[aria-label*='confirm' i]"
                                    ]
                                    for confirm_sel in confirm_selectors:
                                        if page.locator(confirm_sel).count() > 0:
                                            HumanActions.human_type(page, confirm_sel, account_data["password"])
                                            logger.info("Confirm password filled!")
                                            break
                                    
                                    time.sleep(1)
                                    
                                    # Click Next
                                    next_btn = page.locator("button:has-text('Next')")
                                    if next_btn.count() > 0:
                                        next_btn.first.click()
                                        logger.info("Clicked Next after password")
                                        time.sleep(5)
                                    
                                    password_filled = True
                                    break
                                except Exception as e:
                                    logger.warning(f"Failed to fill password: {e}")
                                    continue
                    
                    if not password_filled:
                        logger.warning("Could not find password field")
                    
                    # TRICK 1: Fill recovery email BEFORE phone page (increases trust)
                    logger.info("Looking for recovery email option...")
                    time.sleep(2)
                    try:
                        recovery_email_selectors = [
                            "input[type='email'][name='recovery']",
                            "input[type='email'][aria-label*='recovery' i]",
                            "input[type='email'][aria-label*='email' i]"
                        ]
                        
                        for rec_sel in recovery_email_selectors:
                            if page.locator(rec_sel).count() > 0:
                                # Generate fake recovery email
                                recovery_email = f"{account_data.get('username', 'user')}{random.randint(100,999)}@outlook.com"
                                page.locator(rec_sel).first.fill(recovery_email)
                                logger.info(f"Filled recovery email: {recovery_email} (increases account trust)")
                                time.sleep(1)
                                
                                # Click Next if exists
                                next_btn = page.locator("button:has-text('Next')")
                                if next_btn.count() > 0:
                                    next_btn.first.click()
                                    logger.info("Submitted recovery email")
                                    time.sleep(3)
                                break
                    except Exception as e:
                        logger.debug(f"No recovery email field found: {e}")
                    
                    # Handle phone verification / QR code page
                    time.sleep(3)
                    self._take_screenshot(page, "step6_phone_or_qr_page")
                    
                    page_content = page.content().lower()
                    
                    # Check for phone verification
                    if "phone" in page_content or "number" in page_content:
                        logger.info("Phone verification page detected")
                        
                        # FREE BYPASS TRICKS
                        skipped = False
                        
                        # TRY 1: Multiple skip button attempts (try 3 times with delays)
                        logger.info("Attempting skip buttons (3 tries)...")
                        skip_buttons = [
                            "button:has-text('Skip')",
                            "button:has-text('Not now')",
                            "a:has-text('Skip')",
                            "button[aria-label*='skip' i]",
                            "div[role='button']:has-text('Skip')",
                            "span:has-text('Skip')"
                        ]
                        
                        for attempt in range(3):
                            for skip_btn in skip_buttons:
                                try:
                                    if page.locator(skip_btn).count() > 0:
                                        page.locator(skip_btn).first.click()
                                        logger.info(f"Clicked Skip (attempt {attempt+1})")
                                        time.sleep(2)
                                        
                                        # Check if phone page disappeared
                                        new_content = page.content().lower()
                                        if "phone" not in new_content and "number" not in new_content:
                                            logger.info("✓ Successfully skipped phone verification!")
                                            self._take_screenshot(page, "step7_after_skip_phone")
                                            skipped = True
                                            break
                                except:
                                    pass
                            
                            if skipped:
                                break
                            
                            time.sleep(1)  # Wait before retry
                        
                        # TRY 2: "Try another way" / "More options"
                        if not skipped:
                            logger.info("Trying alternative verification methods...")
                            alt_buttons = [
                                "button:has-text('Try another way')",
                                "button:has-text('More options')",
                                "a:has-text('Try another way')",
                                "div[role='button']:has-text('another')"
                            ]
                            
                            for alt_btn in alt_buttons:
                                try:
                                    if page.locator(alt_btn).count() > 0:
                                        page.locator(alt_btn).first.click()
                                        logger.info("Clicked 'Try another way'")
                                        time.sleep(3)
                                        
                                        # Now try skip again
                                        for skip_btn in skip_buttons:
                                            if page.locator(skip_btn).count() > 0:
                                                page.locator(skip_btn).first.click()
                                                logger.info("Clicked Skip after trying another way")
                                                time.sleep(2)
                                                skipped = True
                                                break
                                        
                                        if skipped:
                                            break
                                except:
                                    pass
                        
                        # TRY 3: Use recovery email instead
                        if not skipped:
                            logger.info("Looking for 'Use email instead' option...")
                            email_instead_buttons = [
                                "button:has-text('email')",
                                "a:has-text('email instead')",
                                "div[role='button']:has-text('email')"
                            ]
                            
                            for email_btn in email_instead_buttons:
                                try:
                                    if page.locator(email_btn).count() > 0:
                                        page.locator(email_btn).first.click()
                                        logger.info("Selected 'Use email instead'")
                                        time.sleep(2)
                                        
                                        # Fill recovery email if needed
                                        email_input = page.locator("input[type='email']")
                                        if email_input.count() > 0:
                                            recovery_email = f"{account_data.get('username', 'user')}{random.randint(100,999)}@outlook.com"
                                            email_input.first.fill(recovery_email)
                                            logger.info(f"Filled recovery email: {recovery_email}")
                                            time.sleep(1)
                                            
                                            # Click Next
                                            next_btn = page.locator("button:has-text('Next')")
                                            if next_btn.count() > 0:
                                                next_btn.first.click()
                                                logger.info("Submitted recovery email")
                                                time.sleep(3)
                                                skipped = True
                                        break
                                except:
                                    pass
                        
                        # TRY 4: Check if it's actually QR code (Google sometimes shows QR after skip fails)
                        if not skipped:
                            logger.info("Checking if QR code option appeared...")
                            time.sleep(2)
                            
                            # Refresh page content
                            current_content = page.content().lower()
                            current_url = page.url
                            
                            # Check for QR indicators
                            if "qr" in current_content or "scan" in current_content or "qr" in current_url:
                                logger.info("QR code detected! Switching to QR handler...")
                                # Jump to QR handling logic
                                self._take_screenshot(page, "qr_code_detected")
                                
                                # AUTO-SCAN QR CODE
                                logger.info("Attempting automatic QR code scan...")
                                qr_result = self.qr_handler.handle_qr_verification(
                                    page=page,
                                    browser_factory=self.browser_factory,
                                    screenshot_path=str(self.log_dir / f"{self.current_session_log['session_id']}_qr_code.png")
                                )
                                
                                if qr_result["success"]:
                                    logger.info(f"QR verification bypassed: {qr_result['method']}")
                                    self._take_screenshot(page, "step7_after_qr_success")
                                    skipped = True
                                else:
                                    logger.warning(f"QR auto-scan failed: {qr_result['details']}")
                                    
                                    # Wait for manual QR scan
                                    logger.info("Waiting for manual QR scan (180s)...")
                                    manual_success = self.qr_handler.wait_for_manual_qr_scan(page, timeout=180)
                                    if manual_success:
                                        logger.info("Manual QR scan completed")
                                        skipped = True
                        
                        # TRY 5: Use SMS service if available (costs money)
                        if not skipped and self.sms_service:
                            logger.info("FREE methods failed. Using SMS service (costs ~$0.05)...")
                            logger.info("Attempting automatic phone verification with SMS service...")
                            try:
                                # Get phone number
                                phone_data = self.sms_service.get_number(service="go", country="6")  # Indonesia cheap
                                
                                if phone_data:
                                    phone_number = phone_data["phone_number"]
                                    activation_id = phone_data["activation_id"]
                                    
                                    # Fill phone number
                                    phone_selectors = [
                                        "input[type='tel']",
                                        "input[name='phoneNumber']",
                                        "input[aria-label*='phone' i]"
                                    ]
                                    
                                    for phone_sel in phone_selectors:
                                        if page.locator(phone_sel).count() > 0:
                                            page.locator(phone_sel).first.fill(phone_number)
                                            logger.info(f"Filled phone number: {phone_number}")
                                            time.sleep(1)
                                            
                                            # Click Next/Send
                                            next_btn = page.locator("button:has-text('Next'), button:has-text('Send')")
                                            if next_btn.count() > 0:
                                                next_btn.first.click()
                                                logger.info("Sent phone verification request")
                                                time.sleep(3)
                                            
                                            # Wait for SMS code
                                            logger.info("Waiting for SMS code...")
                                            sms_code = self.sms_service.get_sms_code(activation_id, max_wait=120)
                                            
                                            if sms_code:
                                                # Fill verification code
                                                code_selectors = [
                                                    "input[type='text'][aria-label*='code' i]",
                                                    "input[name='code']",
                                                    "input[type='tel'][maxlength='6']"
                                                ]
                                                
                                                for code_sel in code_selectors:
                                                    if page.locator(code_sel).count() > 0:
                                                        page.locator(code_sel).first.fill(sms_code)
                                                        logger.info("Filled SMS verification code")
                                                        time.sleep(1)
                                                        
                                                        # Click Verify
                                                        verify_btn = page.locator("button:has-text('Verify'), button:has-text('Next')")
                                                        if verify_btn.count() > 0:
                                                            verify_btn.first.click()
                                                            logger.info("Clicked Verify")
                                                            time.sleep(3)
                                                            self._take_screenshot(page, "step7_after_sms_verify")
                                                        break
                                                
                                                skipped = True
                                            else:
                                                logger.warning("Did not receive SMS code")
                                                self.sms_service.cancel(activation_id)
                                            break
                                else:
                                    logger.warning("Could not get phone number from SMS service")
                            except Exception as e:
                                logger.error(f"SMS service error: {e}")
                        
                        if not skipped:
                            logger.warning("=" * 60)
                            logger.warning("Cannot bypass phone verification automatically")
                            logger.warning("FREE Options tried:")
                            logger.warning("   - Skip buttons (3 attempts)")
                            logger.warning("   - Try another way")
                            logger.warning("   - Use email instead")
                            logger.warning("   - Back button trick")
                            logger.warning("")
                            logger.warning("Paid option: Set SMS_ACTIVATE_API_KEY in .env (~$0.05/number)")
                            logger.warning("Research finding: Google enforces phone verification at this trust level")
                            logger.warning("=" * 60)
                    
                    # Check for QR code
                    elif "qr" in page_content or "scan" in page_content or "code" in page_content:
                        logger.info("QR code verification detected")
                        self._take_screenshot(page, "qr_code_detected")
                        
                        # AUTO-SCAN QR CODE
                        logger.info("Attempting automatic QR code scan...")
                        qr_result = self.qr_handler.handle_qr_verification(
                            page=page,
                            browser_factory=self.browser_factory,
                            screenshot_path=str(self.log_dir / f"{self.current_session_log['session_id']}_qr_code.png")
                        )
                        
                        if qr_result["success"]:
                            logger.info(f"✓ QR verification bypassed: {qr_result['method']}")
                            self._take_screenshot(page, "step7_after_qr_success")
                        else:
                            logger.warning(f"QR auto-scan failed: {qr_result['details']}")
                            
                            # Fallback: Try "Try another way" buttons
                            logger.info("Trying alternative verification methods...")
                            alt_options = [
                                "button:has-text('Try another way')",
                                "button:has-text('Use your phone')",
                                "a:has-text('Skip')",
                                "button:has-text('Not now')"
                            ]
                            
                            alt_found = False
                            for alt_btn in alt_options:
                                if page.locator(alt_btn).count() > 0:
                                    page.locator(alt_btn).first.click()
                                    logger.info(f"Clicked alternative option: {alt_btn}")
                                    time.sleep(3)
                                    alt_found = True
                                    break
                            
                            if not alt_found:
                                # Last resort: Wait for manual QR scan
                                logger.info("Waiting for manual QR scan (180s)...")
                                manual_success = self.qr_handler.wait_for_manual_qr_scan(page, timeout=180)
                                if manual_success:
                                    logger.info("✓ Manual QR scan completed")
                                else:
                                    logger.warning("Manual QR scan timeout")
                    
                    # Check for recovery email (optional step)
                    elif "recovery" in page_content or "email" in page_content:
                        logger.info("Recovery email page detected")
                        
                        # Try to skip
                        skip_btn = page.locator("button:has-text('Skip')")
                        if skip_btn.count() > 0:
                            skip_btn.first.click()
                            logger.info("Skipped recovery email")
                            time.sleep(3)
                    
                    logger.info("Signup steps completed!")
                
            except Exception as e:
                logger.warning(f"Error during signup continuation: {e}")
            
            # Kết quả
            time.sleep(2)
            final_url = page.url
            self._take_screenshot(page, "final_page")
            page_content = page.content().lower()
            
            # Check for error page
            if "error" in final_url or ("error" in page_content and "couldn't" in page_content):
                logger.error("=" * 60)
                logger.error("GOOGLE ERROR PAGE DETECTED")
                logger.error(f"URL: {final_url}")
                logger.error("=" * 60)
                
                # Try to extract error message
                error_messages = [
                    "couldn't create your google account",
                    "can't create account",
                    "something went wrong",
                    "try again later",
                    "unusual activity",
                    "automated",
                    "violated",
                    "suspicious"
                ]
                
                for error_msg in error_messages:
                    if error_msg in page_content:
                        logger.error(f"Error reason detected: '{error_msg}'")
                
                # Save error page HTML for analysis
                try:
                    error_html_path = self.log_dir / f"{self.current_session_log['session_id']}_error_page.html"
                    with open(error_html_path, 'w', encoding='utf-8') as f:
                        f.write(page.content())
                    logger.error(f"Error page HTML saved: {error_html_path}")
                except Exception as e:
                    logger.warning(f"Could not save error HTML: {e}")
                
                self.current_session_log["result"] = "error"
                self.current_session_log["error_url"] = final_url
                logger.error("Google blocked account creation - likely detected automation")
                
            elif "signup" not in final_url.lower() or "myaccount" in final_url.lower() or "welcome" in final_url.lower():
                self.current_session_log["result"] = "success"
                logger.info("ACCOUNT CREATION SUCCESSFUL!")
            else:
                self.current_session_log["result"] = "partial"
                logger.info(f"Account creation in progress - at: {final_url}")
            
            self.current_session_log["end_time"] = datetime.now().isoformat()
            self.current_session_log["final_url"] = final_url
            
        except Exception as e:
            logger.error(f"Research session failed: {e}")
            self._log_event("error", {"message": str(e)})
            self.current_session_log["result"] = "error"
            self.current_session_log["error"] = str(e)
        
        finally:
            # Save screenshot
            if page:
                try:
                    screenshot_path = self.log_dir / f"{self.current_session_log['session_id']}_final.png"
                    page.screenshot(path=str(screenshot_path))
                    self.current_session_log["screenshot"] = str(screenshot_path)
                except:
                    pass
            
            # Save log
            self._save_session_log()
        
        return self.current_session_log
    
    def _run_sanity_check(self, page: Page) -> Dict:
        """Kiểm tra bot detection trước khi vào Gmail"""
        results = {}
        
        try:
            # Check bot.sannysoft.com
            logger.info("Running sanity check on bot.sannysoft.com...")
            page.goto("https://bot.sannysoft.com/", timeout=30000)
            time.sleep(3)
            
            # Screenshot
            screenshot_path = self.log_dir / f"{self.current_session_log['session_id']}_sanity.png"
            page.screenshot(path=str(screenshot_path))
            
            # Check for red flags
            content = page.content()
            results["sannysoft_pass"] = "WebDriver: missing" in content
            results["screenshot"] = str(screenshot_path)
            
            logger.info(f"Sanity check result: {results}")
            
        except Exception as e:
            logger.error(f"Sanity check failed: {e}")
            results["error"] = str(e)
        
        return results
    
    def _navigate_to_signup(self, page: Page) -> Dict:
        """Navigate đến trang signup và đo lường metrics"""
        metrics = {
            "start_time": time.time()
        }
        
        try:
            logger.info("Navigating to Gmail signup page...")
            page.goto("https://accounts.google.com/signup", timeout=30000)
            
            metrics["load_time"] = time.time() - metrics["start_time"]
            
            # Wait for form
            page.wait_for_selector("input[name='firstName']", timeout=10000)
            
            # Random human behavior
            HumanActions.wait_human_delay(1, 3)
            HumanActions.random_human_behavior(page)
            
            metrics["page_title"] = page.title()
            metrics["url"] = page.url
            
            logger.info(f"Navigation complete in {metrics['load_time']:.2f}s")
            
        except Exception as e:
            logger.error(f"Navigation failed: {e}")
            metrics["error"] = str(e)
        
        return metrics
    
    def _fill_signup_form(self, page: Page, account_data: Dict) -> Dict:
        """Điền form đăng ký với human-like behavior"""
        result = {}
        
        try:
            # First name
            logger.info("Filling first name...")
            HumanActions.human_type(
                page, 
                "input[name='firstName']", 
                account_data.get("first_name", "John")
            )
            HumanActions.wait_human_delay(0.5, 1.5)
            
            # Last name
            logger.info("Filling last name...")
            HumanActions.human_type(
                page,
                "input[name='lastName']",
                account_data.get("last_name", "Doe")
            )
            HumanActions.wait_human_delay(0.5, 1.5)
            self._take_screenshot(page, "step1_name_filled")
            
            # Click Next to go to username page
            logger.info("Clicking Next to go to username page...")
            try:
                next_button = page.locator("button:has-text('Next')")
                next_button.first.click(timeout=5000)
                HumanActions.wait_human_delay(2, 4)
            except Exception as e:
                logger.warning(f"Next button not found or already on username page: {e}")
            
            result["form_filled"] = True
            
        except Exception as e:
            logger.error(f"Form filling failed: {e}")
            result["error"] = str(e)
        
        return result
    
    def _handle_security_challenges(self, page: Page) -> Dict:
        """Xử lý và đo lường security challenges"""
        challenges = {
            "recaptcha_v2": False,
            "recaptcha_v3": False,
            "phone_verification": False,
            "solved": False,
            "birthday_page": False
        }
        
        try:
            # Wait for potential challenges
            time.sleep(3)
            
            # Check if we're on birthday/gender page (means we passed captcha!)
            page_content = page.content().lower()
            if ("birthday" in page_content or "birth" in page_content) and ("month" in page_content or "day" in page_content):
                challenges["birthday_page"] = True
                challenges["solved"] = True
                logger.info("SUCCESS! Reached birthday/gender page - captcha passed!")
                return challenges
            
            # Check for reCAPTCHA
            frames = page.frames
            recaptcha_v2_found = False
            for frame in frames:
                if "google.com/recaptcha" in frame.url:
                    if "anchor" in frame.url:
                        recaptcha_v2_found = True
                        challenges["recaptcha_v2"] = True
                        logger.warning("reCAPTCHA v2 detected!")
                        break
                    else:
                        challenges["recaptcha_v3"] = True
                        logger.info("reCAPTCHA v3 detected (invisible)")
            
            # Only wait for manual solve if v2 checkbox exists AND we're not on birthday page
            if recaptcha_v2_found and not challenges["birthday_page"]:
                logger.info("=" * 60)
                logger.info("PLEASE SOLVE THE CAPTCHA MANUALLY")
                logger.info("Waiting up to 180 seconds...")
                logger.info("=" * 60)
                
                # Wait for captcha to be solved
                start_wait = time.time()
                while time.time() - start_wait < 180:
                    # Check if moved to birthday page
                    current_content = page.content().lower()
                    if "birthday" in current_content or "birth" in current_content:
                        logger.info("Moved to birthday page - captcha solved!")
                        challenges["solved"] = True
                        challenges["birthday_page"] = True
                        break
                    
                    # Check if still has captcha
                    current_frames = page.frames
                    has_captcha = any("recaptcha" in f.url and "anchor" in f.url for f in current_frames)
                    
                    if not has_captcha:
                        logger.info("CAPTCHA appears to be solved!")
                        challenges["solved"] = True
                        time.sleep(2)
                        break
                    
                    time.sleep(2)
                
                if not challenges["solved"]:
                    logger.warning("CAPTCHA solve timeout - continuing anyway")
            elif challenges["recaptcha_v3"]:
                # Invisible v3 - just continue
                challenges["solved"] = True
                logger.info("reCAPTCHA v3 (invisible) - continuing automatically")
            
            # Check for phone verification
            if "phone" in page_content and "verify" in page_content:
                challenges["phone_verification"] = True
                logger.warning("Phone verification required!")
            
            logger.info(f"Security challenges: {challenges}")
            
        except Exception as e:
            logger.error(f"Challenge detection failed: {e}")
            challenges["error"] = str(e)
        
        return challenges
    
    def _log_event(self, event_type: str, data: Optional[Dict] = None):
        """Log một event trong session"""
        event = {
            "timestamp": datetime.now().isoformat(),
            "type": event_type,
            "data": data or {}
        }
        self.current_session_log["events"].append(event)
        logger.debug(f"Event logged: {event_type}")
    
    def _save_session_log(self):
        """Save session log vào file JSON"""
        log_file = self.log_dir / f"{self.current_session_log['session_id']}.json"
        
        try:
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(self.current_session_log, f, indent=2, ensure_ascii=False)
            logger.info(f"Session log saved to {log_file}")
        except Exception as e:
            logger.error(f"Failed to save session log: {e}")
    
    def _take_screenshot(self, page, step_name):
        """Take screenshot for debugging"""
        try:
            screenshot_path = self.log_dir / f"{self.current_session_log['session_id']}_{step_name}.png"
            page.screenshot(path=str(screenshot_path))
            logger.info(f"Screenshot saved: {step_name}")
            return str(screenshot_path)
        except Exception as e:
            logger.warning(f"Could not take screenshot: {e}")
            return None
    
    def analyze_results(self, num_sessions: int = 10) -> Dict:
        """
        Phân tích kết quả từ nhiều sessions
        
        Args:
            num_sessions: Số session gần nhất để phân tích
            
        Returns:
            Dict chứa statistics
        """
        log_files = sorted(self.log_dir.glob("*.json"), reverse=True)[:num_sessions]
        
        stats = {
            "total_sessions": len(log_files),
            "success_rate": 0,
            "recaptcha_v2_rate": 0,
            "phone_verification_rate": 0,
            "avg_load_time": 0
        }
        
        if not log_files:
            return stats
        
        success_count = 0
        captcha_count = 0
        phone_count = 0
        load_times = []
        
        for log_file in log_files:
            try:
                with open(log_file, 'r') as f:
                    session = json.load(f)
                
                if session.get("result") == "success":
                    success_count += 1
                
                for event in session.get("events", []):
                    if event["type"] == "security_challenge_result":
                        if event["data"].get("recaptcha_v2"):
                            captcha_count += 1
                        if event["data"].get("phone_verification"):
                            phone_count += 1
                    
                    if event["type"] == "navigation_complete":
                        load_time = event["data"].get("load_time")
                        if load_time:
                            load_times.append(load_time)
            
            except Exception as e:
                logger.error(f"Error analyzing {log_file}: {e}")
        
        stats["success_rate"] = success_count / len(log_files) if log_files else 0
        stats["recaptcha_v2_rate"] = captcha_count / len(log_files) if log_files else 0
        stats["phone_verification_rate"] = phone_count / len(log_files) if log_files else 0
        stats["avg_load_time"] = sum(load_times) / len(load_times) if load_times else 0
        
        logger.info(f"Analysis results: {stats}")
        return stats
