# Dashboard_CD7 – Dashboard XLDV-Fiber

Dashboard quản trị giám sát xử lý dịch vụ Fiber (XLDV-Fiber): tỷ lệ xử lý đúng hạn, tồn quá hạn, thời gian xử lý, nguyên nhân sự cố, lỗi thiết bị đầu cuối, biến động bất thường và xếp hạng 34 tỉnh/thành.

**Link xem:** https://dunglevtn.github.io/Dashboard_CD7/

| Tệp | Nội dung |
|---|---|
| `index.html` | Dashboard (trang chính): nhập Excel, cộng dồn dữ liệu, trợ lý tra cứu (AI hoặc offline), Báo cáo AI, mục Hướng dẫn sử dụng |
| `ai-config.js` | Cấu hình AI phía trang: bật/tắt, địa chỉ máy chủ trung gian. **Không chứa khóa API** |
| `api/ai.js` | Máy chủ trung gian AI (hàm serverless Vercel): giữ khóa API, chuyển yêu cầu sang nhà cung cấp AI |
| `api/thong-bao.js`, `api/du-lieu.js`, `api/quan-tri.js`, `api/_lib.js` | Máy chủ thông báo và cập nhật dữ liệu trên web (Vercel + Vercel Blob), đăng nhập quản trị |
| `may-chu-config.js` | Địa chỉ máy chủ Vercel cho thông báo và cập nhật dữ liệu. **Không chứa mật khẩu** |
| `quan-tri-web.js` | Giao diện chuông thông báo, hộp nổi, dải cảnh báo khẩn và hộp Quản trị trên trang |
| `vendor/vercel-blob-client.js` | Thư viện `@vercel/blob/client` đóng gói sẵn để trình duyệt tải tệp dữ liệu lớn thẳng lên kho Blob |
| `du-lieu/tong-hop.json.gz` | Dữ liệu chung, trang tự đọc khi mở (cập nhật hằng ngày) |
| `dashboard_web.html` | Bản web rút gọn: https://dunglevtn.github.io/Dashboard_CD7/dashboard_web.html |
| `Form_nhap_XLDV_Fiber.xlsx` | Form mẫu nhập liệu (có sheet Hướng dẫn, Danh mục tỉnh, Mã phân loại KH) |

Dữ liệu mẫu nhúng sẵn (báo cáo 26/11/2026) **đã được ẩn danh**: mã thuê bao thay bằng mã ngẫu nhiên, cột Ghi chú và Lý do tồn để trống. Các chỉ số, biểu đồ, xếp hạng giữ nguyên.

## Dữ liệu đang đăng

`du-lieu/tong-hop.json.gz`: 693.933 phiếu (đã loại 35 phiếu báo hỏng trước 01/01/2026) XLDV Fiber, ngày báo hỏng chủ yếu T9–T12/2026. Ngày dữ liệu 16/12/2026, số liệu đến 07:15 ngày 15/12: kỳ mặc định và so sánh tính đến hết 14/12; phiếu của sáng 15/12 vẫn được lưu để tính cảnh báo sắp đến hạn.

