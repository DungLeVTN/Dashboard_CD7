/* =====================================================================
   CẤU HÌNH MÁY CHỦ THÔNG BÁO + CẬP NHẬT DỮ LIỆU TRÊN WEB (phía trình duyệt)
   ---------------------------------------------------------------------
   Tệp này công khai: KHÔNG ghi mật khẩu hay khóa ở đây. Mật khẩu quản trị chỉ đặt ở
   biến môi trường ADMIN_PASSWORD trên Vercel.

   base: địa chỉ dự án Vercel đang chạy thư mục api/, ví dụ 'https://dashboard-cd7.vercel.app'
         Để trống ('') thì tắt: trang chạy như cũ (đọc du-lieu/tong-hop.json.gz trong repo,
         không có thông báo). Khi mở trang ngay trên tên miền *.vercel.app, trang tự dùng
         chính tên miền đó, không cần điền.

   Mạng nội bộ không có internet: trang mở ở địa chỉ khác GitHub Pages / Vercel (ví dụ http://10.x.x.x:8080)
   thì không gọi Vercel nữa (base để trống) và đọc dữ liệu trong thư mục du-lieu/ trên máy chủ nội bộ.
   Khi chạy bằng may-chu-noi-bo/server.js, máy chủ tự thay tệp này bằng cấu hình trỏ về chính nó
   (có thông báo, đăng nhập quản trị, đăng dữ liệu). Xem HUONG_DAN_MAY_CHU_NOI_BO.md.
   ===================================================================== */
window.SERVER_CONFIG = {
  base: /(^|\.)github\.io$|\.vercel\.app$/i.test(location.hostname)
    ? 'https://dashboard-eight-tau.vercel.app'      // dự án Vercel chạy thư mục api/
    : '',                                           // mạng nội bộ / mở trên máy: không gọi internet
  pollMinutes: 5,           // bao lâu kiểm tra thông báo mới một lần khi trang đang mở
  timeoutMs: 8000           // thời gian chờ máy chủ trả lời trước khi dùng dữ liệu trong repo
};
