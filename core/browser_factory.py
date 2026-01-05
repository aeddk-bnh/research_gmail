"""
Browser Factory - Khởi tạo trình duyệt với cấu hình stealth
"""
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)


class BrowserFactory:
    """Factory để tạo và quản lý các instance trình duyệt"""
    
    def __init__(self):
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.contexts: list[BrowserContext] = []
    
    def create_research_browser(
        self, 
        proxy_settings: Optional[Dict] = None,
        user_agent: Optional[str] = None,
        viewport: Optional[Dict] = None,
        headless: bool = False
    ) -> Page:
        """
        Tạo trình duyệt research với cấu hình stealth
        
        Args:
            proxy_settings: {"server": "http://proxy:port", "username": "user", "password": "pass"}
            user_agent: Custom user agent
            viewport: {"width": 1920, "height": 1080}
            headless: Chạy headless hay không (nghiên cứu nên để False)
            
        Returns:
            Page object đã được cấu hình stealth
        """
        if not self.playwright:
            self.playwright = sync_playwright().start()
        
        if not self.browser:
            logger.info("Launching Chromium browser...")
            self.browser = self.playwright.chromium.launch(
                headless=headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--disable-web-security',
                    '--disable-features=IsolateOrigins,site-per-process',
                    '--disable-infobars',
                    '--disable-notifications',
                    '--disable-save-password-bubble',
                    '--mute-audio',
                    '--no-first-run',
                    '--no-default-browser-check',
                    '--disable-background-timer-throttling',
                    '--disable-backgrounding-occluded-windows',
                    '--disable-renderer-backgrounding',
                    '--disable-device-discovery-notifications',
                    '--autoplay-policy=user-gesture-required',
                    '--disable-domain-reliability',
                    '--disable-component-update',
                    '--disable-default-apps',
                    '--disable-sync',
                    '--metrics-recording-only',
                    '--no-pings',
                    '--password-store=basic',
                    '--use-mock-keychain'
                ]
            )
        
        # Cấu hình context
        context_options = {
            "viewport": viewport or {"width": 1920, "height": 1080},
            "user_agent": user_agent or self._get_default_user_agent(),
            "locale": "en-US",
            "timezone_id": "America/New_York",
            "permissions": ["geolocation", "notifications"],
            "java_script_enabled": True,
            "has_touch": False,
            "is_mobile": False,
            "device_scale_factor": 1
        }
        
        if proxy_settings:
            context_options["proxy"] = proxy_settings
            logger.info(f"Using proxy: {proxy_settings.get('server')}")
        
        context = self.browser.new_context(**context_options)
        self.contexts.append(context)
        
        # Tạo page và apply stealth
        page = context.new_page()
        self._apply_stealth_scripts(page)
        
        logger.info("Browser created successfully with stealth configuration")
        return page
    
    def _apply_stealth_scripts(self, page: Page):
        """Apply các script stealth để bypass detection"""
        # Override navigator.webdriver - CRITICAL
        page.add_init_script("""
            delete Object.getPrototypeOf(navigator).webdriver;
        """)
        
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
                configurable: true
            });
        """)
        
        # Override chrome property
        page.add_init_script("""
            window.navigator.chrome = {
                runtime: {},
                loadTimes: function() {},
                csi: function() {},
                app: {}
            };
        """)
        
        # Override permissions
        page.add_init_script("""
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
        """)
        
        # Override plugins
        page.add_init_script("""
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
        """)
        
        # Override languages
        page.add_init_script("""
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
        """)
        
        logger.debug("Stealth scripts applied to page")
    
    def _get_default_user_agent(self) -> str:
        """Trả về user agent mặc định (Windows Chrome)"""
        return (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    
    def cleanup(self):
        """Đóng tất cả contexts và browser"""
        logger.info("Cleaning up browser resources...")
        for context in self.contexts:
            context.close()
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
        logger.info("Browser cleanup completed")