- **T9–T11**: gộp từ 3 file (Fiber T9.10.11, KPSC full T10, KPSC T11 full), lọc trùng theo ID báo hỏng (596.158 dòng → 544.006 phiếu; mỗi ID giữ bản đã hoàn thành có ngày hoàn thành muộn nhất, nếu bằng nhau thì bản từ file mới hơn). Lưu ý: T9 chỉ có dữ liệu TP.HCM.
- **T12 (01–13/12)**: 129.773 dòng từ file OneBSS (gồm 1.273 phiếu báo hỏng trước 01/12 của Hà Nội, TP.HCM, Đà Nẵng xử lý trong tháng 12; 481 phiếu trong số đó đã có trong T9–T11 nên thay bằng bản mới), gộp bằng `cong-cu/gop_onebss.py`. Cột "Đơn vị" theo 63 tỉnh cũ được quy về 34 tỉnh/thành (ví dụ Long An → TNH, Bình Dương → HCM). ID báo hỏng là số thứ tự riêng từng tỉnh: 8.585 phiếu OneBSS trùng số ID với phiếu khác tỉnh của T9–T11 (khác ngày báo hỏng, không phải trùng phiếu) nên được ghi ID dạng `<ID>_<Mã tỉnh>`. Nhóm nguyên nhân để trống ở nguồn IPCC được suy ra từ mã nguyên nhân. Hạng KH (CA/CB/DA/DB/DC) quy về một ID phân loại đại diện của nhóm; Tổng thời gian = Ngày hoàn thành − Ngày báo hỏng. File OneBSS không có Hẹn sửa từ và Mã báo hỏng.
- **Cập nhật đến 07:21 ngày 14/12**: file "Báo cáo OneBSS" gồm 3 sheet: *Bc vùng* (17.571 phiếu hoàn thành 12–14/12), *18001166* và *IPCC* (9.479 phiếu báo hỏng 13–14/12, cả phiếu còn tồn). khoảng 24 nghìn phiếu đã có được cập nhật trạng thái/ngày hoàn thành, 2.858 phiếu mới được thêm. File này có cả tên khách hàng, địa chỉ, điện thoại, tên nhân viên: tất cả đã bỏ, chỉ giữ các cột như trên.
- **Cập nhật đến 08:30 ngày 14/12**: bản lọc trùng `XLDV_LOC_TRUNG_14.12_0830` (01/12–14/12 08:30, 131.328 phiếu, cột `ID báo hỏng (BAOHONG_ID)`). Bỏ 806 phiếu dịch vụ DTCD, MYTV, IMS; 129.258 phiếu cập nhật, 1.163 phiếu mới, 47 phiếu trùng số ID khác tỉnh được tách ID.
- **Cập nhật đến 07:07 ngày 15/12**: bản `XLDV_LOC_TRUNG_HOAN_CHINH_15.12_0707` (20.856 phiếu, cột `ID báo hỏng (BAOHONG_ID)`, `Mã thuê bao (MA_TB)`, `Trạng thái báo hỏng`). Lọc trùng với dữ liệu đang có theo ID báo hỏng + Ngày báo hỏng: 4.206 phiếu đã có (3.709 phiếu đổi trạng thái/ngày hoàn thành), 16.649 phiếu mới (ngày báo hỏng 15/11–15/12, phần lớn 14/12; 4.367 phiếu TP.HCM 01–13/12 trạng thái *Đã nghiệm thu* chưa có ở các file trước), 707 phiếu trùng số ID khác tỉnh được tách ID, 1 phiếu báo hỏng năm 2018 bị loại.
- **Lưu ý T12**: phiếu báo hỏng trước 01/12 chỉ có trong file OneBSS cho Hà Nội, TP.HCM, Đà Nẵng. Ở các tỉnh khác, 4.479 phiếu tồn tại 01/12 chưa có thông tin hoàn thành trong tháng 12 và vẫn được tính là tồn, làm tỷ lệ đúng hạn T12 của các tỉnh này thấp hơn thực tế. Cần file OneBSS có các phiếu này để cập nhật.

Đã bỏ các cột Mã thuê bao, Lý do tồn, Ghi chú (chỉ giữ kết quả đối chiếu ghi chú – nguyên nhân, xem bên dưới), nội dung báo hỏng, tên/email nhân viên, đơn vị xử lý, địa chỉ. Mã tỉnh theo danh mục 34 tỉnh mới (DLC trong file gốc đổi thành DLK – Đắk Lắk).

Dữ liệu lớn nên lần đầu mở trang mất vài giây để tải và tính (khoảng 6 giây xử lý trên máy tính, cộng thời gian tải 18 MB); lần sau trình duyệt dùng lại bản đã tải nếu dữ liệu chưa đổi. Nên xem trên máy tính bằng Chrome hoặc Edge.

## Quy tắc cố định: chỉ tính phiếu báo hỏng từ 01/01/2026

Mọi chỉ tiêu trên dashboard (tiếp nhận, hoàn thành, tồn, tỷ lệ đúng hạn, thời gian xử lý TB, xếp hạng tỉnh, cảnh báo, trợ lý tra cứu, Báo cáo AI) **chỉ tính phiếu có Ngày báo hỏng từ 01/01/2026**. Phiếu báo hỏng trước mốc này bị loại ở hai chỗ để lần cập nhật nào cũng giữ đúng:

- `index.html`: hằng `DATA_FROM` trong bộ tính `XL`. Phiếu cũ bị loại ngay khi nạp (cả tệp chung lẫn file nhập bằng nút Nhập Excel), trang ghi cảnh báo số phiếu đã loại.
- `cong-cu/gop_onebss.py`: hằng `DATA_FROM`. Phiếu cũ không được ghi vào `du-lieu/tong-hop.json.gz`.

Đổi mốc thì sửa cả hai chỗ.

## Mục tiêu và xếp hạng tỉnh theo tháng

**Mục tiêu tỷ lệ xử lý đúng hạn: > 97%** (đúng 97% là chưa đạt). Mục tiêu này dùng chung cho cảnh báo, nhận xét tự động, đánh giá sơ bộ, bảng xếp hạng, đường mục tiêu trên biểu đồ, trợ lý tra cứu và Báo cáo AI. Có thể đổi tạm trong phiên ở ô "Mục tiêu tỷ lệ đúng hạn" (mục Tổng quan); đổi mặc định tại `TARGET` trong `index.html`.

