/* Kiểm thử máy chủ thông báo + dữ liệu với kho giả lập trong bộ nhớ. Chạy: npm test */
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const zlib = require('zlib');

process.env.ADMIN_PASSWORD = 'mat-khau-thu-123';
process.env.ADMIN_SECRET = 'bi-mat-thu';
process.env.BLOB_READ_WRITE_TOKEN = 'vercel_blob_rw_test_x';
process.env.ALLOWED_ORIGINS = 'https://dunglevtn.github.io';

const L = require('../api/_lib');
const quanTri = require('../api/quan-tri');
const thongBao = require('../api/thong-bao');
const duLieu = require('../api/du-lieu');

/* Kho giả lập */
const FILES = new Map(); let etagN = 0; const DELETED = [];
const BASE = 'https://abc123.public.blob.vercel-storage.com/';
L.setStore({
  async readJson(p) { const f = FILES.get(p); return f ? { value: JSON.parse(f.body), etag: f.etag } : null; },
  async writeJson(p, v, etag) { const f = FILES.get(p); if (etag && f && f.etag !== etag) throw L.httpError(409, 'xung đột'); FILES.set(p, { body: JSON.stringify(v), etag: 'e' + (++etagN) }); },
  async head(url) { const p = url.replace(BASE, ''); const f = FILES.get(p); return f ? { url, pathname: p, size: f.body.length } : null; },
  async del(urls) { urls.forEach(u => { DELETED.push(u); FILES.delete(u.replace(BASE, '')); }); },
  async readStart(url, n) { return FILES.get(url.replace(BASE, '')).body.subarray(0, n); },
  isOwnUrl(url) { return String(url).startsWith(BASE); },
  async handleUpload(opts) {
    const r = await opts.onBeforeGenerateToken(opts.body.payload.pathname, opts.body.payload.clientPayload, false);
    return { type: 'blob.generate-client-token', clientToken: 'tok', opts: r };
  }
});

function call(handler, { method = 'GET', url = '/', body, headers = {} } = {}) {
  return new Promise((resolve) => {
    const res = {
      statusCode: 200, h: {},
      setHeader(k, v) { this.h[k.toLowerCase()] = v; },
      end(s) { resolve({ status: this.statusCode, headers: this.h, json: s ? JSON.parse(s) : null }); }
    };
    const req = { method, url, body, headers: Object.assign({ origin: 'https://dunglevtn.github.io', 'x-forwarded-for': '1.2.3.' + Math.floor(Math.random() * 200) }, headers), socket: {} };
    handler(req, res);
  });
}
const put = (path, obj) => { FILES.set(path, { body: zlib.gzipSync(Buffer.from(JSON.stringify(obj))), etag: 'x' }); return BASE + path; };
const header = ['Trạng Thái', 'Dịch vụ', 'Mã tỉnh', 'ID báo hỏng', 'Mã báo hỏng', 'Ngày báo hỏng', 'Nguyên nhân'];

