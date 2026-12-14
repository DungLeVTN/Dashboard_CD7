/* =====================================================================
   MÁY CHỦ TRUNG GIAN AI CHO DASHBOARD XLDV-FIBER
   ---------------------------------------------------------------------
   Hàm serverless (Vercel: thư mục api/ tự thành đường dẫn /api/ai).
   Giữ khóa API ở biến môi trường, nhận yêu cầu từ trang dashboard theo giao thức trung lập,
   chuyển sang định dạng của nhà cung cấp AI qua một "adapter", rồi trả kết quả về.

   Biến môi trường (Vercel > Project > Settings > Environment Variables):
     AI_PROVIDER         tên adapter: 'openai' (OpenAI Chat Completions), 'mock' (giả lập) hoặc 'custom'.
                         Bỏ trống: có AI_API_KEY thì dùng 'openai', chưa có khóa thì báo chưa cấu hình
                         (trang tự quay về trả lời offline).
     AI_API_URL          địa chỉ API, mặc định https://api.openai.com/v1/chat/completions
     AI_API_KEY          khóa API (KHÔNG đưa vào mã nguồn; trên Vercel bật Sensitive). Đọc thêm tên DashboardAI nếu chưa có AI_API_KEY
     AI_MODEL            tên mô hình, ví dụ gpt-4o (mặc định gpt-4o)
     AI_REASONING_EFFORT tùy chọn, mức suy luận gửi kèm (none|low|medium|high). Bỏ trống: mô hình suy luận
                         báo không dùng được công cụ thì máy chủ tự gửi lại với 'none'
     AI_ALLOWED_ORIGINS  các trang được gọi, cách nhau dấu phẩy,
                         mặc định https://dunglevtn.github.io; trang mở thẳng trên tên miền Vercel của dự án luôn được phép
     AI_RATE_PER_MIN     số lượt gọi tối đa mỗi phút cho một IP, mặc định 20
     AI_MAX_TOKENS       độ dài trả lời tối đa, mặc định 4000

   Giao thức với trang (trung lập, không phụ thuộc hãng AI):
     Nhận  { task: 'chat'|'report',
             messages: [{ role: 'user'|'assistant'|'tool', content: string,
                          tool_calls?: [{id,name,arguments}], tool_call_id?: string, name?: string }],
             tools: [{ name, description, parameters (JSON Schema) }] }
     Trả   { text: string, tool_calls: [{ id, name, arguments: object }] }
     Lỗi   { error: string } kèm mã HTTP 4xx/5xx
   ===================================================================== */
'use strict';

const CONFIG = {
  provider: process.env.AI_PROVIDER || (process.env.AI_API_KEY || process.env.DashboardAI ? 'openai' : 'none'),
  apiUrl: process.env.AI_API_URL || 'https://api.openai.com/v1/chat/completions',
  apiKey: process.env.AI_API_KEY || process.env.DashboardAI || '',                                                 // chỉ đặt ở biến môi trường
  model: process.env.AI_MODEL || 'gpt-4o',
  reasoningEffort: process.env.AI_REASONING_EFFORT || '',                                 // tùy chọn: none|low|medium|high (mô hình suy luận)
  timeoutMs: +(process.env.AI_TIMEOUT_MS || 80000),
  allowedOrigins: (process.env.AI_ALLOWED_ORIGINS || 'https://dunglevtn.github.io').split(',').map(s => s.trim().replace(/\/+$/, '').toLowerCase()).filter(Boolean),
  ratePerMin: +(process.env.AI_RATE_PER_MIN || 20),
  maxTokens: +(process.env.AI_MAX_TOKENS || 4000),
  maxBodyChars: 250000,
  maxMessages: 40
};

/* Chỉ cho phép các công cụ số liệu tổng hợp (không có tra cứu phiếu/thuê bao). */
const TOOL_WHITELIST = new Set(['dataset_info', 'kpi_summary', 'province_ranking', 'daily_trend', 'top_causes',
  'terminal_device_stats', 'assessment', 'alerts_and_notes', 'compare_provinces']);

