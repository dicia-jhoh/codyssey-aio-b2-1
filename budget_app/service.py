"""서비스(업무 규칙) 계층 — 「무엇을 해도 되는가」를 정한다.

CLI 는 사용자에게 묻고 보여 주기만, 저장소는 파일을 읽고 쓰기만 한다.
그 사이의 규칙(카테고리가 등록돼 있어야 한다, 사용 중인 카테고리는 못 지운다,
export 에는 기간 조건이 꼭 있어야 한다 …)은 전부 여기 있다.
"""

from __future__ import annotations

import csv
import os
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass, replace
from itertools import islice
from pathlib import Path

from .models import (
    AppError,
    Budget,
    MonthlySummary,
    NotFoundError,
    Transaction,
    ValidationError,
    format_tx_id,
    parse_amount,
    parse_category_name,
    parse_date,
    parse_month,
    parse_tags,
    parse_type,
    tx_id_number,
)
from .repository import Storage

CSV_COLUMNS: tuple[str, ...] = ("date", "type", "category", "amount", "memo", "tags")
CSV_REQUIRED: tuple[str, ...] = ("date", "type", "category", "amount")


@dataclass(frozen=True)
class TxFilter:
    """search·export 조건. 비어 있는 조건(None)은 「안 거른다」는 뜻."""

    date_from: str | None = None
    date_to: str | None = None
    month: str | None = None
    category: str | None = None
    type: str | None = None
    q: str | None = None
    tag: str | None = None

    def matches(self, tx: Transaction) -> bool:
        if self.date_from and tx.date < self.date_from:
            return False
        if self.date_to and tx.date > self.date_to:
            return False
        if self.month and tx.month != self.month:
            return False
        if self.category and tx.category != self.category:
            return False
        if self.type and tx.type != self.type:
            return False
        if self.q and self.q.lower() not in tx.memo.lower():
            return False
        return not (self.tag and self.tag not in tx.tags)


@dataclass(frozen=True)
class ImportResult:
    imported: int
    skipped: int
    problems: list[str]


