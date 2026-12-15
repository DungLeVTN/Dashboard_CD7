/* =====================================================================
   CẬP NHẬT DỮ LIỆU DASHBOARD TRÊN WEB  –  /api/du-lieu
   GET  -> { current: { url, size, fileName, ids, dataDate, updatedAt, note } | null, history?: [...] }
           Trang dashboard đọc địa chỉ này khi mở; có bản trên máy chủ thì dùng bản đó,
           không có thì dùng du-lieu/tong-hop.json.gz trong repo như trước.

   Luồng quản trị (trình duyệt đã đọc Excel, lọc trùng theo ID báo hỏng, bỏ cột nhạy cảm, nén gzip):
     1. POST { type: 'blob.generate-client-token', ... }  (thư viện @vercel/blob/client tự gửi)
        -> cấp quyền tải tệp thẳng lên kho Blob (tệp lớn, không đi qua hàm này).
     2. POST { action: 'publish', url, meta }   máy chủ đọc phần đầu tệp, kiểm tra không còn cột
        Mã thuê bao / Lý do tồn / Ghi chú / thông tin cá nhân, có đủ cột bắt buộc, rồi đặt làm bản đang dùng.
        Tệp không đạt bị xóa ngay.
     POST { action: 'restore', url }  quay lại một bản cũ     POST { action: 'reset' }  dùng lại tệp trong repo
     POST { action: 'discard', url }  xóa tệp vừa tải nhưng chưa đăng
   Mọi thao tác POST cần đăng nhập quản trị (token ở header Authorization hoặc trong clientPayload).
   ===================================================================== */
'use strict';
const L = require('./_lib');

const MAX_BYTES = 300 * 1048576;
/* Vercel Blob chèn hậu tố ngẫu nhiên trước phần mở rộng cuối: tong-hop-<thời điểm>.json.gz -> tong-hop-<thời điểm>.json-<ngẫu nhiên>.gz */
const PATH_RE = /^du-lieu\/tong-hop-\d{8}-\d{6}(-[A-Za-z0-9]+)?\.json(-[A-Za-z0-9]+)?\.gz$/;
const num = v => (isFinite(+v) ? +v : null);

function publicView(v) {
  if (!v) return null;
  return { url: v.url, size: v.size, fileName: v.fileName, ids: v.ids, rows: v.rows, dataDate: v.dataDate, updatedAt: v.updatedAt, note: v.note, columns: v.columns };
}

async function checkUploaded(url) {
  const S = L.store();
  if (!S.isOwnUrl(url)) throw L.httpError(400, 'Địa chỉ tệp không thuộc kho dữ liệu của dashboard');
  const h = await S.head(url);
  if (!h) throw L.httpError(404, 'Không thấy tệp vừa tải lên');
  if (!PATH_RE.test(h.pathname)) throw L.httpError(400, 'Tên tệp không đúng quy ước du-lieu/tong-hop-*.json.gz');
  if (h.size > MAX_BYTES) { await S.del([url]); throw L.httpError(413, 'Tệp quá lớn'); }
  const info = L.inspectDataHead(await S.readStart(url, 512 * 1024));
  const problems = [];
  if (info.bad.length) problems.push('còn cột cần ẩn danh: ' + info.bad.join(', '));
  if (info.missing.length) problems.push('thiếu cột: ' + info.missing.join(', '));
  if (problems.length) { await S.del([url]); throw L.httpError(422, 'Tệp không được đăng (' + problems.join('; ') + '). Tệp đã bị xóa khỏi kho.'); }
  return { h, info };
}

