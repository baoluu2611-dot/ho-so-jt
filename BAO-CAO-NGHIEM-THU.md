# BÁO CÁO NGHIỆM THU — WEB HỒ SƠ HỢP ĐỒNG J&T

Nhánh phát triển: `claude/check-ai-usage-optimizer-oe4vdn` · Điểm quay lại trước khi sửa: `34a3d42`
**Chưa merge main, chưa deploy production.**

---

## A. RÀ SOÁT 28 QUYẾT ĐỊNH OWNER

| # | OWNER chốt | Web trước đây | Đã sửa thành | Kết quả kiểm thử | Còn thiếu |
|---|---|---|---|---|---|
| 1 | Xin giá khi giá ≤17.000đ | Mốc "dưới 19.000đ" | Đúng ≤17.000đ | Thực tế: 16.999 / 17.000 phải xin, 17.001 không | — |
| 2 | Mốc kg đầu từ 3kg trở lên | "trên 2kg" | Đúng ≥3kg | Thực tế: 2kg không xin, 3kg phải xin | — |
| 3 | Có nhiều mốc kg | Có | Giữ, đổi theo cách nhập mới | Thực tế trên giao diện | — |
| 4 | Phí khai giá dưới 0,5% | Ghi "phí bảo hiểm" | Đổi đúng chữ "phí khai giá" | Thực tế | — |
| 5 | Khách cũ dưới 50 đơn/ngày | Có | Giữ | Mô phỏng | — |
| 6 | Khách cũ ngừng gửi ≥2 tháng | Có | Giữ | Mô phỏng | — |
| 7 | Khách cũ xin giảm giá | Có | Giữ, sửa lại câu chữ | Mô phỏng | — |
| 8 | 2 tuyến <22.000đ và <1.500 đơn/tháng: chỉ cảnh báo | Chưa có | Có, chỉ cảnh báo, không chặn | Mô phỏng | — |
| 9 | Giá ≤17.000đ bắt buộc ảnh giá đối thủ đi tỉnh | Mốc <19.000đ | Đúng ≤17.000đ | Thực tế | — |
| 10 | Ảnh phải thấy thông tin người gửi | Chưa nhắc | Có nhắc + ô tick xác nhận | Thực tế | — |
| 11 | Ảnh sản lượng đối thủ khi giá thấp, sản lượng thấp | Chưa có | Nhắc Sale, không tự đặt ngưỡng mới | Mô phỏng | — |
| 12 | Giá ≤18.000đ cần hình PIC/trưởng nhóm | Chưa có | Có | Thực tế: 18.000 cần, 18.001 không | — |
| 13 | Cho nợ hình PIC khi PIC nghỉ/công tác | Chưa có | Tick + bắt ghi lý do, hồ sơ ghi rõ còn nợ | Thực tế | — |
| 14 | Mọi khách cần ảnh sản phẩm thật | Chỉ khi giá thấp | Mọi khách + ô tick "ảnh thật" | Thực tế | — |
| 15 | Giá tuyến tỉnh ≤23.000đ cần ảnh có định vị | Chưa có | Có | Thực tế: 22.000/23.000 cần, 23.001 không | — |
| 16 | Luôn cần hình tin nhắn với khách | Có | Giữ | Thực tế | — |
| 17 | HKD bắt buộc ký giấy | Chỉ gợi ý | Tự chọn ký giấy, khóa ký điện tử, nhắc 3 bản bút xanh | Thực tế | — |
| 18 | Cảnh báo chủ tài khoản khác tên, giữ quy định VietinBank/Sacombank | Có | Giữ nguyên | Mô phỏng | — |
| 19 | Công ty 2 người đại diện: hỏi và tải điều lệ | Chưa có | Có | Thực tế (khối giấy tờ pháp lý) | — |
| 20 | Người ký ủy quyền / chi nhánh: tải giấy ủy quyền | Chưa có | Có, tách rõ chi nhánh và địa điểm kinh doanh | Mô phỏng | — |
| 21 | Chặn <18 tuổi, CCCD hết hạn, ngày sinh phải hợp lệ; áp cả cho phụ lục | Thiếu ngày sinh lọt qua | Chặn trống, chặn ngày không có thật, chặn <18, phụ lục cũng kiểm CCCD | Thực tế (4 ca) | — |
| 22 | Chặn làm phụ lục khi hợp đồng quá hạn, cả giao diện lẫn bộ tạo file | Chỉ báo đỏ, không chặn | Chặn cả hai nơi; tính 12 tháng theo lịch, giờ VN | Thực tế + mô phỏng (6 ca ngày biên) | — |
| 23 | PLC nhiều mốc kg, giữ nguyên định dạng mẫu | Chặn, không làm được | Nhân bản dòng bảng cước, giữ nguyên định dạng, chữ đen | Thực tế + đối chiếu PDF | Cần Team HĐ xác nhận bản mẫu |
| 24 | Sale chỉ nhập phần thay đổi; PLC xuất đủ cả giá và phí | Có | Giữ; thêm chép sẵn bảng giá đang áp dụng | Thực tế | — |
| 25 | Giữ quy trình OA, không tích hợp thêm | — | Không đụng tới | — | — |
| 26 | PLA/PLB nhắc lấy phiếu OA cũ | Chưa có | Có nhắc | Thực tế | — |
| 27 | Chứng từ nợ: tick, ghi lý do, ghi rõ danh sách còn nợ | Chưa có | Có; gửi kèm hồ sơ lên bảng theo dõi | Thực tế | — |
| 28 | PIC duyệt ngoại lệ | Chưa có | Phần web đã xong; phần duyệt cần sửa Apps Script | — | **Chờ OWNER duyệt phương án** (xem `PHUONG-AN-PIC-DUYET-NGOAI-LE.md`) |