Menu **Xếp hạng tỉnh theo tháng** xếp hạng 34 tỉnh/thành theo từng tháng về tỷ lệ xử lý sự cố đạt (đúng hạn):

- Chọn tháng (T9, T10, T11…): bảng hạng 1–34, tỷ lệ đạt, đạt/mẫu số, so với mục tiêu 97% (thiếu bao nhiêu phiếu), tăng/giảm hạng so với tháng trước.
- Bảng tổng hợp tỉnh × tháng: hạng và tỷ lệ từng tháng, nền xanh đạt mục tiêu, nền đỏ chưa đạt; bấm tiêu đề tháng để sắp xếp.
- Mỗi tháng tính như một kỳ riêng từ ngày 01 đến cuối tháng (tháng chưa hết tính lũy kế đến ngày trước Ngày dữ liệu), cùng công thức tỷ lệ với mục Tỷ lệ XLDV đúng hạn. Tỉnh không có phiếu hoàn thành trong tháng được ghi "chưa có dữ liệu" và không xếp hạng (T9 hiện chỉ có TP.HCM).

## Thời gian xử lý trung bình

**Thời gian xử lý TB = Tổng giờ xử lý / Số phiếu hoàn thành trong kỳ.** Phiếu hoàn thành là phiếu có Ngày hoàn thành trong kỳ (tháng); giờ xử lý của mỗi phiếu = Ngày hoàn thành − Ngày báo hỏng (ngày tiếp nhận), không tính đến Hẹn sửa từ/Hẹn sửa đến. Phiếu báo hỏng trước 01/01/2026 đã bị loại khỏi mọi chỉ tiêu (xem quy tắc ở trên). Hẹn sửa đến chỉ dùng để đánh giá đúng hạn (SLA). Công thức này dùng chung cho Tổng quan, theo tỉnh, theo ngày, cảnh báo, nhận xét, trợ lý tra cứu và Báo cáo AI.

## Cảnh báo và nhận xét tự động

Đầu trang có **Cảnh báo tự động** (tỉnh tụt hạng ≥ 5 bậc, tỷ lệ đúng hạn dưới mục tiêu, tồn quá hạn tăng đột biến) so với kỳ trước cùng độ dài. Mục Tổng quan có **Nhận xét tự động** về chỉ tiêu, xu hướng, xếp hạng, nguyên nhân chính, lỗi thiết bị đầu cuối. Trợ lý tra cứu trả lời thêm: cảnh báo, nhận xét, so sánh tỉnh, top tồn quá hạn, thời gian xử lý.

## Chủng loại thiết bị đầu cuối theo thuê bao

Mục **Chủng loại thiết bị** có thêm bảng **Sự cố theo chủng loại thiết bị đầu cuối (mọi nguyên nhân)**: mỗi chủng loại ONU có số phiếu sự cố, số phiếu lỗi thiết bị đầu cuối, số ONU đang dùng và tỷ lệ **phiếu / 1.000 ONU** (ô đỏ: chủng loại có ≥ 500 ONU và tỷ lệ gấp ≥ 1,5 lần mức chung). Bấm số phiếu để xem danh sách. Bảng “Theo chủng loại” của lỗi thiết bị đầu cuối cũng dùng cột này thay cho gợi ý từ khóa.

Nguồn: file `BaoCaoChiTietOnu` từng tỉnh (Tỉnh/TP, Tên thuê bao, Loại Onu). `cong-cu/gop_onebss.py --onu <các file>` lập bảng tra thuê bao → chủng loại, lưu ở thư mục riêng ngoài repo (khóa là mã băm thuê bao), rồi ghi cột **Chủng loại thiết bị đầu cuối** cho mọi phiếu có mã thuê bao, kể cả phiếu sự cố mới ở các lần gộp sau. Repo chỉ có thêm `du-lieu/chung-loai-onu.json`: số ONU theo tỉnh và chủng loại, không có mã thuê bao. Gửi file ONU mới của tỉnh nào thì số liệu tỉnh đó được thay bằng file mới.

## Đối chiếu nguyên nhân với ghi chú kỹ thuật (tab Nguyên nhân)

Mục **Nguyên nhân sự cố** có khối **Đối chiếu nguyên nhân với ghi chú kỹ thuật**: mỗi phiếu hoàn thành trong kỳ được so nguyên nhân đã ghi với ghi chú xử lý của kỹ thuật (cột `ghichu` của KPSC, `Ghi chú` của file chi tiết, phần sau tên nguyên nhân trong `NGUYENHAN_SUA` của OneBSS). Kết quả:

