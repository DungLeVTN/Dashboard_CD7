#!/usr/bin/env node
/* =====================================================================
   MÁY CHỦ NỘI BỘ CHO DASHBOARD XLDV-FIBER (chạy trong mạng LAN, không cần internet)
   ---------------------------------------------------------------------
   - Phục vụ trang dashboard (index.html, du-lieu/, vendor/...) từ thư mục repo.
   - Chạy luôn các API trong thư mục api/ (thông báo, đăng nhập quản trị, cập nhật dữ liệu,
     AI) với kho lưu trữ là thư mục trên ổ đĩa thay cho Vercel Blob.
   - Không cần cài thư viện (npm install): chỉ cần Node.js 20 trở lên.

   Chạy:   node may-chu-noi-bo/server.js            (hoặc chay-may-chu.bat / chay-may-chu.sh)
   Cấu hình: may-chu-noi-bo/cau-hinh.env (chép từ cau-hinh.mau.env), hoặc biến môi trường:
     PORT (mặc định 8080), HOST (mặc định 0.0.0.0 = mọi máy trong LAN vào được),
     KHO_DIR (mặc định may-chu-noi-bo/kho), ADMIN_PASSWORD, ADMIN_SECRET,
     AI_PROVIDER / AI_API_URL / AI_API_KEY / AI_MODEL (chỉ khi có máy chủ AI trong mạng nội bộ).
   ===================================================================== */
'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ROOT = path.resolve(__dirname, '..');           // thư mục repo (chứa index.html)
const HERE = __dirname;

