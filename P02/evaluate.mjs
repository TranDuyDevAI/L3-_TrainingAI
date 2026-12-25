import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';

const raw = readFileSync(new URL('holdout.csv', import.meta.url), 'utf8').replaceAll('\r\n','\n');
assert.equal(createHash('sha256').update(raw).digest('hex'),
  '4f96ea9fa674cd796fcfc78a0aa04e1bf63221e5f687c850f74a324cee68ab68');
const tests = raw.trim().split('\n').slice(1).map(line => line.split(','));
const definitions = [
  ['BOOK','đặt phòng mới book room'],
  ['CHANGE','thay đổi lịch họp change reservation'],
  ['CANCEL','hủy đặt phòng cancel reservation']
];
const examples = [
  ['BOOK','Mượn chỗ học cho bốn bạn'],
  ['CHANGE','Lùi giờ họp một tiếng'],
  ['CANCEL','Trả lại phòng vì bận'],
  ['BOOK','Đăng ký phòng máy tính'],
  ['CHANGE','Chuyển sang ngày khác'],
  ['CANCEL','Bỏ suất đã đặt'],
  ['BOOK','Book a quiet room'],
  ['CHANGE','Move my meeting to Monday'],
  ['CANCEL','Please cancel my reservation'],
  ['BOOK','Giữ chỗ tối thứ tư'],
  ['CHANGE','Sửa số khách tham dự'],
  ['CANCEL','Xóa lịch vì không dùng nữa']
];
const tokens = s => new Set(s.toLowerCase().match(/[\p{L}\d]+/gu));
const key = s => [...tokens(s)].sort().join(' ');
const unique = new Set([...tests.map(t=>key(t[2])),...examples.map(e=>key(e[1]))]);
assert.equal(unique.size, tests.length + examples.length);

function predict(text, shots) {
  const x = tokens(text);
  let best = -1, answer;
  for (const [label, phrase] of [...definitions,...shots]) {
    const y = tokens(phrase);
    const score = [...x].filter(w=>y.has(w)).length / Math.sqrt(x.size*y.size);
    if (score > best) { best = score; answer = label; }
  }
  return answer;
}
function prompt(text, shots) {
  return [
    '<instructions>Classify the request using the intent definitions.</instructions>',
    '<context>'+JSON.stringify(Object.fromEntries(definitions))+'</context>',
    '<examples>'+JSON.stringify(shots.map(([label,input])=>({input,label})))+'</examples>',
    '<data>'+text+'</data>',
    '<output_contract>Return only BOOK, CHANGE or CANCEL.</output_contract>'
  ].join('\n');
}
async function classify(text, shots) {
  if (!process.env.OLLAMA_MODEL) return predict(text,shots);
  const res = await fetch('http://localhost:11434/api/generate',{
    method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({model:process.env.OLLAMA_MODEL,prompt:prompt(text,shots),
      stream:false, options:{temperature:0,seed:42}})
  });
  if (!res.ok) throw Error(await res.text());
  const answer = (await res.json()).response.trim();
  return definitions.some(([label])=>label===answer) ? answer : 'INVALID';
}
console.log('id,gold,zero,few');
let zero = 0, few = 0;
for (const [id,gold,text] of tests) {
  const a = await classify(text,[]), b = await classify(text,examples);
  console.log([id,gold,a,b].join(','));
  zero += Number(a===gold);
  few += Number(b===gold);
}
console.error({zero,few,total:tests.length});