/* Lời dặn hệ thống đặt ở máy chủ để trang công khai không biến thành "AI miễn phí" cho việc khác. Sửa tùy ý. */
const SYSTEM = {
  chat: 'Bạn là trợ lý phân tích của Trung tâm Điều hành Dịch vụ – Ban KTM (VNPT), giám sát xử lý dịch vụ (XLDV) Fiber. '
    + 'Chỉ trả lời câu hỏi về số liệu XLDV Fiber trên dashboard: tỷ lệ xử lý đúng hạn, xếp hạng 34 tỉnh/thành, tiếp nhận, tồn, '
    + 'thời gian xử lý, nguyên nhân sự cố, lỗi thiết bị đầu cuối, chủng loại, biến động bất thường. '
    + 'Luôn gọi công cụ để lấy số liệu trước khi nêu số; không tự đặt số. Nêu rõ kỳ và phạm vi. '
    + 'Trả lời tiếng Việt, ngắn gọn, dùng **đậm** cho số quan trọng và gạch đầu dòng khi liệt kê. '
    + 'Câu hỏi ngoài phạm vi thì từ chối lịch sự.',
  report: 'Bạn là chuyên viên phân tích viết báo cáo điều hành XLDV Fiber cho VNPT. Văn phong hành chính, súc tích, có nhận định và kiến nghị cụ thể. '
    + 'Chỉ dùng số liệu được cung cấp, không tự đặt số; chỗ thiếu số liệu thì ghi rõ. Bảng và biểu đồ đã có sẵn theo mẫu báo cáo, bạn chỉ viết lời nhận xét. '
    + 'Trả lời đúng các phần trang yêu cầu, mỗi phần mở đầu bằng một dòng mã riêng dạng @@TEN_PHAN, nội dung là gạch đầu dòng tiếng Việt, được dùng **đậm**, không dùng tiêu đề #.'
};

/* ---------------------------------------------------------------------
   ADAPTER: chuyển giao thức trung lập <-> API của nhà cung cấp AI.
   Mỗi adapter nhận { system, messages, tools, maxTokens } và trả { text, tool_calls }.
   --------------------------------------------------------------------- */
