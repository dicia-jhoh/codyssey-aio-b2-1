"""테스트 공용 도구 — 임시 데이터 폴더에서 `python3 -m budget_app` 을 실제로 실행한다."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class CliTestCase(unittest.TestCase):
    """테스트마다 새 임시 폴더를 data-dir 로 쓴다. 끝나면 폴더째 지운다."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.data_dir = self.tmp / "data"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_app(
        self, *args: str, stdin: str = "", data_dir: Path | None = None
    ) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
        return subprocess.run(
            [sys.executable, "-m", "budget_app", *args, "--data-dir", str(data_dir or self.data_dir)],
            input=stdin,
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=ROOT,
            env=env,
            timeout=30,
        )

    def ok(self, *args: str, stdin: str = "") -> str:
        result = self.run_app(*args, stdin=stdin)
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def err(self, *args: str, stdin: str = "", code: int = 1) -> subprocess.CompletedProcess[str]:
        result = self.run_app(*args, stdin=stdin)
        self.assertEqual(result.returncode, code, msg=result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn("[오류]", result.stderr)
        self.assertIn("[힌트]", result.stderr)
        return result

    def add(self, date: str, type_: str, category: str, amount: str, memo: str = "", tags: str = "") -> str:
        out = self.ok("add", stdin="\n".join([date, type_, category, amount, memo, tags]) + "\n")
        last = out.strip().splitlines()[-1]
        self.assertTrue(last.startswith("[저장 완료] id=TX-"), last)
        return last.split("id=")[1]
