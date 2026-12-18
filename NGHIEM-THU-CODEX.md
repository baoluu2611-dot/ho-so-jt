# Kiểm tra hồ sơ J&T · 18/12/2026

Bản thử tiếp nối 639073c. Đọc kèm bảng 28 mục trong BAO-CAO-NGHIEM-THU.md. Chưa phát hành.

## Các điểm cần biết trước khi cho Sale dùng

- Mục 23–24. Đã thử PLC từ 2 kg 16.000đ sang thêm bậc 3 kg 17.000đ, sau đó cộng 5.000đ/kg. Team HĐ cần duyệt bố cục thêm dòng.
- Mục 22. Mẫu Excel của PKD có công thức BC = BB + 364. Word ghi 12 tháng. Ví dụ ngày đầu 01/03/2023, Excel kết thúc 28/02/2024 còn ngày cuối theo web là 29/02/2024. Giữ cách tính từng nguồn, cảnh báo khi ngày kết thúc trong Excel khác web. Chờ PKD xác nhận.
- Mục 11. Giữ nhắc minh chứng sản lượng theo quy tắc hiện có. Chưa đặt thêm ngưỡng chặn.
- Mục 27–28. Giao diện hiển thị khoản nợ sau khi gửi. Gửi trường no_chung_tu chưa chứng minh Sheet đã lưu hoặc PIC đã duyệt. Chưa tìm thấy backend Apps Script trong mã được kiểm tra. Cần kiểm tra trên môi trường thử riêng trước khi phát hành.
- Trường hợp hai tuyến không dùng cùng mốc hoặc giá mỗi kg tăng thêm khác nhau, web không tự chọn giá một tuyến cho tuyến kia. Đối chiếu lại bảng gốc với Team HĐ.
- PDF và Word dùng để đối chiếu. Chỉ file tạo mã cập nhật gần nhất mới cung cấp dữ liệu kế thừa. Giá cũ thiếu hoặc sai cấu trúc phải kiểm tra lại trước khi xuất.

## Kết quả độc lập

1. python tools/selftest.py đạt 37 ca mỗi lượt, hai lượt gồm bộ tạo file và bộ tạo file áp các bản vá trên web. Bản cũ kiểm thử mốc lẻ mới như ca hợp lệ. Đã đổi sang chặn nhập mới, giữ khả năng đọc mốc cũ.
2. node tools/check_prices.cjs đạt ở UTC, Asia/Ho_Chi_Minh và America/New_York. Chạy hàm JavaScript của trang với dữ liệu giả, gồm kết quả OCR mô phỏng, không dùng dịch vụ OCR.
3. Tạo Excel dữ liệu giả từ mẫu trong bundle cũ của main, đọc nối tiếp PLA, PLA.1, PLA.2, PLB, PLC cho cả ba loại khách. Kiểm tra lịch sử, số điện thoại sửa lần cuối và giá mới. Chưa dùng hồ sơ thật.
4. python tools/mau_nghiem_thu.py với thư mục tạm mới tạo 6 bộ. Xuất 12 Word sang PDF bằng LibreOffice. Kiểm tra màu chữ cả 12 PDF và xem trang đầu PLC. Chưa đối chiếu bằng Microsoft Word trên máy Sale.
5. Hai kịch bản Playwright trước đây trỏ vào thư mục tạm riêng của Claude. Chạy python tools/mau_e2e.py rồi đặt JT_FIXTURES theo dòng cuối để tạo dữ liệu giả. Chỉ thử với cấu hình dịch vụ thử nghiệm. Đã kiểm cú pháp, chưa chạy trình duyệt trong phiên Codex do thiếu Chromium. Các số 38 và 19 trong báo cáo trước là kết quả Claude.
6. Chưa nghiệm thu gửi Sheet, quyền PIC, OCR thật, email, thanh toán, Team 6. Không dùng endpoint thật để gửi hồ sơ.