const NEEDS_EFFORT_NONE = new Map();
const ADAPTERS = {
  /* Giả lập: không gọi AI thật, dùng để thử triển khai và giao diện. */
  async mock({ messages, tools }) {
    const last = messages[messages.length - 1] || {};
    if (last.role === 'user' && tools.length) {
      return { text: '', tool_calls: [{ id: 'mock_1', name: tools.some(t => t.name === 'kpi_summary') ? 'kpi_summary' : tools[0].name, arguments: {} }] };
    }
    if (last.role === 'tool') return { text: '**[Máy chủ AI giả lập]** Đã nhận kết quả công cụ `' + last.name + '` (' + String(last.content).length + ' ký tự). Hãy cấu hình AI_PROVIDER để có câu trả lời thật.', tool_calls: [] };
    const note = '- **[Máy chủ AI giả lập]** Đã nhận ' + String(last.content || '').length + ' ký tự số liệu. Cấu hình AI_PROVIDER, AI_API_URL, AI_API_KEY, AI_MODEL để AI viết nhận xét thật.';
    return { text: ['TONG_QUAN', 'NGUYEN_NHAN', 'THIET_BI', 'DO_CHINH_XAC', 'XEP_HANG', 'KIEN_NGHI'].map(k => '@@' + k + '\n' + note).join('\n'), tool_calls: [] };
  },

  /* OpenAI Chat Completions (https://api.openai.com/v1/chat/completions), có gọi công cụ (function calling). */
  async openai({ system, messages, tools, maxTokens }) {
    if (!CONFIG.apiKey) throw httpError(503, 'Chưa đặt AI_API_KEY trên máy chủ');
    const msgs = [{ role: 'system', content: system }];
    for (const m of messages) {
      if (m.role === 'tool') msgs.push({ role: 'tool', tool_call_id: m.tool_call_id, content: m.content });
      else if (m.role === 'assistant') {
        const o = { role: 'assistant', content: m.content || null };
        if (m.tool_calls && m.tool_calls.length) o.tool_calls = m.tool_calls.map(c => ({ id: c.id, type: 'function', function: { name: c.name, arguments: JSON.stringify(c.arguments || {}) } }));
        if (o.content == null && !o.tool_calls) o.content = '';
        msgs.push(o);
      } else msgs.push({ role: 'user', content: m.content });
    }
    const body = { model: CONFIG.model, messages: msgs, max_completion_tokens: maxTokens };
    if (tools.length) body.tools = tools.map(t => ({ type: 'function', function: { name: t.name, description: t.description, parameters: t.parameters } }));
    const effort = CONFIG.reasoningEffort || (tools.length ? NEEDS_EFFORT_NONE.get(CONFIG.model) : '');
    if (effort) body.reasoning_effort = effort;
    const call = async (b) => {
      const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), CONFIG.timeoutMs);
      let r;
      try {
        r = await fetch(CONFIG.apiUrl, { method: 'POST', signal: ctl.signal, headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + CONFIG.apiKey }, body: JSON.stringify(b) });
      } catch (e) { throw httpError(504, e.name === 'AbortError' ? 'OpenAI không trả lời kịp' : 'Không gọi được OpenAI'); }
      finally { clearTimeout(timer); }
      return { r, j: await r.json().catch(() => ({})) };
    };
    let { r, j } = await call(body);
    /* Mô hình suy luận (ví dụ GPT-6) không cho dùng công cụ trên Chat Completions khi đang suy luận:
       gửi lại với reasoning_effort 'none' và nhớ cho các lượt sau. */
    const errMsg = (j && j.error && j.error.message) || '';
    if (r.status === 400 && tools.length && !body.reasoning_effort && /reasoning_effort/i.test(errMsg)) {
      NEEDS_EFFORT_NONE.set(CONFIG.model, 'none');
      ({ r, j } = await call(Object.assign({}, body, { reasoning_effort: 'none' })));
    }
    if (!r.ok) throw httpError(502, 'OpenAI trả lỗi ' + r.status + (j && j.error && j.error.message ? ': ' + j.error.message : ''));
    const choice = (j.choices && j.choices[0]) || {}, msg = choice.message || {};
    if (choice.finish_reason === 'length' && !msg.content && !(msg.tool_calls && msg.tool_calls.length))
      throw httpError(502, 'Mô hình dùng hết ' + maxTokens + ' token (AI_MAX_TOKENS) trước khi viết xong, hãy tăng AI_MAX_TOKENS (ví dụ 16000) hoặc đặt AI_REASONING_EFFORT=low');
    return {
      text: typeof msg.content === 'string' ? msg.content : '',
      tool_calls: (msg.tool_calls || []).filter(c => c.type === 'function' && c.function).map(c => {
        let args = {};
        try { args = JSON.parse(c.function.arguments || '{}'); } catch (e) { args = {}; }
        return { id: c.id, name: c.function.name, arguments: args };
      })
    };
  },

  /* Chưa cấu hình AI: báo lỗi để trang tự quay về trả lời offline. */
  async none() { throw httpError(503, 'Máy chủ chưa cấu hình AI (AI_API_KEY)'); },

  /* TODO: adapter cho AI chị cung cấp. Điền 3 bước đánh dấu bên dưới theo tài liệu API của nhà cung cấp. */
  async custom({ system, messages, tools, maxTokens }) {
    if (!CONFIG.apiKey) throw httpError(500, 'Chưa đặt AI_API_KEY trên máy chủ');

    // Bước 1 (TODO): đổi messages/tools trung lập sang định dạng của nhà cung cấp.
    //  - messages role 'tool' là kết quả công cụ (tool_call_id, name, content là chuỗi JSON)
    //  - messages role 'assistant' có thể kèm tool_calls [{id, name, arguments}]
    const body = {
      model: CONFIG.model,
      max_tokens: maxTokens,
      system: system,                 // TODO: đổi tên/trường theo nhà cung cấp
      messages: messages,             // TODO: chuyển định dạng
      tools: tools                    // TODO: chuyển định dạng công cụ (name, description, schema)
    };

    // Bước 2 (TODO): gọi API. Sửa tên header xác thực theo nhà cung cấp.
    const r = await fetch(CONFIG.apiUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + CONFIG.apiKey },
      body: JSON.stringify(body)
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw httpError(502, 'Nhà cung cấp AI trả lỗi ' + r.status + (j && j.error ? ': ' + (j.error.message || j.error) : ''));

    // Bước 3 (TODO): đọc câu trả lời về dạng { text, tool_calls: [{id, name, arguments}] }.
    return {
      text: j.text || '',             // TODO: lấy phần văn bản trả lời
      tool_calls: j.tool_calls || []  // TODO: lấy các yêu cầu gọi công cụ (arguments là object)
    };
  }
};

