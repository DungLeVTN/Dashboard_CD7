/* =====================================================================
   THÔNG BÁO + QUẢN TRỊ TRÊN WEB CHO DASHBOARD XLDV-FIBER
   ---------------------------------------------------------------------
   - Người xem: chuông thông báo trên đầu trang, hộp nổi khi có thông báo mới,
     dải cảnh báo khẩn, tự kiểm tra thông báo mới mỗi vài phút.
   - Quản trị viên: nút "Quản trị" -> đăng nhập bằng mật khẩu (đặt ở máy chủ) ->
       * soạn, sửa, xóa thông báo theo đầu mục, mức độ, tỉnh, thời gian hiệu lực;
       * chọn Excel -> trang đọc, lọc trùng theo ID báo hỏng, cộng dồn (như nút Nhập Excel),
         bỏ cột nhạy cảm (Mã thuê bao, Lý do tồn, Ghi chú), nén rồi đăng lên máy chủ;
         máy chủ kiểm tra lại trước khi đặt làm bản dữ liệu chung; xem/khôi phục bản cũ.
   Cấu hình: may-chu-config.js (window.SERVER_CONFIG). Máy chủ: thư mục api/ (Vercel).
   ===================================================================== */
(function () {
  'use strict';
  var CFG = window.SERVER_CONFIG || {};
  var base = String(CFG.base || '').trim().replace(/\/+$/, '');
  if (!base && /\.vercel\.app$/i.test(location.hostname)) base = location.origin;
  var ENABLED = !!base && /^https?:/.test(base);
  var NOI_BO = !!CFG.noiBo; // chạy bằng may-chu-noi-bo/server.js trong mạng nội bộ: kho là thư mục trên máy chủ
  var TIMEOUT = +CFG.timeoutMs || 8000;
  var EMB_VIEWER = (function () { try { var e = document.getElementById('xldvEmbed'); var j = e && JSON.parse(e.textContent || 'null'); return !!(j && j.role === 'viewer'); } catch (x) { return false; } })();

  var $ = function (id) { return document.getElementById(id); };
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  var nf0 = new Intl.NumberFormat('vi-VN');
  var pad = function (n) { return String(n).padStart(2, '0'); };
  var fmt = function (ms) { if (!ms) return ''; var d = new Date(ms); return pad(d.getHours()) + ':' + pad(d.getMinutes()) + ' ' + pad(d.getDate()) + '/' + pad(d.getMonth() + 1) + '/' + d.getFullYear(); };
  var fmtDay = function (ms) { if (!ms) return ''; var d = new Date(ms); return pad(d.getDate()) + '/' + pad(d.getMonth() + 1) + '/' + d.getFullYear(); };
  var toLocalInput = function (ms) { if (!ms) return ''; var d = new Date(ms); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + 'T' + pad(d.getHours()) + ':' + pad(d.getMinutes()); };
  var mb = function (b) { return (b / 1048576).toLocaleString('vi-VN', { maximumFractionDigits: 1 }) + ' MB'; };
  var LEVEL = { info: 'Thông tin', warn: 'Lưu ý', urgent: 'Khẩn' };
  var TOPICS = ['Chung', 'Cập nhật dữ liệu', 'Tỷ lệ XLDV đúng hạn', 'Tồn quá hạn', 'Sự cố mạng', 'Thiết bị đầu cuối', 'Xếp hạng tỉnh', 'Bảo trì hệ thống'];
  /* Cột phải bỏ trước khi đăng lên web (máy chủ kiểm tra lại) */
  var DROP_COLS = ['mã thuê bao', 'lý do tồn', 'ghi chú'];
  var DROP_RE = /e-?mail|địa chỉ|dia chi|điện thoại|dien thoai|\bsđt\b|\bsdt\b|họ tên|ho ten|nhân viên|nhan vien|người xử lý|nguoi xu ly/i;

  /* ---------------------- Gọi máy chủ ---------------------- */
  var TOKEN_KEY = 'xldv-admin-token';
  var session = (function () { try { var j = JSON.parse(sessionStorage.getItem(TOKEN_KEY) || 'null'); return j && j.exp > Date.now() ? j : null; } catch (e) { return null; } })();
  function setSession(s) { session = s; try { if (s) sessionStorage.setItem(TOKEN_KEY, JSON.stringify(s)); else sessionStorage.removeItem(TOKEN_KEY); } catch (e) { /* bỏ qua */ } }
  function api(path, opt) {
    opt = opt || {};
    var ctl = typeof AbortController !== 'undefined' ? new AbortController() : null;
    var t = ctl ? setTimeout(function () { ctl.abort(); }, opt.timeout || TIMEOUT) : 0;
    var h = { 'Content-Type': 'application/json' };
    if (session && session.token && opt.auth !== false) h.Authorization = 'Bearer ' + session.token;
    return fetch(base + path, { method: opt.body ? 'POST' : 'GET', headers: opt.body || h.Authorization ? h : undefined, body: opt.body ? JSON.stringify(opt.body) : undefined, cache: 'no-store', signal: ctl ? ctl.signal : undefined })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (j) {
          if (!r.ok) { var e = new Error(j.error || ('Máy chủ trả lỗi ' + r.status)); e.status = r.status; if (r.status === 401 && session) setSession(null); throw e; }
          return j;
        });
      }, function (e) { throw new Error(e && e.name === 'AbortError' ? 'Máy chủ không phản hồi' : 'Không kết nối được máy chủ (' + (e && e.message || e) + ')'); })
      .finally(function () { if (t) clearTimeout(t); });
  }

  /* Dùng bởi index.html khi nạp dữ liệu chung: bản trên máy chủ (nếu có) */
  window.__XLDV_SERVER = {
    base: base, enabled: ENABLED,
    dataInfo: function () { return ENABLED && !EMB_VIEWER ? api('/api/du-lieu', { auth: false }).then(function (j) { return j.current || null; }) : Promise.resolve(null); }
  };
  if (EMB_VIEWER) return; // bản HTML chỉ xem gửi đi: không có thông báo, không quản trị

  /* ---------------------- Giao diện ---------------------- */
  var css = '' +
    '.xs-bell{position:relative;margin-left:6px}.xs-bell .xs-badge{position:absolute;top:-6px;right:-6px;min-width:18px;height:18px;padding:0 5px;border-radius:9px;background:#D92D20;color:#fff;font-size:11px;line-height:18px;text-align:center;font-weight:700}' +
    '.xs-strip{background:#FDECEA;border-bottom:2px solid #D92D20;color:#5A1712}.xs-strip .wrap{display:flex;gap:10px;align-items:center;padding-top:8px;padding-bottom:8px;font-size:14px}.xs-strip b{color:#B42318}.xs-strip button{margin-left:auto;background:none;border:0;cursor:pointer;color:inherit;font-size:13px;text-decoration:underline}' +
    '.xs-pop{position:fixed;z-index:9000;right:16px;top:72px;width:min(440px,94vw);max-height:72vh;overflow:auto;background:var(--surface,#fff);color:var(--ink,#172430);border:1px solid var(--line,#D6DFE8);border-radius:8px;box-shadow:0 10px 30px rgba(0,0,0,.2)}' +
    '.xs-pop header{display:flex;align-items:center;gap:8px;padding:10px 14px;border-bottom:1px solid var(--line,#D6DFE8);position:sticky;top:0;background:inherit}.xs-pop header h3{margin:0;font-size:15px;flex:1}' +
    '.xs-chips{display:flex;flex-wrap:wrap;gap:6px;padding:8px 14px 0}.xs-chip{border:1px solid var(--line,#D6DFE8);background:none;border-radius:14px;padding:3px 10px;font-size:12px;cursor:pointer;color:inherit}.xs-chip.on{background:var(--vnpt,#0068B5);border-color:var(--vnpt,#0068B5);color:#fff}' +
    '.xs-item{padding:10px 14px;border-bottom:1px solid var(--line-soft,#E8EEF4)}.xs-item:last-child{border-bottom:0}.xs-item h4{margin:2px 0 4px;font-size:14px}.xs-item p{margin:0;font-size:13px;white-space:pre-line;line-height:1.5}.xs-meta{font-size:11.5px;color:var(--muted,#5A6B7C);display:flex;flex-wrap:wrap;gap:6px;align-items:center}' +
    '.xs-lv{display:inline-block;border-radius:4px;padding:1px 6px;font-size:11px;font-weight:700}.xs-lv.info{background:var(--sky,#E9F2FB);color:var(--vnpt-deep,#004A84)}.xs-lv.warn{background:#FEF0C7;color:#93370D}.xs-lv.urgent{background:#D92D20;color:#fff}' +
    '.xs-new{width:8px;height:8px;border-radius:50%;background:#D92D20;display:inline-block}' +
    '.xs-empty{padding:18px 14px;color:var(--muted,#5A6B7C);font-size:13px}' +
    '.xs-dlg{border:1px solid var(--line,#D6DFE8);border-radius:10px;padding:0;width:min(760px,96vw);max-height:90vh;background:var(--surface,#fff);color:var(--ink,#172430)}.xs-dlg::backdrop{background:rgba(10,20,30,.45)}' +
    '.xs-dlg .xs-h{display:flex;align-items:center;gap:10px;padding:12px 16px;border-bottom:1px solid var(--line,#D6DFE8)}.xs-dlg .xs-h h2{margin:0;font-size:17px;flex:1}.xs-dlg .xs-b{padding:14px 16px;overflow:auto;max-height:calc(90vh - 60px)}' +
    '.xs-tabs{display:flex;gap:4px;margin-bottom:12px;border-bottom:1px solid var(--line,#D6DFE8)}.xs-tabs button{border:0;background:none;padding:8px 12px;cursor:pointer;font-weight:600;color:var(--muted,#5A6B7C);border-bottom:2px solid transparent}.xs-tabs button.on{color:var(--vnpt,#0068B5);border-bottom-color:var(--vnpt,#0068B5)}' +
    '.xs-form{display:grid;grid-template-columns:1fr 1fr;gap:10px}.xs-form label{display:flex;flex-direction:column;gap:4px;font-size:13px;font-weight:600}.xs-form .full{grid-column:1/-1}.xs-form input,.xs-form select,.xs-form textarea{font:inherit;font-weight:400;padding:7px 9px;border:1px solid var(--line,#D6DFE8);border-radius:6px;background:var(--surface,#fff);color:inherit}.xs-form textarea{min-height:90px;resize:vertical}.xs-form .chk{flex-direction:row;align-items:center;gap:8px;font-weight:400}' +
    '.xs-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}.xs-msg{font-size:13px;margin-top:8px;white-space:pre-line}.xs-msg.err{color:var(--late,#C23A2E)}.xs-msg.ok{color:var(--ok,#1C7F52)}' +
    '.xs-tbl{width:100%;border-collapse:collapse;font-size:13px;margin-top:8px}.xs-tbl th,.xs-tbl td{border-bottom:1px solid var(--line-soft,#E8EEF4);padding:6px 6px;text-align:left;vertical-align:top}.xs-tbl th{color:var(--muted,#5A6B7C);font-weight:600}' +
    '.xs-box{border:1px solid var(--line,#D6DFE8);border-radius:8px;padding:10px 12px;margin:8px 0;font-size:13px;line-height:1.55}.xs-box.warn{background:var(--warn-bg,#FFF6E0)}' +
    '.xs-prog{height:8px;background:var(--line-soft,#E8EEF4);border-radius:4px;overflow:hidden;margin-top:8px}.xs-prog i{display:block;height:100%;width:0;background:var(--vnpt,#0068B5);transition:width .2s}' +
    '.xs-dlg .btn{min-height:36px}.xs-sm{font-size:12px;padding:3px 8px;min-height:0!important}' +
    '@media (max-width:640px){.xs-form{grid-template-columns:1fr}}';
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);

  var actions = document.querySelector('.band .wrap > div:last-child') || document.querySelector('.band .wrap') || document.body;
  function btn(id, html, title) { var b = document.createElement('button'); b.type = 'button'; b.className = 'btn primary'; b.id = id; b.innerHTML = html; b.title = title; b.style.marginLeft = '6px'; actions.appendChild(b); return b; }
  var bell = ENABLED ? btn('btnNotice', '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M18 8a6 6 0 10-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 01-3.4 0"/></svg>Thông báo<span class="xs-badge" hidden></span>', 'Thông báo của quản trị viên theo đầu mục') : null;
  if (bell) bell.classList.add('xs-bell');
  var adminBtn = btn('btnAdmin', '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 018 0v4"/></svg>Quản trị', 'Quản trị viên: soạn thông báo, cập nhật dữ liệu trên web');

  /* ---------------------- Thông báo cho người xem ---------------------- */
  var SEEN_KEY = 'xldv-notice-seen';
  var seen = (function () { try { return JSON.parse(localStorage.getItem(SEEN_KEY) || '{}') || {}; } catch (e) { return {}; } })();
  var key = function (n) { return n.id + '@' + (n.updatedAt || 0); };
  var isNew = function (n) { return !seen[key(n)]; };
  function markSeen(list) {
    list.forEach(function (n) { seen[key(n)] = Date.now(); });
    var ks = Object.keys(seen); if (ks.length > 400) ks.sort(function (a, b) { return seen[a] - seen[b]; }).slice(0, ks.length - 400).forEach(function (k) { delete seen[k]; });
    try { localStorage.setItem(SEEN_KEY, JSON.stringify(seen)); } catch (e) { /* bỏ qua */ }
    renderBadge();
  }
  var NOTICES = [], topicFilter = '', popupShown = {};
  function renderBadge() {
    if (!bell) return;
    var b = bell.querySelector('.xs-badge'), n = NOTICES.filter(isNew).length;
    b.hidden = !n; b.textContent = n > 99 ? '99+' : String(n);
    bell.title = n ? n + ' thông báo mới' : 'Thông báo của quản trị viên theo đầu mục';
  }
  function provTag(n) {
    if (!n.provs || !n.provs.length) return 'Toàn quốc';
    var P = {}; (window.__PROVINCES || []).forEach(function (p) { P[p[0]] = p[1]; });
    return n.provs.map(function (c) { return P[c] ? P[c] + ' (' + c + ')' : c; }).join(', ');
  }
  function itemHtml(n, showNew) {
    return '<div class="xs-item"><div class="xs-meta">' + (showNew && isNew(n) ? '<span class="xs-new" title="Mới"></span>' : '') +
      '<span class="xs-lv ' + esc(n.level) + '">' + esc(LEVEL[n.level] || n.level) + '</span><b>' + esc(n.topic) + '</b><span>· ' + esc(provTag(n)) + '</span><span>· ' + esc(fmt(n.updatedAt || n.createdAt)) + '</span></div>' +
      '<h4>' + esc(n.title) + '</h4>' + (n.body ? '<p>' + esc(n.body) + '</p>' : '') +
      (n.to ? '<div class="xs-meta" style="margin-top:4px">Hiệu lực đến ' + esc(fmt(n.to)) + '</div>' : '') + '</div>';
  }
  var pop = null;
  function closePop() { if (pop) { pop.remove(); pop = null; document.removeEventListener('click', outside, true); } }
  function outside(e) { if (pop && !pop.contains(e.target) && !(bell && bell.contains(e.target))) closePop(); }
  function renderPop() {
    if (!pop) return;
    var topics = []; NOTICES.forEach(function (n) { if (topics.indexOf(n.topic) < 0) topics.push(n.topic); });
    if (topicFilter && topics.indexOf(topicFilter) < 0) topicFilter = '';
    var list = NOTICES.filter(function (n) { return !topicFilter || n.topic === topicFilter; });
    pop.innerHTML = '<header><h3>Thông báo (' + NOTICES.length + ')</h3>' + (NOTICES.some(isNew) ? '<button type="button" class="btn xs-sm" data-x="read">Đánh dấu đã xem</button>' : '') + '<button type="button" class="btn xs-sm" data-x="close">Đóng</button></header>' +
      (topics.length > 1 ? '<div class="xs-chips"><button type="button" class="xs-chip' + (topicFilter ? '' : ' on') + '" data-t="">Tất cả</button>' + topics.map(function (t) { return '<button type="button" class="xs-chip' + (t === topicFilter ? ' on' : '') + '" data-t="' + esc(t) + '">' + esc(t) + ' (' + NOTICES.filter(function (n) { return n.topic === t; }).length + ')</button>'; }).join('') + '</div>' : '') +
      (list.length ? list.map(function (n) { return itemHtml(n, true); }).join('') : '<div class="xs-empty">Hiện chưa có thông báo nào.</div>');
  }
  function togglePop() {
    if (pop) { closePop(); return; }
    pop = document.createElement('div'); pop.className = 'xs-pop'; pop.setAttribute('role', 'dialog'); pop.setAttribute('aria-label', 'Thông báo');
    var r = bell.getBoundingClientRect(); pop.style.top = Math.max(8, r.bottom + 8) + 'px';
    document.body.appendChild(pop); renderPop();
    pop.addEventListener('click', function (e) {
      var t = e.target.closest('[data-t]'); if (t) { topicFilter = t.getAttribute('data-t'); renderPop(); return; }
      var x = e.target.closest('[data-x]'); if (!x) return;
      if (x.getAttribute('data-x') === 'close') closePop(); else { markSeen(NOTICES); renderPop(); }
    });
    setTimeout(function () { document.addEventListener('click', outside, true); }, 0);
  }
  if (bell) bell.onclick = togglePop;

  var strip = null, stripHidden = (function () { try { return sessionStorage.getItem('xldv-strip-off') || ''; } catch (e) { return ''; } })();
  function renderStrip() {
    var urgent = NOTICES.filter(function (n) { return n.level === 'urgent'; });
    var sig = urgent.map(key).join('|');
    if (!urgent.length || sig === stripHidden) { if (strip) { strip.remove(); strip = null; } return; }
    if (!strip) { strip = document.createElement('div'); strip.className = 'xs-strip'; var band = document.querySelector('.band'); if (band && band.parentNode) band.parentNode.insertBefore(strip, band.nextSibling); else document.body.insertBefore(strip, document.body.firstChild); }
    strip.innerHTML = '<div class="wrap"><b>KHẨN</b><span>' + esc(urgent[0].topic) + ': ' + esc(urgent[0].title) + (urgent.length > 1 ? ' (và ' + (urgent.length - 1) + ' thông báo khẩn khác)' : '') + '</span><button type="button" data-a="open">Xem</button><button type="button" data-a="hide" style="margin-left:4px">Ẩn</button></div>';
    strip.onclick = function (e) {
      var a = e.target.getAttribute('data-a'); if (!a) return;
      if (a === 'open') { if (!pop) togglePop(); }
      else { stripHidden = sig; try { sessionStorage.setItem('xldv-strip-off', sig); } catch (x) { /* bỏ qua */ } renderStrip(); }
    };
  }
  /* Hộp nổi: thông báo mới có bật "hiện hộp nổi", mức Khẩn trước */
  var popDlg = null;
  function showPopup() {
    var fresh = NOTICES.filter(function (n) { return n.popup !== false && isNew(n) && !popupShown[key(n)]; });
    if (!fresh.length || (popDlg && popDlg.open) || (adminDlg && adminDlg.open)) return;
    fresh.forEach(function (n) { popupShown[key(n)] = 1; });
    if (!popDlg) { popDlg = document.createElement('dialog'); popDlg.className = 'xs-dlg'; document.body.appendChild(popDlg); }
    popDlg.innerHTML = '<div class="xs-h"><h2>Thông báo mới (' + fresh.length + ')</h2></div><div class="xs-b">' + fresh.slice(0, 5).map(function (n) { return itemHtml(n, false); }).join('') +
      (fresh.length > 5 ? '<div class="xs-empty">Còn ' + (fresh.length - 5) + ' thông báo khác, bấm nút Thông báo trên đầu trang để xem.</div>' : '') +
      '<div class="xs-row" style="justify-content:flex-end"><button type="button" class="btn" data-a="later">Để sau</button><button type="button" class="btn" style="background:var(--vnpt);color:#fff;border-color:var(--vnpt)" data-a="ok">Đã xem</button></div></div>';
    popDlg.onclick = function (e) {
      var a = e.target.getAttribute && e.target.getAttribute('data-a'); if (!a) return;
      if (a === 'ok') markSeen(fresh);
      popDlg.close();
    };
    try { popDlg.showModal(); } catch (e) { popDlg.setAttribute('open', ''); }
  }
  function loadNotices() {
    if (!ENABLED) return Promise.resolve();
    return api('/api/thong-bao', { auth: false }).then(function (j) {
      NOTICES = (j.notices || []).slice();
      renderBadge(); renderStrip(); renderPop(); showPopup();
    }, function () { /* máy chủ lỗi: giữ nguyên, không làm phiền người xem */ });
  }
  if (ENABLED) {
    setTimeout(loadNotices, 800);
    var every = Math.max(1, +CFG.pollMinutes || 5) * 60000;
    setInterval(function () { if (!document.hidden) loadNotices(); }, every);
    document.addEventListener('visibilitychange', function () { if (!document.hidden) loadNotices(); });
  }

  /* ---------------------- Quản trị ---------------------- */
  var adminDlg = null, tab = 'tb', editing = null, ADM = { notices: [], data: null, ready: null };
  function ensureDlg() {
    if (adminDlg) return adminDlg;
    adminDlg = document.createElement('dialog'); adminDlg.className = 'xs-dlg'; adminDlg.id = 'adminDlg';
    adminDlg.innerHTML = '<div class="xs-h"><h2>Quản trị dashboard trên web</h2><span id="admWho" class="xs-meta"></span><button type="button" class="btn" id="admOut" hidden>Đăng xuất</button><button type="button" class="btn" id="admClose">Đóng</button></div><div class="xs-b" id="admBody"></div>';
    document.body.appendChild(adminDlg);
    $('admClose').onclick = function () { adminDlg.close(); };
    $('admOut').onclick = function () { setSession(null); render(); };
    return adminDlg;
  }
  function msg(id, kind, text) { var el = $(id); if (el) { el.className = 'xs-msg ' + (kind || ''); el.textContent = text || ''; } }
  function render() {
    var body = $('admBody'); if (!body) return;
    $('admOut').hidden = !session; $('admWho').textContent = session ? 'Đã đăng nhập, phiên đến ' + fmt(session.exp) : '';
    if (!ENABLED) {
      body.innerHTML = '<div class="xs-box warn"><b>Chưa nối máy chủ.</b> Trang đang chạy như trước: dữ liệu đọc từ <code>du-lieu/tong-hop.json.gz</code> trong repo, chưa có thông báo.<br>Để bật: triển khai repo lên Vercel, nối kho Vercel Blob, đặt biến <code>ADMIN_PASSWORD</code>, rồi điền địa chỉ Vercel vào <code>base</code> trong tệp <code>may-chu-config.js</code>. Các bước chi tiết có trong README, mục “Thông báo và cập nhật dữ liệu trên web”.<br><b>Mạng nội bộ không có internet:</b> chạy máy chủ bằng Node.js (<code>chay-may-chu.bat</code> hoặc <code>chay-may-chu.sh</code>), đặt <code>ADMIN_PASSWORD</code> trong <code>may-chu-noi-bo/cau-hinh.env</code>. Xem <code>HUONG_DAN_MAY_CHU_NOI_BO.md</code>.</div>';
      return;
    }
    if (!session) {
      body.innerHTML = '<form id="admLogin" class="xs-form" autocomplete="on"><label class="full">Mật khẩu quản trị<input type="password" id="admPw" autocomplete="current-password" required></label><div class="full xs-row"><button class="btn" type="submit" style="background:var(--vnpt);color:#fff;border-color:var(--vnpt)">Đăng nhập</button><span class="xs-meta">Mật khẩu do người cài đặt đặt ở biến ADMIN_PASSWORD trên Vercel.</span></div><div id="admLoginMsg" class="xs-msg full"></div></form><div id="admReady"></div>';
      $('admLogin').onsubmit = function (e) {
        e.preventDefault(); msg('admLoginMsg', '', 'Đang đăng nhập…');
        api('/api/quan-tri', { body: { action: 'login', password: $('admPw').value }, auth: false }).then(function (j) { setSession(j); tab = 'tb'; render(); refreshAdmin(); }, function (er) { msg('admLoginMsg', 'err', er.message); });
      };
      readiness();
      setTimeout(function () { var p = $('admPw'); if (p) p.focus(); }, 50);
      return;
    }
    body.innerHTML = '<div class="xs-tabs"><button type="button" data-tab="tb">Thông báo</button><button type="button" data-tab="dl">Cập nhật dữ liệu</button></div><div id="admTab"></div><div id="admReady"></div>';
    body.querySelectorAll('[data-tab]').forEach(function (b) { b.classList.toggle('on', b.getAttribute('data-tab') === tab); b.onclick = function () { tab = b.getAttribute('data-tab'); render(); }; });
    if (tab === 'tb') renderNoticeTab(); else renderDataTab();
    readiness();
  }
  function readiness() {
    api('/api/quan-tri').then(function (j) {
      ADM.ready = j.ready; var r = j.ready || {}, miss = [];
      if (!r.password) miss.push(r.local ? 'chưa đặt ADMIN_PASSWORD trong may-chu-noi-bo/cau-hinh.env' : 'chưa đặt ADMIN_PASSWORD');
      if (r.local) { /* máy chủ nội bộ: kho là thư mục trên ổ đĩa, không cần Vercel Blob */ }
      else if (!r.blob) miss.push('chưa nối kho Vercel Blob');
      else if (!r.uploadToken) miss.push('chưa có BLOB_READ_WRITE_TOKEN (cần để đăng dữ liệu)');
      var el = $('admReady'); if (el) el.innerHTML = miss.length ? '<div class="xs-box warn"><b>Máy chủ chưa cài đủ:</b> ' + esc(miss.join('; ')) + '. Xem ' + (r.local ? 'HUONG_DAN_MAY_CHU_NOI_BO.md' : 'README, mục “Thông báo và cập nhật dữ liệu trên web”') + '.</div>' : '';
    }, function (e) { var el = $('admReady'); if (el) el.innerHTML = '<div class="xs-box warn">Không kết nối được máy chủ ' + esc(base) + ': ' + esc(e.message) + '</div>'; });
  }
  function refreshAdmin() {
    if (!session) return Promise.resolve();
    return Promise.all([api('/api/thong-bao?all=1'), api('/api/du-lieu')]).then(function (r) {
      ADM.notices = r[0].notices || []; ADM.data = r[1];
      if (adminDlg && adminDlg.open) render();
    }, function (e) { if (e.status === 401) render(); else { var el = $('admTab'); if (el) el.insertAdjacentHTML('afterbegin', '<div class="xs-box warn">' + esc(e.message) + '</div>'); } });
  }
  function statusOf(n) { var now = Date.now(); return n.from && n.from > now ? 'Chưa đến ngày' : n.to && n.to < now ? 'Hết hạn' : 'Đang hiện'; }
  function renderNoticeTab() {
    var n = editing || { topic: 'Chung', level: 'info', popup: true };
    var el = $('admTab');
    el.innerHTML = '<form id="ntForm" class="xs-form"><label>Đầu mục<input id="ntTopic" list="ntTopics" maxlength="60" required value="' + esc(n.topic) + '"></label><datalist id="ntTopics">' + TOPICS.map(function (t) { return '<option value="' + esc(t) + '">'; }).join('') + '</datalist>' +
      '<label>Mức độ<select id="ntLevel"><option value="info">Thông tin</option><option value="warn">Lưu ý</option><option value="urgent">Khẩn (hiện dải đỏ đầu trang)</option></select></label>' +
      '<label class="full">Tiêu đề<input id="ntTitle" maxlength="160" required value="' + esc(n.title || '') + '"></label>' +
      '<label class="full">Nội dung<textarea id="ntBody" maxlength="4000" placeholder="Ví dụ: Đề nghị các tỉnh có tỷ lệ đúng hạn dưới mục tiêu rà soát phiếu tồn quá hạn trước 16h hôm nay.">' + esc(n.body || '') + '</textarea></label>' +
      '<label>Tỉnh áp dụng (mã, cách nhau dấu phẩy; trống = toàn quốc)<input id="ntProvs" placeholder="HNI, HCM" value="' + esc((n.provs || []).join(', ')) + '"></label>' +
      '<label class="chk" style="align-self:end"><input type="checkbox" id="ntPopup"' + (n.popup !== false ? ' checked' : '') + '> Hiện hộp nổi khi người xem mở trang</label>' +
      '<label>Hiệu lực từ (trống = ngay)<input type="datetime-local" id="ntFrom" value="' + esc(toLocalInput(n.from)) + '"></label>' +
      '<label>Hiệu lực đến (trống = không hạn)<input type="datetime-local" id="ntTo" value="' + esc(toLocalInput(n.to)) + '"></label>' +
      '<div class="full xs-row"><button class="btn" type="submit" style="background:var(--vnpt);color:#fff;border-color:var(--vnpt)">' + (editing ? 'Lưu thay đổi' : 'Đăng thông báo') + '</button>' + (editing ? '<button class="btn" type="button" id="ntCancel">Hủy sửa</button>' : '') + '<span class="xs-meta">Người xem thấy thông báo trong vòng 1 phút (trang đang mở tự kiểm tra mỗi ' + (+CFG.pollMinutes || 5) + ' phút).</span></div><div id="ntMsg" class="xs-msg full"></div></form>' +
      '<h3 style="margin:16px 0 4px;font-size:15px">Các thông báo (' + ADM.notices.length + ')</h3>' +
      (ADM.notices.length ? '<table class="xs-tbl"><thead><tr><th>Đầu mục</th><th>Tiêu đề</th><th>Mức</th><th>Phạm vi</th><th>Trạng thái</th><th></th></tr></thead><tbody>' + ADM.notices.map(function (x) {
        return '<tr><td>' + esc(x.topic) + '</td><td><b>' + esc(x.title) + '</b><div class="xs-meta">' + esc(fmt(x.updatedAt)) + '</div></td><td><span class="xs-lv ' + esc(x.level) + '">' + esc(LEVEL[x.level]) + '</span></td><td>' + esc(provTag(x)) + '</td><td>' + esc(statusOf(x)) + (x.to ? '<div class="xs-meta">đến ' + esc(fmtDay(x.to)) + '</div>' : '') + '</td><td style="white-space:nowrap"><button type="button" class="btn xs-sm" data-ed="' + esc(x.id) + '">Sửa</button> <button type="button" class="btn xs-sm" data-del="' + esc(x.id) + '">Xóa</button></td></tr>';
      }).join('') + '</tbody></table>' : '<div class="xs-empty">Chưa có thông báo.</div>');
    $('ntLevel').value = n.level || 'info';
    if ($('ntCancel')) $('ntCancel').onclick = function () { editing = null; render(); };
    $('ntForm').onsubmit = function (e) {
      e.preventDefault();
      var from = $('ntFrom').value ? new Date($('ntFrom').value).getTime() : null, to = $('ntTo').value ? new Date($('ntTo').value).getTime() : null;
      var notice = { id: editing ? editing.id : undefined, topic: $('ntTopic').value, level: $('ntLevel').value, title: $('ntTitle').value, body: $('ntBody').value, provs: $('ntProvs').value, popup: $('ntPopup').checked, from: from, to: to };
      msg('ntMsg', '', 'Đang lưu…');
      api('/api/thong-bao', { body: { action: 'save', notice: notice } }).then(function () { editing = null; msg('ntMsg', 'ok', 'Đã lưu.'); return refreshAdmin(); }).then(function () { loadNotices(); }, function (er) { msg('ntMsg', 'err', er.message); });
    };
    el.querySelectorAll('[data-ed]').forEach(function (b) { b.onclick = function () { editing = ADM.notices.filter(function (x) { return x.id === b.getAttribute('data-ed'); })[0] || null; render(); $('admBody').scrollTop = 0; }; });
    el.querySelectorAll('[data-del]').forEach(function (b) {
      b.onclick = function () {
        if (b.getAttribute('data-sure') !== '1') { b.setAttribute('data-sure', '1'); b.textContent = 'Bấm lần nữa để xóa'; return; }
        api('/api/thong-bao', { body: { action: 'delete', id: b.getAttribute('data-del') } }).then(refreshAdmin).then(loadNotices, function (er) { alertBox(er.message); });
      };
    });
  }
  function alertBox(t) { var el = $('admTab'); if (el) el.insertAdjacentHTML('afterbegin', '<div class="xs-box warn">' + esc(t) + '</div>'); }

  /* ---- Tab dữ liệu ---- */
  var publishing = false, wantPublish = false;
  function verLine(v) {
    if (!v) return '';
    return esc(v.fileName || 'tong-hop') + ' · ' + (v.ids != null ? nf0.format(v.ids) + ' ID · ' : '') + (v.size ? mb(v.size) + ' · ' : '') + 'đăng ' + esc(fmt(v.updatedAt)) + (v.dataDate ? ' · ngày dữ liệu ' + esc(fmtDay(v.dataDate)) : '');
  }
  function renderDataTab() {
    var d = ADM.data || {}, cur = d.current, hist = d.history || [];
    var el = $('admTab');
    var local = window.__webPayload ? true : false;
    el.innerHTML = '<div class="xs-box"><b>Bản dữ liệu đang dùng trên web:</b><br>' + (cur ? verLine(cur) : 'Chưa đăng bản nào trên máy chủ, trang đang đọc <code>du-lieu/tong-hop.json.gz</code> trong repo.') + '</div>' +
      '<div class="xs-box"><b>Cập nhật bằng file Excel</b><ol style="margin:6px 0 0;padding-left:20px"><li>Bấm <b>Chọn Excel và đăng</b>, chọn báo cáo XLDV chi tiết (đúng cột như Form mẫu).</li><li>Trang đọc tệp ngay trên máy này, <b>cộng dồn và lọc trùng theo ID báo hỏng</b> (trùng ID thì bản mới thay bản cũ).</li><li>Trước khi gửi, trang <b>bỏ các cột Mã thuê bao, Lý do tồn, Ghi chú</b> và thông tin cá nhân, nén lại rồi đăng. Máy chủ kiểm tra lại, tệp còn cột nhạy cảm sẽ bị từ chối và xóa.</li><li>Người xem mở lại trang là thấy số liệu mới (không cần vào GitHub).</li></ol>' +
      '<div class="xs-row"><button type="button" class="btn" id="dlPick" style="background:var(--vnpt);color:#fff;border-color:var(--vnpt)">Chọn Excel và đăng</button><button type="button" class="btn" id="dlNow"' + (local ? '' : ' disabled') + '>Đăng dữ liệu đang xem</button></div>' +
      '<div class="xs-meta" style="margin-top:6px">“Đăng dữ liệu đang xem” gửi đúng file tổng đang hiển thị trên trang (sau khi đã Nhập Excel).</div><div class="xs-prog" id="dlProg" hidden><i></i></div><div id="dlMsg" class="xs-msg"></div></div>' +
      '<h3 style="margin:16px 0 4px;font-size:15px">Các bản trước (giữ 5 bản gần nhất)</h3>' +
      (hist.length ? '<table class="xs-tbl"><tbody>' + hist.map(function (v) { return '<tr><td>' + verLine(v) + '</td><td style="white-space:nowrap"><button type="button" class="btn xs-sm" data-rs="' + esc(v.url) + '">Khôi phục</button></td></tr>'; }).join('') + '</tbody></table>' : '<div class="xs-empty">Chưa có bản trước.</div>') +
      (cur ? '<div class="xs-row"><button type="button" class="btn xs-sm" id="dlReset">Thôi dùng bản trên máy chủ, quay về tệp trong repo</button></div>' : '');
    $('dlPick').onclick = function () {
      if (publishing) return;
      var fi = $('fileIn'); if (!fi) { msg('dlMsg', 'err', 'Không tìm thấy nút Nhập Excel trên trang.'); return; }
      wantPublish = true; msg('dlMsg', '', 'Chọn tệp Excel… Sau khi trang đọc và cộng dồn xong, dữ liệu sẽ được đăng tự động.');
      fi.value = ''; fi.click();
    };
    $('dlNow').onclick = function () { publish(); };
    el.querySelectorAll('[data-rs]').forEach(function (b) {
      b.onclick = function () {
        if (b.getAttribute('data-sure') !== '1') { b.setAttribute('data-sure', '1'); b.textContent = 'Bấm lần nữa để khôi phục'; return; }
        api('/api/du-lieu', { body: { action: 'restore', url: b.getAttribute('data-rs') } }).then(refreshAdmin).then(function () { msg('dlMsg', 'ok', 'Đã khôi phục. Tải lại trang để xem bản này.'); }, function (er) { alertBox(er.message); });
      };
    });
    if ($('dlReset')) $('dlReset').onclick = function () {
      var b = $('dlReset'); if (b.getAttribute('data-sure') !== '1') { b.setAttribute('data-sure', '1'); b.textContent = 'Bấm lần nữa để xác nhận'; return; }
      api('/api/du-lieu', { body: { action: 'reset' } }).then(refreshAdmin).then(function () { msg('dlMsg', 'ok', 'Trang sẽ đọc lại tệp trong repo từ lần mở sau.'); }, function (er) { alertBox(er.message); });
    };
  }
  /* index.html gọi hàm này mỗi khi file tổng được lưu sau Nhập Excel */
  window.__onTotalSaved = function () {
    if (!wantPublish || !session) return;
    wantPublish = false;
    if (adminDlg && !adminDlg.open) { try { adminDlg.showModal(); } catch (e) { /* bỏ qua */ } tab = 'dl'; render(); }
    publish();
  };
  /* Nếu người dùng đóng hộp chọn tệp mà không chọn gì thì thôi chờ */
  window.addEventListener('focus', function () { if (wantPublish) setTimeout(function () { var fi = $('fileIn'); if (wantPublish && fi && !fi.files.length) { wantPublish = false; msg('dlMsg', '', 'Chưa chọn tệp.'); } }, 1500); });
  (function () {
    var fi = $('fileIn'), bn = $('banners');
    if (fi) fi.addEventListener('change', function () { if (wantPublish && fi.files[0]) msg('dlMsg', '', 'Đang đọc, lọc trùng và cộng dồn “' + fi.files[0].name + '”…'); });
    /* Nhập Excel lỗi (sai cột, tệp trống…): báo ngay trong hộp quản trị thay vì chờ mãi */
    if (bn && typeof MutationObserver !== 'undefined') new MutationObserver(function () {
      if (!wantPublish) return;
      var e = bn.querySelector('.banner.err');
      if (e) { wantPublish = false; msg('dlMsg', 'err', 'Không đăng: ' + e.textContent); }
    }).observe(bn, { childList: true });
  })();

  function anonymize(pl) {
    var head = (pl.aoa && pl.aoa[0] || []).map(function (h) { return String(h == null ? '' : h).trim(); });
    var keep = [], dropped = [];
    head.forEach(function (h, i) { if (DROP_COLS.indexOf(h.toLowerCase()) >= 0 || DROP_RE.test(h)) dropped.push(h); else keep.push(i); });
    if (!dropped.length) return { pl: pl, dropped: dropped };
    var map = {}; keep.forEach(function (c, j) { map[c] = j; });
    var out = {}; Object.keys(pl).forEach(function (k) { out[k] = pl[k]; });
    out.aoa = pl.aoa.map(function (row) { var r = new Array(keep.length); for (var j = 0; j < keep.length; j++) r[j] = row[keep[j]]; return r; });
    out.dd = (pl.dd || []).filter(function (x) { return map[x[1]] != null; }).map(function (x) { return [x[0], map[x[1]], x[2]]; });
    return { pl: out, dropped: dropped };
  }
  function gzip(text) {
    if (typeof CompressionStream === 'undefined') return Promise.reject(new Error('Trình duyệt không hỗ trợ nén, hãy dùng Chrome hoặc Edge bản mới'));
    return new Response(new Blob([text]).stream().pipeThrough(new CompressionStream('gzip'))).blob();
  }
  var blobLib = null;
  function loadBlobLib() {
    if (window.VercelBlobClient) return Promise.resolve(window.VercelBlobClient);
    if (blobLib) return blobLib;
    blobLib = new Promise(function (res, rej) {
      var s = document.createElement('script'); s.src = 'vendor/vercel-blob-client.js';
      s.onload = function () { window.VercelBlobClient ? res(window.VercelBlobClient) : rej(new Error('Thư viện tải lên không hợp lệ')); };
      s.onerror = function () { blobLib = null; rej(new Error('Không tải được vendor/vercel-blob-client.js')); };
      document.head.appendChild(s);
    });
    return blobLib;
  }
  /* Máy chủ nội bộ: gửi thẳng tệp nén lên /api/tai-len (không qua Vercel Blob) */
  function uploadLocal(gz) {
    return new Promise(function (resolve, reject) {
      var x = new XMLHttpRequest();
      x.open('PUT', base + '/api/tai-len?ten=' + encodeURIComponent('du-lieu/tong-hop-' + stamp() + '.json.gz'));
      x.setRequestHeader('Content-Type', 'application/gzip');
      if (session && session.token) x.setRequestHeader('Authorization', 'Bearer ' + session.token);
      x.upload.onprogress = function (e) { if (e.lengthComputable) prog(0.05 + 0.85 * e.loaded / e.total); };
      x.onload = function () {
        var j = {}; try { j = JSON.parse(x.responseText || '{}'); } catch (e) { /* bỏ qua */ }
        if (x.status >= 200 && x.status < 300 && j.url) resolve(j);
        else { if (x.status === 401) setSession(null); reject(new Error(j.error || ('Máy chủ trả lỗi ' + x.status))); }
      };
      x.onerror = function () { reject(new Error('Không kết nối được máy chủ nội bộ')); };
      x.send(gz);
    });
  }
  function stamp() { var d = new Date(); return d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) + '-' + pad(d.getHours()) + pad(d.getMinutes()) + pad(d.getSeconds()); }
  function prog(p) { var el = $('dlProg'); if (!el) return; el.hidden = p == null; el.firstChild.style.width = Math.round((p || 0) * 100) + '%'; }
  function publish() {
    if (publishing) return;
    if (!session) { msg('dlMsg', 'err', 'Hãy đăng nhập lại.'); return; }
    var got = window.__webPayload && window.__webPayload();
    if (!got) { msg('dlMsg', 'err', 'Chưa có file tổng trên trang. Bấm “Chọn Excel và đăng” hoặc Nhập Excel trước.'); return; }
    publishing = true; var uploadedUrl = null;
    msg('dlMsg', '', 'Đang bỏ cột nhạy cảm và nén dữ liệu (' + nf0.format(got.ids) + ' ID)…'); prog(0.02);
    var a = anonymize(got.pl), files = got.pl.files || [];
    var meta = { ids: got.ids, rows: got.rows, dataDate: got.pl.dataDate || null, fileName: files.length ? files[files.length - 1].name + (files.length > 1 ? ' (+' + (files.length - 1) + ' tệp cộng dồn)' : '') : 'tong-hop', note: a.dropped.length ? 'Đã bỏ cột: ' + a.dropped.join(', ') : '' };
    new Promise(function (r) { setTimeout(r, 30); }).then(function () { return gzip(JSON.stringify(a.pl)); }).then(function (gz) {
      msg('dlMsg', '', 'Đang tải lên ' + mb(gz.size) + (a.dropped.length ? ' (đã bỏ cột ' + a.dropped.join(', ') + ')' : '') + '…'); prog(0.05);
      if (NOI_BO) return uploadLocal(gz);
      return loadBlobLib().then(function (lib) {
        return lib.upload('du-lieu/tong-hop-' + stamp() + '.json.gz', gz, {
          access: 'public', handleUploadUrl: base + '/api/du-lieu', contentType: 'application/gzip',
          clientPayload: JSON.stringify({ token: session.token }), multipart: gz.size > 40 * 1048576,
          onUploadProgress: function (e) { prog(0.05 + 0.85 * (e.percentage || 0) / 100); }
        });
      });
    }).then(function (b) {
      uploadedUrl = b.url; prog(0.93); msg('dlMsg', '', 'Máy chủ đang kiểm tra ẩn danh và đăng…');
      return api('/api/du-lieu', { body: { action: 'publish', url: b.url, meta: meta }, timeout: 60000 });
    }).then(function (j) {
      uploadedUrl = null; prog(1);
      msg('dlMsg', 'ok', 'Đã đăng: ' + (j.current ? (j.current.ids != null ? nf0.format(j.current.ids) + ' ID, ' : '') + mb(j.current.size) : '') + '. Người xem mở lại trang (Ctrl+F5) sẽ thấy số liệu mới.');
      return refreshAdmin().then(function () { msg('dlMsg', 'ok', 'Đã đăng lúc ' + fmt(Date.now()) + '. Người xem mở lại trang (Ctrl+F5) sẽ thấy số liệu mới.'); });
    }).catch(function (e) {
      prog(null);
      var t = e && e.message || String(e);
      if (/client token|401|hết hạn/i.test(t)) t += ' (hãy đăng nhập lại)';
      msg('dlMsg', 'err', 'Không đăng được: ' + t);
      if (uploadedUrl) api('/api/du-lieu', { body: { action: 'discard', url: uploadedUrl } }).catch(function () { /* bỏ qua */ });
    }).then(function () { publishing = false; setTimeout(function () { if (!publishing) prog(null); }, 4000); });
  }

  adminBtn.onclick = function () {
    ensureDlg(); closePop(); render();
    try { adminDlg.showModal(); } catch (e) { adminDlg.setAttribute('open', ''); }
    refreshAdmin();
  };
})();
