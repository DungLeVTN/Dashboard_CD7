/* =====================================================================
   CẤU HÌNH MÁY CHỦ THÔNG BÁO + CẬP NHẬT DỮ LIỆU TRÊN WEB (phía trình duyệt)
   ---------------------------------------------------------------------
   Tệp này công khai: KHÔNG ghi mật khẩu hay khóa ở đây. Mật khẩu quản trị chỉ đặt ở
   biến môi trường ADMIN_PASSWORD trên Vercel.

   base: địa chỉ dự án Vercel đang chạy thư mục api/, ví dụ 'https://dashboard-cd7.vercel.app'
         Để trống ('') thì tắt: trang chạy như cũ (đọc du-lieu/tong-hop.json.gz trong repo,
         không có thông báo). Khi mở trang ngay trên tên miền *.vercel.app, trang tự dùng
         chính tên miền đó, không cần điền.
   ===================================================================== */
window.SERVER_CONFIG = {
  base: '',                 // TODO: điền địa chỉ Vercel sau khi triển khai (xem README)
  pollMinutes: 5,           // bao lâu kiểm tra thông báo mới một lần khi trang đang mở
  timeoutMs: 8000           // thời gian chờ máy chủ trả lời trước khi dùng dữ liệu trong repo
};
