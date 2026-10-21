"""summary · budget — 원문 결과 예시(총 지출 215000원, 사용률 43.0%)를 그대로 재현한다."""

from __future__ import annotations

from tests.helpers import CliTestCase


class SummaryBudgetTest(CliTestCase):
    def setUp(self) -> None:
        super().setUp()
        # 원문 예시 숫자: 수입 3,000,000 / 지출 rent 150,000 + food 45,000 + transport 20,000 = 215,000
        self.add("2024-01-01", "expense", "rent", "150000", "월세")
        self.add("2024-01-12", "expense", "transport", "20000")
        self.add("2024-01-14", "income", "salary", "3000000")
        self.add("2024-01-15", "expense", "food", "15000", "점심", "meal")
        self.add("2024-01-20", "expense", "food", "30000", "장보기")
        self.add("2024-02-03", "expense", "food", "999999")  # 다른 달은 섞이면 안 된다

    def test_budget_set_message(self) -> None:
        out = self.ok("budget", "set", "--month", "2024-01", "--amount", "500000")
        self.assertEqual(out, "[저장 완료] 2024-01 예산 500000원\n")

    def test_summary_matches_mission_example(self) -> None:
        self.ok("budget", "set", "--month", "2024-01", "--amount", "500000")
        out = self.ok("summary", "--month", "2024-01", "--top", "3")
        self.assertEqual(
            out,
            "총 수입: 3000000원\n총 지출: 215000원\n잔액: 2785000원\n"
            "예산: 500000원 (사용률 43.0%)\n\n"
            "지출 TOP 3\n1) rent 150000원\n2) food 45000원\n3) transport 20000원\n",
        )

    def test_summary_without_budget_and_top_default(self) -> None:
        out = self.ok("summary", "-month", "2024-01")
        self.assertNotIn("예산", out)
        self.assertIn("지출 TOP 3", out)
        self.assertIn("1) rent 150000원", self.ok("summary", "--month", "2024-01", "-top", "1"))
        self.assertNotIn("2)", self.ok("summary", "--month", "2024-01", "-top", "1"))

    def test_over_budget_warning(self) -> None:
        self.ok("budget", "set", "--month", "2024-01", "--amount", "200000")
        out = self.ok("summary", "--month", "2024-01")
        self.assertIn("예산: 200000원 (사용률 107.5%)", out)
        self.assertIn("[경고] 예산을 15000원 초과했습니다!", out)

    def test_budget_set_overwrites_same_month_and_persists(self) -> None:
        self.ok("budget", "set", "--month", "2024-01", "--amount", "100")
        self.ok("budget", "set", "--month", "2024-01", "--amount", "500000")
        self.ok("budget", "set", "--month", "2023-12", "--amount", "1000")
        lines = (self.data_dir / "budgets.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines, ['{"month":"2023-12","amount":1000}', '{"month":"2024-01","amount":500000}'])
        out = self.ok("budget", "show")
        self.assertIn("2024-01 | 예산 500000원 | 지출 215000원 | 사용률 43.0%", out)
        self.assertIn("2023-12 | 예산 1000원 | 지출 0원 | 사용률 0.0%", out)
        self.assertEqual(self.ok("budget", "show", "--month", "2023-12").count("\n"), 1)

    def test_no_data_month(self) -> None:
        self.assertEqual(self.ok("summary", "--month", "2024-03"), "2024-03: 데이터 없음\n")
        self.assertEqual(self.ok("budget", "show", "--month", "2024-03"), "데이터 없음\n")

    def test_bad_inputs(self) -> None:
        self.assertIn("월 형식", self.err("summary", "--month", "2024-13").stderr)
        self.err("summary", code=2)  # --month 빠짐
        self.assertIn("금액은 0보다", self.err("budget", "set", "--month", "2024-01", "--amount", "0").stderr)
        self.assertIn("정수", self.err("budget", "set", "--month", "2024-01", "--amount", "abc").stderr)
        self.assertIn("할 일을 적어야", self.err("budget", code=2).stderr)
