"""
Actions - Giả lập hành vi người dùng thật
"""
from playwright.sync_api import Page
import random
import time
import math
import logging

logger = logging.getLogger(__name__)


class HumanActions:
    """Giả lập các hành động của người dùng thật"""
    
    @staticmethod
    def human_type(page: Page, selector: str, text: str, mistake_probability: float = 0.05):
        """
        Gõ phím giống người thật với:
        - Độ trễ ngẫu nhiên giữa các ký tự
        - Xác suất gõ sai và sửa lại
        
        Args:
            page: Playwright page object
            selector: CSS selector của input
            text: Text cần gõ
            mistake_probability: Xác suất gõ sai (0.0 - 1.0)
        """
        try:
            page.wait_for_selector(selector, timeout=5000)
            page.focus(selector)
            time.sleep(random.uniform(0.1, 0.3))
            
            for i, char in enumerate(text):
                # Random typing speed (30-150ms per char)
                delay = random.randint(30, 150)
                
                # Simulate mistakes
                if random.random() < mistake_probability and i > 0:
                    # Type wrong char
                    wrong_char = random.choice('abcdefghijklmnopqrstuvwxyz')
                    page.keyboard.type(wrong_char, delay=delay)
                    time.sleep(random.uniform(0.1, 0.3))
                    # Backspace
                    page.keyboard.press('Backspace')
                    time.sleep(random.uniform(0.05, 0.15))
                
                # Type correct char
                page.keyboard.type(char, delay=delay)
                
                # Occasional pauses (thinking time)
                if random.random() < 0.1:
                    time.sleep(random.uniform(0.3, 0.8))
            
            logger.debug(f"Typed '{text}' into {selector}")
            
        except Exception as e:
            logger.error(f"Error typing into {selector}: {e}")
            raise
    
    @staticmethod
    def human_click(page: Page, selector: str, move_cursor: bool = True):
        """
        Click chuột giống người thật
        
        Args:
            page: Playwright page object
            selector: CSS selector
            move_cursor: Di chuyển chuột đến vị trí trước khi click
        """
        try:
            element = page.wait_for_selector(selector, timeout=5000)
            box = element.bounding_box()
            
            if not box:
                logger.warning(f"Element {selector} has no bounding box, using default click")
                element.click()
                return
            
            # Calculate click position (random within element)
            x = box['x'] + box['width'] * random.uniform(0.3, 0.7)
            y = box['y'] + box['height'] * random.uniform(0.3, 0.7)
            
            if move_cursor:
                HumanActions.human_move_mouse(page, x, y)
            
            # Random delay before click
            time.sleep(random.uniform(0.1, 0.3))
            
            # Click with random duration
            page.mouse.click(x, y, delay=random.randint(50, 150))
            
            logger.debug(f"Clicked on {selector}")
            
        except Exception as e:
            logger.error(f"Error clicking {selector}: {e}")
            raise
    
    @staticmethod
    def human_move_mouse(page: Page, target_x: float, target_y: float, steps: int = None):
        """
        Di chuyển chuột theo đường cong tự nhiên
        Sử dụng Bezier curve để tạo đường đi smooth
        
        Args:
            page: Playwright page object
            target_x: Tọa độ x đích
            target_y: Tọa độ y đích
            steps: Số bước di chuyển (None = auto calculate)
        """
        try:
            # Get current position (assume center of screen if first move)
            current_x = random.uniform(100, 500)
            current_y = random.uniform(100, 500)
            
            # Calculate distance
            distance = math.sqrt((target_x - current_x)**2 + (target_y - current_y)**2)
            
            # Auto calculate steps based on distance
            if steps is None:
                steps = int(distance / 10) + random.randint(5, 15)
            
            # Generate control points for Bezier curve
            control_x1 = current_x + (target_x - current_x) * random.uniform(0.2, 0.4)
            control_y1 = current_y + (target_y - current_y) * random.uniform(0.2, 0.4) + random.uniform(-50, 50)
            
            control_x2 = current_x + (target_x - current_x) * random.uniform(0.6, 0.8)
            control_y2 = current_y + (target_y - current_y) * random.uniform(0.6, 0.8) + random.uniform(-50, 50)
            
            # Move along curve
            for step in range(steps):
                t = step / steps
                
                # Cubic Bezier curve
                x = (1-t)**3 * current_x + \
                    3*(1-t)**2*t * control_x1 + \
                    3*(1-t)*t**2 * control_x2 + \
                    t**3 * target_x
                
                y = (1-t)**3 * current_y + \
                    3*(1-t)**2*t * control_y1 + \
                    3*(1-t)*t**2 * control_y2 + \
                    t**3 * target_y
                
                page.mouse.move(x, y)
                time.sleep(random.uniform(0.001, 0.005))
            
            # Final precise move
            page.mouse.move(target_x, target_y)
            
            logger.debug(f"Moved mouse to ({target_x}, {target_y})")
            
        except Exception as e:
            logger.error(f"Error moving mouse: {e}")
            raise
    
    @staticmethod
    def human_scroll(page: Page, direction: str = "down", amount: int = None):
        """
        Scroll trang giống người thật
        
        Args:
            page: Playwright page object
            direction: "up" hoặc "down"
            amount: Số pixel scroll (None = random)
        """
        if amount is None:
            amount = random.randint(100, 500)
        
        delta_y = amount if direction == "down" else -amount
        
        # Scroll in small increments
        increments = random.randint(3, 8)
        for _ in range(increments):
            page.mouse.wheel(0, delta_y / increments)
            time.sleep(random.uniform(0.05, 0.15))
        
        logger.debug(f"Scrolled {direction} by {amount}px")
    
    @staticmethod
    def random_human_behavior(page: Page):
        """
        Thực hiện hành vi ngẫu nhiên để giống người thật:
        - Di chuyển chuột random
        - Scroll nhẹ
        - Pause ngắn
        """
        actions = [
            lambda: HumanActions.human_move_mouse(
                page, 
                random.uniform(200, 800), 
                random.uniform(200, 600)
            ),
            lambda: HumanActions.human_scroll(page, random.choice(["up", "down"]), random.randint(50, 200)),
            lambda: time.sleep(random.uniform(0.5, 2.0))
        ]
        
        # Perform 1-3 random actions
        for _ in range(random.randint(1, 3)):
            random.choice(actions)()
        
        logger.debug("Performed random human-like behavior")
    
    @staticmethod
    def wait_human_delay(min_seconds: float = 1.0, max_seconds: float = 3.0):
        """Wait với thời gian ngẫu nhiên giống người thật"""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
        logger.debug(f"Human delay: {delay:.2f}s")