class BudgetService:
    """가계부의 모든 기능. 데이터 폴더 하나(Storage)를 맡는다."""

    def __init__(self, storage: Storage) -> None:
        self.storage = storage

    # ── 카테고리 ─────────────────────────────────────────────────────
    def categories(self) -> list[str]:
        return self.storage.categories.names()

    def require_category(self, name: str) -> str:
        """등록된 카테고리인지 확인한다. 없으면 등록된 목록을 힌트로 보여 준다."""
        value = name.strip()
        names = self.categories()
        if value in names:
            return value
        raise NotFoundError(
            f"등록되지 않은 카테고리입니다: {value!r}",
            f"사용 가능: {', '.join(names)} · 새로 만들려면 category add",
        )

    def add_category(self, name: str) -> str:
        value = parse_category_name(name)
        if not self.storage.categories.add(value):
            raise ValidationError(
                f"이미 있는 카테고리입니다: {value}", "category list 로 목록을 확인하세요"
            )
        return value

    def remove_category(self, name: str, replacement: str | None = None) -> int:
        """카테고리를 지운다. 쓰는 거래가 있으면 replacement 가 꼭 있어야 한다.

        replacement 를 주면 해당 거래들의 카테고리를 먼저 바꾸고 지운다. 바꾼 건수를 돌려준다.
        """
        value = name.strip()
        if value not in self.categories():
            raise NotFoundError(
                f"없는 카테고리입니다: {value!r}", "category list 로 목록을 확인하세요"
            )
        in_use = self.storage.transactions.count_category(value)
        moved = 0
        if in_use:
            if replacement is None:
                raise ValidationError(
                    f"사용 중인 카테고리는 삭제할 수 없습니다: {value} (거래 {in_use}건)",
                    f"--replace <다른 카테고리> 를 주면 거래 {in_use}건을 옮긴 뒤 삭제합니다",
                )
            target = self.require_category(replacement)
            if target == value:
                raise ValidationError(
                    "대체 카테고리가 삭제할 카테고리와 같습니다.", "다른 카테고리를 지정하세요"
                )
            moved = self.storage.transactions.rename_category(value, target)
        self.storage.categories.remove(value)
        return moved

    # ── 거래 ─────────────────────────────────────────────────────────
    def add_transaction(
        self,
        *,
        date: str,
        type: str,
        category: str,
        amount: int | str,
        memo: str = "",
        tags: str | list[str] | None = None,
    ) -> Transaction:
        tx = Transaction(
            id=self.storage.next_tx_id(),
            type=parse_type(type),
            date=parse_date(date),
            amount=parse_amount(amount),
            category=self.require_category(category),
            memo=memo.strip(),
            tags=tuple(parse_tags(tags)),
        )
        self.storage.transactions.insert_many([tx])
        self.storage.commit_tx_id(tx.id)
        return tx

    def latest(self, limit: int) -> Iterator[Transaction]:
        """최신순으로 limit 개. 제너레이터라 limit 개를 꺼내면 파일 읽기도 거기서 멈춘다."""
        return islice(self.storage.transactions.iter_newest_first(), limit)

    def search(self, flt: TxFilter, limit: int | None = None) -> Iterator[Transaction]:
        """조건에 맞는 거래를 최신순으로 하나씩 내준다."""
        matched = (tx for tx in self.storage.transactions.iter_newest_first() if flt.matches(tx))
        return islice(matched, limit) if limit is not None else matched

    def update_transaction(self, tx_id: str, **changes: object) -> Transaction:
        """주어진 필드만 바꾼다(None 인 필드는 그대로). 바뀐 거래를 돌려준다."""
        current = self._require_tx(tx_id)
        fields: dict[str, object] = {}
        if changes.get("date") is not None:
            fields["date"] = parse_date(str(changes["date"]))
        if changes.get("type") is not None:
            fields["type"] = parse_type(str(changes["type"]))
        if changes.get("category") is not None:
            fields["category"] = self.require_category(str(changes["category"]))
        if changes.get("amount") is not None:
            fields["amount"] = parse_amount(str(changes["amount"]))
        if changes.get("memo") is not None:
            fields["memo"] = str(changes["memo"]).strip()
        if changes.get("tags") is not None:
            tags = changes["tags"]
            fields["tags"] = tuple(
                parse_tags(tags if isinstance(tags, (list, tuple)) else str(tags))
            )
        if not fields:
            raise ValidationError(
                "바꿀 필드가 없습니다.",
                "--date/--type/--category/--amount/--memo/--tags 중 하나 이상을 주세요",
            )
        updated = replace(current, **fields)
        self.storage.transactions.replace(current.id, updated)
        return updated

    def delete_transaction(self, tx_id: str) -> Transaction:
        current = self._require_tx(tx_id)
        self.storage.transactions.replace(current.id, None)
        return current

    def find(self, tx_id: str) -> Transaction:
        return self._require_tx(tx_id)

    def _require_tx(self, tx_id: str) -> Transaction:
        found = self.storage.transactions.find(tx_id)
        if found is None:
            raise NotFoundError(
                f"없는 데이터입니다: id={tx_id}", "list 또는 search 로 id 를 확인하세요"
            )
        return found

    # ── 예산·요약 ────────────────────────────────────────────────────
    def set_budget(self, month: str, amount: int | str) -> Budget:
        budget = Budget(month=parse_month(month), amount=parse_amount(amount))
        self.storage.budgets.set(budget)
        return budget

    def budgets(self, month: str | None = None) -> list[Budget]:
        return [b for b in self.storage.budgets.iter_budgets() if month in (None, b.month)]

    def summary(self, month: str) -> MonthlySummary:
        """한 달을 한 번 훑으며(스트리밍) 합계를 낸다. 파일이 날짜순이라 그 달을 지나면 멈춘다."""
        result = MonthlySummary(month=month)
        for tx in self.storage.transactions.iter_oldest_first():
            if tx.month < month:
                continue
            if tx.month > month:
                break
            result.count += 1
            if tx.type == "income":
                result.income += tx.amount
            else:
                result.expense += tx.amount
                result.by_category[tx.category] = result.by_category.get(tx.category, 0) + tx.amount
        budget = self.storage.budgets.get(month)
        result.budget = budget.amount if budget else None
        return result

    # ── 가져오기·내보내기 ──────────────────────────────────────────────
    def import_csv(self, path: Path) -> ImportResult:
        """CSV 를 읽어 올바른 행만 등록한다. 틀린 행은 건너뛰고 이유를 모은다."""
        if not path.is_file():
            raise NotFoundError(
                f"가져올 파일이 없습니다: {path}", "경로를 확인하세요 (예: examples/import.csv)"
            )
        categories = set(self.categories())
        new_items: list[Transaction] = []
        problems: list[str] = []
        next_number = tx_id_number(self.storage.next_tx_id())
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as fh:
                reader = csv.DictReader(fh)
                header = [h.strip() for h in (reader.fieldnames or [])]
                missing = [c for c in CSV_REQUIRED if c not in header]
                if missing:
                    raise ValidationError(
                        f"CSV 헤더에 필수 열이 없습니다: {', '.join(missing)}",
                        "첫 줄 예: " + ",".join(CSV_COLUMNS),
                    )
                reader.fieldnames = header
                for row in reader:
                    rowno = reader.line_num
                    try:
                        category = (row.get("category") or "").strip()
                        if category not in categories:
                            raise ValidationError(f"등록되지 않은 카테고리 {category!r}")
                        tx = Transaction(
                            id=format_tx_id(next_number),
                            date=parse_date(row.get("date") or ""),
                            type=parse_type(row.get("type") or ""),
                            category=category,
                            amount=parse_amount(row.get("amount") or ""),
                            memo=(row.get("memo") or "").strip(),
                            tags=tuple(parse_tags(row.get("tags") or "")),
                        )
                    except ValidationError as exc:
                        problems.append(f"{rowno}행: {exc.message}")
                        continue
                    new_items.append(tx)
                    next_number += 1
        except UnicodeDecodeError:
            raise ValidationError(
                f"UTF-8 로 읽을 수 없는 파일입니다: {path}", "엑셀이라면 「CSV UTF-8」로 저장하세요"
            ) from None
        if new_items:
            self.storage.transactions.insert_many(new_items)
            self.storage.commit_tx_id(new_items[-1].id)
        return ImportResult(imported=len(new_items), skipped=len(problems), problems=problems)

    def export_csv(self, path: Path, flt: TxFilter) -> int:
        """조건에 맞는 거래를 날짜순으로 CSV 에 쓴다(임시 파일 → 원자적 교체)."""
        if not (flt.month or flt.date_from or flt.date_to):
            raise ValidationError(
                "export 에는 기간 조건이 꼭 필요합니다.",
                "--month YYYY-MM 또는 --from YYYY-MM-DD --to YYYY-MM-DD 를 함께 주세요",
            )
        target = path.resolve()
        if target in self.storage.managed_paths():
            raise ValidationError(
                f"저장 파일에는 내보낼 수 없습니다: {path}", "data 폴더 밖의 다른 파일 이름을 주세요"
            )
        if target.is_dir():
            raise ValidationError(f"폴더에는 쓸 수 없습니다: {path}", "파일 이름까지 적으세요")
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=target.parent)
        count = 0
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
                writer = csv.writer(fh)
                writer.writerow(CSV_COLUMNS)
                for tx in self.storage.transactions.iter_oldest_first():
                    if flt.matches(tx):
                        writer.writerow(
                            [tx.date, tx.type, tx.category, tx.amount, tx.memo, ",".join(tx.tags)]
                        )
                        count += 1
            os.replace(tmp_name, target)
        except BaseException:
            Path(tmp_name).unlink(missing_ok=True)
            raise
        return count

    # ── 백업(보너스) ─────────────────────────────────────────────────
    def backup(self) -> Path:
        return self.storage.backup()


__all__ = ["AppError", "BudgetService", "ImportResult", "TxFilter", "CSV_COLUMNS"]
