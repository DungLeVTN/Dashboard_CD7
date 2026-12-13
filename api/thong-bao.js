/* =====================================================================
   THÔNG BÁO THEO ĐẦU MỤC  –  /api/thong-bao
   GET                    -> { notices: [...] } các thông báo đang hiệu lực (ai cũng đọc được)
   GET (kèm quyền quản trị) ?all=1 -> mọi thông báo, kể cả hết hạn
   POST { action: 'save', notice }   tạo mới hoặc sửa (có id thì sửa)      [quản trị]
   POST { action: 'delete', id }     xóa                                  [quản trị]

   Một thông báo: { id, topic (đầu mục), level: info|warn|urgent, title, body,
                    provs: ['HNI', ...] (bỏ trống = toàn quốc), from, to (ms, bỏ trống = không giới hạn),
                    popup: true|false (hiện hộp nổi khi mở trang), createdAt, updatedAt }
   ===================================================================== */
'use strict';
const crypto = require('crypto');
const L = require('./_lib');

const LEVELS = ['info', 'warn', 'urgent'];
const MAX_NOTICES = 200;
const str = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').trim().slice(0, n);
const ms = v => { if (v == null || v === '') return null; const t = typeof v === 'number' ? v : Date.parse(v); return isFinite(t) ? t : null; };

function clean(n, old) {
  const o = {
    id: old ? old.id : 'tb_' + Date.now().toString(36) + crypto.randomBytes(3).toString('hex'),
    topic: str(n.topic, 60) || 'Chung',
    level: LEVELS.includes(n.level) ? n.level : 'info',
    title: str(n.title, 160),
    body: str(n.body, 4000),
    provs: (Array.isArray(n.provs) ? n.provs : String(n.provs || '').split(/[,;\s]+/))
      .map(p => str(p, 3).toUpperCase()).filter(p => /^[A-Z]{3}$/.test(p)).slice(0, 34),
    from: ms(n.from), to: ms(n.to),
    popup: n.popup === undefined ? true : !!n.popup,
    createdAt: old ? old.createdAt : Date.now(),
    updatedAt: Date.now()
  };
  if (!o.title) throw L.httpError(400, 'Thông báo cần có tiêu đề');
  if (o.from && o.to && o.to < o.from) throw L.httpError(400, 'Ngày kết thúc phải sau ngày bắt đầu');
  return o;
}
const active = (n, now) => (!n.from || n.from <= now) && (!n.to || n.to >= now);
const order = (a, b) => LEVELS.indexOf(b.level) - LEVELS.indexOf(a.level) || (b.updatedAt || 0) - (a.updatedAt || 0);

module.exports = L.wrap(async function (req, res) {
  if (req.method === 'GET') {
    if (!L.blobConfigured()) return L.send(res, 200, { notices: [], configured: false }, 'public, max-age=30');
    const admin = L.isAdmin(req);
    const { state } = await L.readState(admin);
    const now = Date.now();
    const list = state.notices.filter(n => (admin && /[?&]all=1/.test(req.url || '')) || active(n, now)).sort(order);
    return L.send(res, 200, { notices: list, now: now }, admin ? 'no-store' : 'public, max-age=20, s-maxage=20, stale-while-revalidate=40');
  }
  if (req.method !== 'POST') throw L.httpError(405, 'Chỉ nhận GET hoặc POST');
  const b = L.readBody(req);
  L.requireAdmin(req, b.token);
  if (b.action === 'save') {
    const saved = await L.updateState(s => {
      const n = b.notice || {};
      const i = n.id ? s.notices.findIndex(x => x.id === n.id) : -1;
      if (n.id && i < 0) throw L.httpError(404, 'Không tìm thấy thông báo cần sửa (có thể đã bị xóa)');
      const o = clean(n, i >= 0 ? s.notices[i] : null);
      if (i >= 0) s.notices[i] = o; else s.notices.unshift(o);
      // Giới hạn số lượng: bỏ bớt thông báo đã hết hạn lâu nhất
      if (s.notices.length > MAX_NOTICES) s.notices = s.notices.sort(order).slice(0, MAX_NOTICES);
      return o;
    });
    return L.send(res, 200, { notice: saved });
  }
  if (b.action === 'delete') {
    await L.updateState(s => {
      const before = s.notices.length;
      s.notices = s.notices.filter(x => x.id !== b.id);
      if (s.notices.length === before) throw L.httpError(404, 'Không tìm thấy thông báo');
    });
    return L.send(res, 200, { ok: true });
  }
  throw L.httpError(400, 'action phải là save hoặc delete');
});
