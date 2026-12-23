"""入口頁與州頁對同一個郵區必須給出同一個答案。

答案面板與色點的邏輯現在集中在共用的 src/verdict.js，兩頁不再各寫一份。
這裡同時從結構（不准在頁面 JS 重複定義）與行為（兩頁在 zh／en 下對 32 種
旗標組合跑 answerHead／answerBody／paintDot）兩層守住。細節見 tests/answers.js。
"""
import unittest, subprocess, shutil, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


class TestVerdictSingleSource(unittest.TestCase):

    def test_判定與色點邏輯集中在verdict_js(self):
        self.assertTrue((ROOT / "src" / "verdict.js").exists(),
                        "缺少共用模組 src/verdict.js")
        for tpl in ("template.html", "portal.html"):
            html = (ROOT / "src" / tpl).read_text(encoding="utf-8")
            self.assertIn("__VERDICT__", html,
                          f"src/{tpl} 缺少 __VERDICT__ 注入點")
        for name in ("map.js", "portal.js"):
            js = (ROOT / "src" / name).read_text(encoding="utf-8")
            for fn in ("indGroups", "paintDot", "answerHead", "answerBody"):
                self.assertIsNone(
                    re.search(rf"\bfunction\s+{fn}\s*\(", js),
                    f"src/{name} 重複定義了 {fn}()，請改用 src/verdict.js 的 createVerdict()")


@unittest.skipIf(NODE is None, "找不到 node，略過兩頁答案比對")
class TestAnswersMatch(unittest.TestCase):

    def test_兩頁的答案邏輯沒有漂掉(self):
        for name in ("index.html", "nsw.html"):
            if not (ROOT / "dist" / name).exists():
                self.skipTest(f"dist/{name} 不存在，請先 make all")
        r = subprocess.run([NODE, str(ROOT / "tests" / "answers.js")],
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr or r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