/* ---------------------- Đọc cấu hình ---------------------- */
function loadEnvFile(file) {
  if (!fs.existsSync(file)) return false;
  const text = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '');
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith('#')) continue;
    const i = line.indexOf('=');
    if (i < 1) continue;
    const k = line.slice(0, i).trim();
    let v = line.slice(i + 1).trim();
    if (/^(['"]).*\1$/.test(v)) v = v.slice(1, -1);
    if (process.env[k] === undefined) process.env[k] = v;   // biến môi trường đặt sẵn được ưu tiên
  }
  return true;
}
const ENV_FILE = process.env.CAU_HINH || path.join(HERE, 'cau-hinh.env');
const envLoaded = loadEnvFile(ENV_FILE);

const PORT = +(process.env.PORT || 8080);
const HOST = process.env.HOST || '0.0.0.0';
const KHO = path.resolve(process.env.KHO_DIR || path.join(HERE, 'kho'));
const KHO_URL = '/kho/';                               // tệp dữ liệu do quản trị viên đăng: /kho/du-lieu/...
const MAX_UPLOAD = 300 * 1048576;
const MAX_JSON = 4 * 1048576;

// Báo cho api/ biết đang chạy nội bộ: kho là thư mục trên ổ đĩa, không cần khóa Vercel Blob.
process.env.XLDV_NOI_BO = '1';
if (!process.env.BLOB_STORE_ID) process.env.BLOB_STORE_ID = 'noi-bo';
// AI nội bộ: có địa chỉ máy chủ AI mà chưa chọn nhà cung cấp thì coi là API kiểu OpenAI.
if (!process.env.AI_PROVIDER && process.env.AI_API_URL) process.env.AI_PROVIDER = 'openai';

const L = require(path.join(ROOT, 'api', '_lib'));
const HANDLERS = {
  '/api/thong-bao': require(path.join(ROOT, 'api', 'thong-bao')),
  '/api/du-lieu': require(path.join(ROOT, 'api', 'du-lieu')),
  '/api/quan-tri': require(path.join(ROOT, 'api', 'quan-tri')),
  '/api/ai': require(path.join(ROOT, 'api', 'ai'))
};
const AI = HANDLERS['/api/ai'].CONFIG;
const aiReady = () => AI.provider === 'mock' || (AI.provider !== 'none' && !!AI.apiUrl && (!!AI.apiKey || !/api\.openai\.com/i.test(AI.apiUrl)));

/* ---------------------- Kho lưu trữ trên ổ đĩa (thay Vercel Blob) ---------------------- */
function khoPath(pathname) {
  const p = path.resolve(KHO, pathname);
  if (p !== KHO && !p.startsWith(KHO + path.sep)) throw L.httpError(400, 'Đường dẫn kho không hợp lệ');
  return p;
}
function urlToPathname(url) {
  const u = String(url || '');
  if (!u.startsWith(KHO_URL)) return null;
  const p = decodeURIComponent(u.slice(KHO_URL.length).split('?')[0]);
  if (!/^du-lieu\/[A-Za-z0-9._-]+$/.test(p)) return null;
  return p;
}
const etagOf = buf => crypto.createHash('sha1').update(buf).digest('hex');
const LOCAL_STORE = {
  async readJson(pathname) {
    let buf;
    try { buf = await fs.promises.readFile(khoPath(pathname)); } catch (e) { if (e.code === 'ENOENT') return null; throw e; }
    return { value: JSON.parse(buf.toString('utf8')), etag: etagOf(buf) };
  },
  async writeJson(pathname, value, etag) {
    const file = khoPath(pathname);
    if (etag) {
      let cur = null;
      try { cur = etagOf(await fs.promises.readFile(file)); } catch (e) { if (e.code !== 'ENOENT') throw e; }
      if (cur !== etag) throw L.httpError(409, 'Có người vừa cập nhật cùng lúc, hãy thử lại');
    }
    await fs.promises.mkdir(path.dirname(file), { recursive: true });
    const tmp = file + '.' + process.pid + '.tmp';
    await fs.promises.writeFile(tmp, JSON.stringify(value));
    await fs.promises.rename(tmp, file);
  },
  async head(url) {
    const p = urlToPathname(url);
    if (!p) return null;
    try { const st = await fs.promises.stat(khoPath(p)); return { url: KHO_URL + p, pathname: p, size: st.size, uploadedAt: st.mtime }; } catch (e) { return null; }
  },
  async del(urls) {
    for (const u of urls || []) {
      const p = urlToPathname(u);
      if (p) await fs.promises.unlink(khoPath(p)).catch(() => {});
    }
  },
  async readStart(url, maxBytes) {
    const p = urlToPathname(url);
    const fh = await fs.promises.open(khoPath(p), 'r');
    try { const buf = Buffer.alloc(maxBytes); const { bytesRead } = await fh.read(buf, 0, maxBytes, 0); return buf.subarray(0, bytesRead); } finally { await fh.close(); }
  },
  isOwnUrl(url) { return !!urlToPathname(url); },
  async handleUpload() { throw L.httpError(400, 'Máy chủ nội bộ nhận tệp qua /api/tai-len, hãy tải lại trang (Ctrl+F5)'); }
};
L.setStore(LOCAL_STORE);

/* Nhận tệp dữ liệu từ trang quản trị: PUT /api/tai-len?ten=du-lieu/tong-hop-YYYYMMDD-HHMMSS.json.gz */
async function handleUploadLocal(req, res, q) {
  if (req.method !== 'PUT' && req.method !== 'POST') throw L.httpError(405, 'Chỉ nhận PUT');
  L.requireAdmin(req);
  const m = String(q.get('ten') || '').match(/^du-lieu\/(tong-hop-\d{8}-\d{6})\.json\.gz$/);
  if (!m) throw L.httpError(400, 'Tên tệp không đúng quy ước du-lieu/tong-hop-*.json.gz');
  const len = +(req.headers['content-length'] || 0);
  if (len > MAX_UPLOAD) throw L.httpError(413, 'Tệp quá lớn');
  const pathname = 'du-lieu/' + m[1] + '-' + crypto.randomBytes(4).toString('hex') + '.json.gz';
  const file = khoPath(pathname);
  await fs.promises.mkdir(path.dirname(file), { recursive: true });
  let n = 0;
  await new Promise((resolve, reject) => {
    const out = fs.createWriteStream(file);
    req.on('data', c => { n += c.length; if (n > MAX_UPLOAD) { req.destroy(); out.destroy(); reject(L.httpError(413, 'Tệp quá lớn')); } });
    req.on('error', reject); out.on('error', reject); out.on('finish', resolve);
    req.pipe(out);
  }).catch(async e => { await fs.promises.unlink(file).catch(() => {}); throw e; });
  L.send(res, 200, { url: KHO_URL + pathname, pathname, size: n });
}

/* ---------------------- Cấu hình phía trang (thay may-chu-config.js, ai-config.js) ---------------------- */
function serverConfigJs() {
  return '/* Tạo bởi máy chủ nội bộ (may-chu-noi-bo/server.js): dùng chính máy chủ này cho thông báo và dữ liệu */\n'
    + 'window.SERVER_CONFIG = { base: location.origin, noiBo: true, pollMinutes: 5, timeoutMs: 8000 };\n';
}
function aiConfigJs() {
  const on = aiReady();
  const cfg = {
    enabled: on, provider: 'proxy', endpoint: '__ORIGIN__/api/ai',
    model: on ? String(process.env.AI_LABEL || AI.model || 'AI nội bộ') : 'offline',
    timeoutMs: +(process.env.AI_PAGE_TIMEOUT_MS || 90000), maxSteps: 6, maxToolChars: 24000, reportExtra: ''
  };
  return '/* Tạo bởi máy chủ nội bộ: ' + (on ? 'AI qua máy chủ AI trong mạng nội bộ' : 'chưa cấu hình AI nội bộ, trợ lý trả lời offline') + ' */\n'
    + 'window.AI_CONFIG = ' + JSON.stringify(cfg).replace('"__ORIGIN__/api/ai"', 'location.origin + "/api/ai"') + ';\n';
}

/* ---------------------- Phục vụ tệp tĩnh ---------------------- */
const MIME = {
  '.html': 'text/html; charset=utf-8', '.htm': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8',
  '.gz': 'application/gzip', '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', '.md': 'text/markdown; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon', '.woff': 'font/woff', '.woff2': 'font/woff2', '.pdf': 'application/pdf'
};
/* Không cho tải: mã máy chủ, cấu hình có mật khẩu, kho, thư mục ẩn (.git, .env...) */
const DENY_TOP = new Set(['api', 'may-chu-noi-bo', 'node_modules', 'test', 'cong-cu']);
function staticFile(pathname) {
  let rel;
  try { rel = decodeURIComponent(pathname); } catch (e) { return null; }
  if (rel.includes('\0')) return null;
  const parts = rel.split('/').filter(Boolean);
  if (parts.some(s => s.startsWith('.') || s === '..') || (parts.length && DENY_TOP.has(parts[0]))) return null;
  if (parts.length === 1 && /\.(bat|sh|ps1|env)$/i.test(parts[0])) return null;
  const file = path.resolve(ROOT, parts.join(path.sep) || 'index.html');
  if (file !== ROOT && !file.startsWith(ROOT + path.sep)) return null;
  return file;
}
function sendFile(req, res, file, cacheControl) {
  fs.stat(file, (err, st) => {
    if (!err && st.isDirectory()) return sendFile(req, res, path.join(file, 'index.html'), cacheControl);
    if (err || !st.isFile()) return L.send(res, 404, { error: 'Không tìm thấy' });
    const etag = '"' + st.size.toString(36) + '-' + Math.floor(st.mtimeMs).toString(36) + '"';
    res.setHeader('ETag', etag);
    res.setHeader('Last-Modified', st.mtime.toUTCString());
    res.setHeader('Cache-Control', cacheControl || 'no-cache');
    res.setHeader('X-Content-Type-Options', 'nosniff');
    if (req.headers['if-none-match'] === etag) { res.statusCode = 304; return res.end(); }
    res.statusCode = 200;
    res.setHeader('Content-Type', MIME[path.extname(file).toLowerCase()] || 'application/octet-stream');
    res.setHeader('Content-Length', st.size);
    if (req.method === 'HEAD') return res.end();
    fs.createReadStream(file).on('error', () => res.destroy()).pipe(res);
  });
}

/* ---------------------- Đọc thân yêu cầu JSON cho api/ ---------------------- */
function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    if (req.method === 'GET' || req.method === 'HEAD' || req.method === 'OPTIONS') return resolve('');
    const chunks = []; let n = 0;
    req.on('data', c => { n += c.length; if (n > MAX_JSON) { reject(L.httpError(413, 'Yêu cầu quá lớn')); req.destroy(); } else chunks.push(c); });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

/* ---------------------- Máy chủ ---------------------- */
const server = http.createServer(async (req, res) => {
  const started = Date.now();
  res.on('finish', () => { if (req.url.startsWith('/api/') && req.method !== 'GET') console.log(new Date().toISOString(), req.method, req.url.split('?')[0], res.statusCode, (Date.now() - started) + 'ms'); });
  try {
    const u = new URL(req.url, 'http://x');
    const p = u.pathname;
    /* Trang mở trên chính máy chủ này (http://ten-may:8080): các api/ chỉ tin trang https hoặc localhost,
       nên yêu cầu cùng nguồn được coi như từ localhost. Trang ở nơi khác vẫn bị kiểm tra như trên Vercel. */
    const origin = req.headers.origin;
    if (origin && req.headers.host && (origin === 'http://' + req.headers.host || origin === 'https://' + req.headers.host)) req.headers.origin = 'http://localhost';

    if (p === '/api/tai-len') return await handleUploadLocal(req, res, u.searchParams);
    if (p === '/api/suc-khoe') return L.send(res, 200, { ok: true, noiBo: true, ai: aiReady(), matKhau: !!process.env.ADMIN_PASSWORD, kho: KHO });
    const h = HANDLERS[p.replace(/\/+$/, '')];
    if (h) {
      req.body = await readJsonBody(req);
      return await h(req, res);
    }
    if (p.startsWith('/api/')) return L.send(res, 404, { error: 'Không có API ' + p });
    if (req.method !== 'GET' && req.method !== 'HEAD') return L.send(res, 405, { error: 'Chỉ nhận GET' });

    if (p === '/may-chu-config.js' || p === '/ai-config.js') {
      const body = p === '/ai-config.js' ? aiConfigJs() : serverConfigJs();
      res.setHeader('Content-Type', 'text/javascript; charset=utf-8');
      res.setHeader('Cache-Control', 'no-store');
      return res.end(req.method === 'HEAD' ? undefined : body);
    }
    if (p.startsWith(KHO_URL)) {
      const kp = urlToPathname(p);
      if (!kp) return L.send(res, 404, { error: 'Không tìm thấy' });
      return sendFile(req, res, khoPath(kp), 'public, max-age=31536000, immutable'); // tên tệp có dấu thời gian, không đổi nội dung
    }
    const file = staticFile(p);
    if (!file) return L.send(res, 404, { error: 'Không tìm thấy' });
    return sendFile(req, res, file);
  } catch (e) {
    if (!e.status) console.error(e);
    if (!res.headersSent) L.send(res, e.status || 500, { error: e.status ? e.message : 'Lỗi máy chủ' });
    else res.destroy();
  }
});
server.requestTimeout = 30 * 60000; // tải lên tệp lớn qua mạng chậm

function lanAddresses() {
  const out = [];
  for (const list of Object.values(require('os').networkInterfaces())) for (const a of list || []) if (a.family === 'IPv4' && !a.internal) out.push(a.address);
  return out;
}

if (require.main === module) {
  server.listen(PORT, HOST, () => {
    console.log('Dashboard XLDV-Fiber - may chu noi bo dang chay');
    console.log('  Thu muc trang : ' + ROOT);
    console.log('  Kho du lieu   : ' + KHO);
    console.log('  Cau hinh      : ' + (envLoaded ? ENV_FILE : 'chua co ' + path.relative(ROOT, ENV_FILE) + ' (chep tu cau-hinh.mau.env)'));
    console.log('  Quan tri      : ' + (process.env.ADMIN_PASSWORD ? 'da dat mat khau' : 'CHUA dat ADMIN_PASSWORD (khong dang duoc thong bao, du lieu)'));
    console.log('  AI            : ' + (aiReady() ? 'qua ' + AI.apiUrl + ' (' + AI.model + ')' : 'tat, tro ly tra loi offline'));
    console.log('  Mo tren may nay: http://localhost:' + PORT + '/');
    for (const ip of lanAddresses()) console.log('  Mo tu may khac : http://' + ip + ':' + PORT + '/');
    console.log('Nhan Ctrl+C de dung.');
  });
  server.on('error', e => {
    if (e.code === 'EADDRINUSE') console.error('Cong ' + PORT + ' dang bi chuong trinh khac dung. Dat PORT=... trong cau-hinh.env.');
    else console.error(e);
    process.exit(1);
  });
}
module.exports = { server, LOCAL_STORE, staticFile, aiReady };
