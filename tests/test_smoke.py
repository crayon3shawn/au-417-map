"""在 node 裡把產出頁面的腳本真的跑一遍，抓執行期就會炸掉的錯。

TDZ、拼錯的變數、呼叫不存在的東西——這類錯在瀏覽器只會讓整段腳本靜靜掛掉，
畫面上看起來就只是「地圖沒出來」。這個專案已經栽過三次，所以列為必跑。
細節見 tests/smoke.js。
"""
import unittest, subprocess, shutil, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


@unittest.skipIf(NODE is None, "找不到 node，略過腳本煙霧測試")
class TestSmoke(unittest.TestCase):

    def test_每個產出頁面的腳本都跑得完(self):
        pages = sorted((ROOT / "dist").glob("*.html"))
        self.assertTrue(pages, "dist/ 裡沒有頁面，請先 make build")
        for page in pages:
            with self.subTest(page=page.name):
                r = subprocess.run([NODE, str(ROOT / "tests" / "smoke.js"), str(page)],
                                   capture_output=True, text=True, timeout=120)
                self.assertEqual(r.returncode, 0, r.stderr or r.stdout)


class TestReadmeTestCount(unittest.TestCase):
    """README 寫的測試數量要跟實際一致。

    這個數字在版本之間漂過兩次——它沒有任何東西在盯，而讀 README 的人會拿它
    當「這個專案測得多細」的參考。加測試的人順手改一個數字很便宜，發現它是
    錯的卻要有人剛好去數。

    失敗時就照訊息把 README 那個數字改掉，不必想太多。
    """

    def test_數量與README一致(self):
        import re
        loader = unittest.defaultTestLoader
        # 跟 Makefile 同一種呼叫方式（`unittest discover -s tests`）——
        # tests/ 沒有 __init__.py，指定 top_level_dir 會匯入不了。
        suite = loader.discover(str(ROOT / "tests"))
        def count(s):
            return sum(count(x) if isinstance(x, unittest.TestSuite) else 1 for x in s)
        actual = count(suite)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        m = re.search(r"make test\s+# (\d+) 項", readme)
        self.assertIsNotNone(m, "README 裡找不到「make test # N 項」那一行")
        self.assertEqual(int(m.group(1)), actual,
                         f"README 寫 {m.group(1)} 項，實際 {actual} 項——把 README 改成 {actual}")


class TestSuiteHygiene(unittest.TestCase):
    """擋住兩種會讓測試靜靜消失的寫法：

    1. 把新測試接在 `if __name__ == "__main__":` 後面。unittest.main() 會在檔案
       中段呼叫 sys.exit()，直接執行該測試檔時後面的 class 全被跳過（這個專案
       在四個測試檔裡踩過同一種坑）。
    2. 讀 dist/ 的 TestBuiltPages 在沒有建置產物時跑過空迴圈並回報 ok。
    """

    def test_沒有測試寫在main區塊之後(self):
        import ast
        bad = []
        for p in sorted((ROOT / "tests").glob("test_*.py")):
            tree = ast.parse(p.read_text(encoding="utf-8"), str(p))
            mains = [i for i, node in enumerate(tree.body)
                     if isinstance(node, ast.If) and "__main__" in ast.unparse(node.test)]
            if len(mains) > 1:
                bad.append(f"{p.name}: 有 {len(mains)} 個 __main__ 區塊，請只留檔案最後一個")
            elif mains and mains[0] != len(tree.body) - 1:
                after = [getattr(n, "name", type(n).__name__) for n in tree.body[mains[0] + 1:]]
                bad.append(f"{p.name}: __main__ 之後還有 {after}，請把 __main__ 移到檔尾")
        self.assertEqual([], bad, "測試檔的 __main__ 位置會導致直接執行時靜靜跳過測試")

    def test_讀dist的測試在無產物時不會靜默通過(self):
        import importlib.util, re, tempfile
        for p in sorted((ROOT / "tests").glob("test_*.py")):
            if not re.search(r"^class TestBuiltPages\b", p.read_text(encoding="utf-8"), re.M):
                continue
            with self.subTest(file=p.name), tempfile.TemporaryDirectory() as tmp:
                spec = importlib.util.spec_from_file_location(f"_hygiene_{p.stem}", p)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                old_root = mod.ROOT
                mod.ROOT = pathlib.Path(tmp)
                try:
                    suite = unittest.defaultTestLoader.loadTestsFromTestCase(mod.TestBuiltPages)
                    res = unittest.TestResult()
                    suite.run(res)
                finally:
                    mod.ROOT = old_root
                skipped_cases = sum(1 for t, _ in res.skipped if isinstance(t, unittest.TestCase))
                passed = res.testsRun - len(res.failures) - len(res.errors) - skipped_cases
                self.assertEqual(
                    0, passed,
                    f"{p.name}::TestBuiltPages 在 dist/ 為空時仍有 {passed} 項靜默通過，"
                    "請在 setUpClass 檢查 dist/*.html 並 raise unittest.SkipTest")
                self.assertTrue(
                    res.skipped or res.failures or res.errors,
                    f"{p.name}::TestBuiltPages 在 dist/ 為空時既沒略過也沒失敗")


if __name__ == "__main__":
    unittest.main(verbosity=2)