| Kết quả | Ý nghĩa |
|---|---|
| Sai nhóm so với ghi chú | Ghi chú nêu dấu hiệu thuộc nhóm khác, ví dụ ghi chú “thay modem”, nguyên nhân “Hỗ trợ KT” |
| Thiếu nguyên nhân | Phiếu đã hoàn thành nhưng không có nguyên nhân |
| Ghi “khác” dù ghi chú nêu cụ thể | Nguyên nhân “Lỗi khác…/Nguyên nhân khác…” trong khi ghi chú nêu rõ, ví dụ “đứt dây”, “treo modem” |
| Ghi chú không nêu nguyên nhân | Ghi chú chỉ ghi “ok”, “xong”, “đã xử lý”… |
| Khớp ghi chú, Không có ghi chú, Danh mục tỉnh tự bổ sung | Các trường hợp còn lại |

Có thẻ số lượng từng loại, biểu đồ tỉnh theo % phiếu ghi chưa đúng/chưa đủ và bảng cặp “nguyên nhân đã ghi → ghi chú nêu” kèm từ khóa; bấm để xem danh sách phiếu. Đối chiếu bằng từ khóa (giải thích được), quy tắc nằm ở `cong-cu/doi_chieu_ghi_chu.py` và `XL.doiChieu` trong `index.html` (hai bản phải giống nhau). **Nội dung ghi chú không đăng lên repo**: tệp dữ liệu chỉ có cột `Đối chiếu ghi chú` dạng `kết quả|dấu hiệu|từ khóa` (ví dụ `sai|TB|modem`). Nếu nhập file Excel có cột Ghi chú, trang tự đối chiếu ngay.

- Bổ sung cho dữ liệu đã có: `python3 cong-cu/doi_chieu_ghi_chu.py <các file gốc có ghi chú>` (file sau thắng).
- `cong-cu/gop_onebss.py` tự ghi cột này khi gộp file OneBSS mới; sheet “Bc vùng” không có ghi chú nên giữ kết quả cũ của phiếu.
- Sửa lỗi gộp: bản lọc trùng lấy dòng “Bc vùng” ghi tên nguyên nhân không kèm `[mã]` trước đây bị bỏ trống nguyên nhân; nay giữ tên nguyên nhân (đã bổ sung lại cho 4.701 phiếu T12).

## Menu

Menu gồm 8 nhóm: Tổng quan · Cảnh báo · Tỷ lệ & xếp hạng (theo kỳ, theo tháng) · Tiếp nhận & nguyên nhân · Thiết bị đầu cuối (lỗi thiết bị, chủng loại) · Chi tiết phiếu · Báo cáo AI · Dữ liệu & hướng dẫn (kiểm tra dữ liệu, hướng dẫn). Nhóm có nhiều mục con hiện thanh chọn mục con ở đầu trang; địa chỉ `#ten-muc` cũ vẫn mở đúng mục.


Giao diện dạng dashboard, ít chữ:

- **Tổng quan**: thẻ chỉ tiêu, bên dưới 2 tab **Nhận xét tự động** (4 dòng ngắn) và **Đánh giá sơ bộ**. Ô Ngày dữ liệu được ẩn, tự lấy theo dữ liệu.
- **Xuất file** ở góc phải mỗi mục: Excel tổng hợp (chỉ tiêu, số liệu biểu đồ, bảng đang hiện), Excel chi tiết phiếu (phiếu tiếp nhận/hoàn thành/tồn của kỳ; mục Cảnh báo: phiếu sắp đến hạn và báo hỏng lặp), Word tổng hợp (.docx kèm ảnh biểu đồ).
- **Tải form mẫu, Xuất Excel tổng, Xuất dữ liệu web** chuyển vào khung **Công cụ dữ liệu** ở mục Dữ liệu & hướng dẫn.
- **Tỷ lệ & xếp hạng**: cột So với mục tiêu chỉ ghi Đạt / Không đạt. Biểu đồ theo ngày (tỷ lệ, tiếp nhận, thời gian xử lý) mặc định 1 đường toàn phạm vi; chọn thêm tối đa 6 tỉnh để so sánh thay cho 34 đường. Biểu đồ nguyên nhân theo tỉnh khi chọn đúng 1 tỉnh.
## Cảnh báo (biểu đồ): sắp đến hạn và báo hỏng lặp

Menu **Cảnh báo** mở ra là 3 thẻ chỉ tiêu và 3 biểu đồ đường: phiếu còn ≤ 1 giờ đến hạn (đếm theo giờ trong 48 giờ đến thời điểm dữ liệu), tỷ lệ XLDV đúng hạn (14 ngày, so với mục tiêu), phiếu tồn cuối ngày (tổng tồn và tồn quá hạn, 14 ngày), tiếp theo là danh sách **Cảnh báo cần chú ý**. Khối cảnh báo không còn hiện cố định ở các mục khác. Ngày chưa trọn (dữ liệu mới đến vài giờ đầu ngày) không được dùng làm kỳ mặc định và không đem ra so sánh, tránh báo sai tỷ lệ 0% hay tụt hạng. Phần **Biểu đồ chi tiết theo tỉnh** (bấm để mở): phiếu sắp đến hạn theo tỉnh (chia ≤ 15, 15–30, 30–60 phút), phiếu tồn so với hạn xử lý, tỷ lệ báo hỏng lặp theo tỉnh và theo ngày, 15 tỉnh có tỷ lệ đúng hạn thấp nhất so với đường mục tiêu, tỉnh tụt hạng, tồn quá hạn kỳ trước so với kỳ này. Bấm cột tỉnh để mở danh sách phiếu bên dưới.

