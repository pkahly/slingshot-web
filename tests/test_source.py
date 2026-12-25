import ast
import unittest
import warnings

from support import ROOT, SCRIPT


class SourceTest(unittest.TestCase):
    def test_sources_parse_without_warnings(self):
        files = [SCRIPT, ROOT / "setup.py", ROOT / "web/main.py", *(ROOT / "src/slingshot").rglob("*.py")]
        for path in files:
            with self.subTest(path=path.name), warnings.catch_warnings():
                warnings.simplefilter("error")
                compile(path.read_text(), str(path), "exec", ast.PyCF_ONLY_AST)
                compile(path.read_text(), str(path), "exec")


if __name__ == "__main__":
    unittest.main()
