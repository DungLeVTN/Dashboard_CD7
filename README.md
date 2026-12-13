# Dashboard_CD7 – Dashboard XLDV-Fiber

Dashboard quản trị giám sát xử lý dịch vụ Fiber (XLDV-Fiber): tỷ lệ xử lý đúng hạn, tồn quá hạn, thời gian xử lý, nguyên nhân sự cố, lỗi thiết bị đầu cuối, biến động bất thường và xếp hạng 34 tỉnh/thành.

**Link xem:** https://dunglevtn.github.io/Dashboard_CD7/

| Tệp | Nội dung |
|---|---|
| `index.html` | Dashboard (trang chính): nhập Excel, cộng dồn dữ liệu, trợ lý hỏi đáp offline, mục Hướng dẫn sử dụng |
| `du-lieu/tong-hop.xlsx` | Dữ liệu chung, trang tự đọc khi mở (tải lên hằng ngày) |
| `dashboard_web.html` | Bản web rút gọn: https://dunglevtn.github.io/Dashboard_CD7/dashboard_web.html |
| `Form_nhap_XLDV_Fiber.xlsx` | Form mẫu nhập liệu (có sheet Hướng dẫn, Danh mục tỉnh, Mã phân loại KH) |

Dữ liệu mẫu nhúng sẵn (báo cáo 26/11/2026) **đã được ẩn danh**: mã thuê bao thay bằng mã ngẫu nhiên, cột Ghi chú và Lý do tồn để trống. Các chỉ số, biểu đồ, xếp hạng giữ nguyên.

## Cập nhật hằng ngày

1. Mở link dashboard, bấm **Nhập Excel** và chọn báo cáo XLDV chi tiết trong ngày (đúng cột như `Form_nhap_XLDV_Fiber.xlsx`). Số liệu được cộng dồn vào file tổng và lưu trong trình duyệt của máy đang dùng.
2. Kiểm tra số liệu, bấm **Xuất Excel tổng**. Trình duyệt tải về `XLDV_Fiber_TONG_HOP_ddmmyyyy.xlsx`.
3. Đổi tên tệp thành `tong-hop.xlsx`.
4. Vào thư mục [`du-lieu`](du-lieu) của repo → **Add file → Upload files** → kéo thả `tong-hop.xlsx` → **Commit changes** (ghi đè tệp cũ).
5. Sau 1–2 phút, ai mở link cũng thấy số liệu mới (Ctrl+F5 nếu chưa thấy).

Khi mở trang, dashboard tự đọc `du-lieu/tong-hop.xlsx`; nếu máy đang dùng có dữ liệu cộng dồn mới hơn thì dùng bản trong máy. Hướng dẫn chi tiết có ở mục **Hướng dẫn sử dụng** trong menu bên trái của dashboard.

## Lưu ý bảo mật

Repo và GitHub Pages đang **công khai**: ai có link đều xem được, kể cả dữ liệu từng dòng nhúng trong tệp HTML. Tệp `tong-hop.xlsx` chứa nguyên dữ liệu từng dòng, gồm mã thuê bao và ghi chú. Trước khi tải lên, hãy xóa hoặc thay giá trị các cột **Mã thuê bao (F)**, **Lý do tồn (M)**, **Ghi chú (Q)** trong file Excel. Lịch sử commit trên GitHub giữ lại mọi bản cũ, nên tệp đã đẩy lên thì coi như đã công khai.
