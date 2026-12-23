"""設計 token 的單一來源。

配色定義如果在兩個樣板裡各存一份，改配色時漏掉一邊不會報錯、測試也抓不到，
只會變成「入口頁舊配色、點進地圖新配色」。這裡就是那個「抓得到」的機制。
"""
import unittest, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOKENS = ROOT / "src" / "tokens.css"
TEMPLATES = [ROOT / "src" / "template.html", ROOT / "src" / "portal.html",
             ROOT / "src" / "about.html"]

THEME_BLOCKS = [
    (r"^:root\{(.*?)^\}", "light"),
    (r'@media \(prefers-color-scheme:dark\)\{ :root:not\(\[data-theme="light"\]\)\{(.*?)^\}\}', "auto-dark"),
    (r'^:root\[data-theme="dark"\]\{(.*?)^\}', "explicit-dark"),
]


def decls(text):
    return dict(re.findall(r"(--[a-z0-9-]+):\s*([^;]+);", text))


class TestTokenSource(unittest.TestCase):

    def test_共用檔存在且三個主題區塊都在(self):
        css = TOKENS.read_text(encoding="utf-8")
        for pattern, name in THEME_BLOCKS:
            with self.subTest(block=name):
                # 必須自己指定 re.S|re.M，assertRegex 不會套用
                self.assertIsNotNone(re.search(pattern, css, re.S | re.M),
                                     f"tokens.css 缺少 {name} 區塊")

    def test_三個主題區塊的token名稱要一致(self):
        # 少一個就代表某個主題下那個顏色沒有定義，會沿用上一個主題的值
        css = TOKENS.read_text(encoding="utf-8")
        sets = []
        for pattern, name in THEME_BLOCKS:
            body = re.search(pattern, css, re.S | re.M).group(1)
            sets.append((name, set(decls(body))))
        base_name, base = sets[0]
        for name, s in sets[1:]:
            with self.subTest(block=name):
                self.assertEqual(s, base, f"{name} 與 {base_name} 的 token 名稱不一致")

    def test_樣板不可以自己宣告token(self):
        for p in TEMPLATES:
            with self.subTest(template=p.name):
                css = re.search(r"<style>(.*?)</style>", p.read_text(encoding="utf-8"), re.S).group(1)
                self.assertNotIn(":root{", css, "樣板裡不該再宣告一次 token，請改 src/tokens.css")
                self.assertIn("__TOKENS__", css, "樣板缺少 __TOKENS__ 注入點")


