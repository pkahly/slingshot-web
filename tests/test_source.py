import ast
import os
import runpy
import subprocess
import tempfile
import unittest
import warnings
from pathlib import Path
from unittest import mock

from support import ROOT, SCRIPT


class SourceTest(unittest.TestCase):
    def test_sources_parse_without_warnings(self):
        files = [SCRIPT, ROOT / "setup.py", ROOT / "web/main.py", *(ROOT / "src/slingshot").rglob("*.py")]
        for path in files:
            with self.subTest(path=path.name), warnings.catch_warnings():
                warnings.simplefilter("error")
                compile(path.read_text(), str(path), "exec", ast.PyCF_ONLY_AST)
                compile(path.read_text(), str(path), "exec")

    def test_run_script_works_from_any_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            python = Path(folder, "python3")
            python.write_text('#!/bin/sh\nls "$1" && ls -d "$PYTHONPATH/slingshot"\n')
            python.chmod(0o755)
            result = subprocess.run([ROOT / "run.sh"], cwd=folder, capture_output=True, text=True,
                                    env={**os.environ, "PATH": folder + os.pathsep + os.environ["PATH"]})
        self.assertEqual((result.returncode, result.stderr), (0, ""))

    def test_every_data_file_is_installed(self):
        setup = mock.Mock()
        with mock.patch.dict("sys.modules", setuptools=mock.Mock(setup=setup)):
            runpy.run_path(str(ROOT / "setup.py"))
        package = ROOT / "src/slingshot"
        installed = {path for pattern in setup.call_args.kwargs["package_data"]["slingshot"]
                     for path in package.glob(pattern)}
        self.assertEqual({path for path in (package / "data").iterdir() if path.suffix not in (".py", ".pyc")
                          and path.is_file()} - installed, set())


if __name__ == "__main__":
    unittest.main()