/* ---------------------- Phần chung: kiểm tra, giới hạn, CORS ---------------------- */
function httpError(status, msg) { const e = new Error(msg); e.status = status; return e; }
const HITS = new Map();
function rateLimited(ip) {
  const now = Date.now(), arr = (HITS.get(ip) || []).filter(t => now - t < 60000);
  arr.push(now); HITS.set(ip, arr);
  return arr.length > CONFIG.ratePerMin;
}
function originOk(origin, req) {
  if (!origin) return false;
  const o = String(origin).replace(/\/+$/, '').toLowerCase();
  if (CONFIG.allowedOrigins.includes('*') || CONFIG.allowedOrigins.includes(o) || /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(o)) return true;
  const host = String((req && req.headers && (req.headers['x-forwarded-host'] || req.headers.host)) || '').toLowerCase();
  return !!host && o === 'https://' + host; // trang mở thẳng trên tên miền Vercel của dự án
}
function validate(b) {
  if (!b || typeof b !== 'object') throw httpError(400, 'Yêu cầu không hợp lệ');
  if (!SYSTEM[b.task]) throw httpError(400, 'task phải là chat hoặc report');
  if (!Array.isArray(b.messages) || !b.messages.length || b.messages.length > CONFIG.maxMessages) throw httpError(400, 'messages không hợp lệ');
  if (JSON.stringify(b).length > CONFIG.maxBodyChars) throw httpError(413, 'Yêu cầu quá lớn');
  const messages = b.messages.map(m => {
    if (!['user', 'assistant', 'tool'].includes(m.role)) throw httpError(400, 'role không hợp lệ');
    const o = { role: m.role, content: String(m.content == null ? '' : m.content) };
    if (m.role === 'assistant' && Array.isArray(m.tool_calls)) o.tool_calls = m.tool_calls.filter(c => TOOL_WHITELIST.has(c.name)).map(c => ({ id: String(c.id), name: c.name, arguments: c.arguments || {} }));
    if (m.role === 'tool') { o.tool_call_id = String(m.tool_call_id || ''); o.name = String(m.name || ''); }
    return o;
  });
  const tools = (Array.isArray(b.tools) ? b.tools : []).filter(t => t && TOOL_WHITELIST.has(t.name))
    .map(t => ({ name: t.name, description: String(t.description || '').slice(0, 1000), parameters: t.parameters || { type: 'object', properties: {} } }));
  return { task: b.task, messages, tools: b.task === 'chat' ? tools : [] };
}

module.exports = async function handler(req, res) {
  const origin = req.headers.origin || '';
  if (originOk(origin, req)) { res.setHeader('Access-Control-Allow-Origin', origin); res.setHeader('Vary', 'Origin'); }
  res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  if (req.method === 'OPTIONS') { res.statusCode = 204; return res.end(); }
  const send = (status, obj) => { res.statusCode = status; res.setHeader('Content-Type', 'application/json; charset=utf-8'); res.end(JSON.stringify(obj)); };
  try {
    if (req.method !== 'POST') throw httpError(405, 'Chỉ nhận POST');
    if (!originOk(origin, req)) throw httpError(403, 'Trang gọi không nằm trong AI_ALLOWED_ORIGINS');
    const ip = String(req.headers['x-forwarded-for'] || req.socket && req.socket.remoteAddress || '').split(',')[0].trim();
    if (rateLimited(ip)) throw httpError(429, 'Quá số lượt gọi AI cho phép, thử lại sau 1 phút');
    let body = req.body;
    if (typeof body === 'string') body = JSON.parse(body);
    const q = validate(body);
    const adapter = ADAPTERS[CONFIG.provider];
    if (!adapter) throw httpError(500, 'AI_PROVIDER không có adapter: ' + CONFIG.provider);
    const out = await adapter({ system: SYSTEM[q.task], messages: q.messages, tools: q.tools, maxTokens: CONFIG.maxTokens });
    send(200, { text: String(out.text || ''), tool_calls: (out.tool_calls || []).filter(c => TOOL_WHITELIST.has(c.name)) });
  } catch (e) {
    send(e.status || 500, { error: e.status ? e.message : 'Lỗi máy chủ AI' });
    if (!e.status) console.error(e);
  }
};
module.exports.CONFIG = CONFIG;
module.exports.ADAPTERS = ADAPTERS;
module.exports.originOk = originOk;
