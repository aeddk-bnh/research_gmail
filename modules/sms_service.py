import requests
import time
import logging
from typing import Optional, Dict

logger = logging.getLogger(__name__)

class SMSService:
    """Tích hợp SMS-Activate API để nhận OTP tự động"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.sms-activate.org/stubs/handler_api.php"
        self.activation_id = None
    
    def get_number(self, service: str = "go", country: str = "0") -> Optional[Dict]:
        """Lấy số điện thoại mới
        service: 'go' = Google, 'ot' = Other
        country: '0' = Russia, '6' = Indonesia, '187' = Nigeria (cheap)
        """
        try:
            params = {
                "api_key": self.api_key,
                "action": "getNumber",
                "service": service,
                "country": country
            }
            
            response = requests.get(self.base_url, params=params, timeout=30)
            result = response.text
            
            if result.startswith("ACCESS_NUMBER"):
                parts = result.split(":")
                self.activation_id = parts[1]
                phone_number = parts[2]
                logger.info(f"Got phone number: {phone_number}")
                return {
                    "activation_id": self.activation_id,
                    "phone_number": phone_number
                }
            else:
                logger.error(f"Failed to get number: {result}")
                return None
                
        except Exception as e:
            logger.error(f"SMS service error: {e}")
            return None
    
    def get_sms_code(self, activation_id: str = None, max_wait: int = 180) -> Optional[str]:
        """Đợi và lấy SMS code"""
        activation_id = activation_id or self.activation_id
        if not activation_id:
            logger.error("No activation ID")
            return None
        
        try:
            # Set status to waiting for SMS
            self._set_status(activation_id, "1")
            
            start_time = time.time()
            while time.time() - start_time < max_wait:
                params = {
                    "api_key": self.api_key,
                    "action": "getStatus",
                    "id": activation_id
                }
                
                response = requests.get(self.base_url, params=params, timeout=30)
                result = response.text
                
                if result.startswith("STATUS_OK"):
                    code = result.split(":")[1]
                    logger.info(f"Received SMS code: {code}")
                    self._set_status(activation_id, "6")  # Mark as complete
                    return code
                elif result == "STATUS_WAIT_CODE":
                    logger.debug("Waiting for SMS...")
                    time.sleep(5)
                elif result == "STATUS_CANCEL":
                    logger.warning("Activation cancelled")
                    return None
                else:
                    logger.debug(f"Status: {result}")
                    time.sleep(5)
            
            logger.warning("SMS timeout")
            self._set_status(activation_id, "8")  # Cancel
            return None
            
        except Exception as e:
            logger.error(f"Error getting SMS: {e}")
            return None
    
    def _set_status(self, activation_id: str, status: str):
        """Set activation status
        1 = ready, 3 = resend, 6 = complete, 8 = cancel
        """
        try:
            params = {
                "api_key": self.api_key,
                "action": "setStatus",
                "id": activation_id,
                "status": status
            }
            requests.get(self.base_url, params=params, timeout=10)
        except:
            pass
    
    def cancel(self, activation_id: str = None):
        """Cancel activation and get refund"""
        activation_id = activation_id or self.activation_id
        if activation_id:
            self._set_status(activation_id, "8")
            logger.info("Activation cancelled")
