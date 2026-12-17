# Hướng dẫn chạy Dashboard XLDV-Fiber trên máy chủ nội bộ (không cần internet)

Dashboard là trang web tĩnh: mọi thư viện (biểu đồ, đọc/xuất Excel, Word) đã nhúng sẵn trong `index.html`, phông chữ dùng phông có sẵn của Windows. Khi chạy trong mạng nội bộ, trang **không gọi ra internet**: không gọi GitHub, Vercel hay OpenAI.

| | Cách A: Node.js (khuyên dùng) | Cách B: không cài gì thêm |
|---|---|---|
| Chạy bằng | `may-chu-noi-bo/server.js` | PowerShell (Windows) hoặc Python 3 (Linux) |
| Xem dashboard, dữ liệu chung | Có | Có |
| Nhập Excel, xuất Excel/Word trên trang | Có | Có |
| Trợ lý tra cứu, Báo cáo tự động | Có (chế độ offline) | Có (chế độ offline) |
| Chuông thông báo, nút **Quản trị** | Có | Không |
| Đăng dữ liệu mới từ trình duyệt cho mọi người | Có | Không (chép tệp vào thư mục `du-lieu`) |
| AI thật | Chỉ khi có máy chủ AI trong mạng nội bộ | Không |

`chay-may-chu.bat` (Windows) và `chay-may-chu.sh` (Linux) tự chọn: có Node.js thì chạy Cách A, không có thì chạy Cách B.

---

## 1. Chuẩn bị (làm trên máy có internet)

1. Tải mã nguồn: vào https://github.com/DungLeVTN/Dashboard_CD7 → **Code → Download ZIP** (khoảng 25 MB, đã có sẵn dữ liệu trong `du-lieu/`).
2. Tải Node.js (cho Cách A), chọn bản **LTS**, dạng **zip** (không cần cài đặt):
   - Windows: https://nodejs.org/en/download → *Windows Binary (.zip)*, 64-bit, ví dụ `node-v22.x.x-win-x64.zip`.
   - Linux: *Linux Binaries (x64)*, ví dụ `node-v22.x.x-linux-x64.tar.xz`.
3. Chép hai tệp trên vào USB hoặc ổ mạng nội bộ để mang sang máy chủ.

Không có Node.js thì bỏ qua bước 2, dùng Cách B.

## 2. Cài trên máy chủ Windows

