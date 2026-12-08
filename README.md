# Hệ thống khảo sát chất lượng giảng dạy (Streamlit)
Đại học Bách khoa Hà Nội · Khoa Khoa học và Công nghệ giáo dục (đơn vị thí điểm đầu tiên)

## A. Chạy thử trên máy (không cần Google)
1. Cài Python, mở Terminal trong thư mục này.
2. `py -m pip install -r requirements.txt`
3. `py gen_secrets.py` rồi nhập mật khẩu (>= 10 ký tự). Chép dòng `password_hash = "..."`.
4. Tạo file `.streamlit/secrets.toml` chỉ gồm:
   ```
   [admin]
   password_hash = "..."   # dán vào đây
   ```
5. `py -m streamlit run app.py`, mở link hiện ra.
6. Vào "Khu vực quản lý" → đăng nhập → tab "Khảo sát" → để tick "Bắt đầu từ mẫu" → đặt Trạng thái "Đang mở" → Lưu.
7. Sang "Làm khảo sát", điền và gửi. Quay lại tab "Kết quả" để xem số liệu.
Ở chế độ này dữ liệu nằm trong file khao_sat_local.db (chỉ để thử).

## B. Dùng Google Sheets (dữ liệu thật, bền vững)
Thêm vào secrets.toml: `sheet_id`, `app_url` và mục `[gcp_service_account]` (xem secrets.toml.example).
App tự tạo 2 tab `khao_sat` và `tra_loi` trong file Sheet; không cần nhập tay.
Nhớ Share Sheet cho email Service Account với quyền Editor.

## C. Triển khai Streamlit Community Cloud
Đẩy code lên GitHub (không đẩy secrets.toml và *.db), tạo app từ repo, dán nội dung secrets vào Settings > Secrets.

## D. Checklist kiểm thử
Sinh viên: bỏ trống câu bắt buộc → báo lỗi và giữ đáp án; gửi đủ → báo thành công; F5 → dữ liệu vẫn có; khảo sát nháp/đóng/quá hạn → không hiện.
Quản lý: sai mật khẩu 5 lần → khóa 5 phút; đăng nhập đúng → thấy 3 tab; Làm mới; Kiểm tra kết nối; xuất CSV/XLSX; quét QR bằng điện thoại; chưa có dữ liệu → "Chưa có phản hồi hợp lệ".

## E. Giới hạn
- Ẩn danh: ô văn bản có thể tự lộ danh tính nếu sinh viên viết ra.
- 2FA, khóa đăng nhập và phiên hết hạn được kiểm tra trong app Streamlit, không phải hệ thống xác thực riêng.
- Chưa tính "tỷ lệ hoàn thành" vì app không ghi nhận lượt bắt đầu (để giữ ẩn danh).
