/* =====================================================================
   CẤU HÌNH AI CHO DASHBOARD XLDV-FIBER (phía trình duyệt)
   ---------------------------------------------------------------------
   Tệp này công khai trên GitHub Pages: TUYỆT ĐỐI KHÔNG ghi khóa API ở đây.
   Khóa API chỉ đặt ở máy chủ trung gian (api/ai.js, biến môi trường AI_API_KEY).

   Cách bật AI:
     1. Triển khai api/ai.js lên Vercel (hoặc máy chủ nội bộ), điền biến môi trường.
     2. Sửa endpoint bên dưới thành địa chỉ máy chủ đó, đặt enabled: true.
   Muốn thử giao diện khi chưa có AI: đặt enabled: true, provider: 'mock'.
   ===================================================================== */
window.AI_CONFIG = {
  enabled: true,                                             // false để tắt AI (máy chủ chưa có khóa thì trang tự trả lời offline)
  provider: 'proxy',                                         // 'proxy' = gọi máy chủ trung gian; 'mock' = AI giả lập để thử
  endpoint: 'https://dashboard-eight-tau.vercel.app/api/ai', // máy chủ trung gian trên Vercel
  model: 'OpenAI',                                           // chỉ để hiển thị; mô hình thật do máy chủ quyết định (AI_MODEL)
  timeoutMs: 90000,                                          // thời gian chờ mỗi lượt gọi AI
  maxSteps: 6,                                               // số lượt tối đa AI được gọi công cụ cho một câu hỏi
  maxToolChars: 24000,                                       // cắt bớt kết quả công cụ quá dài
  reportExtra: ''                                            // yêu cầu chung cho mọi báo cáo, ví dụ 'Văn phong báo cáo hành chính VNPT'
};
