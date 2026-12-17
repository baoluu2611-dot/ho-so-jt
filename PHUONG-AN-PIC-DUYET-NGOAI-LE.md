# Phương án: PIC duyệt ngoại lệ (quyết định 28) — CHƯA TRIỂN KHAI, CHỜ OWNER

## Vì sao tách riêng

Yêu cầu 28 nói: *"Kiểm tra cơ chế duyệt hiện tại trước khi triển khai. Không giả lập quyền PIC
bằng checkbox phía Sale. Nếu cần thay đổi Apps Script/backend, tách riêng phương án và báo OWNER."*

Đã kiểm tra: toàn bộ phần duyệt nằm ở **Google Apps Script**, không nằm trong repo này.
Repo chỉ có trang web tĩnh (`index.html`), bộ tạo file Python (`src/`) và bộ mẫu (`tpl/`).
Trang web gọi Apps Script qua link trong `config.js` và chỉ nhận lại 3 thứ: `ok`, `phi`, `tu_duyet`.
Vì vậy **không thể làm PIC duyệt chỉ bằng sửa web** — làm vậy sẽ thành "giả lập quyền PIC
bằng checkbox phía Sale", đúng cái mà yêu cầu cấm.

## Phần đã làm được ngay trong web (không cần backend)

- Sale xin nợ hình PIC / trưởng nhóm khi PIC nghỉ hoặc đi công tác: tick ô ở cuối mục 8 và
  **bắt buộc ghi lý do**.
- Hồ sơ nợ chứng từ hiện khung đỏ "Hồ sơ còn nợ chứng từ: ... — lý do: ..." ngay trước khi gửi,
  và **không bao giờ báo là hồ sơ đã đủ chứng từ**.
- Danh sách chứng từ còn nợ được gửi kèm hồ sơ lên Google Sheet ở cột `no_chung_tu`
  (dạng `Tên chứng từ (lý do: ...)`), để người duyệt nhìn thấy ngay trên bảng theo dõi.

## Phần cần backend (chờ OWNER quyết)

Để PIC thật sự *duyệt* ngoại lệ, cần sửa Apps Script. Đề xuất mức nhỏ nhất:

1. **Danh sách PIC**: thêm 1 sheet `PIC` gồm mã nhân viên, họ tên, email, nhóm phụ trách.
2. **Trạng thái hồ sơ**: hồ sơ có chứng từ nợ vào trạng thái `CHỜ PIC DUYỆT` thay vì `ĐÃ GỬI`.
3. **Mail cho PIC**: Apps Script gửi mail cho PIC phụ trách nhóm của Sale, kèm link duyệt có
   token dùng một lần (không dùng checkbox trên web của Sale).
4. **Ghi nhận khi duyệt**: lưu đủ 4 thông tin theo yêu cầu 28 — *người duyệt, thời gian,
   lý do, điều kiện được duyệt* — vào các cột mới của sheet hồ sơ.
5. **Giới hạn cứng, PIC cũng không vượt được** (yêu cầu 28 ghi rõ): sai dữ liệu, CCCD hết hạn,
   chưa đủ 18 tuổi, hợp đồng hết hạn, làm mất mốc giá. Các lỗi này web đã chặn ở bước
   "Kiểm tra" nên hồ sơ không bao giờ tới được bước duyệt.

## Việc OWNER cần làm

- Xác nhận có làm bước 1–5 không.
- Nếu có: gửi quyền sửa Apps Script (hoặc file script) và danh sách PIC theo nhóm.

Chừng nào chưa làm, web vẫn chạy bình thường: hồ sơ nợ hình vẫn gửi được, nhưng ghi rõ còn nợ gì
và vì sao, để trưởng nhóm / Team HĐ tự quyết như hiện nay.
