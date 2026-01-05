"""
Proxy Manager - Quản lý và xoay vòng proxy
"""
from typing import List, Optional, Dict
import random
import logging
import json
from pathlib import Path

logger = logging.getLogger(__name__)


class ProxyManager:
    """Quản lý pool các proxy và rotation logic"""
    
    def __init__(self, proxy_file: Optional[str] = None):
        """
        Initialize proxy manager
        
        Args:
            proxy_file: Path đến file JSON chứa danh sách proxy
                       Format: [{"server": "http://ip:port", "username": "user", "password": "pass"}]
        """
        self.proxies: List[Dict] = []
        self.current_index = 0
        self.used_proxies: List[Dict] = []
        
        if proxy_file and Path(proxy_file).exists():
            self.load_proxies_from_file(proxy_file)
        else:
            logger.warning("No proxy file provided or file not found. Using direct connection.")
    
    def load_proxies_from_file(self, file_path: str):
        """Load danh sách proxy từ file JSON"""
        try:
            with open(file_path, 'r') as f:
                self.proxies = json.load(f)
            logger.info(f"Loaded {len(self.proxies)} proxies from {file_path}")
        except Exception as e:
            logger.error(f"Error loading proxies from file: {e}")
            raise
    
    def add_proxy(self, server: str, username: Optional[str] = None, password: Optional[str] = None):
        """
        Thêm proxy vào pool
        
        Args:
            server: Proxy server (format: "http://ip:port" hoặc "socks5://ip:port")
            username: Username cho auth (optional)
            password: Password cho auth (optional)
        """
        proxy_config = {"server": server}
        if username:
            proxy_config["username"] = username
        if password:
            proxy_config["password"] = password
        
        self.proxies.append(proxy_config)
        logger.info(f"Added proxy: {server}")
    
    def get_next_proxy(self) -> Optional[Dict]:
        """
        Lấy proxy tiếp theo theo round-robin
        
        Returns:
            Dict chứa proxy config hoặc None nếu không có proxy
        """
        if not self.proxies:
            logger.warning("No proxies available")
            return None
        
        proxy = self.proxies[self.current_index]
        self.current_index = (self.current_index + 1) % len(self.proxies)
        
        logger.info(f"Selected proxy: {proxy['server']}")
        return proxy
    
    def get_random_proxy(self) -> Optional[Dict]:
        """
        Lấy proxy ngẫu nhiên từ pool
        
        Returns:
            Dict chứa proxy config hoặc None nếu không có proxy
        """
        if not self.proxies:
            logger.warning("No proxies available")
            return None
        
        proxy = random.choice(self.proxies)
        logger.info(f"Selected random proxy: {proxy['server']}")
        return proxy
    
    def get_unused_proxy(self) -> Optional[Dict]:
        """
        Lấy proxy chưa được sử dụng
        
        Returns:
            Dict chứa proxy config hoặc None nếu tất cả đã dùng
        """
        unused = [p for p in self.proxies if p not in self.used_proxies]
        
        if not unused:
            logger.warning("All proxies have been used. Resetting used list.")
            self.used_proxies = []
            unused = self.proxies
        
        if not unused:
            return None
        
        proxy = random.choice(unused)
        self.used_proxies.append(proxy)
        
        logger.info(f"Selected unused proxy: {proxy['server']}")
        return proxy
    
    def mark_proxy_as_bad(self, proxy: Dict):
        """
        Đánh dấu proxy bị lỗi/banned
        
        Args:
            proxy: Proxy config cần remove
        """
        if proxy in self.proxies:
            self.proxies.remove(proxy)
            logger.warning(f"Removed bad proxy: {proxy['server']}")
    
    def get_proxy_count(self) -> int:
        """Trả về số lượng proxy available"""
        return len(self.proxies)
    
    def save_working_proxies(self, file_path: str):
        """
        Lưu danh sách proxy working vào file
        
        Args:
            file_path: Path đến file JSON để lưu
        """
        try:
            with open(file_path, 'w') as f:
                json.dump(self.proxies, f, indent=2)
            logger.info(f"Saved {len(self.proxies)} working proxies to {file_path}")
        except Exception as e:
            logger.error(f"Error saving proxies to file: {e}")
    
    @staticmethod
    def validate_proxy_format(proxy_config: Dict) -> bool:
        """
        Validate proxy config format
        
        Args:
            proxy_config: Dict chứa proxy settings
            
        Returns:
            True nếu format hợp lệ
        """
        required_keys = ["server"]
        if not all(key in proxy_config for key in required_keys):
            return False
        
        # Check server format
        server = proxy_config["server"]
        if not (server.startswith("http://") or 
                server.startswith("https://") or 
                server.startswith("socks5://")):
            return False
        
        return True
    
    def get_proxy_stats(self) -> Dict:
        """
        Lấy thống kê về proxy pool
        
        Returns:
            Dict chứa stats
        """
        return {
            "total_proxies": len(self.proxies),
            "used_proxies": len(self.used_proxies),
            "unused_proxies": len(self.proxies) - len(self.used_proxies),
            "current_index": self.current_index
        }


class ProxyRotator:
    """Helper class để tự động rotate proxy sau mỗi request"""
    
    def __init__(self, proxy_manager: ProxyManager, rotation_strategy: str = "random"):
        """
        Args:
            proxy_manager: ProxyManager instance
            rotation_strategy: "random", "round-robin", hoặc "unused"
        """
        self.proxy_manager = proxy_manager
        self.rotation_strategy = rotation_strategy
        self.request_count = 0
        self.rotation_threshold = random.randint(3, 7)  # Rotate sau 3-7 requests
    
    def get_proxy_for_request(self) -> Optional[Dict]:
        """
        Lấy proxy cho request tiếp theo
        Auto rotate theo strategy
        """
        self.request_count += 1
        
        # Check if should rotate
        if self.request_count >= self.rotation_threshold:
            self.rotation_threshold = random.randint(3, 7)
            self.request_count = 0
            logger.info("Rotating proxy based on threshold")
        
        # Get proxy based on strategy
        if self.rotation_strategy == "random":
            return self.proxy_manager.get_random_proxy()
        elif self.rotation_strategy == "round-robin":
            return self.proxy_manager.get_next_proxy()
        elif self.rotation_strategy == "unused":
            return self.proxy_manager.get_unused_proxy()
        else:
            logger.warning(f"Unknown rotation strategy: {self.rotation_strategy}")
            return self.proxy_manager.get_random_proxy()
