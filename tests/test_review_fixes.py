"""OCR 코드 리뷰 지적을 재현하는 회귀 테스트 — 고치기 전에는 실패했고, 고친 뒤 통과한다."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from budget_app.models import ValidationError
from budget_app.repository import Storage
from budget_app.service import BudgetService, TxFilter
from tests.helpers import CliTestCase


class ServiceCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        storage = Storage(Path(self._tmp.name) / "data")
        storage.initialize()
        self.service = BudgetService(storage)
        self.tx = self.service.add_transaction(
            date="2024-01-15", type="expense", category="food", amount=15000, tags="meal"
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()


class ExportOverStoreTest(CliTestCase):
    """OCR #1: export --out 이 저장 파일 자체를 가리키면 가계부를 CSV 로 덮어써 버렸다."""

    def test_export_cannot_overwrite_store_files(self) -> None:
        self.add("2024-01-15", "expense", "food", "15000")
        path = self.data_dir / "transactions.jsonl"
        before = path.read_bytes()
        result = self.err("export", "--out", str(path), "--month", "2024-01")
        self.assertIn("저장 파일에는 내보낼 수 없습니다", result.stderr)
        self.assertEqual(path.read_bytes(), before)
        self.assertIn("TX-000001", self.ok("list"))


class ServiceContractTest(ServiceCase):
    def test_set_budget_validates_month(self) -> None:
        """OCR #2: 서비스에 바로 '2024-13' 을 주면 저장된 뒤 이후 읽기가 전부 깨졌다."""
        with self.assertRaises(ValidationError):
            self.service.set_budget("2024-13", 1000)
        self.assertEqual(self.service.budgets(), [])

    def test_search_limit_zero_means_zero(self) -> None:
        """OCR #3: limit=0 이 「제한 없음」으로 해석돼 전부 나왔다."""
        self.assertEqual(list(self.service.search(TxFilter(), limit=0)), [])
        self.assertEqual(len(list(self.service.search(TxFilter(), limit=None))), 1)

    def test_update_tags_accepts_list(self) -> None:
        """OCR #4: tags 에 list 를 주면 str() 로 바뀌어 "['a', 'b']" 같은 태그 하나가 됐다."""
        updated = self.service.update_transaction(self.tx.id, tags=["lunch", "friend"])
        self.assertEqual(list(updated.tags), ["lunch", "friend"])
        cleared = self.service.update_transaction(self.tx.id, tags=[])
        self.assertEqual(list(cleared.tags), [])

    def test_update_tags_accepts_tuple_round_trip(self) -> None:
        """OCR 2회차: tags 가 tuple 이 된 뒤 tx.tags 를 그대로 넘기면 "('meal',)" 한 태그가 됐다."""
        updated = self.service.update_transaction(self.tx.id, tags=self.tx.tags)
        self.assertEqual(updated.tags, ("meal",))

    def test_transaction_tags_are_immutable(self) -> None:
        """OCR #7: frozen dataclass 인데 tags 리스트는 제자리에서 바꿀 수 있었다."""
        with self.assertRaises(AttributeError):
            self.tx.tags.append("x")  # type: ignore[attr-defined]


class InvalidUtf8StoreTest(CliTestCase):
    """OCR #6: 저장 파일에 UTF-8 이 아닌 바이트가 있으면 「예상하지 못한 오류」로 떨어졌다."""

    def test_non_utf8_store_is_reported_as_damaged(self) -> None:
        self.add("2024-01-15", "expense", "food", "15000")
        path = self.data_dir / "transactions.jsonl"
        path.write_bytes(path.read_bytes() + b'{"memo":"\xff\xfe"}\n')
        for args in (("list",), ("summary", "--month", "2024-01")):  # 역방향·정방향 읽기 둘 다
            with self.subTest(args=args):
                result = self.err(*args)
                self.assertIn("저장 파일이 손상되었습니다", result.stderr)
                self.assertNotIn("예상하지 못한", result.stderr)
