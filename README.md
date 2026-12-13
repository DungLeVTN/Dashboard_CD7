# Dashboard_CD7 – Dashboard XLDV-Fiber

Dashboard quản trị giám sát xử lý dịch vụ Fiber (XLDV-Fiber): tỷ lệ xử lý đúng hạn, tồn quá hạn, thời gian xử lý, nguyên nhân sự cố, lỗi thiết bị đầu cuối, biến động bất thường và xếp hạng 34 tỉnh/thành.

**Link xem:** https://dunglevtn.github.io/Dashboard_CD7/

| Tệp | Nội dung |
|---|---|
| `index.html` | Dashboard (trang chính): nhập Excel, cộng dồn dữ liệu, trợ lý tra cứu (AI hoặc offline), Báo cáo AI, mục Hướng dẫn sử dụng |
| `ai-config.js` | Cấu hình AI phía trang: bật/tắt, địa chỉ máy chủ trung gian. **Không chứa khóa API** |
| `api/ai.js` | Máy chủ trung gian AI (hàm serverless Vercel): giữ khóa API, chuyển yêu cầu sang nhà cung cấp AI |
| `du-lieu/tong-hop.json.gz` | Dữ liệu chung, trang tự đọc khi mở (cập nhật hằng ngày) |
| `dashboard_web.html` | Bản web rút gọn: https://dunglevtn.github.io/Dashboard_CD7/dashboard_web.html |
| `Form_nhap_XLDV_Fiber.xlsx` | Form mẫu nhập liệu (có sheet Hướng dẫn, Danh mục tỉnh, Mã phân loại KH) |

Dữ liệu mẫu nhúng sẵn (báo cáo 26/11/2026) **đã được ẩn danh**: mã thuê bao thay bằng mã ngẫu nhiên, cột Ghi chú và Lý do tồn để trống. Các chỉ số, biểu đồ, xếp hạng giữ nguyên.

## Dữ liệu đang đăng

`du-lieu/tong-hop.json.gz`: 544.006 phiếu XLDV Fiber, ngày báo hỏng chủ yếu T9–T11/2026, gộp từ 3 file (Fiber T9.10.11, KPSC full T10, KPSC T11 full). Đã lọc trùng theo ID báo hỏng (596.158 dòng → 544.006 phiếu; mỗi ID giữ bản đã hoàn thành có ngày hoàn thành muộn nhất, nếu bằng nhau thì bản từ file mới hơn). Đã bỏ các cột Mã thuê bao, Lý do tồn, Ghi chú, tên/email nhân viên, địa chỉ. Mã tỉnh theo danh mục 34 tỉnh mới (DLC trong file gốc đổi thành DLK – Đắk Lắk). Lưu ý: T9 chỉ có dữ liệu TP.HCM.

Dữ liệu lớn nên lần đầu mở trang mất vài giây để tải và tính (khoảng 6 giây xử lý trên máy tính, cộng thời gian tải 15 MB); lần sau trình duyệt dùng lại bản đã tải nếu dữ liệu chưa đổi. Nên xem trên máy tính bằng Chrome hoặc Edge.

## Cảnh báo và nhận xét tự động

Đầu trang có **Cảnh báo tự động** (tỉnh tụt hạng ≥ 5 bậc, tỷ lệ đúng hạn dưới mục tiêu, tồn quá hạn tăng đột biến) so với kỳ trước cùng độ dài. Mục Tổng quan có **Nhận xét tự động** về chỉ tiêu, xu hướng, xếp hạng, nguyên nhân chính, lỗi thiết bị đầu cuối. Trợ lý tra cứu trả lời thêm: cảnh báo, nhận xét, so sánh tỉnh, top tồn quá hạn, thời gian xử lý.

## Tìm nhanh theo từ khóa

Ô **Tìm nhanh** trên cùng (phím tắt `/`) gợi ý ngay khi gõ, có dấu hoặc không dấu:

