"""update · delete · search."""

from __future__ import annotations

from tests.helpers import CliTestCase


class EditTest(CliTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.add("2024-01-10", "expense", "food", "8000", "아침", "meal")
        self.add("2024-01-20", "expense", "transport", "1500", "버스")

    def test_update_only_given_fields(self) -> None:
        out = self.ok("update", "--id", "TX-000001", "--amount", "9000", "-memo", "브런치")
        self.assertIn("[수정 완료] id=TX-000001", out)
        self.assertIn("전: TX-000001 | 2024-01-10 | expense | food       |      8000 | 아침 #meal", out)
        self.assertIn("후: TX-000001 | 2024-01-10 | expense | food       |      9000 | 브런치 #meal", out)

    def test_update_date_keeps_newest_first_order(self) -> None:
        self.ok("update", "--id", "TX-000001", "--date", "2024-02-01")
        ids = [line.split(" | ")[0] for line in self.ok("list").splitlines()]
        self.assertEqual(ids, ["TX-000001", "TX-000002"])

    def test_update_clears_memo_and_tags(self) -> None:
        self.ok("update", "--id", "TX-000001", "--memo", "", "--tags", "")
        self.assertIn("TX-000001 | 2024-01-10 | expense | food       |      8000 |\n", self.ok("list"))

    def test_update_errors(self) -> None:
        missing = self.err("update", "--id", "TX-000099", "--amount", "1")
        self.assertIn("없는 데이터입니다: id=TX-000099", missing.stderr)
        self.assertIn("바꿀 필드가 없습니다", self.err("update", "--id", "TX-000001").stderr)
        self.assertIn("금액은 0보다 커야", self.err("update", "--id", "TX-000001", "--amount", "-3").stderr)
        self.assertIn("등록되지 않은 카테고리", self.err("update", "--id", "TX-000001", "--category", "x").stderr)
        self.assertIn("날짜 형식", self.err("update", "--id", "TX-000001", "--date", "2024-02-30").stderr)
        self.assertIn("id 형식", self.err("update", "--id", "12", "--amount", "1").stderr)
        self.err("update", "--amount", "1", code=2)  # --id 빠짐

    def test_failed_update_does_not_touch_file(self) -> None:
        path = self.data_dir / "transactions.jsonl"
        before = path.read_bytes()
        self.err("update", "--id", "TX-000001", "--amount", "0")
        self.assertEqual(path.read_bytes(), before)

    def test_delete(self) -> None:
        out = self.ok("delete", "--id", "TX-000001")
        self.assertIn("[삭제 완료] id=TX-000001", out)
        self.assertNotIn("TX-000001", self.ok("list"))
        missing = self.err("delete", "-id", "TX-000001")
        self.assertIn("없는 데이터입니다: id=TX-000001", missing.stderr)

    def test_lowercase_id_is_accepted(self) -> None:
        self.assertIn("[삭제 완료] id=TX-000002", self.ok("delete", "--id", "tx-000002"))

    def test_ids_are_never_reused_after_delete(self) -> None:
        self.ok("delete", "--id", "TX-000002")
        self.assertEqual(self.add("2024-01-03", "expense", "food", "1000"), "TX-000003")

    def test_list_empty_after_deleting_everything(self) -> None:
        self.ok("delete", "--id", "TX-000001")
        self.ok("delete", "--id", "TX-000002")
        self.assertEqual(self.ok("list"), "데이터 없음\n")

    def test_no_temp_files_left_behind(self) -> None:
        self.ok("update", "--id", "TX-000001", "--amount", "1")
        self.ok("delete", "--id", "TX-000002")
        self.assertEqual([p.name for p in self.data_dir.iterdir() if p.name.endswith(".tmp")], [])


class SearchTest(CliTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.add("2024-01-05", "expense", "food", "6000", "편의점 점심", "meal")
        self.add("2024-01-14", "income", "salary", "3000000", "1월 월급")
        self.add("2024-01-20", "expense", "food", "12000", "친구랑 저녁", "meal,friend")
        self.add("2024-02-02", "expense", "transport", "1500", "버스", "commute")

    def ids(self, *args: str) -> list[str]:
        out = self.ok("search", *args)
        if out == "데이터 없음\n":
            return []
        return [line.split(" | ")[0] for line in out.splitlines()]

    def test_each_condition(self) -> None:
        self.assertEqual(self.ids(), ["TX-000004", "TX-000003", "TX-000002", "TX-000001"])
        self.assertEqual(self.ids("--from", "2024-01-14", "--to", "2024-01-20"), ["TX-000003", "TX-000002"])
        self.assertEqual(self.ids("-from", "2024-01-15"), ["TX-000004", "TX-000003"])
        self.assertEqual(self.ids("-to", "2024-01-05"), ["TX-000001"])
        self.assertEqual(self.ids("--category", "food"), ["TX-000003", "TX-000001"])
        self.assertEqual(self.ids("--type", "income"), ["TX-000002"])
        self.assertEqual(self.ids("-q", "점심"), ["TX-000001"])
        self.assertEqual(self.ids("--tag", "friend"), ["TX-000003"])

    def test_conditions_are_and_and_newest_first(self) -> None:
        self.assertEqual(self.ids("--category", "food", "--tag", "meal", "--from", "2024-01-10"), ["TX-000003"])
        self.assertEqual(self.ids("--type", "expense", "--limit", "2"), ["TX-000004", "TX-000003"])

    def test_no_result(self) -> None:
        self.assertEqual(self.ok("search", "--q", "없는말"), "데이터 없음\n")

    def test_bad_conditions(self) -> None:
        self.assertIn("날짜 형식", self.err("search", "--from", "2024/01/01").stderr)
        self.assertIn("허용되지 않은 타입", self.err("search", "--type", "spend").stderr)
        self.assertIn("거꾸로", self.err("search", "--from", "2024-02-01", "--to", "2024-01-01").stderr)
