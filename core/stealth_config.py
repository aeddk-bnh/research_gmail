"""
Stealth Config - Cấu hình nâng cao để bypass detection
"""
from playwright.sync_api import Page
import logging

logger = logging.getLogger(__name__)


class StealthConfig:
    """Quản lý các cấu hình stealth nâng cao"""
    
    @staticmethod
    def apply_advanced_stealth(page: Page):
        """
        Apply các kỹ thuật stealth nâng cao
        Bao gồm: Canvas fingerprint, WebGL, Audio context, etc.
        """
        # 1. Canvas Fingerprint Protection
        page.add_init_script("""
            const getImageData = CanvasRenderingContext2D.prototype.getImageData;
            CanvasRenderingContext2D.prototype.getImageData = function(...args) {
                const imageData = getImageData.apply(this, args);
                // Thêm noise nhỏ để tạo fingerprint unique nhưng consistent
                for (let i = 0; i < imageData.data.length; i += 4) {
                    imageData.data[i] = imageData.data[i] + Math.floor(Math.random() * 3) - 1;
                }
                return imageData;
            };
        """)
        
        # 2. WebGL Fingerprint Protection
        page.add_init_script("""
            const getParameter = WebGLRenderingContext.prototype.getParameter;
            WebGLRenderingContext.prototype.getParameter = function(parameter) {
                if (parameter === 37445) {
                    return 'Intel Inc.';
                }
                if (parameter === 37446) {
                    return 'Intel Iris OpenGL Engine';
                }
                return getParameter.call(this, parameter);
            };
        """)
        
        # 3. Audio Context Fingerprint
        page.add_init_script("""
            const audioContext = window.AudioContext || window.webkitAudioContext;
            if (audioContext) {
                const originalCreateAnalyser = audioContext.prototype.createAnalyser;
                audioContext.prototype.createAnalyser = function() {
                    const analyser = originalCreateAnalyser.call(this);
                    const originalGetFloatFrequencyData = analyser.getFloatFrequencyData;
                    analyser.getFloatFrequencyData = function(array) {
                        originalGetFloatFrequencyData.call(this, array);
                        for (let i = 0; i < array.length; i++) {
                            array[i] = array[i] + Math.random() * 0.1;
                        }
                    };
                    return analyser;
                };
            }
        """)
        
        # 4. Screen Resolution và Color Depth
        page.add_init_script("""
            Object.defineProperty(screen, 'colorDepth', {
                get: () => 24
            });
            Object.defineProperty(screen, 'pixelDepth', {
                get: () => 24
            });
        """)
        
        # 5. Battery API
        page.add_init_script("""
            if (navigator.getBattery) {
                navigator.getBattery = () => Promise.resolve({
                    charging: true,
                    chargingTime: 0,
                    dischargingTime: Infinity,
                    level: 1
                });
            }
        """)
        
        # 6. Hardware Concurrency
        page.add_init_script("""
            Object.defineProperty(navigator, 'hardwareConcurrency', {
                get: () => 8
            });
        """)
        
        # 7. Device Memory
        page.add_init_script("""
            Object.defineProperty(navigator, 'deviceMemory', {
                get: () => 8
            });
        """)
        
        # 8. Connection API
        page.add_init_script("""
            Object.defineProperty(navigator, 'connection', {
                get: () => ({
                    effectiveType: '4g',
                    rtt: 50,
                    downlink: 10,
                    saveData: false
                })
            });
        """)
        
        # 9. Media Devices
        page.add_init_script("""
            if (navigator.mediaDevices && navigator.mediaDevices.enumerateDevices) {
                const originalEnumerateDevices = navigator.mediaDevices.enumerateDevices;
                navigator.mediaDevices.enumerateDevices = async function() {
                    return [
                        {
                            deviceId: 'default',
                            kind: 'audioinput',
                            label: 'Default - Microphone (Realtek High Definition Audio)',
                            groupId: 'default'
                        },
                        {
                            deviceId: 'communications',
                            kind: 'audioinput',
                            label: 'Communications - Microphone (Realtek High Definition Audio)',
                            groupId: 'communications'
                        },
                        {
                            deviceId: 'default',
                            kind: 'audiooutput',
                            label: 'Default - Speakers (Realtek High Definition Audio)',
                            groupId: 'default'
                        }
                    ];
                };
            }
        """)
        
        # 10. Timezone offset consistency
        page.add_init_script("""
            const originalGetTimezoneOffset = Date.prototype.getTimezoneOffset;
            Date.prototype.getTimezoneOffset = function() {
                return -300; // EST timezone
            };
        """)
        
        logger.info("Advanced stealth configuration applied")
    
    @staticmethod
    def inject_mouse_tracking_prevention(page: Page):
        """Inject code để khó theo dõi mouse movement patterns"""
        page.add_init_script("""
            // Override mouse event timestamps để add jitter
            const originalAddEventListener = EventTarget.prototype.addEventListener;
            EventTarget.prototype.addEventListener = function(type, listener, options) {
                if (type === 'mousemove' || type === 'mousedown' || type === 'mouseup') {
                    const wrappedListener = function(e) {
                        // Add small random delay
                        setTimeout(() => listener.call(this, e), Math.random() * 2);
                    };
                    return originalAddEventListener.call(this, type, wrappedListener, options);
                }
                return originalAddEventListener.call(this, type, listener, options);
            };
        """)
        logger.debug("Mouse tracking prevention injected")
    
    @staticmethod
    def set_consistent_fingerprint(page: Page, fingerprint_config: dict):
        """
        Set một fingerprint consistent cho một session
        
        Args:
            fingerprint_config: Dict chứa các thông số fingerprint
        """
        # Apply custom fingerprint parameters
        if "canvas_noise" in fingerprint_config:
            noise_seed = fingerprint_config["canvas_noise"]
            page.add_init_script(f"""
                const noiseSeed = {noise_seed};
                const getImageData = CanvasRenderingContext2D.prototype.getImageData;
                CanvasRenderingContext2D.prototype.getImageData = function(...args) {{
                    const imageData = getImageData.apply(this, args);
                    for (let i = 0; i < imageData.data.length; i += 4) {{
                        imageData.data[i] = imageData.data[i] + ((i + noiseSeed) % 3) - 1;
                    }}
                    return imageData;
                }};
            """)
        
        if "webgl_vendor" in fingerprint_config:
            vendor = fingerprint_config["webgl_vendor"]
            renderer = fingerprint_config.get("webgl_renderer", "Unknown")
            page.add_init_script(f"""
                const getParameter = WebGLRenderingContext.prototype.getParameter;
                WebGLRenderingContext.prototype.getParameter = function(parameter) {{
                    if (parameter === 37445) return '{vendor}';
                    if (parameter === 37446) return '{renderer}';
                    return getParameter.call(this, parameter);
                }};
            """)
        
        logger.info(f"Consistent fingerprint applied: {fingerprint_config.get('id', 'unknown')}")
