# Hướng dẫn sử dụng SMS Service để tự động bypass phone verification

## 3 cách để né phone verification:

### ✅ Cách 1: SMS-Activate API (RECOMMENDED - Tự động 100%)

1. **Đăng ký tài khoản SMS-Activate:**
   - Truy cập: https://sms-activate.org/
   - Đăng ký tài khoản
   - Nạp tiền (tối thiểu $1, mỗi số Google ~$0.10-0.20)

2. **Lấy API Key:**
   - Vào: https://sms-activate.org/en/api2
   - Copy API key của bạn

3. **Cấu hình bot:**
   ```bash
   # Tạo file .env
   cp .env.example .env
   
   # Thêm API key vào file .env
   SMS_ACTIVATE_API_KEY=your_api_key_here
   ```

4. **Chạy bot:**
   ```bash
   # Bot sẽ tự động:
   # - Request số điện thoại từ SMS-Activate
   # - Nhập số vào Gmail
   # - Đợi SMS code (max 2 phút)
   # - Nhập code tự động
   # - Verify thành công!
   
   python main.py --mode single
   ```

**Chi phí:**
- Russia: ~$0.10/số
- Indonesia: ~$0.05/số (RẺ NHẤT)
- Nigeria: ~$0.15/số
- Bangladesh: ~$0.08/số

### ✅ Cách 2: Chọn username từ Google suggestions (MIỄN PHÍ)

Bot đã được cập nhật để:
1. Kiểm tra xem Google có suggest usernames không
2. Nếu có → Click vào suggestion (Google trust hơn)
3. Nếu không → Tự generate username như cũ

**Lợi ích:** 
- Google trust account hơn khi dùng suggestion
- Có thể giảm tỷ lệ bị yêu cầu phone verification
- MIỄN PHÍ

**Code tự động:**
```python
# Bot tự động tìm và click vào username suggestions
suggestion_selectors = [
    "button[data-is-username='true']",
    "div[role='button']:has-text('@gmail.com')",
    ".VfPpkd-StrnGf-rymPhb"
]
```

### ⚠️ Cách 3: Recovery Email (Thử nghiệm)

Trong một số trường hợp, Google cho phép dùng recovery email thay vì phone:
- Bot sẽ tự động tìm option "Use email instead"
- Nhập email recovery
- Verify qua email

**Lưu ý:** Không phải lúc nào Google cũng cho option này.

## Workflow tự động khi bot chạy:

```
1. Điền first name, last name ✅
2. Điền birthday, gender ✅
3. Username page:
   → TRY 1: Tìm username suggestions từ Google
   → TRY 2: Nếu không có, tự generate username
4. Điền password ✅
5. Phone verification page:
   → TRY 1: Tìm nút "Skip"
   → TRY 2: Nếu có SMS_ACTIVATE_API_KEY:
      - Lấy số điện thoại
      - Nhập số
      - Đợi SMS code
      - Nhập code
      - ✅ DONE!
   → TRY 3: Nếu không có API key:
      - Log warning
      - Dừng lại chờ user nhập manual
```

## Test SMS Service riêng:

```python
from modules.sms_service import SMSService

# Test connection
sms = SMSService(api_key="your_key")

# Get phone number
phone_data = sms.get_number(service="go", country="6")  # Indonesia
print(f"Phone: {phone_data['phone_number']}")

# Wait for SMS (max 2 minutes)
code = sms.get_sms_code(phone_data['activation_id'], max_wait=120)
print(f"Code: {code}")
```

## Logs khi chạy:

```
22:30:00 - SMS service enabled for automatic phone verification
22:30:30 - Phone verification page detected
22:30:30 - Attempting automatic phone verification with SMS service...
22:30:32 - Got phone number: +6287812345678
22:30:32 - Filled phone number: +6287812345678
22:30:32 - Sent phone verification request
22:30:35 - Waiting for SMS code...
22:30:45 - Received SMS code: 123456
22:30:45 - Filled SMS verification code
22:30:45 - Clicked Verify
22:30:48 - ✅ Phone verification successful!
```

## Troubleshooting:

**"Could not get phone number from SMS service":**
- Kiểm tra API key đúng chưa
- Kiểm tra balance (nạp tiền)
- Thử đổi country code (6=Indonesia, 0=Russia)

**"Did not receive SMS code":**
- SMS có thể delay 1-2 phút
- Thử lại với số khác
- Kiểm tra service="go" (Google) đúng không

**"SMS service error":**
- Kiểm tra internet connection
- Kiểm tra firewall không block sms-activate.org
- Kiểm tra API key hợp lệ

## Cost Optimization:

Để tiết kiệm chi phí:
1. Dùng country="6" (Indonesia) - RẺ NHẤT $0.05/số
2. Batch mode: Mua nhiều số cùng lúc có discount
3. Test kỹ với --mode single trước khi chạy batch
4. Monitor balance: https://sms-activate.org/en/profile

## Alternative Services:

Nếu SMS-Activate không hoạt động, có thể thử:
- 5SIM.net (tương tự SMS-Activate)
- GetSMSCode.com
- OnlineSIM.ru
- SMS-Man.com

Tất cả đều có API tương tự, chỉ cần đổi base_url trong `modules/sms_service.py`