- **Phiếu sắp đến hạn xử lý**: phiếu chưa hoàn thành, chưa quá hạn, còn ≤ 1 giờ (chọn được 30 phút, 1 giờ, 2 giờ) đến hạn, tính tại **thời điểm dữ liệu mới nhất** (giờ của bản trích xuất OneBSS, không phải giờ máy người xem). Hạn xử lý theo cùng quy tắc SLA: có hẹn = Hẹn sửa đến + 2 giờ; không hẹn = Ngày báo hỏng + ngưỡng nhóm KH (CA 6, CB 12, DA 4, DB 5, DC 6 giờ). Danh sách có hạn xử lý, số phút còn lại; không phụ thuộc khoảng ngày đang chọn, có theo bộ lọc tỉnh/dịch vụ/nhóm KH.
- **Báo hỏng lặp trong 7 ngày**: phiếu có Ngày báo hỏng trong kỳ đang chọn, mà cùng thuê bao (cùng tỉnh) đã có phiếu khác **hoàn thành** trong vòng 7 ngày (168 giờ) trước đó. Danh sách ghép từng phiếu lặp với phiếu trước (ID, ngày báo hỏng, ngày hoàn thành, cách nhau bao nhiêu giờ, nguyên nhân hai lần), số phiếu và tỷ lệ lặp theo tỉnh.

Mỗi danh sách tải được CSV, lọc theo tỉnh, và mở được trong **Chi tiết phiếu** (bấm vào ID để xem phiếu). Trợ lý tra cứu cũng đọc được hai cảnh báo này.

Báo hỏng lặp được tính khi gộp dữ liệu (`cong-cu/gop_onebss.py`) vì cần mã thuê bao: tệp dữ liệu công khai chỉ có cột **Báo hỏng lặp (ID phiếu trước)**, không có mã thuê bao. Mã thuê bao được băm bằng khóa bí mật và lưu ở thư mục riêng ngoài repo để các lần gộp sau nối tiếp được. T10–T11 nối theo `thuebao_id` của file KPSC, T12 theo mã thuê bao OneBSS; hai nguồn khác mã nên phiếu lặp vắt từ cuối T11 sang đầu T12 chưa nối được, T9 chưa có mã thuê bao. Cột BAOHONG_LAP của OneBSS dùng quy tắc khác nên không dùng.

## Tìm nhanh theo từ khóa

Ô **Tìm nhanh** trên cùng (phím tắt `/`) gợi ý ngay khi gõ, có dấu hoặc không dấu:

- **Tỉnh/thành** (`ha noi`, `hn`, `sai gon`, `DLK`): xem hạng, tỷ lệ đúng hạn, tồn quá hạn; chọn để lọc theo tỉnh.
- **Chỉ tiêu** (`tỷ lệ đạt`, `ty le xu ly su co dat`, `tồn quá hạn`, `thời gian xử lý`, `quá hạn`): xem số liệu kỳ đang chọn, mở mục hoặc danh sách phiếu.
- **Nguyên nhân, nhóm nguyên nhân** (`treo`, `cáp quang`, `khách hàng`) và **thiết bị đầu cuối, chủng loại** (`modem`, `ONT`, `igate`): chọn để xem danh sách phiếu tương ứng trong Chi tiết phiếu.
- **Mục** trên menu, **mã phiếu** (ID báo hỏng), hoặc chuyển câu hỏi sang **Trợ lý tra cứu**.

Ô tìm trong **Chi tiết phiếu** lọc được theo nhiều từ cùng lúc: ID, mã báo hỏng, tỉnh, nguyên nhân, chủng loại, trạng thái (ví dụ `qua han HCM`, `treo HNI`).

## Tích hợp AI (trợ lý tra cứu và Báo cáo AI)