class TestBuiltPages(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.pages = sorted((ROOT / "dist").glob("*.html"))
        if not cls.pages:
            raise unittest.SkipTest("dist/ 裡沒有頁面，請先 make all")

    def light_tokens(self, page):
        body = re.search(r"^:root\{(.*?)^\}", page.read_text(encoding="utf-8"), re.S | re.M)
        return decls(body.group(1)) if body else {}

    def test_每個產出頁面都只有一組token定義(self):
        for p in self.pages:
            with self.subTest(page=p.name):
                n = len(re.findall(r"^:root\{", p.read_text(encoding="utf-8"), re.M))
                self.assertEqual(n, 1, "重複注入或樣板殘留了自己的宣告")

    def test_所有產出頁面的配色完全一致(self):
        if len(self.pages) < 2:
            self.skipTest("產出頁面不足兩個")
        first, *rest = self.pages
        base = self.light_tokens(first)
        self.assertTrue(base, "讀不到 token")
        for p in rest:
            with self.subTest(page=p.name):
                self.assertEqual(self.light_tokens(p), base,
                                 f"{p.name} 的配色跟 {first.name} 不同")

    def test_頁面用到的token都有定義(self):
        # 有些 token 是元素層級的區域變數（style="--sw:…"），不在 :root 裡，
        # 所以要看整份文件有沒有定義過，不是只看主題區塊。
        for p in self.pages:
            text = p.read_text(encoding="utf-8")
            declared = set(re.findall(r"(--[a-z0-9-]+)\s*:", text))
            # 也有些區域變數是 JS 在執行時設的（style.setProperty）
            declared |= set(re.findall(r"setProperty\(\s*['\"](--[a-z0-9-]+)", text))
            used = set(re.findall(r"var\((--[a-z0-9-]+)\)", text))
            with self.subTest(page=p.name):
                self.assertFalse(used - declared, f"用了但沒定義：{sorted(used - declared)}")

    def test_主題token在三個區塊都齊全(self):
        # 頁面實際用到的全域 token，三個主題下都必須有值
        for p in self.pages:
            text = p.read_text(encoding="utf-8")
            root = set(self.light_tokens(p))
            for pattern, name in THEME_BLOCKS[1:]:
                m = re.search(pattern, text, re.S | re.M)
                with self.subTest(page=p.name, block=name):
                    self.assertIsNotNone(m, f"{p.name} 缺少 {name} 區塊")
                    self.assertEqual(set(decls(m.group(1))), root)


class TestSharedComponents(unittest.TestCase):
    """外殼與元件的 CSS 只能有一份，且檔案本身必須是合法、無重複的規則。

    這條規則是被咬過才立的：兩個頁面原本各自維護一份 CSS，27 個同名選擇器裡
    有 13 個內容已經漂走（內距 22 vs 26、圓角 3 vs 4、卡片背景色不同），而且
    有三個是同名不同物（.card／.verdict／.bar 在兩頁指不同元件）。後來又在
    abb068b 刪各州卡片時把 portal.css 貼重了 78 行、還留下半條帶孤兒 `}` 的
    殘片，這些都不會拋錯，只會默默覆寫或讓瀏覽器吞掉規則。
    """

    PAGE_CSS = ("map.css", "portal.css", "about.css")
    ALL_CSS = ("tokens.css", "base.css", "map.css", "portal.css", "about.css")

    @staticmethod
    def _strip_comments(name):
        t = (ROOT / "src" / name).read_text(encoding="utf-8")
        return re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), t, flags=re.S)

    @classmethod
    def outer_selector_list(cls, name):
        """只看最外層的選擇器（保留出現順序以便抓同檔重複）。@media 裡面的是
        「這個尺寸下的覆寫」，兩邊各自有一份是合理的——州頁的標頭在手機上會
        黏頂並收合，入口頁沒有那個行為。"""
        t = cls._strip_comments(name)
        t = re.sub(r"@media[^{]*\{(?:[^{}]|\{[^{}]*\})*\}", "", t, flags=re.S)
        return [re.sub(r"\s+", "", m.group(1))
                for m in re.finditer(r"([^{}]+)\{", t)
                if not m.group(1).strip().startswith("@")]

    @classmethod
    def selectors(cls, name):
        return set(cls.outer_selector_list(name))

    def test_共用檔存在(self):
        self.assertTrue((ROOT / "src" / "base.css").exists())

    def test_CSS大括弧成對且沒有殘留宣告(self):
        for name in self.ALL_CSS:
            with self.subTest(file=name):
                t = self._strip_comments(name)
                depth = 0
                for lineno, line in enumerate(t.splitlines(), 1):
                    for ch in line:
                        if ch == "{":
                            depth += 1
                        elif ch == "}":
                            depth -= 1
                            self.assertGreaterEqual(
                                depth, 0,
                                f"{name}:{lineno} 出現多餘的 `}}`，請刪除殘留的 CSS 片段")
                self.assertEqual(depth, 0, f"{name} 有未閉合的 `{{`（結尾層數 {depth}）")

    def test_單一CSS檔內不能有重複選擇器(self):
        for name in ("base.css",) + self.PAGE_CSS:
            with self.subTest(file=name):
                seen, dups = set(), []
                for sel in self.outer_selector_list(name):
                    if sel in seen and sel not in dups:
                        dups.append(sel)
                    seen.add(sel)
                self.assertEqual(
                    [], dups,
                    f"{name} 內有重複的最外層選擇器 {dups}，請合併或刪除重複區塊")

    def test_兩個頁面的CSS不能有同名選擇器(self):
        by_file = {name: self.selectors(name) for name in self.PAGE_CSS}
        for i, a in enumerate(self.PAGE_CSS):
            for b in self.PAGE_CSS[i + 1:]:
                self.assertEqual(
                    set(), by_file[a] & by_file[b],
                    f"{a} 與 {b} 有同名選擇器 {by_file[a] & by_file[b]}，請抽到 base.css 或改名")

    def test_共用檔的選擇器不能在頁面檔重複宣告(self):
        base = self.selectors("base.css")
        for name in self.PAGE_CSS:
            dup = base & self.selectors(name)
            self.assertEqual(set(), dup, f"{name} 重複宣告了 base.css 已有的 {dup}")


