"""저장소 단위 테스트 — 스트리밍(전체 로드 안 함)·역방향 읽기·원자적 쓰기·손상 파일·데코레이터."""

from __future__ import annotations

import io
import json
import tempfile
import tracemalloc
import unittest
from contextlib import redirect_stderr, redirect_stdout
from itertools import islice
from pathlib import Path
from unittest import mock

from budget_app import repository
from budget_app.decorators import handle_errors, log_execution, setup_logging
from budget_app.models import NotFoundError, Transaction
from budget_app.repository import Storage, TransactionRepository, iter_lines_reversed
from tests.helpers import CliTestCase


def make_tx(number: int, date: str, memo: str = "") -> Transaction:
    return Transaction(id=f"TX-{number:06d}", type="expense", date=date, amount=number,
                       category="food", memo=memo)


class TempDirCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()


class ReverseReaderTest(TempDirCase):
    def test_reverse_lines_with_tiny_blocks_and_korean(self) -> None:
        path = self.dir / "t.jsonl"
        lines = [f"{i} 한글줄 {'가' * (i % 7)}".strip() for i in range(50)]
        path.write_text("\n".join(lines) + "\n\n", encoding="utf-8")
        for block in (1, 2, 3, 5, 64, 10_000):  # 블록 경계가 한글(3바이트) 중간에 걸려도 안 깨져야 한다
            with self.subTest(block=block):
                self.assertEqual(list(iter_lines_reversed(path, block)), lines[::-1])

    def test_missing_and_empty_file(self) -> None:
        self.assertEqual(list(iter_lines_reversed(self.dir / "none.jsonl")), [])
        (self.dir / "e.jsonl").write_text("", encoding="utf-8")
        self.assertEqual(list(iter_lines_reversed(self.dir / "e.jsonl")), [])


