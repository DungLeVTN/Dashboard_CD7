# Dashboard_CD7 – Dashboard XLDV-Fiber

Dashboard quản trị giám sát xử lý dịch vụ Fiber (XLDV-Fiber): tỷ lệ xử lý đúng hạn, tồn quá hạn, thời gian xử lý, nguyên nhân sự cố, lỗi thiết bị đầu cuối, biến động bất thường và xếp hạng 34 tỉnh/thành.

**Link xem:** https://dunglevtn.github.io/Dashboard_CD7/

| Tệp | Nội dung |
|---|---|
| `index.html` | Dashboard (trang chính): nhập Excel, cộng dồn dữ liệu, trợ lý hỏi đáp offline, mục Hướng dẫn sử dụng |
| `du-lieu/tong-hop.json.gz` | Dữ liệu chung, trang tự đọc khi mở (cập nhật hằng ngày) |
| `dashboard_web.html` | Bản web rút gọn: https://dunglevtn.github.io/Dashboard_CD7/dashboard_web.html |
| `Form_nhap_XLDV_Fiber.xlsx` | Form mẫu nhập liệu (có sheet Hướng dẫn, Danh mục tỉnh, Mã phân loại KH) |

Dữ liệu mẫu nhúng sẵn (báo cáo 26/11/2026) **đã được ẩn danh**: mã thuê bao thay bằng mã ngẫu nhiên, cột Ghi chú và Lý do tồn để trống. Các chỉ số, biểu đồ, xếp hạng giữ nguyên.

## Dữ liệu đang đăng

`du-lieu/tong-hop.json.gz`: 544.006 phiếu XLDV Fiber, ngày báo hỏng chủ yếu T9–T11/2026, gộp từ 3 file (Fiber T9.10.11, KPSC full T10, KPSC T11 full). Đã lọc trùng theo ID báo hỏng (596.158 dòng → 544.006 phiếu; mỗi ID giữ bản đã hoàn thành có ngày hoàn thành muộn nhất, nếu bằng nhau thì bản từ file mới hơn). Đã bỏ các cột Mã thuê bao, Lý do tồn, Ghi chú, tên/email nhân viên, địa chỉ. Mã tỉnh theo danh mục 34 tỉnh mới (DLC trong file gốc đổi thành DLK – Đắk Lắk). Lưu ý: T9 chỉ có dữ liệu TP.HCM.

Dữ liệu lớn nên lần đầu mở trang mất vài giây để tải và tính (khoảng 6 giây xử lý trên máy tính, cộng thời gian tải 15 MB); lần sau trình duyệt dùng lại bản đã tải nếu dữ liệu chưa đổi. Nên xem trên máy tính bằng Chrome hoặc Edge.

## Cảnh báo và nhận xét tự động

Đầu trang có **Cảnh báo tự động** (tỉnh tụt hạng ≥ 5 bậc, tỷ lệ đúng hạn dưới mục tiêu, tồn quá hạn tăng đột biến) so với kỳ trước cùng độ dài. Mục Tổng quan có **Nhận xét tự động** về chỉ tiêu, xu hướng, xếp hạng, nguyên nhân chính, lỗi thiết bị đầu cuối. Trợ lý tra cứu trả lời thêm: cảnh báo, nhận xét, so sánh tỉnh, top tồn quá hạn, thời gian xử lý.

## Cập nhật hằng ngày

1. Mở link dashboard, chờ nạp xong dữ liệu chung, bấm **Nhập Excel** và chọn báo cáo XLDV chi tiết trong ngày (đúng cột như `Form_nhap_XLDV_Fiber.xlsx`). Số liệu được cộng dồn, trùng ID báo hỏng thì bản mới thay bản cũ.
2. Kiểm tra số liệu, bấm **Xuất dữ liệu web**. Trình duyệt tải về `tong-hop.json.gz`.
3. Vào thư mục [`du-lieu`](du-lieu) của repo → **Add file → Upload files** → kéo thả `tong-hop.json.gz` → **Commit changes** (ghi đè tệp cũ).
4. Sau 1–2 phút, ai mở link cũng thấy số liệu mới (Ctrl+F5 nếu chưa thấy).

Nên bấm **Xuất Excel tổng** định kỳ để sao lưu dạng Excel. Hướng dẫn chi tiết có ở mục **Hướng dẫn sử dụng** trong menu bên trái.

## Lưu ý bảo mật

Repo và GitHub Pages đang **công khai**: ai có link đều xem được, kể cả dữ liệu từng dòng nhúng trong tệp HTML. Tệp trong `du-lieu` chứa dữ liệu từng phiếu, gồm mã thuê bao và ghi chú. Trước khi tải lên, hãy xóa hoặc thay giá trị các cột **Mã thuê bao (F)**, **Lý do tồn (M)**, **Ghi chú (Q)** trong file Excel. Lịch sử commit trên GitHub giữ lại mọi bản cũ, nên tệp đã đẩy lên thì coi như đã công khai.
