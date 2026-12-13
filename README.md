# Dashboard_CD7 – Dashboard XLDV-Fiber

Dashboard quản trị giám sát xử lý dịch vụ Fiber (XLDV-Fiber): tỷ lệ xử lý đúng hạn, tồn quá hạn, thời gian xử lý, nguyên nhân sự cố, lỗi thiết bị đầu cuối, biến động bất thường và xếp hạng 34 tỉnh/thành.

| Link | Dành cho |
|---|---|
| https://dunglevtn.github.io/Dashboard_CD7/ | Người xem: trang có **mật khẩu**, nhập đúng mới thấy số liệu |
| https://dunglevtn.github.io/Dashboard_CD7/quan-tri.html | Người quản trị: nhập Excel, cộng dồn dữ liệu, xuất bản cho người xem |

| Tệp | Nội dung |
|---|---|
| `index.html` | Bản cho người xem, dữ liệu đã mã hóa bằng mật khẩu (AES-256) |
| `quan-tri.html` | Bản quản trị, chỉ chứa dữ liệu mẫu đã ẩn danh |
| `Form_nhap_XLDV_Fiber.xlsx` | Form mẫu nhập liệu (có sheet Hướng dẫn, Danh mục tỉnh, Mã phân loại KH) |

## Cập nhật hằng ngày

1. Mở trang quản trị, bấm **Nhập Excel** và chọn báo cáo XLDV chi tiết trong ngày (đúng cột như `Form_nhap_XLDV_Fiber.xlsx`). Dữ liệu được cộng dồn và lưu trong trình duyệt của máy đang dùng, không gửi lên mạng.
2. Gõ mật khẩu vào ô **Mật khẩu cho người xem** (ít nhất 6 ký tự), rồi bấm **Xuất HTML cho người xem**. Trình duyệt tải về tệp `XLDV_Fiber_Dashboard_ddmmyyyy.html` đã mã hóa.
3. Đổi tên tệp vừa tải thành `index.html`.
4. Vào repo trên GitHub → **Add file → Upload files** → kéo thả `index.html` → **Commit changes** (ghi đè tệp cũ).
5. Sau khoảng 1–2 phút, link người xem có số liệu mới. Người xem tải lại trang (Ctrl+F5) và nhập mật khẩu.

Nên **Xuất Excel tổng** định kỳ để sao lưu, vì dữ liệu cộng dồn chỉ nằm trong trình duyệt của máy quản trị.

## Lưu ý bảo mật

- Repo công khai, nhưng `index.html` chỉ chứa dữ liệu đã mã hóa: không có mật khẩu thì không đọc được, kể cả khi tải tệp về.
- Dùng cùng một mật khẩu mỗi ngày để người xem khỏi phải hỏi lại. Muốn đổi mật khẩu, chỉ cần xuất lại với mật khẩu mới; các bản cũ trong lịch sử repo vẫn mở được bằng mật khẩu cũ.
- Chọn mật khẩu dài (từ 10 ký tự, có chữ và số). Mật khẩu ngắn có thể bị dò.
- Gửi mật khẩu cho người xem qua kênh riêng, không ghi vào repo.
- Không tải tệp Excel dữ liệu thật hay tệp xuất chưa mã hóa lên repo.