- **Tỉnh/thành** (`ha noi`, `hn`, `sai gon`, `DLK`): xem hạng, tỷ lệ đúng hạn, tồn quá hạn; chọn để lọc theo tỉnh.
- **Chỉ tiêu** (`tỷ lệ đạt`, `ty le xu ly su co dat`, `tồn quá hạn`, `thời gian xử lý`, `quá hạn`): xem số liệu kỳ đang chọn, mở mục hoặc danh sách phiếu.
- **Nguyên nhân, nhóm nguyên nhân** (`treo`, `cáp quang`, `khách hàng`) và **thiết bị đầu cuối, chủng loại** (`modem`, `ONT`, `igate`): chọn để xem danh sách phiếu tương ứng trong Chi tiết phiếu.
- **Mục** trên menu, **mã phiếu** (ID báo hỏng), hoặc chuyển câu hỏi sang **Trợ lý tra cứu**.

Ô tìm trong **Chi tiết phiếu** lọc được theo nhiều từ cùng lúc: ID, mã báo hỏng, tỉnh, nguyên nhân, chủng loại, trạng thái (ví dụ `qua han HCM`, `treo HNI`).

## Tích hợp AI (trợ lý tra cứu và Báo cáo AI)

Mặc định AI đang **tắt**: trợ lý trả lời bằng bộ tra cứu offline, mục **Báo cáo AI** tạo bản nháp tự động từ số liệu (vẫn tải Word/PDF được).

Cách hoạt động:

```
Trang dashboard (GitHub Pages)  --số liệu tổng hợp-->  api/ai.js (Vercel, giữ khóa)  -->  Nhà cung cấp AI
      ^  chạy công cụ số liệu tại trình duyệt  <--yêu cầu gọi công cụ / câu trả lời--
```

- Trang công khai nên **không được đặt khóa API trong `index.html` hay `ai-config.js`**. Khóa chỉ đặt ở biến môi trường của máy chủ trung gian.
- AI chỉ nhận số liệu tổng hợp theo tỉnh/ngày/nguyên nhân/chủng loại. Không gửi mã phiếu, mã thuê bao, ghi chú, lý do tồn. Chức năng tra cứu từng phiếu không mở cho AI (danh sách công cụ được lọc ở cả trang và máy chủ).
- **Báo cáo AI** theo bố cục `Mẫu báo cáo.docx`: 3.2.1 Kết quả xử lý (bảng chỉ tiêu, biểu đồ thời gian xử lý TB theo ngày), 3.2.2 Nguyên nhân XLDV FiberVNN và phương án (a nhóm nguyên nhân theo HNI/HCM/ĐNG và toàn quốc, b thiết bị đầu cuối, c độ chính xác dữ liệu đóng phiếu), 3.2.3 Xếp hạng 34 tỉnh, 3.2.4 Đánh giá và kiến nghị, Phụ lục biểu đồ C1–C4. Tải về dạng Word `.docx` (A4, Times New Roman 12, tiêu đề bảng nền xanh đậm, số trang giữa chân trang) hoặc in PDF. Bảng, biểu đồ tính từ số liệu; AI chỉ viết phần nhận xét theo các mã `@@TONG_QUAN`, `@@NGUYEN_NHAN`, `@@THIET_BI`, `@@DO_CHINH_XAC`, `@@XEP_HANG`, `@@KIEN_NGHI`.
- Trợ lý tra cứu là một **AI agent**: AI chọn công cụ (`kpi_summary`, `province_ranking`, `daily_trend`, `top_causes`, `terminal_device_stats`, `assessment`, `alerts_and_notes`, `compare_provinces`, `dataset_info`), trang chạy công cụ trên dữ liệu đang nạp rồi gửi kết quả lại, tối đa 6 lượt mỗi câu hỏi. AI lỗi thì tự quay về trả lời offline.

Các bước bật AI:

