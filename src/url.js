/* 可分享的網址：?ind=<產業>&pc=<郵區>

   兩頁共用一份，理由跟 base.css 一樣——格式各寫一份的話，改了一邊不會有任何
   錯誤訊息，只會變成「入口頁貼出來的連結，在州頁打不開」，要有人踩到才會發現。

   為什麼產業一定要在網址裡：判定本身取決於產業。只帶 ?pc=2264 貼給別人，
   對方看到的可能是完全不同的答案（觀光餐旅跟建築用的不是同一張表）。

   行政區框選仍然走 #lga=<名稱>|<郵區清單>：那是一份會很長的酬載，而且是入口頁
   交棒給州頁的機制，不是使用者會自己編或自己讀的網址。 */
function readUrlState() {
  var q = new URLSearchParams(location.search);
  var pc = q.get('pc');
  return { ind: q.get('ind') || null, pc: /^\d{3,4}$/.test(pc || '') ? pc : null };
}

/* 用 replaceState 不是 pushState：每查一個郵區就塞一筆歷史，等於把「上一頁」
   變成「上一個郵區」——使用者按返回是想離開這個站，不是想倒帶查詢過程。 */
function writeUrlState(ind, pc) {
  if (!window.history || !history.replaceState) return;
  var q = new URLSearchParams(location.search);
  if (ind) q.set('ind', ind); else q.delete('ind');
  if (pc) q.set('pc', String(pc)); else q.delete('pc');
  var s = q.toString();
  history.replaceState(null, '', location.pathname + (s ? '?' + s : '') + location.hash);
}

/* ---- 語言 ----
   三頁共用同一套判斷順序，放在這裡理由同上：各寫一份遲早會漂。

   優先順序：
     1. 網址 ?lang=zh / ?lang=en（不分大小寫，zh-TW、zh-Hant → zh；en-AU → en）
        ——分享出去的連結指定了語言，就照連結。只是點進來不會寫入 localStorage，
        否則別人貼一個英文連結就把你的偏好永久改掉了。
     2. localStorage 的 'lang'（使用者按過切換鈕才會有）
     3. 瀏覽器語言：navigator.languages / navigator.language 以 zh 開頭 → 中文
     4. 其餘一律英文 */
function normLang(v) {
  if (typeof v !== 'string') return null;
  var s = v.trim().toLowerCase();
  if (s.indexOf('zh') === 0) return 'zh';
  if (s.indexOf('en') === 0) return 'en';
  return null;
}

function resolveLang() {
  try {
    var q = (typeof location !== 'undefined' && location && location.search) || '';
    var fromUrl = normLang(new URLSearchParams(q).get('lang'));
    if (fromUrl) return fromUrl;
  } catch (_) {}
  try {
    var saved = localStorage.getItem('lang');
    if (saved === 'zh' || saved === 'en') return saved;
  } catch (_) {}
  try {
    if (typeof navigator !== 'undefined' && navigator) {
      var list = (navigator.languages && navigator.languages.length)
        ? navigator.languages : [navigator.language];
      var first = list[0];
      if (typeof first === 'string' && first) return normLang(first) === 'zh' ? 'zh' : 'en';
    }
  } catch (_) {}
  return 'en';
}

/* 按切換鈕：存偏好，並把網址上的 ?lang= 換成新的語言。不改網址的話，
   帶著 ?lang=en 的頁面切到中文後一重新整理又跳回英文——鈕看起來像沒作用。 */
function saveLang(lang) {
  try { localStorage.setItem('lang', lang); } catch (_) {}
  try {
    if (typeof history === 'undefined' || !history.replaceState) return;
    var q = new URLSearchParams(location.search);
    if (!q.has('lang')) return;
    q.set('lang', lang);
    var s = q.toString();
    history.replaceState(null, '', location.pathname + (s ? '?' + s : '') + location.hash);
  } catch (_) {}
}
