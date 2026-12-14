/* =====================================================================
   PHẦN DÙNG CHUNG CHO MÁY CHỦ THÔNG BÁO + DỮ LIỆU (Vercel Functions)
   ---------------------------------------------------------------------
   Tệp bắt đầu bằng dấu "_" nên Vercel không biến nó thành đường dẫn API.

   Biến môi trường (Vercel > Project > Settings > Environment Variables):
     ADMIN_PASSWORD         mật khẩu quản trị (bắt buộc, tự đặt, tối thiểu 10 ký tự)
     ADMIN_SECRET           chuỗi ngẫu nhiên dài để ký phiên đăng nhập (nên đặt; nếu bỏ trống
                            thì suy ra từ ADMIN_PASSWORD)
     BLOB_READ_WRITE_TOKEN  Vercel tự thêm khi nối kho Blob và chọn "Add a read-write token"
                            (cần cho việc tải tệp dữ liệu lớn từ trình duyệt lên kho)
     ALLOWED_ORIGINS        các trang được gọi, cách nhau dấu phẩy; mặc định lấy AI_ALLOWED_ORIGINS
                            hoặc https://dunglevtn.github.io
     ADMIN_SESSION_HOURS    số giờ giữ phiên đăng nhập, mặc định 8

   Lưu trữ: một kho Vercel Blob dạng PUBLIC.
     trang-thai.json                    thông báo + con trỏ tới bản dữ liệu đang dùng (không chứa bí mật)
     du-lieu/tong-hop-<thời điểm>-*.json.gz  từng bản dữ liệu (không ghi đè, giữ 6 bản gần nhất)
   ===================================================================== */
'use strict';
const crypto = require('crypto');

/* Khi nối kho Blob mà đổi tiền tố biến (ví dụ DASHBOARD_READ_WRITE_TOKEN thay cho BLOB_READ_WRITE_TOKEN),
   tìm biến *_READ_WRITE_TOKEN có khóa kho Blob rồi gán sang tên chuẩn để thư viện @vercel/blob dùng được. */
function adoptBlobToken(env) {
  if (env.BLOB_READ_WRITE_TOKEN) return 'BLOB_READ_WRITE_TOKEN';
  const name = Object.keys(env).find(k => /_READ_WRITE_TOKEN$/.test(k) && /^vercel_blob_rw_/.test(String(env[k] || '')));
  if (name) env.BLOB_READ_WRITE_TOKEN = env[name];
  return name || '';
}
const BLOB_TOKEN_VAR = adoptBlobToken(process.env);

const STATE_PATH = 'trang-thai.json';
const DATA_PREFIX = 'du-lieu/';
const KEEP_VERSIONS = 6;
const SESSION_HOURS = +(process.env.ADMIN_SESSION_HOURS || 8);

/* Cột không được đưa lên web (ẩn danh). Khớp theo tên cột, không phân biệt hoa thường. */
const FORBIDDEN_COLUMNS = ['Mã thuê bao', 'Lý do tồn', 'Ghi chú'];
const FORBIDDEN_PATTERN = /e-?mail|địa chỉ|dia chi|điện thoại|dien thoai|\bsđt\b|\bsdt\b|họ tên|ho ten|nhân viên|nhan vien|người xử lý|nguoi xu ly/i;
const REQUIRED_COLUMNS = ['ID báo hỏng', 'Mã tỉnh', 'Ngày báo hỏng'];

function httpError(status, msg) { const e = new Error(msg); e.status = status; return e; }

/* ---------------------- CORS ---------------------- */
function allowedOrigins() {
  return (process.env.ALLOWED_ORIGINS || process.env.AI_ALLOWED_ORIGINS || 'https://dunglevtn.github.io')
    .split(',').map(s => s.trim().replace(/\/+$/, '')).filter(Boolean);
}
function originOk(req) {
  const origin = req.headers.origin || '';
  if (!origin) return true; // gọi cùng trang hoặc không qua trình duyệt
  const list = allowedOrigins();
  if (list.includes('*') || list.includes(origin)) return true;
  if (/^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(origin)) return true;
  const host = req.headers['x-forwarded-host'] || req.headers.host || '';
  return host && origin === 'https://' + host; // trang mở thẳng trên tên miền Vercel của dự án
}
function cors(req, res, methods) {
  const origin = req.headers.origin || '';
  if (origin && originOk(req)) { res.setHeader('Access-Control-Allow-Origin', origin); res.setHeader('Vary', 'Origin'); }
  else if (origin && req.method === 'GET') res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', methods || 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  res.setHeader('Access-Control-Max-Age', '600');
}
function send(res, status, obj, cache) {
  res.statusCode = status;
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', cache || 'no-store');
  res.end(JSON.stringify(obj));
}
function clientIp(req) {
  return String(req.headers['x-forwarded-for'] || (req.socket && req.socket.remoteAddress) || '').split(',')[0].trim();
}
function readBody(req) {
  let b = req.body;
  if (b == null || b === '') return {};
  if (Buffer.isBuffer(b)) b = b.toString('utf8');
  if (typeof b === 'string') { try { return JSON.parse(b); } catch (e) { throw httpError(400, 'Nội dung gửi lên không phải JSON'); } }
  return b;
}
/* Bọc một handler: CORS, OPTIONS, kiểm tra trang gọi, trả lỗi gọn. */
function wrap(fn, methods) {
  return async function handler(req, res) {
    cors(req, res, methods);
    if (req.method === 'OPTIONS') { res.statusCode = 204; return res.end(); }
    try {
      if (req.method !== 'GET' && !originOk(req)) throw httpError(403, 'Trang gọi không nằm trong ALLOWED_ORIGINS');
      await fn(req, res);
    } catch (e) {
      if (!e.status) console.error(e);
      send(res, e.status || 500, { error: e.status ? e.message : 'Lỗi máy chủ: ' + (e && e.message || e) });
    }
  };
}

