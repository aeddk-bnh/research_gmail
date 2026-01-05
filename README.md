# Gmail Research Bot

Ứng dụng nghiên cứu khả năng phát hiện bot của Google khi đăng ký tài khoản Gmail.

## 🎯 Mục đích

Nghiên cứu các biến số ảnh hưởng đến việc Google phát hiện bot:
- **IP Reputation**: Proxy residential vs datacenter vs mobile
- **Browser Fingerprint**: Canvas, WebGL, Audio context
- **Behavioral Biometrics**: Mouse movement, typing patterns
- **Security Challenges**: reCAPTCHA v2/v3, phone verification

## 📁 Cấu trúc dự án

```
gmail_research_bot/
├── core/
│   ├── browser_factory.py    # Khởi tạo trình duyệt stealth
│   ├── stealth_config.py      # Cấu hình anti-detection
│   └── actions.py             # Giả lập hành vi người dùng
├── modules/
│   ├── proxy_manager.py       # Quản lý proxy pool
│   ├── captcha_solver.py      # Tích hợp API giải captcha
│   └── account_generator.py   # Logic đăng ký & logging
├── data/
│   ├── fingerprints.json      # Database fingerprints
│   ├── proxies_example.json   # Template proxy config
│   └── logs/                  # Kết quả research
├── main.py                    # Entry point
└── requirements.txt
```

## 🚀 Cài đặt

### 1. Clone hoặc tải project

### 2. Cài đặt dependencies

```bash
pip install -r requirements.txt
```

### 3. Cài đặt Playwright browsers

```bash
playwright install chromium
```

## 📝 Cấu hình

### Fingerprints

File `data/fingerprints.json` chứa 10 bộ fingerprint mẫu. Bạn có thể thêm/sửa theo nhu cầu.

### Proxies (Optional)

Tạo file `data/proxies.json` từ template:

```json
[
  {
    "server": "http://your-proxy-ip:port",
    "username": "user",
    "password": "pass"
  }
]
```

### Captcha Solver (Optional)

Nếu muốn tự động giải captcha, đăng ký API key từ:
- [2Captcha](https://2captcha.com)
- [Anti-Captcha](https://anti-captcha.com)
- [CapSolver](https://www.capsolver.com)

## 💻 Sử dụng

### Chạy 1 session test

```bash
python main.py --mode single
```

### Chạy batch testing (10 sessions)

```bash
python main.py --mode batch --count 10
```

### Sử dụng proxy

```bash
python main.py --mode single --proxy-file data/proxies.json
```

### Tích hợp captcha solver

```bash
python main.py --mode single --captcha-api-key YOUR_API_KEY --captcha-service 2captcha
```

### Phân tích kết quả

```bash
python main.py --mode analyze
```

## 📊 Kết quả Research

Mỗi session tạo ra:

1. **JSON Log** (`data/logs/{session_id}.json`):
   - Timeline các events
   - Metrics (load time, challenges encountered)
   - Kết quả cuối cùng

2. **Screenshots**:
   - Sanity check (bot detection test)
   - Final state của session

3. **Statistics** (`data/logs/statistics.json`):
   - Success rate
   - reCAPTCHA trigger rate
   - Phone verification rate
   - Average metrics

## 🔬 Workflow Nghiên cứu

```
1. Thiết lập môi trường
   ├─ Load fingerprint
   ├─ Load proxy
   └─ Khởi tạo browser với stealth config

2. Sanity Check
   └─ Test bot detection tại bot.sannysoft.com

3. Navigate đến Gmail Signup
   └─ Đo load time, check challenges

4. Điền form đăng ký
   ├─ Human-like typing
   ├─ Mouse movement patterns
   └─ Check username suggestions

5. Security Challenges
   ├─ Detect reCAPTCHA v2/v3
   ├─ Detect phone verification
   └─ Log tất cả findings
```

## ⚙️ Tùy chỉnh

### Thêm fingerprint mới

Edit `data/fingerprints.json`:

```json
{
  "id": "custom_fp_1",
  "user_agent": "...",
  "viewport": {"width": 1920, "height": 1080},
  "canvas_noise": 12345,
  "webgl_vendor": "...",
  ...
}
```

### Điều chỉnh hành vi

Edit `core/actions.py`:
- `human_type()`: Typing speed, mistake rate
- `human_move_mouse()`: Bezier curve parameters
- `random_human_behavior()`: Random actions

### Custom stealth scripts

Edit `core/stealth_config.py` để thêm/sửa các injection scripts.

## 🛡️ Lưu ý Pháp lý & Đạo đức

⚠️ **QUAN TRỌNG**:
- Dự án này CHỈ phục vụ mục đích **NGHIÊN CỨU** và **HỌC TẬP**
- KHÔNG sử dụng để spam hoặc tạo tài khoản ảo vi phạm ToS của Google
- Tuân thủ luật pháp địa phương về automation và web scraping
- Tôn trọng rate limits và robots.txt

## 📈 Metrics quan trọng

App tự động đo lường:

| Metric | Ý nghĩa |
|--------|---------|
| **Success Rate** | % sessions hoàn thành không bị chặn |
| **reCAPTCHA v2 Rate** | % sessions gặp captcha checkbox |
| **Phone Verification** | % sessions yêu cầu SĐT |
| **Load Time** | Thời gian tải trang signup |
| **Bot Detection** | Kết quả từ sanity check |

## 🔧 Troubleshooting

### Lỗi: "Playwright not installed"
```bash
playwright install
```

### Lỗi: "Proxy connection failed"
- Kiểm tra proxy có hoạt động không
- Thử format khác: `http://`, `https://`, `socks5://`

### Lỗi: "Element not found"
- Google có thể đã thay đổi UI
- Check selector trong `modules/account_generator.py`

## 📚 Tài liệu tham khảo

- [Playwright Documentation](https://playwright.dev/python/)
- [Browser Fingerprinting](https://pixelscan.net/)
- [reCAPTCHA Documentation](https://developers.google.com/recaptcha)

## 🤝 Đóng góp

Mọi đóng góp đều được chào đón! Pull requests, bug reports, suggestions.

## 📄 License

MIT License - Tự do sử dụng cho mục đích nghiên cứu và học tập.

---

**Disclaimer**: Tác giả không chịu trách nhiệm về việc sử dụng code này cho mục đích vi phạm điều khoản dịch vụ hoặc pháp luật.