1. Giải nén mã nguồn vào một thư mục cố định, ví dụ `D:\DashboardXLDV`. Trong thư mục phải thấy `index.html`, `chay-may-chu.bat`.
2. (Cách A) Giải nén tệp zip Node.js, đổi tên thư mục vừa giải nén thành `node` rồi chép vào `D:\DashboardXLDV\may-chu-noi-bo\`. Kết quả phải có tệp `D:\DashboardXLDV\may-chu-noi-bo\node\node.exe`. (Máy đã cài Node.js 20 trở lên thì không cần bước này.)
3. Tạo tệp cấu hình: chép `may-chu-noi-bo\cau-hinh.mau.env` thành `may-chu-noi-bo\cau-hinh.env`, mở bằng Notepad và đặt:
   - `ADMIN_PASSWORD=` mật khẩu quản trị (tối thiểu 10 ký tự) để dùng nút **Quản trị**.
   - `PORT=8080` (đổi nếu cổng 8080 đã bị dùng).
4. Mở cổng trên tường lửa (chạy **Command Prompt** bằng *Run as administrator*):
   ```
   netsh advfirewall firewall add rule name="Dashboard XLDV" dir=in action=allow protocol=TCP localport=8080
   ```
5. Nhấp đúp `chay-may-chu.bat`. Cửa sổ hiện địa chỉ, ví dụ:
   ```
   Mo tren may nay: http://localhost:8080/
   Mo tu may khac : http://10.10.1.25:8080/
   ```
   Gửi địa chỉ *Mo tu may khac* cho người dùng trong mạng nội bộ. Giữ cửa sổ này mở; đóng cửa sổ là dừng máy chủ.

**Cách B trên Windows (không có Node.js):** `chay-may-chu.bat` tự chạy máy chủ PowerShell. Để máy khác vào được, nhấp chuột phải `chay-may-chu.bat` → **Run as administrator**, hoặc chạy một lần lệnh sau bằng quyền Administrator rồi chạy bình thường:
```
netsh http add urlacl url=http://+:8080/ user=Everyone
```

**Tự chạy khi khởi động máy chủ** (Command Prompt quyền Administrator, sửa đường dẫn cho đúng):
```
schtasks /Create /TN "Dashboard XLDV" /SC ONSTART /RU SYSTEM /TR "D:\DashboardXLDV\may-chu-noi-bo\node\node.exe D:\DashboardXLDV\may-chu-noi-bo\server.js"
```
Xóa: `schtasks /Delete /TN "Dashboard XLDV" /F`.

## 3. Cài trên máy chủ Linux

```sh
sudo mkdir -p /opt/dashboard-xldv && cd /opt/dashboard-xldv
sudo unzip ~/Dashboard_CD7-main.zip && sudo mv Dashboard_CD7-main/* Dashboard_CD7-main/.[!.]* . && sudo rmdir Dashboard_CD7-main
# Cách A: giải nén Node.js vào may-chu-noi-bo/node (phải có may-chu-noi-bo/node/bin/node)
sudo mkdir -p may-chu-noi-bo/node && sudo tar -xJf ~/node-v22.*-linux-x64.tar.xz -C may-chu-noi-bo/node --strip-components=1
sudo cp may-chu-noi-bo/cau-hinh.mau.env may-chu-noi-bo/cau-hinh.env && sudo nano may-chu-noi-bo/cau-hinh.env
sudo sh chay-may-chu.sh
```
Không có Node.js thì `chay-may-chu.sh` dùng Python 3 (Cách B). Mở cổng nếu có tường lửa: `sudo ufw allow 8080/tcp` hoặc `sudo firewall-cmd --add-port=8080/tcp --permanent && sudo firewall-cmd --reload`.

Chạy nền và tự khởi động bằng systemd, tạo `/etc/systemd/system/dashboard-xldv.service`:
```ini
[Unit]
Description=Dashboard XLDV-Fiber
After=network.target

[Service]
WorkingDirectory=/opt/dashboard-xldv
ExecStart=/bin/sh /opt/dashboard-xldv/chay-may-chu.sh
Restart=always

[Install]
WantedBy=multi-user.target
```
rồi `sudo systemctl daemon-reload && sudo systemctl enable --now dashboard-xldv`.

## 4. Cập nhật dữ liệu khi không có internet

Có ba cách, chọn một:

**Cách 1: đăng trên trang (cần Cách A và mật khẩu quản trị).** Mở dashboard → **Quản trị** → đăng nhập → tab **Cập nhật dữ liệu** → **Chọn Excel và đăng**. Trang đọc file Excel ngay trên máy người đăng, lọc trùng, cộng dồn, bỏ cột nhạy cảm rồi gửi lên máy chủ nội bộ. Tệp được lưu trong `may-chu-noi-bo/kho/` (giữ 5 bản cũ để **Khôi phục**). Người xem mở lại trang (Ctrl+F5) là thấy số liệu mới.

**Cách 2: chép tệp dữ liệu vào thư mục `du-lieu`.** Tệp cần thay:
- `du-lieu/tong-hop.json.gz` và `du-lieu/phien-ban.json` (luôn thay cùng nhau);
- `du-lieu/chung-loai-onu.json` khi có số liệu ONU mới.

Lấy các tệp này từ:
- trang dashboard: **Nhập Excel** → **Xuất dữ liệu web** (mục Dữ liệu & hướng dẫn → Công cụ dữ liệu), hoặc
- công cụ gộp `cong-cu/gop_onebss.py` (xem mục 5), hoặc
- bản mới trên GitHub (tải ở máy có internet rồi chép sang).

Chép đè vào thư mục `du-lieu` trên máy chủ, không cần khởi động lại. Lưu ý: nếu đang dùng bản đăng qua Quản trị (Cách 1), trang chỉ đọc tệp trong `du-lieu` khi tệp này **mới hơn** bản đã đăng; muốn quay về tệp trong `du-lieu` thì vào Quản trị → Cập nhật dữ liệu → **Thôi dùng bản trên máy chủ**.

**Cách 3: chỉ xem trên máy mình.** Bấm **Nhập Excel** trên trang. Số liệu chỉ lưu trong trình duyệt của máy đó, người khác không thấy.

## 5. Chạy công cụ gộp dữ liệu (Python) không có internet

`cong-cu/gop_onebss.py` và `cong-cu/loc_trung_t9_t12.py` cần Python 3.10 trở lên và hai thư viện `openpyxl`, `python-calamine`.

1. Trên máy có internet, cùng hệ điều hành và cùng phiên bản Python với máy chủ:
   ```
   pip download -r cong-cu/requirements.txt -d goi-python
   ```
2. Chép thư mục `goi-python` sang máy chủ, cài:
   ```
   pip install --no-index --find-links goi-python -r cong-cu/requirements.txt
   ```
3. Chạy như hướng dẫn trong README (mục Dữ liệu đang đăng, Chủng loại thiết bị đầu cuối). Công cụ ghi thẳng vào `du-lieu/`, trang đọc bản mới ở lần mở sau.

## 6. Cập nhật phiên bản dashboard

1. Ở máy có internet, tải lại ZIP mới nhất từ GitHub.
2. Trên máy chủ, dừng máy chủ, chép đè các tệp mới vào thư mục cài đặt.
3. **Giữ nguyên** `may-chu-noi-bo/cau-hinh.env`, `may-chu-noi-bo/kho/` (thông báo và dữ liệu đã đăng), `may-chu-noi-bo/node/`. Nếu dữ liệu trên máy chủ mới hơn bản trong ZIP thì đừng chép đè thư mục `du-lieu`.
4. Chạy lại `chay-may-chu.bat` / `chay-may-chu.sh`.

## 7. AI khi không có internet

Không có internet thì trang tự tắt AI: **Trợ lý tra cứu** trả lời bằng bộ tra cứu offline (tỷ lệ, xếp hạng, tồn quá hạn, nguyên nhân, lỗi thiết bị, cảnh báo, so sánh tỉnh…), **Báo cáo AI** tạo bản nháp tự động từ số liệu, vẫn tải Word/PDF được. Trang không chờ và không báo lỗi.

Nếu trong mạng nội bộ có máy chủ AI theo chuẩn OpenAI (Ollama, vLLM, LM Studio…), điền vào `may-chu-noi-bo/cau-hinh.env` rồi khởi động lại máy chủ (Cách A):
```
AI_API_URL=http://10.0.0.5:11434/v1/chat/completions
AI_MODEL=qwen2.5:14b
AI_API_KEY=khong-can
```
Mô hình cần hỗ trợ gọi công cụ (tool calling) để trợ lý lấy được số liệu. Dữ liệu gửi cho AI chỉ là số liệu tổng hợp, không có mã phiếu hay mã thuê bao.

## 8. Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| Mở trang bằng nhấp đúp `index.html` (địa chỉ `file:///…`) không thấy dữ liệu chung | Trình duyệt chặn đọc tệp khi mở trực tiếp; phải chạy máy chủ và mở bằng `http://…:8080/` |
| Máy khác không vào được | Kiểm tra tường lửa (mục 2 bước 4), `HOST=0.0.0.0`; Cách B trên Windows cần quyền Administrator |
| `Cong 8080 dang bi chuong trinh khac dung` | Đổi `PORT` trong `cau-hinh.env` |
| Nút Quản trị báo chưa đặt mật khẩu | Đặt `ADMIN_PASSWORD` trong `may-chu-noi-bo/cau-hinh.env`, khởi động lại |
| Nút Quản trị báo “Chưa nối máy chủ” | Đang chạy Cách B; cài Node.js (mục 2 bước 2) |
| Lần đầu mở trang chậm | Dữ liệu khoảng 20 MB; lần sau trình duyệt dùng lại bản đã tải nếu dữ liệu chưa đổi. Dùng Chrome hoặc Edge bản mới |
| Kiểm tra máy chủ còn chạy | Mở `http://<máy chủ>:8080/api/suc-khoe` (Cách A) |

**Bảo mật:** máy chủ không cho tải mã máy chủ, tệp cấu hình (`cau-hinh.env`), thư mục `.git`, `api/`, `cong-cu/`. Dữ liệu dashboard trong `du-lieu/` thì ai trong mạng nội bộ vào được trang đều tải được, như trên GitHub Pages.