/* ---------------------- Giới hạn tần suất (theo IP, trong bộ nhớ) ---------------------- */
const HITS = new Map();
function limited(key, max, windowMs) {
  const now = Date.now(), arr = (HITS.get(key) || []).filter(t => now - t < windowMs);
  arr.push(now); HITS.set(key, arr);
  if (HITS.size > 5000) HITS.clear();
  return arr.length > max;
}

/* ---------------------- Đăng nhập quản trị ---------------------- */
function secret() {
  const pw = process.env.ADMIN_PASSWORD || '';
  if (!pw) throw httpError(503, 'Máy chủ chưa đặt ADMIN_PASSWORD');
  // Khóa ký gồm cả mật khẩu: đổi mật khẩu thì mọi phiên cũ hết hiệu lực.
  return crypto.createHash('sha256').update('xldv-fiber|' + (process.env.ADMIN_SECRET || '') + '|' + pw).digest();
}
const b64u = buf => Buffer.from(buf).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
function sign(payload) { return b64u(crypto.createHmac('sha256', secret()).update(payload).digest()); }
function safeEqual(a, b) {
  const x = Buffer.from(String(a)), y = Buffer.from(String(b));
  return x.length === y.length && crypto.timingSafeEqual(x, y);
}
function login(req, password) {
  const ip = clientIp(req);
  if (limited('login:' + ip, 5, 60000) || limited('login-h:' + ip, 30, 3600000)) throw httpError(429, 'Nhập sai quá nhiều lần, thử lại sau ít phút');
  const pw = process.env.ADMIN_PASSWORD || '';
  if (!pw) throw httpError(503, 'Máy chủ chưa đặt ADMIN_PASSWORD');
  const a = crypto.createHash('sha256').update(String(password || '')).digest();
  const b = crypto.createHash('sha256').update(pw).digest();
  if (!crypto.timingSafeEqual(a, b)) throw httpError(401, 'Sai mật khẩu quản trị');
  const exp = Date.now() + SESSION_HOURS * 3600000;
  const payload = b64u(JSON.stringify({ r: 'admin', exp: exp, n: crypto.randomBytes(6).toString('hex') }));
  return { token: payload + '.' + sign(payload), exp: exp };
}
function verifyToken(token) {
  const parts = String(token || '').split('.');
  if (parts.length !== 2 || !safeEqual(sign(parts[0]), parts[1])) return false;
  try {
    const p = JSON.parse(Buffer.from(parts[0].replace(/-/g, '+').replace(/_/g, '/'), 'base64').toString('utf8'));
    return p.r === 'admin' && p.exp > Date.now();
  } catch (e) { return false; }
}
function bearer(req) { const h = String(req.headers.authorization || ''); return h.startsWith('Bearer ') ? h.slice(7).trim() : ''; }
function isAdmin(req, tokenFromBody) { return verifyToken(bearer(req) || tokenFromBody || ''); }
function requireAdmin(req, tokenFromBody) {
  if (!isAdmin(req, tokenFromBody)) throw httpError(401, 'Phiên quản trị đã hết hạn, hãy đăng nhập lại');
}