class TestNoDeadCSS(unittest.TestCase):
    """CSS 裡不該有沒人用的 class。

    改版面時最容易留下這種東西：把一組併排的控制項改成堆疊之後，原本那組
    規則就沒人用了，但不會有任何錯誤訊息。實際上一次改版就留下 14 條。

    比對的是實際出現在 HTML／JS／strings.json 裡的 class 名稱，不是全文子字串
    ——用子字串比對時 `.lay` 會被 `display=swap` 擋住、`.mix` 會被 `p_state_mix`
    擋住、`.na` 會被 `name=` 擋住，死規則會悄悄活下來。
    """

    @staticmethod
    def used_classes():
        import json
        used = set()
        for p in sorted((ROOT / "src").glob("*.html")):
            t = re.sub(r"<!--.*?-->", "", p.read_text(encoding="utf-8"), flags=re.S)
            for m in re.finditer(r'class="([^"]+)"', t):
                used |= {c for c in m.group(1).split() if re.fullmatch(r"[a-z][a-z0-9-]*", c)}
        strings = json.loads((ROOT / "data" / "strings.json").read_text(encoding="utf-8"))["s"]
        for entry in strings.values():
            for text in entry.values():
                for m in re.finditer(r'class="([^"]+)"', text):
                    used |= {c for c in m.group(1).split() if re.fullmatch(r"[a-z][a-z0-9-]*", c)}
        for p in sorted((ROOT / "src").glob("*.js")):
            t = p.read_text(encoding="utf-8")
            t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
            t = "\n".join(re.sub(r"//.*$", "", ln) for ln in t.splitlines())
            for m in re.finditer(r'class="([^"]+)"', t):
                raw = re.sub(r"\$\{[^}]*\}", " ", m.group(1))
                used |= {c for c in raw.split() if re.fullmatch(r"[a-z][a-z0-9-]*", c)}
            for m in re.finditer(r"\.className\s*=\s*([^\n;]+)", t):
                for lit in re.findall(r"['\"]([^'\"]+)['\"]", m.group(1)):
                    used |= {c for c in lit.split() if re.fullmatch(r"[a-z][a-z0-9-]*", c)}
            for m in re.finditer(r"\bclass\s*:\s*([^,}]+)", t):
                for lit in re.findall(r"['\"]([^'\"]+)['\"]", m.group(1)):
                    used |= {c for c in lit.split() if re.fullmatch(r"[a-z][a-z0-9-]*", c)}
            for m in re.finditer(r"\.classList\.\w+\(([^)]+)\)", t):
                for lit in re.findall(r"['\"]([a-z][a-z0-9-]*)['\"]", m.group(1)):
                    used.add(lit)
            for m in re.finditer(r"const\s+(\w+)\s*=\s*\[([^\]]+)\]", t):
                if re.search(r"classList\.\w+\(\s*\.\.\." + re.escape(m.group(1)), t):
                    for lit in re.findall(r"['\"]([a-z][a-z0-9-]*)['\"]", m.group(2)):
                        used.add(lit)
            for m in re.finditer(r"(?:querySelector(?:All)?|closest)\(\s*['\"]([^'\"]+)['\"]", t):
                used |= set(re.findall(r"\.([a-z][a-z0-9-]*)", m.group(1)))
        return used

    def test_沒有沒人用的class(self):
        used = self.used_classes()
        dead = set()
        for name in ("base.css", "map.css", "portal.css", "about.css"):
            t = (ROOT / "src" / name).read_text(encoding="utf-8")
            t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
            for sel in re.findall(r"([^{}]+)\{", t):
                if sel.strip().startswith("@"):
                    continue
                for cls in re.findall(r"\.([a-z][a-z0-9-]*)", sel):
                    if cls not in used:
                        dead.add(f"{name}: .{cls}")
        self.assertEqual(set(), dead, "CSS 有沒人用的 class，請刪除對應規則")


if __name__ == "__main__":
    unittest.main(verbosity=2)