let token;
test('chưa đăng nhập thì không ghi được', async () => {
  const r = await call(thongBao, { method: 'POST', body: { action: 'save', notice: { title: 'x' } } });
  assert.strictEqual(r.status, 401);
});
test('sai mật khẩu bị từ chối, đúng thì có token', async () => {
  const bad = await call(quanTri, { method: 'POST', body: { action: 'login', password: 'sai' } });
  assert.strictEqual(bad.status, 401);
  const ok = await call(quanTri, { method: 'POST', body: { action: 'login', password: 'mat-khau-thu-123' } });
  assert.strictEqual(ok.status, 200); token = ok.json.token; assert.ok(token && ok.json.exp > Date.now());
  const st = await call(quanTri, { headers: { authorization: 'Bearer ' + token } });
  assert.deepStrictEqual(st.json, { ready: { password: true, blob: true, uploadToken: true, tokenVar: 'BLOB_READ_WRITE_TOKEN', local: false }, admin: true });
});
test('token giả hoặc sửa đổi không dùng được', async () => {
  const forged = token.split('.')[0] + '.AAAA';
  const r = await call(thongBao, { method: 'POST', body: { action: 'save', notice: { title: 'x' } }, headers: { authorization: 'Bearer ' + forged } });
  assert.strictEqual(r.status, 401);
});
test('trang lạ không gọi POST được', async () => {
  const r = await call(thongBao, { method: 'POST', body: { action: 'save', notice: { title: 'x' } }, headers: { origin: 'https://evil.example', authorization: 'Bearer ' + token } });
  assert.strictEqual(r.status, 403);
});
test('thông báo: tạo, lọc theo hiệu lực, sửa, xóa', async () => {
  const auth = { authorization: 'Bearer ' + token };
  const a = await call(thongBao, { method: 'POST', headers: auth, body: { action: 'save', notice: { topic: 'Tồn quá hạn', level: 'urgent', title: 'Rà soát tồn', body: 'Trước 16h', provs: 'hni, HCM, xx1' } } });
  assert.strictEqual(a.status, 200); assert.deepStrictEqual(a.json.notice.provs, ['HNI', 'HCM']);
  await call(thongBao, { method: 'POST', headers: auth, body: { action: 'save', notice: { title: 'Sắp tới', from: Date.now() + 864e5 } } });
  await call(thongBao, { method: 'POST', headers: auth, body: { action: 'save', notice: { title: 'Đã hết', from: Date.now() - 2 * 864e5, to: Date.now() - 864e5, level: 'warn' } } });
  const bad = await call(thongBao, { method: 'POST', headers: auth, body: { action: 'save', notice: { title: '' } } });
  assert.strictEqual(bad.status, 400);
  const pub = await call(thongBao);
  assert.deepStrictEqual(pub.json.notices.map(n => n.title), ['Rà soát tồn']);
  assert.match(pub.headers['cache-control'], /public/);
  const all = await call(thongBao, { url: '/api/thong-bao?all=1', headers: auth });
  assert.strictEqual(all.json.notices.length, 3);
  const ed = await call(thongBao, { method: 'POST', headers: auth, body: { action: 'save', notice: Object.assign({}, a.json.notice, { title: 'Rà soát tồn (sửa)' }) } });
  assert.strictEqual(ed.json.notice.id, a.json.notice.id); assert.strictEqual(ed.json.notice.createdAt, a.json.notice.createdAt);
  const del = await call(thongBao, { method: 'POST', headers: auth, body: { action: 'delete', id: a.json.notice.id } });
  assert.strictEqual(del.status, 200);
  const pub2 = await call(thongBao);
  assert.strictEqual(pub2.json.notices.length, 0);
});
test('cấp quyền tải lên chỉ cho quản trị viên và đúng tên tệp', async () => {
  const body = p => ({ type: 'blob.generate-client-token', payload: { pathname: p, clientPayload: JSON.stringify({ token }) } });
  const ok = await call(duLieu, { method: 'POST', body: body('du-lieu/tong-hop-20261213-143000.json.gz') });
  assert.strictEqual(ok.status, 200); assert.strictEqual(ok.json.opts.addRandomSuffix, true);
  const badName = await call(duLieu, { method: 'POST', body: body('../index.html') });
  assert.strictEqual(badName.status, 400);
  const noTok = await call(duLieu, { method: 'POST', body: { type: 'blob.generate-client-token', payload: { pathname: 'du-lieu/tong-hop-20261213-143000.json.gz', clientPayload: '{}' } } });
  assert.strictEqual(noTok.status, 401);
});
test('đăng dữ liệu: từ chối tệp còn cột nhạy cảm và xóa nó', async () => {
  const url = put('du-lieu/tong-hop-20261213-143000-abc.json.gz', { v: 2, kind: 'total', aoa: [header.concat(['Mã thuê bao', 'Ghi chú']), ['Hoàn thành', 'FIBER', 'HNI', '1', 'BH1', '1/1', 'x', 'tb1', 'n']] });
  const r = await call(duLieu, { method: 'POST', headers: { authorization: 'Bearer ' + token }, body: { action: 'publish', url } });
  assert.strictEqual(r.status, 422); assert.match(r.json.error, /Mã thuê bao, Ghi chú/);
  assert.ok(DELETED.includes(url));
});
test('đăng dữ liệu: nhận tên tệp có hậu tố ngẫu nhiên Vercel chèn trước .gz', async () => {
  const url = put('du-lieu/tong-hop-20261215-084512.json-Ab12Cd34Ef.gz', { v: 2, kind: 'total', aoa: [header, ['Hoàn thành', 'FIBER', 'HNI', '1', 'BH1', '1/1', 'x']] });
  const r = await call(duLieu, { method: 'POST', headers: { authorization: 'Bearer ' + token }, body: { action: 'publish', url } });
  assert.notStrictEqual(r.status, 400, JSON.stringify(r.json));
});
test('đăng dữ liệu hợp lệ, giữ lịch sử, khôi phục, quay về repo', async () => {
  const auth = { authorization: 'Bearer ' + token };
  const urls = [];
  for (let i = 0; i < 8; i++) {
    const url = put('du-lieu/tong-hop-20261213-1430' + String(i).padStart(2, '0') + '-k' + i + '.json.gz', { v: 2, kind: 'total', aoa: [header, ['Hoàn thành', 'FIBER', 'HNI', String(i), 'BH', '1/1', 'x']] });
    urls.push(url);
    const r = await call(duLieu, { method: 'POST', headers: auth, body: { action: 'publish', url, meta: { ids: 100 + i, fileName: 'T' + i } } });
    assert.strictEqual(r.status, 200, JSON.stringify(r.json));
  }
  const pub = await call(duLieu);
  assert.strictEqual(pub.json.current.url, urls[7]); assert.strictEqual(pub.json.history, undefined);
  const adm = await call(duLieu, { headers: auth });
  assert.strictEqual(adm.json.history.length, L.KEEP_VERSIONS - 1);
  assert.ok(DELETED.includes(urls[0]) && DELETED.includes(urls[1]) && !DELETED.includes(urls[2]));
  const rs = await call(duLieu, { method: 'POST', headers: auth, body: { action: 'restore', url: urls[5] } });
  assert.strictEqual(rs.json.current.url, urls[5]);
  const ds = await call(duLieu, { method: 'POST', headers: auth, body: { action: 'discard', url: urls[7] } });
  assert.strictEqual(ds.status, 400); // bản trong lịch sử không được xóa
  const reset = await call(duLieu, { method: 'POST', headers: auth, body: { action: 'reset' } });
  assert.strictEqual(reset.json.current, null);
  assert.strictEqual((await call(duLieu)).json.current, null);
});
test('kiểm tra phần đầu của tệp dữ liệu thật trong repo', () => {
  const fs = require('fs');
  const buf = fs.readFileSync(__dirname + '/../du-lieu/tong-hop.json.gz').subarray(0, 512 * 1024);
  const info = L.inspectDataHead(buf);
  assert.deepStrictEqual(info.bad, []); assert.deepStrictEqual(info.missing, []);
  assert.strictEqual(info.kind, 'total');
});
test('đăng nhập sai liên tục bị chặn', async () => {
  let last;
  for (let i = 0; i < 7; i++) last = await call(quanTri, { method: 'POST', body: { action: 'login', password: 'sai' }, headers: { 'x-forwarded-for': '9.9.9.9' } });
  assert.strictEqual(last.status, 429);
});

test('nhận khóa kho Blob khi đổi tiền tố biến', () => {
  const L = require('../api/_lib');
  const env = { DASHBOARD_READ_WRITE_TOKEN: 'vercel_blob_rw_abc_xyz', OTHER_READ_WRITE_TOKEN: 'khong-phai' };
  assert.strictEqual(L.adoptBlobToken(env), 'DASHBOARD_READ_WRITE_TOKEN');
  assert.strictEqual(env.BLOB_READ_WRITE_TOKEN, 'vercel_blob_rw_abc_xyz');
  assert.strictEqual(L.adoptBlobToken({ BLOB_READ_WRITE_TOKEN: 'x' }), 'BLOB_READ_WRITE_TOKEN');
  assert.strictEqual(L.adoptBlobToken({}), '');
});