AI đã **bật** và gọi máy chủ `https://dashboard-eight-tau.vercel.app/api/ai` (adapter **OpenAI**). Khi máy chủ chưa có khóa hoặc lỗi, trợ lý trả lời bằng bộ tra cứu offline, mục **Báo cáo AI** tạo bản nháp tự động từ số liệu (vẫn tải Word/PDF được).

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
   | `AI_API_URL` | `https://api.openai.com/v1/chat/completions` (mặc định đã là địa chỉ này) |
   | `AI_API_KEY` | Khóa `sk-...` tạo ở platform.openai.com, bật **Sensitive** (máy chủ cũng đọc tên `DashboardAI` nếu chưa có `AI_API_KEY`) |
   | `AI_MODEL` | Tên mô hình trong tài khoản OpenAI, ví dụ `gpt-4o`. Với mô hình suy luận (GPT-6…), máy chủ tự gửi `reasoning_effort: none` khi trợ lý cần gọi công cụ; đặt `AI_REASONING_EFFORT` nếu muốn cố định mức suy luận |
   | `AI_PROVIDER` | Bỏ trống (có khóa thì tự dùng `openai`); `mock` nếu chỉ muốn thử; `custom` cho nhà cung cấp khác |
   | `AI_ALLOWED_ORIGINS` | `https://dunglevtn.github.io` (thêm địa chỉ khác nếu cần, cách nhau dấu phẩy; không phân biệt chữ hoa, bỏ qua dấu `/` cuối). Trang mở thẳng trên tên miền Vercel của dự án luôn được phép |
   | `AI_RATE_PER_MIN` | Số lượt gọi tối đa mỗi phút cho một IP (mặc định 20) |
   | `AI_MAX_TOKENS` | Độ dài trả lời tối đa (mặc định 4000) |

2. **Adapter.** OpenAI đã có sẵn (`ADAPTERS.openai`: chuyển tin nhắn, công cụ và lời gọi công cụ sang định dạng Chat Completions). Dùng nhà cung cấp khác thì sửa hàm `ADAPTERS.custom` có 3 chỗ đánh dấu `TODO`: đổi tin nhắn và công cụ sang định dạng của nhà cung cấp, gọi API với header xác thực đúng, đọc câu trả lời về dạng `{ text, tool_calls }`. Lời dặn hệ thống (phạm vi trả lời, văn phong báo cáo) nằm ở biến `SYSTEM` trong cùng tệp.
3. **Trang.** `ai-config.js` đã điền sẵn `enabled: true`, `endpoint: 'https://dashboard-eight-tau.vercel.app/api/ai'`, `model: 'OpenAI'` (chỉ để hiển thị). Đặt biến xong bấm **Redeploy** trên Vercel.
4. Thử: mở trang, hỏi trợ lý “Tỉnh nào tụt hạng?”; cuối câu trả lời có dòng “Nguồn: … · AI (tên mô hình)”. Vào **Báo cáo AI**, chọn Tuần, bấm **Tạo báo cáo**.

Thử giao diện khi chưa có AI: đặt `enabled: true, provider: 'mock'` trong `ai-config.js` (AI giả lập ngay trong trình duyệt), hoặc để `AI_PROVIDER=mock` trên Vercel (giả lập ở máy chủ).

Lưu ý chi phí: ai có link đều dùng được AI qua máy chủ trung gian, chi phí tính vào khóa của người cấu hình. `AI_ALLOWED_ORIGINS` và `AI_RATE_PER_MIN` hạn chế lạm dụng nhưng không chặn tuyệt đối; nên đặt hạn mức chi tiêu ở phía nhà cung cấp AI.

## Thông báo và cập nhật dữ liệu trên web

Quản trị viên làm mọi việc ngay trên trang, không cần vào GitHub:

- **Thông báo theo đầu mục.** Nút **Quản trị** → đăng nhập → tab **Thông báo**: chọn đầu mục (Chung, Cập nhật dữ liệu, Tỷ lệ XLDV đúng hạn, Tồn quá hạn, Sự cố mạng, Thiết bị đầu cuối, Xếp hạng tỉnh, Bảo trì hệ thống, hoặc tự gõ), mức độ (Thông tin, Lưu ý, Khẩn), tiêu đề, nội dung, tỉnh áp dụng, thời gian hiệu lực, có hiện hộp nổi hay không. Người xem thấy nút **Thông báo** có số thông báo mới, hộp nổi khi mở trang, lọc theo đầu mục; thông báo **Khẩn** hiện thêm dải đỏ dưới đầu trang. Trang đang mở tự kiểm tra thông báo mới mỗi 5 phút.
- **Cập nhật dữ liệu.** Tab **Cập nhật dữ liệu** → **Chọn Excel và đăng**: trang đọc tệp ngay trên máy, cộng dồn và lọc trùng theo ID báo hỏng như nút Nhập Excel, bỏ các cột Mã thuê bao, Lý do tồn, Ghi chú và cột thông tin cá nhân (email, địa chỉ, điện thoại, họ tên, nhân viên), nén rồi tải thẳng lên kho. Máy chủ đọc lại dòng tiêu đề, tệp còn cột nhạy cảm hoặc thiếu cột ID báo hỏng, Mã tỉnh, Ngày báo hỏng bị từ chối và xóa ngay. Đạt thì thành bản dữ liệu chung: ai mở trang cũng thấy số liệu mới. Máy chủ giữ 5 bản trước để **Khôi phục**, và có nút quay về tệp `du-lieu/tong-hop.json.gz` trong repo.

