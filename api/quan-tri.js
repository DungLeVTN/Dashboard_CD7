/* =====================================================================
   ĐĂNG NHẬP QUẢN TRỊ  –  /api/quan-tri
   GET                         -> { ready: {password, blob, uploadToken}, admin: bool }  (kiểm tra cấu hình)
   POST { action: 'login', password } -> { token, exp }
   Mật khẩu đặt ở biến môi trường ADMIN_PASSWORD, không nằm trong mã nguồn.
   ===================================================================== */
'use strict';
const L = require('./_lib');

module.exports = L.wrap(async function (req, res) {
  if (req.method === 'GET') {
    return L.send(res, 200, {
      ready: {
        password: !!process.env.ADMIN_PASSWORD,
        blob: L.blobConfigured(),
        uploadToken: !!process.env.BLOB_READ_WRITE_TOKEN,
        tokenVar: L.BLOB_TOKEN_VAR || null,  // tên biến chứa khóa kho Blob (chỉ tên, không có giá trị)
        local: !!process.env.XLDV_NOI_BO      // chạy bằng may-chu-noi-bo/server.js: kho là thư mục trên ổ đĩa
      },
      admin: !!process.env.ADMIN_PASSWORD && L.isAdmin(req)
    });
  }
  if (req.method !== 'POST') throw L.httpError(405, 'Chỉ nhận GET hoặc POST');
  const b = L.readBody(req);
  if (b.action === 'login') return L.send(res, 200, L.login(req, b.password));
  throw L.httpError(400, 'action không hợp lệ');
});
