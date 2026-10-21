"""add · list · category · 초기화 · 도움말 · 오류 형식."""

from __future__ import annotations

import json

from tests.helpers import CliTestCase


class InitTest(CliTestCase):
    def test_first_run_creates_files_and_default_categories(self) -> None:
        result = self.run_app("category", "list")
        self.assertEqual(result.returncode, 0)
        self.assertIn("[안내] 저장 파일을 새로 만들었습니다", result.stderr)
        self.assertIn("기본 카테고리", result.stderr)
        self.assertEqual(
            result.stdout.splitlines(), ["- food", "- transport", "- rent", "- salary", "- etc"]
        )
        for name in ("transactions", "categories", "budgets", "meta"):
            self.assertTrue((self.data_dir / f"{name}.jsonl").is_file(), name)

    def test_second_run_is_quiet(self) -> None:
        self.ok("category", "list")
        self.assertEqual(self.run_app("category", "list").stderr, "")


class AddTest(CliTestCase):
    def test_add_matches_mission_example(self) -> None:
        out = self.ok("add", stdin="2024-01-15\nexpense\nfood\n15000\n점심\nmeal\n")
        self.assertEqual(
            out.splitlines(),
            [
                "날짜(YYYY-MM-DD): 2024-01-15",
                "타입(income/expense): expense",
                "카테고리: food",
                "금액(양수): 15000",
                "메모(선택): 점심",
                "태그(쉼표로 구분, 없으면 엔터): meal",
                "[저장 완료] id=TX-000001",
            ],
        )
        saved = json.loads((self.data_dir / "transactions.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(
            saved,
            {"id": "TX-000001", "type": "expense", "date": "2024-01-15", "amount": 15000,
             "category": "food", "memo": "점심", "tags": ["meal"]},
        )

    def test_invalid_inputs_are_asked_again(self) -> None:
        stdin = "2024-13-40\n2024-01-14\nspend\nincome\nfoo\nsalary\n0\n-5\nabc\n3000000\n\n\n"
        result = self.run_app("add", stdin=stdin)
        self.assertEqual(result.returncode, 0, result.stderr)
        err = result.stderr
        self.assertIn("[오류] 날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).\n[힌트] 예: 2024-01-15", err)
        self.assertIn("허용되지 않은 타입", err)
        self.assertIn("등록되지 않은 카테고리입니다: 'foo'", err)
        self.assertIn("금액은 0보다 커야 합니다: 0", err)
        self.assertIn("금액은 0보다 커야 합니다: -5", err)
        self.assertIn("금액은 정수여야 합니다", err)
        self.assertIn("[저장 완료] id=TX-000001", result.stdout)

    def test_eof_in_the_middle_is_an_error_without_traceback(self) -> None:
        result = self.err("add", stdin="2024-01-15\n")
        self.assertIn("EOF", result.stderr)
        self.assertEqual((self.data_dir / "transactions.jsonl").read_text(), "")


class ListTest(CliTestCase):
    def setUp(self) -> None:
        super().setUp()
        # 일부러 날짜 순서를 섞어 넣는다 — 목록은 그래도 날짜 최신순이어야 한다
        self.add("2024-01-12", "expense", "transport", "20000")
        self.add("2024-01-15", "expense", "food", "15000", "점심", "meal")
        self.add("2024-01-14", "income", "salary", "3000000")
        self.add("2024-01-01", "expense", "rent", "150000")

    def test_newest_first_with_limit(self) -> None:
        lines = self.ok("list", "--limit", "3").splitlines()
        self.assertEqual([line[12:22] for line in lines], ["2024-01-15", "2024-01-14", "2024-01-12"])
        self.assertEqual(
            lines[0], "TX-000002 | 2024-01-15 | expense | food       |     15000 | 점심 #meal"
        )

    def test_default_limit_and_single_dash_form(self) -> None:
        self.assertEqual(len(self.ok("list").splitlines()), 4)
        self.assertEqual(len(self.ok("list", "-limit", "1").splitlines()), 1)

    def test_bad_limit(self) -> None:
        self.err("list", "--limit", "0")
        self.err("list", "--limit", "abc")


class CategoryTest(CliTestCase):
    def test_add_interactive_and_list(self) -> None:
        out = self.ok("category", "add", stdin="hobby\n")
        self.assertEqual(out, "카테고리명: hobby\n[저장 완료] category=hobby\n")
        self.assertIn("- hobby", self.ok("category", "list"))

    def test_add_duplicate_and_bad_name(self) -> None:
        self.err("category", "add", "--name", "food")
        self.err("category", "add", "-name", "bad name")

    def test_remove_in_use_is_blocked_then_replaced(self) -> None:
        self.add("2024-01-15", "expense", "food", "15000")
        blocked = self.err("category", "remove", "--name", "food")
        self.assertIn("사용 중인 카테고리는 삭제할 수 없습니다: food (거래 1건)", blocked.stderr)
        self.assertIn("--replace", blocked.stderr)
        out = self.ok("category", "remove", "--name", "food", "--replace", "etc")
        self.assertIn("[변경] 거래 1건의 카테고리 food → etc", out)
        self.assertIn("[삭제 완료] category=food", out)
        self.assertNotIn("- food", self.ok("category", "list"))
        self.assertIn("| etc ", self.ok("list"))

    def test_remove_unused_and_missing(self) -> None:
        self.assertIn("[삭제 완료] category=rent", self.ok("category", "remove", stdin="rent\n"))
        self.err("category", "remove", "--name", "nope")

    def test_remove_all_then_defaults_come_back(self) -> None:
        for name in ("food", "transport", "rent", "salary", "etc"):
            self.ok("category", "remove", "--name", name)
        result = self.run_app("category", "list")
        self.assertIn("기본 카테고리", result.stderr)
        self.assertIn("- food", result.stdout)


class HelpAndUsageTest(CliTestCase):
    def test_every_command_has_help_in_both_forms(self) -> None:
        commands = [[], ["add"], ["list"], ["search"], ["update"], ["delete"], ["summary"], ["budget"],
                    ["budget", "set"], ["budget", "show"], ["import"], ["export"], ["backup"],
                    ["category"],
                    ["category", "add"], ["category", "list"], ["category", "remove"]]
        for cmd in commands:
            for flag in ("--help", "-help", "-h"):
                with self.subTest(cmd=cmd, flag=flag):
                    out = self.ok(*cmd, flag)
                    self.assertIn("usage: python3 -m budget_app", out)

    def test_no_command_prints_help_and_exits_2(self) -> None:
        result = self.run_app()
        self.assertEqual(result.returncode, 2)
        self.assertIn("<command>", result.stdout)

    def test_unknown_option_is_usage_error(self) -> None:
        result = self.err("list", "--bogus", code=2)
        self.assertIn("알 수 없는 인자", result.stderr)

    def test_unknown_command(self) -> None:
        self.err("fly", code=2)

    def test_data_dir_before_command(self) -> None:
        import subprocess
        import sys

        from tests.helpers import ROOT

        result = subprocess.run(
            [sys.executable, "-m", "budget_app", "-data-dir", str(self.data_dir), "category", "list"],
            capture_output=True, text=True, cwd=ROOT, timeout=30,
        )
        self.assertEqual(result.returncode, 0)
        self.assertTrue((self.data_dir / "categories.jsonl").exists())