Cách hoạt động:

```
Trang (GitHub Pages) --GET /api/thong-bao, /api/du-lieu--> Vercel Functions --> Kho Vercel Blob (public)
   quản trị: đăng nhập /api/quan-tri -> phiên 8 giờ; tệp dữ liệu lớn tải thẳng lên Blob, máy chủ chỉ kiểm tra rồi đặt làm bản dùng chung
```

Chưa điền `may-chu-config.js` thì trang chạy như cũ (đọc tệp trong repo, không có thông báo). Máy chủ lỗi hoặc không phản hồi trong 8 giây thì trang cũng tự dùng tệp trong repo.

### Các bước cài đặt (làm một lần)

1. **Dự án Vercel.** Vào [vercel.com](https://vercel.com) → **Add New… → Project** → chọn repo `Dashboard_CD7` → Framework Preset: **Other** → **Deploy**. Ghi lại địa chỉ dạng `https://<tên-dự-án>.vercel.app`. (Nếu đã tạo dự án cho phần AI thì dùng luôn dự án đó.)
2. **Kho lưu trữ.** Trong dự án: **Storage → Create → Blob** → đặt tên (ví dụ `xldv-du-lieu`), chọn **Public**, vùng gần Việt Nam (Singapore) → **Create**. Ở bước nối vào dự án, chọn đủ các môi trường và **tích ô “Add a read-write token env var”** để có biến `BLOB_READ_WRITE_TOKEN` (cần cho việc tải tệp lớn từ trình duyệt). Nên giữ tiền tố mặc định `BLOB`; nếu đã đổi tiền tố, máy chủ vẫn tự nhận biến `*_READ_WRITE_TOKEN` có khóa `vercel_blob_rw_…` (mục `tokenVar` ở `/api/quan-tri` cho biết tên biến đang dùng).
3. **Biến môi trường.** **Settings → Environment Variables**, thêm:

   | Biến | Giá trị |
   |---|---|
   | `ADMIN_PASSWORD` | Mật khẩu quản trị, tự đặt, nên từ 12 ký tự. Chỉ đặt ở đây, không ghi vào repo |
   | `ADMIN_SECRET` | Một chuỗi ngẫu nhiên dài (ví dụ 40 ký tự bất kỳ), dùng để ký phiên đăng nhập |
   | `ALLOWED_ORIGINS` | `https://dunglevtn.github.io` (mặc định đã là giá trị này; thêm địa chỉ khác nếu cần, cách nhau dấu phẩy) |
   | `ADMIN_SESSION_HOURS` | Tùy chọn, số giờ giữ đăng nhập, mặc định 8 |

4. **Triển khai lại** để nhận biến: **Deployments** → bản mới nhất → **⋯ → Redeploy**. Kiểm tra: mở `https://<tên-dự-án>.vercel.app/api/quan-tri`, thấy `"password":true,"blob":true,"uploadToken":true` là đủ.
5. **Trang.** `may-chu-config.js` đã điền sẵn `base: 'https://dashboard-eight-tau.vercel.app'`. Đổi tên miền thì sửa dòng này.
6. **Thử.** Mở dashboard → **Quản trị** → nhập mật khẩu → đăng một thông báo thử, mở trang ở cửa sổ ẩn danh để thấy hộp nổi. Tab **Cập nhật dữ liệu** → **Đăng dữ liệu đang xem** để đưa bản hiện tại lên kho.

Đổi mật khẩu: sửa `ADMIN_PASSWORD` rồi Redeploy; mọi phiên đăng nhập cũ hết hiệu lực.

Lưu ý:

- Gói Hobby (miễn phí) của Vercel Blob có hạn mức mỗi tháng: 1 GB lưu trữ, 10 GB tải xuống, 2.000 lượt ghi. Mỗi bản dữ liệu khoảng 16 MB nên 10 GB đủ cho khoảng 600 lượt tải đầy đủ mỗi tháng (trình duyệt đã tải bản đó thì lần sau dùng lại, không tính thêm). Vượt hạn mức thì kho tạm khóa, trang tự quay về tệp trong repo. Dùng nhiều người thì nên lên gói Pro hoặc báo để chuyển sang đồng bộ tệp vào repo.
- Kho dạng Public: ai có đường dẫn tệp đều tải được, giống thư mục `du-lieu` hiện nay. Vì vậy trang và máy chủ đều bỏ cột nhạy cảm trước khi đăng.
- Đăng nhập sai quá 5 lần mỗi phút bị chặn tạm thời. Mật khẩu và khóa chỉ nằm ở biến môi trường Vercel.
- Kiểm thử máy chủ: `npm install && npm test`. Đóng gói lại thư viện tải lên khi nâng cấp `@vercel/blob`: `npm run build:vendor`.

## Cập nhật hằng ngày

**Cách 1 (khi đã cài máy chủ ở trên):** mở dashboard → **Quản trị** → tab **Cập nhật dữ liệu** → **Chọn Excel và đăng**. Xong là mọi người thấy số liệu mới.

**Cách 2 (qua GitHub, như trước):** khi máy chủ đang có bản dữ liệu do quản trị viên đăng, trang ưu tiên bản đó; muốn trang đọc lại tệp trong repo thì vào Quản trị → Cập nhật dữ liệu → **Thôi dùng bản trên máy chủ**.

1. Mở link dashboard, chờ nạp xong dữ liệu chung, bấm **Nhập Excel** và chọn báo cáo XLDV chi tiết trong ngày (đúng cột như `Form_nhap_XLDV_Fiber.xlsx`). Số liệu được cộng dồn, trùng ID báo hỏng thì bản mới thay bản cũ.
2. Kiểm tra số liệu, bấm **Xuất dữ liệu web**. Trình duyệt tải về `tong-hop.json.gz`.
3. Vào thư mục [`du-lieu`](du-lieu) của repo → **Add file → Upload files** → kéo thả `tong-hop.json.gz` → **Commit changes** (ghi đè tệp cũ).
4. Sau 1–2 phút, ai mở link cũng thấy số liệu mới (Ctrl+F5 nếu chưa thấy).

Nên bấm **Xuất Excel tổng** (mục Dữ liệu & hướng dẫn → Công cụ dữ liệu) định kỳ để sao lưu dạng Excel. Hướng dẫn chi tiết có ở mục **Hướng dẫn sử dụng** trong menu bên trái.

## Bản dữ liệu được dùng khi mở trang

`du-lieu/phien-ban.json` ghi ngày dữ liệu và thời điểm tạo của `du-lieu/tong-hop.json.gz` (script gộp tự ghi). Khi mở trang, bản quản trị viên đăng qua nút **Quản trị** chỉ được dùng nếu mới hơn bản trong repo (ngày dữ liệu lớn hơn, hoặc cùng ngày nhưng đăng sau); nếu không, trang dùng bản trong repo. Trước đây bản đăng qua Quản trị luôn được ưu tiên, nên một bản đăng cũ có thể che bản mới trong repo.

## Nhập bản xuất OneBSS / bản lọc trùng trực tiếp trên trang

Nút **Nhập Excel** (và đăng qua **Quản trị**) nhận được cả bản xuất OneBSS và bản lọc trùng có cột `ID báo hỏng (BAOHONG_ID)` hoặc `BAOHONG_ID`, `Đơn vị`, `MA_TB`, `Dịch vụ`, `TRANGTHAI_BH`, `Ngày báo hỏng`, `Ngày hoàn thành`, `Hẹn sửa đến`, `Hạng KH`, `NHOM_NN`, `NGUYENHAN_SUA`. Trang tự đổi sang cột chuẩn: tên tỉnh cũ → mã tỉnh mới, Hạng KH → ID phân loại khách hàng, nguyên nhân bỏ mã và ghi chú; chỉ giữ cột cần cho chỉ tiêu (bỏ mã thuê bao, nội dung báo hỏng, đơn vị xử lý); bỏ dịch vụ DTCD, MYTV, IMS. Khi cộng dồn, ID trùng giữa các tỉnh mà khác Ngày báo hỏng được tách thành `<ID>_<Mã tỉnh>` như công cụ gộp; cột Báo hỏng lặp và Chủng loại thiết bị của phiếu cũ được giữ lại khi phiếu được cập nhật. Phiếu mới nhập trên trang chưa có Báo hỏng lặp và Chủng loại thiết bị (cần mã thuê bao, chỉ tính được bằng `cong-cu/gop_onebss.py`).

## Lưu ý bảo mật

Repo và GitHub Pages đang **công khai**: ai có link đều xem được, kể cả dữ liệu từng dòng nhúng trong tệp HTML. Tệp trong `du-lieu` chứa dữ liệu từng phiếu, gồm mã thuê bao và ghi chú. Trước khi tải lên, hãy xóa hoặc thay giá trị các cột **Mã thuê bao (F)**, **Lý do tồn (M)**, **Ghi chú (Q)** trong file Excel. Lịch sử commit trên GitHub giữ lại mọi bản cũ, nên tệp đã đẩy lên thì coi như đã công khai.