1. **Máy chủ trung gian.** Repo đã nối Vercel, thư mục `api/` tự thành đường dẫn `https://<tên-dự-án>.vercel.app/api/ai`. Vào Vercel → Project → Settings → Environment Variables, thêm:

   | Biến | Giá trị |
   |---|---|
   | `AI_PROVIDER` | `custom` (adapter điền ở bước 2); để `mock` nếu chỉ muốn thử |
   | `AI_API_URL` | Địa chỉ API của nhà cung cấp AI |
   | `AI_API_KEY` | Khóa API |
   | `AI_MODEL` | Tên mô hình |
   | `AI_ALLOWED_ORIGINS` | `https://dunglevtn.github.io` (thêm địa chỉ khác nếu cần, cách nhau dấu phẩy) |
   | `AI_RATE_PER_MIN` | Số lượt gọi tối đa mỗi phút cho một IP (mặc định 20) |
   | `AI_MAX_TOKENS` | Độ dài trả lời tối đa (mặc định 4000) |

2. **Adapter.** Trong `api/ai.js`, hàm `ADAPTERS.custom` có 3 chỗ đánh dấu `TODO`: đổi tin nhắn và công cụ sang định dạng của nhà cung cấp, gọi API với header xác thực đúng, đọc câu trả lời về dạng `{ text, tool_calls }`. Lời dặn hệ thống (phạm vi trả lời, văn phong báo cáo) nằm ở biến `SYSTEM` trong cùng tệp.
3. **Trang.** Sửa `ai-config.js`: `enabled: true`, `endpoint` là địa chỉ ở bước 1, `model` là tên hiển thị. Commit lên `main`, GitHub Pages cập nhật sau 1–2 phút.
4. Thử: mở trang, hỏi trợ lý “Tỉnh nào tụt hạng?”; cuối câu trả lời có dòng “Nguồn: … · AI (tên mô hình)”. Vào **Báo cáo AI**, chọn Tuần, bấm **Tạo báo cáo**.

Thử giao diện khi chưa có AI: đặt `enabled: true, provider: 'mock'` trong `ai-config.js` (AI giả lập ngay trong trình duyệt), hoặc để `AI_PROVIDER=mock` trên Vercel (giả lập ở máy chủ).

Lưu ý chi phí: ai có link đều dùng được AI qua máy chủ trung gian, chi phí tính vào khóa của người cấu hình. `AI_ALLOWED_ORIGINS` và `AI_RATE_PER_MIN` hạn chế lạm dụng nhưng không chặn tuyệt đối; nên đặt hạn mức chi tiêu ở phía nhà cung cấp AI.

## Cập nhật hằng ngày

1. Mở link dashboard, chờ nạp xong dữ liệu chung, bấm **Nhập Excel** và chọn báo cáo XLDV chi tiết trong ngày (đúng cột như `Form_nhap_XLDV_Fiber.xlsx`). Số liệu được cộng dồn, trùng ID báo hỏng thì bản mới thay bản cũ.
2. Kiểm tra số liệu, bấm **Xuất dữ liệu web**. Trình duyệt tải về `tong-hop.json.gz`.
3. Vào thư mục [`du-lieu`](du-lieu) của repo → **Add file → Upload files** → kéo thả `tong-hop.json.gz` → **Commit changes** (ghi đè tệp cũ).
4. Sau 1–2 phút, ai mở link cũng thấy số liệu mới (Ctrl+F5 nếu chưa thấy).

Nên bấm **Xuất Excel tổng** định kỳ để sao lưu dạng Excel. Hướng dẫn chi tiết có ở mục **Hướng dẫn sử dụng** trong menu bên trái.

## Lưu ý bảo mật

Repo và GitHub Pages đang **công khai**: ai có link đều xem được, kể cả dữ liệu từng dòng nhúng trong tệp HTML. Tệp trong `du-lieu` chứa dữ liệu từng phiếu, gồm mã thuê bao và ghi chú. Trước khi tải lên, hãy xóa hoặc thay giá trị các cột **Mã thuê bao (F)**, **Lý do tồn (M)**, **Ghi chú (Q)** trong file Excel. Lịch sử commit trên GitHub giữ lại mọi bản cũ, nên tệp đã đẩy lên thì coi như đã công khai.
