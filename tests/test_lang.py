"""初始語言：?lang= → localStorage → 瀏覽器語言 → 英文。細節見 tests/lang.js。"""
import unittest, subprocess, shutil, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


@unittest.skipIf(NODE is None, "找不到 node，略過語言判斷測試")
class TestLangResolution(unittest.TestCase):

    def test_每頁的語言判斷順序(self):
        pages = sorted((ROOT / "dist").glob("*.html"))
        self.assertTrue(pages, "dist/ 裡沒有頁面，請先 make build")
        for page in pages:
            with self.subTest(page=page.name):
                r = subprocess.run([NODE, str(ROOT / "tests" / "lang.js"), str(page)],
                                   capture_output=True, text=True, timeout=300)
                self.assertEqual(r.returncode, 0, r.stderr or r.stdout)


class TestEnglishStaticDefault(unittest.TestCase):
    """JS 跑之前（爬蟲、慢網路）看到的是英文，不會先閃中文。"""

    def test_樣板預設英文(self):
        for name in ("portal.html", "template.html", "about.html"):
            with self.subTest(name=name):
                s = (ROOT / "src" / name).read_text(encoding="utf-8")
                self.assertTrue(s.startswith('<html lang="en">'), name)
                title = re.search(r"<title>(.*?)</title>", s).group(1)
                self.assertNotRegex(title, r"[\u4e00-\u9fff]", f"{name} 的 <title> 有中文")

    def test_產出頁的標題與靜態文字是英文(self):
        pages = sorted((ROOT / "dist").glob("*.html"))
        self.assertTrue(pages, "dist/ 裡沒有頁面，請先 make build")
        for page in pages:
            with self.subTest(page=page.name):
                s = page.read_text(encoding="utf-8")
                self.assertIn('<html lang="en">', s[:200])
                title = re.search(r"<title>(.*?)</title>", s).group(1)
                self.assertNotRegex(title, r"[\u4e00-\u9fff]")
                body = re.sub(r"<!--.*?-->", "", s, flags=re.S)
                body = re.sub(r"<(script|style)>.*?</\1>", "", body, flags=re.S)
                body = re.sub(r"<[^>]+>", "", body)
                self.assertNotRegex(body, r"[\u4e00-\u9fff]", "JS 執行前就有中文字")


class TestSharedHelper(unittest.TestCase):
    def test_三頁都用共用的判斷(self):
        for name in ("portal.js", "map.js", "about.js"):
            with self.subTest(name=name):
                s = (ROOT / "src" / name).read_text(encoding="utf-8")
                self.assertIn("let lang = resolveLang();", s)
                self.assertIn("saveLang(lang)", s)
                self.assertNotIn("localStorage.setItem('lang'", s)
