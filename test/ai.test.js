/* Kiểm thử adapter OpenAI với fetch giả lập (không gọi mạng). */
'use strict';
const test = require('node:test');
const assert = require('node:assert');
process.env.AI_API_KEY = 'sk-test';
delete process.env.AI_PROVIDER;
const ai = require('../api/ai');

test('mặc định dùng OpenAI khi có AI_API_KEY', () => {
  assert.strictEqual(ai.CONFIG.provider, 'openai');
  assert.strictEqual(ai.CONFIG.apiUrl, 'https://api.openai.com/v1/chat/completions');
});
test('chuyển tin nhắn, công cụ và đọc tool_calls theo định dạng OpenAI', async () => {
  let sent;
  global.fetch = async (url, opt) => {
    sent = { url, headers: opt.headers, body: JSON.parse(opt.body) };
    return { ok: true, status: 200, json: async () => ({ choices: [{ message: { content: null, tool_calls: [{ id: 'call_1', type: 'function', function: { name: 'kpi_summary', arguments: '{"prov":"HNI"}' } }] } }] }) };
  };
  const out = await ai.ADAPTERS.openai({
    system: 'SYS', maxTokens: 100,
    tools: [{ name: 'kpi_summary', description: 'd', parameters: { type: 'object', properties: {} } }],
    messages: [
      { role: 'user', content: 'Hà Nội?' },
      { role: 'assistant', content: '', tool_calls: [{ id: 'c0', name: 'dataset_info', arguments: {} }] },
      { role: 'tool', tool_call_id: 'c0', name: 'dataset_info', content: '{"n":1}' }
    ]
  });
  assert.strictEqual(sent.headers.Authorization, 'Bearer sk-test');
  assert.deepStrictEqual(sent.body.messages[0], { role: 'system', content: 'SYS' });
  assert.deepStrictEqual(sent.body.messages[2].tool_calls[0], { id: 'c0', type: 'function', function: { name: 'dataset_info', arguments: '{}' } });
  assert.deepStrictEqual(sent.body.messages[3], { role: 'tool', tool_call_id: 'c0', content: '{"n":1}' });
  assert.strictEqual(sent.body.tools[0].type, 'function');
  assert.strictEqual(sent.body.max_completion_tokens, 100);
  assert.deepStrictEqual(out, { text: '', tool_calls: [{ id: 'call_1', name: 'kpi_summary', arguments: { prov: 'HNI' } }] });
});
test('lỗi OpenAI trả mã 502 kèm thông điệp', async () => {
  global.fetch = async () => ({ ok: false, status: 401, json: async () => ({ error: { message: 'Incorrect API key' } }) });
  await assert.rejects(ai.ADAPTERS.openai({ system: '', maxTokens: 1, tools: [], messages: [{ role: 'user', content: 'x' }] }), /502|Incorrect API key/);
});

test('origin: GitHub Pages, chữ hoa/dấu / cuối, và trang mở trên chính tên miền Vercel', () => {
  const req = { headers: { host: 'dashboard-eight-tau.vercel.app' } };
  assert.ok(ai.originOk('https://dunglevtn.github.io', req));
  assert.ok(ai.originOk('https://DungLeVTN.github.io/', req));
  assert.ok(ai.originOk('https://dashboard-eight-tau.vercel.app', req));
  assert.ok(!ai.originOk('https://evil.example.com', req));
  assert.ok(!ai.originOk('', req));
});

test('mô hình suy luận từ chối công cụ: gửi lại với reasoning_effort none', async () => {
  const bodies = [];
  global.fetch = async (url, opt) => {
    const b = JSON.parse(opt.body); bodies.push(b);
    if (!b.reasoning_effort) return { ok: false, status: 400, json: async () => ({ error: { message: "Function tools with reasoning_effort are not supported for gpt-6-luna in /v1/chat/completions. To use function tools, use /v1/responses or set reasoning_effort to 'none'." } }) };
    return { ok: true, status: 200, json: async () => ({ choices: [{ message: { content: 'OK' } }] }) };
  };
  const args = { system: 'S', maxTokens: 50, messages: [{ role: 'user', content: 'x' }], tools: [{ name: 'kpi_summary', description: 'd', parameters: { type: 'object', properties: {} } }] };
  const out = await ai.ADAPTERS.openai(args);
  assert.strictEqual(out.text, 'OK');
  assert.strictEqual(bodies.length, 2);
  assert.strictEqual(bodies[1].reasoning_effort, 'none');
  bodies.length = 0;
  await ai.ADAPTERS.openai(args);           // lượt sau gửi luôn 'none', không thử lại
  assert.strictEqual(bodies.length, 1);
  assert.strictEqual(bodies[0].reasoning_effort, 'none');
});

test('hết token trước khi viết (mô hình suy luận): báo lỗi rõ ràng', async () => {
  global.fetch = async () => ({ ok: true, status: 200, json: async () => ({ choices: [{ finish_reason: 'length', message: { content: '' } }] }) });
  await assert.rejects(ai.ADAPTERS.openai({ system: 'S', maxTokens: 50, messages: [{ role: 'user', content: 'x' }], tools: [] }), /AI_MAX_TOKENS/);
});