### 7 lỗi ChatGPT nêu

| # | Lỗi | Nguyên nhân gốc | Trạng thái |
|---|---|---|---|
| 1 | PLC làm mất bậc giá | Chỗ đọc/ghi bảng giá chỉ hiểu được 1 bậc | Đã sửa, có ca kiểm thử riêng |
| 2 | Nhập 2,5kg thành 25kg | Dùng chung cách đọc số tiền cho số kg | Đã tách; hồ sơ mới chỉ nhận kg nguyên, hồ sơ cũ kg lẻ giữ nguyên |
| 3 | Chọn nhiều bậc mà thiếu dữ liệu vẫn xuất | Không kiểm tra đủ | Đã chặn ở cả giao diện lẫn bộ tạo file |
| 4 | Ngày sinh trống lọt kiểm tra tuổi | Không kiểm ô trống | Đã chặn, thêm kiểm ngày không có thật |
| 5 | Bộ tự kiểm lấy nhầm phiếu OA khi kiểm chữ ký | Lấy file đầu tiên trong thư mục | Đã kiểm đúng từng phụ lục |
| 6 | 9 lỗi kỹ thuật trong báo cáo kiểm kê | — | Đã rà, cả 9 bản sửa còn nguyên |
| 7 | Bỏ file tạm khỏi Git | — | Đã bỏ, đã có quy tắc bỏ qua |

---

## B. KẾT QUẢ KIỂM THỬ

**Đã kiểm thử thực tế** (chạy thật, mở file ra đối chiếu):

- Bộ tự kiểm: **36 ca, đạt hết**, chạy 2 lượt (bộ tạo file gốc và bộ tạo file có đủ bản vá như trên web thật).
- Thao tác trên giao diện tab hợp đồng: **38 mục, đạt hết**, không có lỗi chương trình.
- Thao tác trên giao diện tab phụ lục: **19 mục, đạt hết**, không có lỗi chương trình.
- Đọc bảng giá do các bản web cũ ghi ra: **4 kiểu, đạt hết**.
- Rà 12 file Word đã tạo: không còn ô mẫu chưa điền, không mất dấu tiếng Việt, số trang đúng bằng mẫu (hợp đồng 17 trang, phiếu OA 2 trang) — không tràn, không phình.
- Đối chiếu trực quan trên PDF: bảng cước hợp đồng 3 mốc và Phụ lục C 2 mốc đúng số, đúng nhãn dòng, chữ đen, giữ nguyên các dòng trống chừa sẵn và mọi nội dung cố định.
- Đối chiếu dữ liệu: mọi ô thông tin khách trong file tạo mã đều có mặt đúng trên hợp đồng và phiếu OA. Các ô không xuất hiện đều là thông tin nội bộ (Sale, bưu cục, phân loại khách) hoặc được ghi theo cách khác trên hợp đồng (ngày ghi dd/mm/yyyy, phí khai giá ghi bằng chữ, bảng giá ghi thành bảng).

