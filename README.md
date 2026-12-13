# Dashboard_CD7 – Dashboard XLDV-Fiber

Dashboard quản trị giám sát xử lý dịch vụ Fiber (XLDV-Fiber): tỷ lệ xử lý đúng hạn, tồn quá hạn, thời gian xử lý, nguyên nhân sự cố, lỗi thiết bị đầu cuối, biến động bất thường và xếp hạng 34 tỉnh/thành.

**Link xem:** https://dunglevtn.github.io/Dashboard_CD7/

| Tệp | Nội dung |
|---|---|
| `index.html` | Bản quản trị (trang chính): nhập Excel, cộng dồn dữ liệu, trợ lý hỏi đáp offline, xuất HTML cho người xem |
| `dashboard_web.html` | Bản web rút gọn: https://dunglevtn.github.io/Dashboard_CD7/dashboard_web.html |
| `Form_nhap_XLDV_Fiber.xlsx` | Form mẫu nhập liệu (có sheet Hướng dẫn, Danh mục tỉnh, Mã phân loại KH) |

Dữ liệu mẫu nhúng sẵn (báo cáo 26/11/2026) **đã được ẩn danh**: mã thuê bao thay bằng mã ngẫu nhiên, cột Ghi chú và Lý do tồn để trống. Các chỉ số, biểu đồ, xếp hạng giữ nguyên.

## Cập nhật hằng ngày

1. Mở link xem (hoặc tệp `index.html` trên máy), bấm **Nhập Excel** và chọn báo cáo XLDV chi tiết trong ngày (đúng cột như `Form_nhap_XLDV_Fiber.xlsx`). Dữ liệu được cộng dồn và lưu trong trình duyệt của máy đang dùng.
2. Kiểm tra số liệu, rồi bấm **Xuất HTML cho người xem**. Trình duyệt tải về tệp `XLDV_Fiber_Dashboard_ddmmyyyy.html` có sẵn toàn bộ dữ liệu.
3. Đổi tên tệp vừa tải thành `index.html`.
4. Vào repo trên GitHub → **Add file → Upload files** → kéo thả `index.html` → **Commit changes** (ghi đè tệp cũ).
5. Sau khoảng 1–2 phút, link xem tự hiển thị số liệu mới. Người xem chỉ cần tải lại trang (Ctrl+F5).

Nên **Xuất Excel tổng** định kỳ để sao lưu, vì dữ liệu cộng dồn chỉ nằm trong trình duyệt của máy quản trị.

## Lưu ý bảo mật

Repo và GitHub Pages đang **công khai**: ai có link đều xem được, kể cả dữ liệu từng dòng nhúng trong tệp HTML. Tệp xuất ra ở bước 2 chứa nguyên dữ liệu đã nhập, gồm mã thuê bao và ghi chú. Trước khi nhập Excel để xuất bản công khai, hãy xóa hoặc thay giá trị các cột **Mã thuê bao (F)**, **Lý do tồn (M)**, **Ghi chú (Q)** trong file Excel. Lịch sử commit trên GitHub giữ lại mọi bản cũ, nên tệp đã đẩy lên thì coi như đã công khai.