class StreamingTest(TempDirCase):
    """10만 건(수 MB) 파일에서 최신 5건을 꺼낼 때 메모리는 블록 몇 개 분량만 쓴다."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._big = tempfile.TemporaryDirectory()
        cls.path = Path(cls._big.name) / "transactions.jsonl"
        with cls.path.open("w", encoding="utf-8") as fh:
            for n in range(1, 100_001):
                day = f"2024-{(n % 12) + 1:02d}-01"
                fh.write(json.dumps(make_tx(n, "2020-01-01" if n < 100_000 else day,
                                            "메모" * 10).to_dict(), ensure_ascii=False) + "\n")
        cls.size = cls.path.stat().st_size

    @classmethod
    def tearDownClass(cls) -> None:
        cls._big.cleanup()

    def test_newest_first_reads_only_the_tail(self) -> None:
        repo = TransactionRepository(self.path)
        reads: list[int] = []
        real_open = Path.open

        def counting_open(path_self, *args, **kwargs):  # type: ignore[no-untyped-def]
            fh = real_open(path_self, *args, **kwargs)
            original_read = fh.read

            def read(size=-1):  # type: ignore[no-untyped-def]
                data = original_read(size)
                reads.append(len(data))
                return data

            fh.read = read
            return fh

        with mock.patch.object(Path, "open", counting_open):
            newest = list(islice(repo.iter_newest_first(block_size=4096), 5))
        self.assertEqual(newest[0].id, "TX-100000")
        self.assertLessEqual(sum(reads), 4096 * 2)  # 파일 전체(수 MB) 중 끝 블록만 읽었다
        self.assertGreater(self.size, 4096 * 500)

    def test_peak_memory_is_far_below_file_size(self) -> None:
        repo = TransactionRepository(self.path)
        tracemalloc.start()
        count = sum(1 for _ in repo.iter_newest_first())  # 끝까지 다 훑어도
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        self.assertEqual(count, 100_000)
        self.assertLess(peak, self.size / 10)  # 한꺼번에 올렸다면 파일 크기 이상이 필요하다


class AtomicWriteTest(TempDirCase):
    def test_crash_during_write_keeps_original(self) -> None:
        path = self.dir / "t.jsonl"
        path.write_text('{"a":1}\n', encoding="utf-8")

        def broken():
            yield "{\"a\":2}"
            raise RuntimeError("전원이 꺼졌다고 치자")

        with self.assertRaises(RuntimeError):
            repository.atomic_write_lines(path, broken())
        self.assertEqual(path.read_text(encoding="utf-8"), '{"a":1}\n')
        self.assertEqual([p.name for p in self.dir.iterdir()], ["t.jsonl"])  # 임시 파일도 안 남는다

    def test_replace_is_used(self) -> None:
        path = self.dir / "t.jsonl"
        with mock.patch.object(repository.os, "replace", wraps=repository.os.replace) as spy:
            repository.atomic_write_lines(path, ["{}"])
        spy.assert_called_once()
        self.assertEqual(Path(spy.call_args.args[1]), path)

    def test_insert_keeps_sorted_order(self) -> None:
        storage = Storage(self.dir)
        storage.initialize()
        repo = storage.transactions
        repo.insert_many([make_tx(1, "2024-01-10"), make_tx(2, "2024-01-01")])
        repo.insert_many([make_tx(3, "2024-01-05"), make_tx(4, "2024-01-10")])
        self.assertEqual([t.id for t in repo.iter_oldest_first()],
                         ["TX-000002", "TX-000003", "TX-000001", "TX-000004"])
        self.assertTrue(repo.replace("TX-000002", make_tx(2, "2024-02-01")))
        self.assertEqual([t.id for t in repo.iter_newest_first()],
                         ["TX-000002", "TX-000004", "TX-000001", "TX-000003"])
        self.assertFalse(repo.replace("TX-000099", None))


class CorruptFileTest(CliTestCase):
    def test_broken_line_is_reported_without_traceback(self) -> None:
        self.add("2024-01-01", "expense", "food", "1000")
        path = self.data_dir / "transactions.jsonl"
        path.write_text(path.read_text(encoding="utf-8") + "{깨진 줄\n", encoding="utf-8")
        result = self.err("list")
        self.assertIn("저장 파일이 손상되었습니다", result.stderr)
        self.assertIn("backup", result.stderr)

    def test_invalid_value_in_file(self) -> None:
        self.ok("category", "list")
        (self.data_dir / "budgets.jsonl").write_text('{"month":"2024-01","amount":-1}\n', encoding="utf-8")
        self.assertIn("저장 파일의 값이 올바르지 않습니다", self.err("budget", "show").stderr)

    def test_data_dir_is_a_file(self) -> None:
        self.data_dir.write_text("x", encoding="utf-8")
        self.assertIn("데이터 폴더 자리에 파일", self.err("list").stderr)


class DecoratorTest(unittest.TestCase):
    def call(self, func) -> tuple[int, str, str]:  # type: ignore[no-untyped-def]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = func()
        return code, out.getvalue(), err.getvalue()

    def test_handle_errors_maps_exceptions_to_exit_codes(self) -> None:
        cases = [
            (NotFoundError("없음", "힌트"), 1, "[오류] 없음\n[힌트] 힌트\n"),
            (KeyboardInterrupt(), 130, "Ctrl+C"),
            (EOFError(), 1, "EOF"),
            (PermissionError(13, "Permission denied", "/x"), 1, "파일을 읽거나 쓸 수 없습니다: /x"),
            (ZeroDivisionError("division by zero"), 1, "예상하지 못한 오류가 났습니다: ZeroDivisionError"),
        ]
        for exc, code, text in cases:
            with self.subTest(exc=type(exc).__name__):

                @handle_errors
                def boom(exc=exc) -> int:  # type: ignore[no-untyped-def]
                    raise exc

                got_code, _, err = self.call(boom)
                self.assertEqual(got_code, code)
                self.assertIn(text, err)
                self.assertNotIn("Traceback", err)

    def test_handle_errors_passes_success_and_none(self) -> None:
        self.assertEqual(handle_errors(lambda: None)(), 0)
        self.assertEqual(handle_errors(lambda: 3)(), 3)

    def test_log_execution_only_when_verbose(self) -> None:
        @log_execution("demo")
        def work() -> int:
            return 0

        setup_logging(verbose=False)
        self.assertEqual(self.call(work)[2], "")
        err = io.StringIO()
        with redirect_stderr(err):
            setup_logging(verbose=True)
            work()
        setup_logging(verbose=False)
        self.assertIn("[로그] 명령 demo 시작", err.getvalue())
        self.assertRegex(err.getvalue(), r"\[로그\] 명령 demo 끝 \(rc=0, \d+\.\dms\)")


class VerboseCliTest(CliTestCase):
    def test_verbose_flag_on_cli(self) -> None:
        result = self.run_app("list", "--verbose")
        self.assertIn("[로그] 명령 list 시작", result.stderr)
        self.assertIn("[로그] 명령 list 끝 (rc=0", result.stderr)

    def test_verbose_log_order_matches_screen(self) -> None:
        import subprocess
        import sys

        from tests.helpers import ROOT

        self.add("2024-01-15", "expense", "food", "15000")
        merged = subprocess.run(
            [sys.executable, "-m", "budget_app", "list", "--verbose", "--data-dir", str(self.data_dir)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=ROOT, timeout=30,
        ).stdout.splitlines()
        self.assertEqual(merged[0], "[로그] 명령 list 시작")
        self.assertTrue(merged[1].startswith("TX-000001"), merged)
        self.assertTrue(merged[2].startswith("[로그] 명령 list 끝"), merged)
