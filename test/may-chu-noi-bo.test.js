/* Kiểm thử máy chủ nội bộ (may-chu-noi-bo/server.js): trang tĩnh, cấu hình offline, quản trị, đăng dữ liệu. Chạy: npm test */
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const zlib = require('zlib');

const KHO = fs.mkdtempSync(path.join(os.tmpdir(), 'xldv-kho-'));
process.env.CAU_HINH = path.join(KHO, 'khong-co.env');
process.env.KHO_DIR = KHO;
process.env.ADMIN_PASSWORD = 'mat-khau-noi-bo-123';
process.env.ADMIN_SECRET = 'bi-mat-noi-bo';
delete process.env.AI_API_KEY; delete process.env.AI_PROVIDER; delete process.env.AI_API_URL; delete process.env.DashboardAI;
delete process.env.BLOB_READ_WRITE_TOKEN;

const { server } = require('../may-chu-noi-bo/server');
let BASE;
test.before(() => new Promise(r => server.listen(0, '127.0.0.1', () => { BASE = 'http://127.0.0.1:' + server.address().port; r(); })));
test.after(() => { server.close(); fs.rmSync(KHO, { recursive: true, force: true }); });

const ORIGIN = () => ({ Origin: BASE });
async function api(p, body, token, method) {
  const h = Object.assign({ 'Content-Type': 'application/json' }, ORIGIN());
  if (token) h.Authorization = 'Bearer ' + token;
  const r = await fetch(BASE + p, { method: method || (body ? 'POST' : 'GET'), headers: h, body: body ? JSON.stringify(body) : undefined });
  return { status: r.status, json: await r.json() };
}

test('phục vụ trang và dữ liệu trong repo', async () => {
  const r = await fetch(BASE + '/');
  assert.strictEqual(r.status, 200);
  assert.match(r.headers.get('content-type'), /text\/html/);
  const v = await fetch(BASE + '/du-lieu/phien-ban.json');
  assert.strictEqual(v.status, 200);
  const g = await fetch(BASE + '/du-lieu/tong-hop.json.gz', { method: 'HEAD' });
  assert.strictEqual(g.headers.get('content-type'), 'application/gzip');
  assert.strictEqual(g.headers.get('content-encoding'), null);
  const again = await fetch(BASE + '/du-lieu/phien-ban.json', { headers: { 'If-None-Match': v.headers.get('etag') } });
  assert.strictEqual(again.status, 304);
});

test('không cho tải mã máy chủ, cấu hình, thư mục ẩn', async () => {
  for (const p of ['/may-chu-noi-bo/cau-hinh.mau.env', '/may-chu-noi-bo/server.js', '/api/_lib.js', '/.git/config', '/%2e%2e/etc/passwd', '/chay-may-chu.bat', '/test/api.test.js', '/kho/trang-thai.json']) {
    const r = await fetch(BASE + p);
    assert.strictEqual(r.status, 404, p);
  }
});

test('cấu hình phía trang trỏ về máy chủ nội bộ, AI tắt khi chưa có máy chủ AI', async () => {
  const s = await (await fetch(BASE + '/may-chu-config.js')).text();
  assert.match(s, /base: location\.origin/);
  assert.match(s, /noiBo: true/);
  const a = await (await fetch(BASE + '/ai-config.js')).text();
  global.window = {}; global.location = { origin: BASE };
  eval(a); // eslint-disable-line no-eval
  assert.strictEqual(window.AI_CONFIG.enabled, false);
  assert.strictEqual(window.AI_CONFIG.endpoint, BASE + '/api/ai');
});

test('đăng nhập, thông báo, tải lên và đăng dữ liệu vào kho trên ổ đĩa', async () => {
  const q = await api('/api/quan-tri');
  assert.strictEqual(q.json.ready.local, true);
  assert.strictEqual((await api('/api/quan-tri', { action: 'login', password: 'sai-mat-khau' })).status, 401);
  const login = await api('/api/quan-tri', { action: 'login', password: 'mat-khau-noi-bo-123' });
  assert.strictEqual(login.status, 200);
  const tok = login.json.token;

  const tb = await api('/api/thong-bao', { action: 'save', notice: { title: 'Bảo trì mạng nội bộ', level: 'warn' } }, tok);
  assert.strictEqual(tb.status, 200);
  assert.strictEqual((await api('/api/thong-bao')).json.notices[0].title, 'Bảo trì mạng nội bộ');

  const header = ['Trạng Thái', 'Dịch vụ', 'Mã tỉnh', 'ID báo hỏng', 'Ngày báo hỏng'];
  const gz = zlib.gzipSync(Buffer.from(JSON.stringify({ v: 1, aoa: [header, ['Hoàn thành', 'Fiber', 'HNI', '1', '01/12/2026']] })));
  const noAuth = await fetch(BASE + '/api/tai-len?ten=du-lieu/tong-hop-20261217-090000.json.gz', { method: 'PUT', body: gz });
  assert.strictEqual(noAuth.status, 401);
  const badName = await fetch(BASE + '/api/tai-len?ten=../../x.json.gz', { method: 'PUT', body: gz, headers: { Authorization: 'Bearer ' + tok } });
  assert.strictEqual(badName.status, 400);
  const up = await fetch(BASE + '/api/tai-len?ten=du-lieu/tong-hop-20261217-090000.json.gz', { method: 'PUT', body: gz, headers: { Authorization: 'Bearer ' + tok, 'Content-Type': 'application/gzip' } });
  assert.strictEqual(up.status, 200);
  const { url } = await up.json();
  assert.match(url, /^\/kho\/du-lieu\/tong-hop-20261217-090000-[0-9a-f]+\.json\.gz$/);

  const pub = await api('/api/du-lieu', { action: 'publish', url, meta: { ids: 1, dataDate: 1797354000000 } }, tok);
  assert.strictEqual(pub.status, 200, JSON.stringify(pub.json));
  const cur = (await api('/api/du-lieu')).json.current;
  assert.strictEqual(cur.url, url);
  const file = await fetch(BASE + cur.url);
  assert.strictEqual(file.status, 200);
  assert.deepStrictEqual(Buffer.from(await file.arrayBuffer()), gz);

  // Tệp còn cột nhạy cảm bị từ chối và xóa khỏi kho
  const bad = zlib.gzipSync(Buffer.from(JSON.stringify({ aoa: [header.concat('Mã thuê bao')] })));
  const up2 = await (await fetch(BASE + '/api/tai-len?ten=du-lieu/tong-hop-20261217-090100.json.gz', { method: 'PUT', body: bad, headers: { Authorization: 'Bearer ' + tok } })).json();
  const pub2 = await api('/api/du-lieu', { action: 'publish', url: up2.url }, tok);
  assert.strictEqual(pub2.status, 422);
  assert.strictEqual((await fetch(BASE + up2.url)).status, 404);
});

test('AI chưa cấu hình thì trả lỗi ngay để trang dùng trợ lý offline', async () => {
  const r = await api('/api/ai', { task: 'chat', messages: [{ role: 'user', content: 'tỷ lệ HNI?' }], tools: [] });
  assert.notStrictEqual(r.status, 200);
  assert.notStrictEqual(r.status, 403);
});
