"""
QR Code Handler - Tự động quét và xử lý QR code verification
"""
import logging
import base64
from pathlib import Path
from typing import Optional, Dict
from playwright.sync_api import Page
import time
import requests

logger = logging.getLogger(__name__)


class QRCodeHandler:
    """Xử lý QR code verification tự động - KHÔNG CẦN thư viện CV"""
    
    def __init__(self):
        logger.info("QR handler initialized (no CV dependencies needed)")
    
    def extract_qr_url_from_page(self, page: Page) -> Optional[str]:
        """
        Extract QR URL trực tiếp từ page source
        
        Google thường embed URL trong:
        - data-url attribute
        - data-qr-code attribute  
        - JavaScript variables
        - Image src với base64
        
        Args:
            page: Playwright page
            
        Returns:
            URL string hoặc None
        """
        try:
            logger.info("Attempting to extract QR URL from page source...")
            
            # METHOD 1: Tìm data attributes
            qr_selectors = [
                "[data-url]",
                "[data-qr-url]", 
                "[data-qr-code]",
                "img[alt*='QR' i]",
                "canvas[data-url]"
            ]
            
            for selector in qr_selectors:
                elements = page.locator(selector).all()
                for elem in elements:
                    # Try various attribute names
                    for attr in ['data-url', 'data-qr-url', 'data-qr-code', 'href', 'src']:
                        try:
                            url = elem.get_attribute(attr)
                            if url and ('google.com' in url or url.startswith('http')):
                                logger.info(f"Found QR URL in {attr} attribute")
                                return url
                        except:
                            pass
            
            # METHOD 2: Extract từ JavaScript variables
            js_code = """
            () => {
                // Tìm trong window object
                for (let key in window) {
                    if (typeof window[key] === 'string') {
                        if (window[key].includes('google.com/authz') || 
                            window[key].includes('accounts.google.com')) {
                            return window[key];
                        }
                    }
                }
                return null;
            }
            """
            
            js_url = page.evaluate(js_code)
            if js_url:
                logger.info("Found QR URL in JavaScript variables")
                return js_url
            
            # METHOD 3: Check page content cho URLs
            page_content = page.content()
            import re
            
            # Tìm Google auth URLs
            patterns = [
                r'https://accounts\.google\.com/[^\s"\'<>]+',
                r'https://[^/]*google\.com/authz[^\s"\'<>]+',
                r'data-url="([^"]+)"',
                r'qrCode["\']:\s*["\']([^"\']+)'
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, page_content)
                if matches:
                    url = matches[0] if isinstance(matches[0], str) else matches[0][0]
                    if 'google.com' in url:
                        logger.info(f"✓ Found QR URL via regex: {url[:50]}...")
                        return url
            
            logger.warning("Could not extract QR URL from page source")
            return None
            
        except Exception as e:
            logger.error(f"Error extracting QR URL: {e}")
            return None
    
    
    def decode_qr_via_api(self, screenshot_path: str) -> Optional[str]:
        """
        Fallback: Decode QR code qua online API
        
        Args:
            screenshot_path: Path to QR screenshot
            
        Returns:
            Decoded URL hoặc None
        """
        try:
            logger.info("Using online QR decoder API...")
            
            # Upload image và decode
            with open(screenshot_path, 'rb') as f:
                files = {'file': f}
                response = requests.post(
                    'https://api.qrserver.com/v1/read-qr-code/',
                    files=files,
                    timeout=30
                )
            
            if response.status_code == 200:
                data = response.json()
                if data and len(data) > 0:
                    qr_text = data[0]['symbol'][0]['data']
                    if qr_text:
                        logger.info("QR decoded via API")
                        return qr_text
            
            logger.warning("API could not decode QR")
            return None
            
        except Exception as e:
            logger.error(f"QR API decode error: {e}")
            return None
    
    def extract_qr_from_page(self, page: Page, screenshot_path: str = None) -> Optional[str]:
        """
        Main method: Extract QR URL từ page
        
        Tries:
        1. Direct URL extraction từ HTML
        2. Screenshot + Online API decode
        
        Args:
            page: Playwright page
            screenshot_path: Path to save screenshot
            
        Returns:
            QR URL hoặc None
        """
        # Try method 1: Direct extraction
        url = self.extract_qr_url_from_page(page)
        if url:
            return url
        
        # Try method 2: Screenshot + API
        logger.info("Trying screenshot + online QR decode...")
        if not screenshot_path:
            screenshot_path = "data/logs/temp_qr.png"
        
        try:
            page.screenshot(path=screenshot_path)
            logger.info(f"QR screenshot saved: {screenshot_path}")
            
            url = self.decode_qr_via_api(screenshot_path)
            if url:
                return url
        except Exception as e:
            logger.error(f"Screenshot/decode error: {e}")
        
        return None
    
    def simulate_mobile_scan(
        self, 
        page: Page, 
        qr_url: str,
        browser_factory
    ) -> bool:
        """
        Simulate quét QR bằng mobile device
        
        Strategy:
        1. Extract URL từ QR code
        2. Mở URL trong mobile browser context
        3. Approve authentication
        
        Args:
            page: Current page (desktop)
            qr_url: URL từ QR code
            browser_factory: BrowserFactory để tạo mobile context
            
        Returns:
            True nếu thành công
        """
        try:
            logger.info("Simulating mobile QR scan...")
            
            # Tạo mobile browser context với stealth
            browser = page.context.browser
            
            mobile_context = browser.new_context(
                user_agent='Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36',
                viewport={'width': 412, 'height': 915},
                device_scale_factor=2.625,
                is_mobile=True,
                has_touch=True,
                locale='en-US',
                timezone_id='America/New_York',
                geolocation={'latitude': 37.7749, 'longitude': -122.4194},
                permissions=['geolocation']
            )
            
            mobile_page = mobile_context.new_page()
            logger.info("Mobile browser context created")
            
            # Navigate tới QR URL
            logger.info(f"Mobile: Navigating to QR URL...")
            mobile_page.goto(qr_url, wait_until='domcontentloaded', timeout=30000)
            time.sleep(3)
            
            # Take screenshot để debug
            mobile_page.screenshot(path="data/logs/mobile_qr_page.png")
            logger.info("Mobile page screenshot saved")
            
            # TRY 1: Tìm và click YES/APPROVE button
            approve_selectors = [
                "button:has-text('Yes, it\\'s me')",
                "button:has-text('Yes')",
                "button:has-text('Allow')",
                "button:has-text('Approve')",
                "button:has-text('Confirm')",
                "button:has-text('Continue')",
                "div[role='button']:has-text('Yes')",
                "div[role='button']:has-text('Allow')",
                "[data-action='approve']",
                "[aria-label*='approve' i]",
                "[aria-label*='yes' i]"
            ]
            
            approved = False
            for attempt in range(3):  # Try 3 times
                logger.info(f"Looking for approve buttons (attempt {attempt+1}/3)...")
                
                for selector in approve_selectors:
                    try:
                        if mobile_page.locator(selector).count() > 0:
                            mobile_page.locator(selector).first.click()
                            logger.info(f"Mobile: Clicked approve button: {selector}")
                            time.sleep(2)
                            approved = True
                            break
                    except:
                        pass
                
                if approved:
                    break
                    
                time.sleep(1)
            
            # TRY 2: Nếu có form input, fill username/confirm
            if not approved:
                logger.info("Trying to fill confirmation form...")
                
                # Check for email/username confirmation
                email_inputs = mobile_page.locator("input[type='email'], input[type='text']").all()
                if len(email_inputs) > 0:
                    # Google sometimes asks to confirm email
                    logger.info("Email confirmation found, attempting to fill...")
                    # (Sẽ cần email từ account_data - skip for now)
            
            # Wait and check desktop page
            time.sleep(5)
            
            # Check if desktop page changed
            try:
                desktop_url = page.url
                logger.info(f"Desktop URL after mobile action: {desktop_url}")
                
                # Success indicators
                if any(indicator in desktop_url for indicator in ['success', 'welcome', 'profile', 'myaccount']):
                    logger.info("SUCCESS! Desktop page redirected to success page")
                    mobile_context.close()
                    return True
                
                # Check if still on verification
                if "mophoneverification" not in desktop_url and "signin/v2/challenge" not in desktop_url:
                    logger.info("SUCCESS! Verification page bypassed")
                    mobile_context.close()
                    return True
                
            except Exception as e:
                logger.debug(f"Error checking desktop page: {e}")
            
            mobile_context.close()
            logger.warning("Mobile simulation completed but verification not confirmed")
            return False
            
        except Exception as e:
            logger.error(f"Error simulating mobile scan: {e}")
            return False
    
    def handle_qr_verification(
        self, 
        page: Page,
        browser_factory,
        screenshot_path: str = None
    ) -> Dict:
        """
        Main handler cho QR verification - tự động quét và approve
        
        Args:
            page: Current page
            browser_factory: BrowserFactory instance
            screenshot_path: Path to save QR screenshot
            
        Returns:
            Dict với keys: success (bool), method (str), details (str)
        """
        logger.info("=" * 60)
        logger.info("QR Code Verification Detected - Attempting Auto-Scan")
        logger.info("=" * 60)
        
        result = {
            "success": False,
            "method": None,
            "details": None
        }
        
        # Step 1: Extract QR code
        logger.info("Step 1: Extracting QR code from page...")
        if not screenshot_path:
            screenshot_path = "data/logs/qr_code_screenshot.png"
        
        qr_url = self.extract_qr_from_page(page, screenshot_path)
        
        if not qr_url:
            result["details"] = "Could not extract QR code from page"
            logger.error(result["details"])
            return result
        
        logger.info("✓ QR code extracted successfully")
        
        # Step 2: Simulate mobile scan
        logger.info("Step 2: Simulating mobile device QR scan...")
        success = self.simulate_mobile_scan(page, qr_url, browser_factory)
        
        if success:
            result["success"] = True
            result["method"] = "mobile_simulation"
            result["details"] = "Successfully scanned QR code and approved via mobile simulation"
            logger.info("=" * 60)
            logger.info("QR VERIFICATION BYPASSED!")
            logger.info("=" * 60)
        else:
            result["details"] = "QR scan simulation failed - may require real mobile device"
            logger.warning(result["details"])
        
        return result
    
    def wait_for_manual_qr_scan(self, page: Page, timeout: int = 180) -> bool:
        """
        Fallback: Chờ user scan QR thủ công
        
        Args:
            page: Current page
            timeout: Max wait time in seconds
            
        Returns:
            True if verification completed
        """
        logger.info("=" * 60)
        logger.info("WAITING FOR MANUAL QR SCAN")
        logger.info("=" * 60)
        logger.info("Please scan the QR code with your mobile device...")
        logger.info(f"Waiting up to {timeout} seconds...")
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                # Check if page changed (verification completed)
                current_url = page.url
                
                if "mophoneverification" not in current_url and "qr" not in current_url.lower():
                    logger.info("QR verification completed!")
                    return True
                
                # Log progress every 30 seconds
                elapsed = int(time.time() - start_time)
                if elapsed % 30 == 0 and elapsed > 0:
                    remaining = timeout - elapsed
                    logger.info(f"Still waiting... {remaining}s remaining")
                
                time.sleep(2)
                
            except Exception as e:
                logger.debug(f"Error checking page: {e}")
                time.sleep(2)
        
        logger.warning("Manual QR scan timeout")
        return False