module.exports = L.wrap(async function (req, res) {
  if (req.method === 'GET') {
    if (!L.blobConfigured()) return L.send(res, 200, { current: null, configured: false }, 'public, max-age=30');
    const admin = L.isAdmin(req);
    const { state } = await L.readState(admin);
    const out = { current: publicView(state.data.current), updatedAt: state.updatedAt || 0 };
    if (admin) out.history = state.data.history.map(publicView);
    return L.send(res, 200, out, admin ? 'no-store' : 'public, max-age=15, s-maxage=20, stale-while-revalidate=40');
  }
  if (req.method !== 'POST') throw L.httpError(405, 'Chỉ nhận GET hoặc POST');
  const b = L.readBody(req);

  /* Bước 1: cấp quyền tải lên trực tiếp từ trình duyệt */
  if (b.type === 'blob.generate-client-token' || b.type === 'blob.upload-completed') {
    if (!process.env.BLOB_READ_WRITE_TOKEN) throw L.httpError(503, 'Chưa có BLOB_READ_WRITE_TOKEN: khi nối kho Blob, chọn thêm "read-write token" (xem README)');
    const out = await L.store().handleUpload({
      request: req, body: b,
      onBeforeGenerateToken: async (pathname, clientPayload) => {
        let tok = '';
        try { tok = JSON.parse(clientPayload || '{}').token; } catch (e) { /* bỏ qua */ }
        L.requireAdmin(req, tok);
        if (!PATH_RE.test(pathname)) throw L.httpError(400, 'Tên tệp không hợp lệ');
        return {
          allowedContentTypes: ['application/gzip', 'application/x-gzip', 'application/octet-stream'],
          maximumSizeInBytes: MAX_BYTES,
          addRandomSuffix: true,
          validUntil: Date.now() + 30 * 60000
        };
      }
    });
    return L.send(res, 200, out);
  }

  L.requireAdmin(req, b.token);
  const S = L.store();

  if (b.action === 'publish') {
    const { h, info } = await checkUploaded(String(b.url || ''));
    const m = b.meta || {};
    const v = {
      url: h.url, pathname: h.pathname, size: h.size, columns: info.header,
      fileName: String(m.fileName || 'tong-hop.json.gz').slice(0, 200),
      ids: num(m.ids), rows: num(m.rows), dataDate: num(m.dataDate),
      note: String(m.note || '').slice(0, 500), updatedAt: Date.now()
    };
    let drop = [];
    await L.updateState(s => {
      if (s.data.current) s.data.history.unshift(s.data.current);
      s.data.current = v;
      drop = s.data.history.slice(L.KEEP_VERSIONS - 1);
      s.data.history = s.data.history.slice(0, L.KEEP_VERSIONS - 1);
    });
    await S.del(drop.map(x => x.url)).catch(e => console.error('Không xóa được bản cũ', e));
    return L.send(res, 200, { current: publicView(v) });
  }
  if (b.action === 'restore') {
    const s2 = await L.updateState(s => {
      const i = s.data.history.findIndex(x => x.url === b.url);
      if (i < 0) throw L.httpError(404, 'Không tìm thấy bản dữ liệu cần khôi phục');
      const pick = s.data.history.splice(i, 1)[0];
      if (s.data.current) s.data.history.unshift(s.data.current);
      s.data.current = Object.assign({}, pick, { restoredAt: Date.now() });
    });
    return L.send(res, 200, { current: publicView(s2.data.current) });
  }
  if (b.action === 'reset') {
    await L.updateState(s => {
      if (s.data.current) s.data.history.unshift(s.data.current);
      s.data.current = null;
      s.data.history = s.data.history.slice(0, L.KEEP_VERSIONS);
    });
    return L.send(res, 200, { current: null });
  }
  if (b.action === 'discard') {
    const url = String(b.url || '');
    if (!S.isOwnUrl(url)) throw L.httpError(400, 'Địa chỉ tệp không hợp lệ');
    const { state } = await L.readState(true);
    if ((state.data.current && state.data.current.url === url) || state.data.history.some(x => x.url === url)) throw L.httpError(400, 'Không xóa bản đang dùng hoặc trong lịch sử');
    await S.del([url]);
    return L.send(res, 200, { ok: true });
  }
  throw L.httpError(400, 'action không hợp lệ');
});

