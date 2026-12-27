// 初始語言的判斷順序：?lang= → localStorage → navigator → en。
// 用法：node tests/lang.js dist/xxx.html（每個產出頁都跑）
'use strict';
const { runPage } = require('./pagevm');
const file = process.argv[2];
const NAV_ZH = { language: 'zh-TW', languages: ['zh-TW', 'en'] };
const NAV_EN = { language: 'en-AU', languages: ['en-AU'] };
const cases = [
  ['?lang=en 勝過 localStorage 與 navigator', { search: '?lang=en', localStorage: { lang: 'zh' }, navigator: NAV_ZH }, 'en'],
  ['?lang=zh 勝過 localStorage 與 navigator', { search: '?lang=zh', localStorage: { lang: 'en' }, navigator: NAV_EN }, 'zh'],
  ['?lang=zh-TW → zh', { search: '?pc=4870&lang=zh-TW', navigator: NAV_EN }, 'zh'],
  ['?lang=ZH-Hant → zh', { search: '?lang=ZH-Hant', navigator: NAV_EN }, 'zh'],
  ['?lang=EN-gb → en', { search: '?lang=EN-gb', navigator: NAV_ZH }, 'en'],
  ['?lang=fr 無效，退回 localStorage', { search: '?lang=fr', localStorage: { lang: 'zh' }, navigator: NAV_EN }, 'zh'],
  ['localStorage zh 勝過 navigator en', { localStorage: { lang: 'zh' }, navigator: NAV_EN }, 'zh'],
  ['localStorage en 勝過 navigator zh', { localStorage: { lang: 'en' }, navigator: NAV_ZH }, 'en'],
  ['localStorage 垃圾值被忽略', { localStorage: { lang: 'xx' }, navigator: NAV_ZH }, 'zh'],
  ['navigator.languages zh-TW → zh', { navigator: NAV_ZH }, 'zh'],
  ['navigator.language zh-CN（無 languages）→ zh', { navigator: { language: 'zh-CN' } }, 'zh'],
  ['navigator.languages 以 languages[0] 為準', { navigator: { language: 'zh-TW', languages: ['en-US', 'zh-TW'] } }, 'en'],
  ['navigator en-US → en', { navigator: { language: 'en-US' } }, 'en'],
  ['navigator ja → en', { navigator: { language: 'ja-JP' } }, 'en'],
  ['沒有 navigator → en', { navigator: null }, 'en'],
  ['navigator 空物件 → en', { navigator: {} }, 'en'],
];
const bad = [];
for (const [name, seed, want] of cases) {
  let ctx;
  try { ctx = runPage(file, seed); } catch (e) { bad.push(`${name}: 拋錯 ${e.message}`); continue; }
  const got = ctx.resolveLang();
  if (got !== want) bad.push(`${name}: 想要 ${want}，得到 ${got}`);
  // 只是帶 ?lang= 點進來，不可以寫入 localStorage
  if (seed.search && ctx.localStorage._v.lang !== (seed.localStorage || {}).lang)
    bad.push(`${name}: 光是造訪 ?lang= 就改了 localStorage`);
}
// 切換鈕：存 localStorage，並改寫網址上的 ?lang=
{
  const ctx = runPage(file, { search: '?pc=4870&lang=en', navigator: NAV_EN });
  ctx.saveLang('zh');
  if (ctx.localStorage._v.lang !== 'zh') bad.push('saveLang 沒寫入 localStorage');
  const u = (ctx._urls || []).pop() || '';
  if (!/[?&]lang=zh\b/.test(u) || !/pc=4870/.test(u)) bad.push(`saveLang 沒改寫 ?lang=：${u}`);
}
{
  const ctx = runPage(file, { navigator: NAV_EN });
  const before = (ctx._urls || []).length;
  ctx.saveLang('zh');
  const after = (ctx._urls || []).slice(before).filter(u => /lang=/.test(u));
  if (after.length) bad.push(`網址原本沒有 ?lang=，saveLang 不該加上：${after}`);
}
if (bad.length) { console.error(file + '\n  ' + bad.join('\n  ')); process.exit(1); }