**Đã kiểm thử mô phỏng** (chạy bằng dữ liệu giả ở phần tính toán, chưa bấm tay trên giao diện): khách cũ đi ít / ngừng gửi / xin giảm giá, cảnh báo sản lượng thấp, quy định ngân hàng, giấy ủy quyền.

**Chưa kiểm thử được:**

- Luồng gửi hồ sơ lên Google Sheet và phần duyệt: môi trường kiểm thử chặn kết nối tới Google Apps Script.
- OCR, lịch sử hồ sơ, Team 6, email, thanh toán, phân quyền: không nằm trong phạm vi sửa lần này, không đụng tới.
- Phụ lục nối tiếp PLA.1 / PLA.2: đã kiểm bằng bộ tự kiểm, chưa bấm tay trên giao diện.

---

## C. TRẢ LỜI 6 CÂU HỎI CỦA OWNER

**1. Sale làm được thêm gì?**
Làm được hợp đồng và phụ lục cho khách có nhiều mốc kg (trước đây bị chặn, phải nhờ Team HĐ làm tay). Sửa giá bằng phụ lục C mà không sợ mất các mốc còn lại. Xin nợ hình PIC khi PIC đi công tác thay vì phải chờ.

**2. Lỗi nào khiến hồ sơ bị trả về đã xử lý?**
Mất mốc giá khi làm phụ lục; nhập 2,5kg thành 25kg; thiếu ngày sinh; CCCD hết hạn; làm phụ lục cho hợp đồng đã hết hiệu lực; thiếu ảnh minh chứng theo mức giá; HKD ký điện tử; phụ lục C in chữ đỏ.

**3. Thao tác thủ công nào đã loại bỏ?**
Tự gõ lại bảng giá cũ khi làm phụ lục (web chép sẵn, chỉ sửa chỗ cần). Tự nhớ mức giá nào cần ảnh gì. Tự tính ngày hết hiệu lực hợp đồng. Tự sửa màu chữ và thêm dòng bảng cước trong Word.

**4. Còn lỗi hoặc rủi ro gì?**
- Phần PIC duyệt ngoại lệ chưa làm được, vì nằm ở Google Apps Script ngoài web này. Đã có phương án riêng, chờ OWNER duyệt.
- Luồng gửi lên Google Sheet chưa kiểm thử được trong môi trường này.
- Bản mẫu Phụ lục C nhiều mốc cần Team HĐ xác nhận trước khi áp dụng chính thức.
- Mức "sản lượng đối thủ thấp" ở quyết định 11 chỉ nhắc Sale, chưa có ngưỡng cụ thể vì tài liệu không quy định.

**5. Web đủ điều kiện dùng chưa?**
Đủ điều kiện để OWNER và ChatGPT nghiệm thu độc lập trên nhánh phát triển. Chưa nên deploy production cho tới khi Team HĐ xác nhận bản mẫu Phụ lục C nhiều mốc và OWNER quyết phần PIC duyệt.

**6. OWNER cần quyết gì?**
1. Duyệt bản mẫu Phụ lục C nhiều mốc với Team HĐ.
2. Duyệt hay không phương án PIC duyệt ngoại lệ (cần sửa Apps Script).
3. Có đặt ngưỡng cụ thể cho "sản lượng đối thủ thấp" hay giữ mức chỉ nhắc Sale.

---

## D. QUAY LẠI BẢN CŨ

Nếu cần bỏ toàn bộ đợt sửa này: quay về mốc `34a3d42` trên nhánh phát triển. Nhánh `main` không bị
đụng tới, bản đang chạy cho Sale không thay đổi.
