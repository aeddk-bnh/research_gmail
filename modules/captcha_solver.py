"""
Captcha Solver - Tích hợp với các API giải captcha
"""
from typing import Optional, Dict
import logging
import time
import requests

logger = logging.getLogger(__name__)


class CaptchaSolver:
    """Interface để tích hợp với các dịch vụ giải captcha"""
    
    def __init__(self, api_key: Optional[str] = None, service: str = "2captcha"):
        """
        Initialize captcha solver
        
        Args:
            api_key: API key của dịch vụ giải captcha
            service: Tên dịch vụ ("2captcha", "anticaptcha", "capsolver")
        """
        self.api_key = api_key
        self.service = service
        self.base_urls = {
            "2captcha": "http://2captcha.com",
            "anticaptcha": "https://api.anti-captcha.com",
            "capsolver": "https://api.capsolver.com"
        }
        
        if not api_key:
            logger.warning("No captcha API key provided. Solver will not work.")
    
    def solve_recaptcha_v2(self, site_key: str, page_url: str, timeout: int = 120) -> Optional[str]:
        """
        Giải reCAPTCHA v2
        
        Args:
            site_key: Site key của reCAPTCHA
            page_url: URL của trang chứa captcha
            timeout: Thời gian chờ tối đa (seconds)
            
        Returns:
            Token giải captcha hoặc None nếu thất bại
        """
        if not self.api_key:
            logger.error("Cannot solve captcha without API key")
            return None
        
        if self.service == "2captcha":
            return self._solve_2captcha_v2(site_key, page_url, timeout)
        elif self.service == "anticaptcha":
            return self._solve_anticaptcha_v2(site_key, page_url, timeout)
        else:
            logger.error(f"Unsupported service: {self.service}")
            return None
    
    def solve_recaptcha_v3(self, site_key: str, page_url: str, action: str = "submit", 
                          min_score: float = 0.3, timeout: int = 120) -> Optional[str]:
        """
        Giải reCAPTCHA v3
        
        Args:
            site_key: Site key của reCAPTCHA
            page_url: URL của trang
            action: Action name (mặc định "submit")
            min_score: Score tối thiểu cần đạt (0.1 - 0.9)
            timeout: Thời gian chờ tối đa
            
        Returns:
            Token giải captcha hoặc None
        """
        if not self.api_key:
            logger.error("Cannot solve captcha without API key")
            return None
        
        if self.service == "2captcha":
            return self._solve_2captcha_v3(site_key, page_url, action, min_score, timeout)
        else:
            logger.error(f"Service {self.service} may not support reCAPTCHA v3")
            return None
    
    def _solve_2captcha_v2(self, site_key: str, page_url: str, timeout: int) -> Optional[str]:
        """Internal: Giải reCAPTCHA v2 qua 2captcha"""
        try:
            # Submit captcha
            submit_url = f"{self.base_urls['2captcha']}/in.php"
            params = {
                "key": self.api_key,
                "method": "userrecaptcha",
                "googlekey": site_key,
                "pageurl": page_url,
                "json": 1
            }
            
            logger.info("Submitting captcha to 2captcha...")
            response = requests.post(submit_url, data=params)
            result = response.json()
            
            if result.get("status") != 1:
                logger.error(f"2captcha submission failed: {result}")
                return None
            
            captcha_id = result.get("request")
            logger.info(f"Captcha submitted, ID: {captcha_id}")
            
            # Poll for result
            result_url = f"{self.base_urls['2captcha']}/res.php"
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                time.sleep(5)
                
                params = {
                    "key": self.api_key,
                    "action": "get",
                    "id": captcha_id,
                    "json": 1
                }
                
                response = requests.get(result_url, params=params)
                result = response.json()
                
                if result.get("status") == 1:
                    token = result.get("request")
                    logger.info("Captcha solved successfully!")
                    return token
                elif result.get("request") == "CAPCHA_NOT_READY":
                    logger.debug("Captcha not ready, waiting...")
                    continue
                else:
                    logger.error(f"Captcha solving failed: {result}")
                    return None
            
            logger.error("Captcha solving timeout")
            return None
            
        except Exception as e:
            logger.error(f"Error solving captcha: {e}")
            return None
    
    def _solve_2captcha_v3(self, site_key: str, page_url: str, action: str, 
                          min_score: float, timeout: int) -> Optional[str]:
        """Internal: Giải reCAPTCHA v3 qua 2captcha"""
        try:
            submit_url = f"{self.base_urls['2captcha']}/in.php"
            params = {
                "key": self.api_key,
                "method": "userrecaptcha",
                "version": "v3",
                "googlekey": site_key,
                "pageurl": page_url,
                "action": action,
                "min_score": min_score,
                "json": 1
            }
            
            logger.info("Submitting reCAPTCHA v3 to 2captcha...")
            response = requests.post(submit_url, data=params)
            result = response.json()
            
            if result.get("status") != 1:
                logger.error(f"2captcha v3 submission failed: {result}")
                return None
            
            captcha_id = result.get("request")
            
            # Poll for result (same as v2)
            result_url = f"{self.base_urls['2captcha']}/res.php"
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                time.sleep(5)
                
                params = {
                    "key": self.api_key,
                    "action": "get",
                    "id": captcha_id,
                    "json": 1
                }
                
                response = requests.get(result_url, params=params)
                result = response.json()
                
                if result.get("status") == 1:
                    token = result.get("request")
                    logger.info("reCAPTCHA v3 solved successfully!")
                    return token
                elif result.get("request") == "CAPCHA_NOT_READY":
                    continue
                else:
                    logger.error(f"reCAPTCHA v3 solving failed: {result}")
                    return None
            
            return None
            
        except Exception as e:
            logger.error(f"Error solving reCAPTCHA v3: {e}")
            return None
    
    def _solve_anticaptcha_v2(self, site_key: str, page_url: str, timeout: int) -> Optional[str]:
        """Internal: Giải reCAPTCHA v2 qua AntiCaptcha"""
        # Implementation tương tự 2captcha nhưng với API khác
        logger.warning("AntiCaptcha integration not fully implemented")
        return None
    
    def get_balance(self) -> Optional[float]:
        """
        Kiểm tra số dư tài khoản
        
        Returns:
            Số dư hoặc None nếu lỗi
        """
        if not self.api_key:
            return None
        
        try:
            if self.service == "2captcha":
                url = f"{self.base_urls['2captcha']}/res.php"
                params = {
                    "key": self.api_key,
                    "action": "getbalance",
                    "json": 1
                }
                response = requests.get(url, params=params)
                result = response.json()
                
                if result.get("status") == 1:
                    balance = float(result.get("request", 0))
                    logger.info(f"2captcha balance: ${balance}")
                    return balance
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting balance: {e}")
            return None


class ManualCaptchaSolver:
    """Fallback: Chờ người dùng tự giải captcha"""
    
    @staticmethod
    def wait_for_manual_solve(page, timeout: int = 120) -> bool:
        """
        Chờ người dùng tự giải captcha
        
        Args:
            page: Playwright page object
            timeout: Thời gian chờ tối đa
            
        Returns:
            True nếu captcha được giải
        """
        logger.info("Waiting for manual captcha solving...")
        logger.info(f"Please solve the captcha within {timeout} seconds")
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            # Check if captcha iframe still exists
            captcha_frames = page.frames
            has_captcha = any("google.com/recaptcha" in frame.url for frame in captcha_frames)
            
            if not has_captcha:
                logger.info("Captcha appears to be solved!")
                return True
            
            time.sleep(2)
        
        logger.error("Manual captcha solving timeout")
        return False
