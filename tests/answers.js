// 入口頁與州頁對同一個郵區必須給出同一個答案，且候選色點必須與面板模型一致。
//
// 歷史上這一段漂過兩次：
//   1. a609a1c：入口頁改成「一次列出全部產業」後，州頁還停在只看選擇器選的那一行。
//   2. cb2aef4：answerBody 已改成二值（算／不算）＋獨立的重建區塊，paintDot 卻還留著
//      三值 catFor，導致 1073 個郵區的色點右半是藍的、點進去面板那一列卻是灰的。
//
// 現在兩頁共用 src/verdict.js（結構上不再各寫一份），這支測試仍從行為端驗證：
// 兩頁在 zh 與 en 兩種語言下，對全部 32 種旗標組合的 answerHead／answerBody／
// paintDot 輸出完全一致，且 paintDot 只用 work／none 兩色並以 .rt 外環標重建。
'use strict';
const path = require('path');
const { runPage } = require('./pagevm');

const ROOT = path.resolve(__dirname, '..');
// 州頁挑 NSW：它是唯一同時有大量 regional、bushfire、disaster 郵區的州，
// 32 種組合裡真的會出現的那些它都有。
const PAGES = [
  ['入口頁', path.join(ROOT, 'dist', 'index.html')],
  ['州頁',   path.join(ROOT, 'dist', 'nsw.html')],
];

const BITS = { remote: 1, northern: 2, regional: 4, bushfire: 8, disaster: 16 };
const NAMES = Object.keys(BITS);
const ALLOWED_DOT_COLORS = new Set(['var(--c-work)', 'var(--c-none)']);

function describe(f) {
  const on = NAMES.filter(n => f & BITS[n]);
  return on.length ? on.join('+') : '（不在任何表上）';
}

function fakeDotBtn() {
  const props = {};
  const classes = new Set();
  return {
    style: { setProperty(k, v) { props[k] = v; } },
    classList: { toggle(c, on) { if (on) classes.add(c); else classes.delete(c); } },
    snapshot() { return { hc: props['--hc'], hc2: props['--hc2'], rt: classes.has('rt') }; },
  };
}

const bad = [];

for (const lang of ['zh', 'en']) {
  let ctx;
  try {
    ctx = PAGES.map(([label, file]) => [label, runPage(file, { localStorage: { lang } })]);
  } catch (e) {
    console.error(`載入頁面（${lang}）時拋錯：${e.name}: ${e.message}`);
    process.exit(1);
  }

  for (const [label, s] of ctx) {
    for (const fn of ['answerHead', 'answerBody', 'paintDot']) {
      if (typeof s[fn] !== 'function') {
        console.error(`${label}（${lang}）沒有頂層的 ${fn}()。`);
        console.error('如果那個函式被改成 const／箭頭函式，它就不會掛到全域上，');
        console.error('這支測試會靜靜地什麼都比不到——所以這裡要硬性失敗。');
        process.exit(1);
      }
    }
  }

  const [[labelA, A], [labelB, B]] = ctx;

  for (let f = 0; f < 32; f++) {
    let ha, hb, ba, bb, da, db;
    try {
      ha = A.answerHead(f); hb = B.answerHead(f);
      ba = A.answerBody(f); bb = B.answerBody(f);
      const btnA = fakeDotBtn(), btnB = fakeDotBtn();
      A.paintDot(btnA, f); B.paintDot(btnB, f);
      da = btnA.snapshot(); db = btnB.snapshot();
    } catch (e) {
      bad.push({ lang, f, why: `呼叫時拋錯：${e.name}: ${e.message}` });
      continue;
    }
    if (ha.say !== hb.say)   bad.push({ lang, f, why: '判定字不同', a: ha.say, b: hb.say });
    if (ha.band !== hb.band) bad.push({ lang, f, why: '色帶不同',   a: ha.band, b: hb.band });
    if (ha.none !== hb.none) bad.push({ lang, f, why: 'none 旗標不同', a: String(ha.none), b: String(hb.none) });
    if (ba !== bb)           bad.push({ lang, f, why: '面板內容不同', a: ba, b: bb });
    if (da.hc !== db.hc || da.hc2 !== db.hc2 || da.rt !== db.rt) {
      bad.push({ lang, f, why: '色點不同', a: JSON.stringify(da), b: JSON.stringify(db) });
    }
    const wantRt = !!(f & (BITS.bushfire | BITS.disaster));
    if (!ALLOWED_DOT_COLORS.has(da.hc) || !ALLOWED_DOT_COLORS.has(da.hc2)) {
      bad.push({ lang, f, why: '色點用了非二值色（重建應改走 .rt 外環）', a: JSON.stringify(da), b: 'work/none only' });
    }
    if (da.rt !== wantRt) {
      bad.push({ lang, f, why: '色點 .rt 外環與災區旗標不一致', a: String(da.rt), b: String(wantRt) });
    }
  }
}

if (bad.length) {
  console.error(`兩頁的答案或色點有 ${bad.length} 處不一致或違規：\n`);
  for (const x of bad.slice(0, 8)) {
    console.error(`  [${x.lang}] 旗標 ${String(x.f).padStart(2)}  ${describe(x.f)}  ——  ${x.why}`);
    if (x.a !== undefined) {
      console.error(`    ${PAGES[0][0]}: ${String(x.a).slice(0, 160)}`);
      console.error(`    ${PAGES[1][0]}: ${String(x.b).slice(0, 160)}`);
    }
  }
  if (bad.length > 8) console.error(`  …另外還有 ${bad.length - 8} 處`);
  console.error('\n答案與色點邏輯集中在 src/verdict.js。');
  process.exit(1);
}

console.log(`兩頁在 zh／en 下對 32 種旗標組合的答案與色點完全一致（${PAGES[0][0]} vs ${PAGES[1][0]}）`);