/* ---------------------- Kho lưu trữ (Vercel Blob, có thể thay khi kiểm thử) ---------------------- */
let STORE = null;
function blobConfigured() { return !!(process.env.BLOB_READ_WRITE_TOKEN || process.env.BLOB_STORE_ID); }
function store() {
  if (STORE) return STORE;
  if (!blobConfigured()) throw httpError(503, 'Chưa nối kho Vercel Blob cho dự án (xem README, mục Thông báo và cập nhật dữ liệu trên web)');
  const blob = require('@vercel/blob');
  STORE = {
    async readJson(pathname) {
      let h;
      try { h = await blob.head(pathname); } catch (e) { if (e instanceof blob.BlobNotFoundError) return null; throw e; }
      // Tham số v đổi theo mỗi lần ghi để không đọc phải bản cũ trong bộ nhớ đệm CDN.
      const r = await fetch(h.url + '?v=' + encodeURIComponent(h.etag || +new Date(h.uploadedAt)), { cache: 'no-store' });
      if (!r.ok) throw new Error('Không đọc được ' + pathname + ' (' + r.status + ')');
      return { value: await r.json(), etag: h.etag };
    },
    async writeJson(pathname, value, etag) {
      try {
        await blob.put(pathname, JSON.stringify(value), {
          access: 'public', addRandomSuffix: false, allowOverwrite: true, contentType: 'application/json; charset=utf-8',
          cacheControlMaxAge: 60, ifMatch: etag || undefined
        });
      } catch (e) {
        if (blob.BlobPreconditionFailedError && e instanceof blob.BlobPreconditionFailedError) throw httpError(409, 'Có người vừa cập nhật cùng lúc, hãy thử lại');
        throw e;
      }
    },
    async head(url) { try { return await blob.head(url); } catch (e) { if (e instanceof blob.BlobNotFoundError) return null; throw e; } },
    async del(urls) { if (urls && urls.length) await blob.del(urls); },
    async readStart(url, maxBytes) {
      const r = await fetch(url, { headers: { Range: 'bytes=0-' + (maxBytes - 1) } });
      if (!r.ok && r.status !== 206) throw new Error('Không đọc được tệp vừa tải (' + r.status + ')');
      // Nếu CDN bỏ qua Range thì chỉ đọc phần đầu luồng rồi dừng.
      const reader = r.body.getReader(), chunks = []; let n = 0;
      while (n < maxBytes) { const { done, value } = await reader.read(); if (done) break; chunks.push(Buffer.from(value)); n += value.length; }
      reader.cancel().catch(() => {});
      return Buffer.concat(chunks).subarray(0, maxBytes);
    },
    isOwnUrl(url) { return /^https:\/\/[a-z0-9-]+\.public\.blob\.vercel-storage\.com\//i.test(String(url)); },
    async handleUpload(opts) { return require('@vercel/blob/client').handleUpload(opts); }
  };
  return STORE;
}
function setStore(s) { STORE = s; CACHE.at = 0; }

/* Trạng thái chung: { notices: [], data: { current, history }, updatedAt } */
const CACHE = { at: 0, val: null };
function emptyState() { return { notices: [], data: { current: null, history: [] }, updatedAt: 0 }; }
async function readState(fresh) {
  if (!fresh && CACHE.val && Date.now() - CACHE.at < 15000) return CACHE.val;
  const r = await store().readJson(STATE_PATH);
  const s = r ? r.value : emptyState();
  s.notices = Array.isArray(s.notices) ? s.notices : [];
  s.data = s.data || { current: null, history: [] };
  s.data.history = Array.isArray(s.data.history) ? s.data.history : [];
  const val = { state: s, etag: r ? r.etag : null };
  CACHE.val = val; CACHE.at = Date.now();
  return val;
}
/* Đọc mới nhất, sửa, ghi lại có kiểm tra ETag (tránh hai người ghi đè nhau). */
async function updateState(mutator) {
  const { state, etag } = await readState(true);
  const s = JSON.parse(JSON.stringify(state));
  const out = await mutator(s);
  s.updatedAt = Date.now();
  await store().writeJson(STATE_PATH, s, etag);
  CACHE.val = { state: s, etag: null }; CACHE.at = 0;
  return out === undefined ? s : out;
}

/* ---------------------- Kiểm tra ẩn danh tệp dữ liệu ---------------------- */
/* Đọc phần đầu tệp .json.gz, lấy dòng tiêu đề của aoa, kiểm tra cột cấm và cột bắt buộc. */
function inspectDataHead(gzBuf) {
  const zlib = require('zlib');
  let text = '';
  try {
    text = zlib.gunzipSync(gzBuf, { finishFlush: zlib.constants.Z_SYNC_FLUSH }).toString('utf8');
  } catch (e) { throw httpError(400, 'Tệp dữ liệu không phải gzip hợp lệ'); }
  if (!/^\s*\{/.test(text)) throw httpError(400, 'Tệp dữ liệu không đúng định dạng tong-hop.json.gz');
  const m = text.match(/"aoa"\s*:\s*\[\s*(\[[^\]]*\])/);
  if (!m) throw httpError(400, 'Không tìm thấy bảng dữ liệu (aoa) trong tệp');
  let header;
  try { header = JSON.parse(m[1]).map(x => String(x == null ? '' : x).trim()); } catch (e) { throw httpError(400, 'Dòng tiêu đề trong tệp không hợp lệ'); }
  const low = header.map(h => h.toLowerCase());
  const bad = header.filter((h, i) => FORBIDDEN_COLUMNS.some(f => f.toLowerCase() === low[i]) || FORBIDDEN_PATTERN.test(h));
  const missing = REQUIRED_COLUMNS.filter(r => !low.includes(r.toLowerCase()));
  const kind = (text.match(/"kind"\s*:\s*"([^"]*)"/) || [])[1] || '';
  return { header, bad, missing, kind };
}

module.exports = {
  STATE_PATH, DATA_PREFIX, KEEP_VERSIONS, FORBIDDEN_COLUMNS, REQUIRED_COLUMNS,
  httpError, wrap, send, readBody, clientIp, limited,
  login, verifyToken, isAdmin, requireAdmin, bearer,
  store, setStore, blobConfigured, adoptBlobToken, BLOB_TOKEN_VAR, readState, updateState, emptyState, inspectDataHead
};
