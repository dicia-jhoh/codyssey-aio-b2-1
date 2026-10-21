"""저장소(파일 입출력) 계층 — JSONL 파일을 읽고 쓰는 일만 한다.

규칙 세 가지:
1. 읽기는 전부 제너레이터다. 파일을 한 번에 list 로 올리지 않고 한 줄씩 yield 한다.
2. 쓰기는 전부 「임시 파일에 새로 쓰기 → fsync → os.replace」다. 중간에 꺼져도
   원래 파일이 통째로 남거나 새 파일이 통째로 남는다(반쯤 쓴 파일이 안 생긴다).
3. transactions.jsonl 은 항상 (날짜, id) 오름차순으로 정렬된 상태를 지킨다.
   그래서 파일을 「뒤에서부터」 읽으면 그대로 최신순이 된다 → 최신순 + 스트리밍이 동시에 된다.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from collections.abc import Callable, Iterable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

from .models import (
    DEFAULT_CATEGORIES,
    Budget,
    Category,
    StorageError,
    Transaction,
    ValidationError,
    format_tx_id,
    tx_id_number,
)

BLOCK_SIZE = 64 * 1024

TRANSACTIONS_FILE = "transactions.jsonl"
CATEGORIES_FILE = "categories.jsonl"
BUDGETS_FILE = "budgets.jsonl"
META_FILE = "meta.jsonl"
DATA_FILES: tuple[str, ...] = (TRANSACTIONS_FILE, CATEGORIES_FILE, BUDGETS_FILE, META_FILE)


# ── 저수준: 줄 단위 스트리밍 ────────────────────────────────────────────────
def _damaged(path: Path, where: str) -> StorageError:
    return StorageError(
        f"저장 파일이 손상되었습니다: {path} ({where})",
        "backup 폴더의 사본으로 되돌리거나, 해당 줄을 고친 뒤 다시 실행하세요",
    )


def iter_lines(path: Path) -> Iterator[tuple[int, str]]:
    """앞에서부터 (줄 번호, 내용)을 하나씩 내준다. 빈 줄은 건너뛴다."""
    if not path.exists():
        return
    with path.open("rb") as fh:
        for lineno, raw in enumerate(fh, start=1):
            text = _decode_utf8(path, raw, f"{lineno}번째 줄").strip()
            if text:
                yield lineno, text


def _decode_utf8(path: Path, raw: bytes, where: str) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise _damaged(path, f"{where}: UTF-8 이 아닌 바이트") from None


def iter_lines_reversed(path: Path, block_size: int = BLOCK_SIZE) -> Iterator[str]:
    """파일 끝에서부터 한 줄씩 거꾸로 내준다.

    block_size 바이트씩 뒤에서 앞으로 읽고, 줄바꿈(b'\\n')으로 자른다. UTF-8 에서 b'\\n' 은
    다른 글자의 일부가 될 수 없으므로 한글이 블록 경계에 걸려도 줄 단위로 자르면 깨지지 않는다.
    메모리에는 「블록 1개 + 아직 덜 끝난 줄 1개」만 있다.
    """
    if not path.exists():
        return
    with path.open("rb") as fh:
        fh.seek(0, os.SEEK_END)
        position = fh.tell()
        tail = b""
        while position > 0:
            step = min(block_size, position)
            position -= step
            fh.seek(position)
            chunk = fh.read(step) + tail
            pieces = chunk.split(b"\n")
            tail = pieces[0]  # 줄의 앞부분이 아직 앞쪽 블록에 남아 있을 수 있다
            for piece in reversed(pieces[1:]):
                text = _decode_utf8(path, piece, "뒤에서 읽는 중").strip()
                if text:
                    yield text
        text = _decode_utf8(path, tail, "첫 줄").strip()
        if text:
            yield text


def _decode(path: Path, line: str, where: str) -> dict[str, Any]:
    try:
        data = json.loads(line)
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict):
        raise _damaged(path, where)
    return data


def atomic_write_lines(path: Path, lines: Iterable[str]) -> int:
    """lines 를 임시 파일에 쓰고 원자적으로 교체한다. 쓴 줄 수를 돌려준다.

    lines 는 제너레이터여도 된다 — 옛 파일을 읽으면서 바로 새 파일에 흘려 쓰므로
    파일 크기와 상관없이 메모리를 거의 쓰지 않는다.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    count = 0
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            for line in lines:
                fh.write(line + "\n")
                count += 1
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        # 실패하면 임시 파일만 지운다 — 원래 파일은 손대지 않았으므로 그대로다.
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return count


def dumps(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


class JsonlFile:
    """JSONL 파일 하나. 공통 동작(스트리밍 읽기·원자적 쓰기)을 모아 둔 부모 클래스."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def iter_dicts(self) -> Iterator[dict[str, Any]]:
        for lineno, line in iter_lines(self.path):
            yield _decode(self.path, line, f"{lineno}번째 줄")

    def iter_dicts_reversed(self, block_size: int = BLOCK_SIZE) -> Iterator[dict[str, Any]]:
        for line in iter_lines_reversed(self.path, block_size):
            yield _decode(self.path, line, "뒤에서 읽는 중")

    def rewrite(self, dicts: Iterable[dict[str, Any]]) -> int:
        return atomic_write_lines(self.path, (dumps(d) for d in dicts))

    def ensure(self) -> bool:
        """파일이 없으면 빈 파일을 만든다. 새로 만들었으면 True."""
        if self.path.exists():
            return False
        atomic_write_lines(self.path, [])
        return True


def _load(factory: Callable[[dict[str, Any]], Any], data: dict[str, Any], path: Path) -> Any:
    try:
        return factory(data)
    except (ValidationError, KeyError) as exc:
        reason = exc.message if isinstance(exc, ValidationError) else f"필드 없음 {exc}"
        raise StorageError(
            f"저장 파일의 값이 올바르지 않습니다: {path} — {reason}",
            "backup 폴더의 사본으로 되돌리거나, 해당 줄을 고친 뒤 다시 실행하세요",
        ) from None


# ── 거래 내역 ───────────────────────────────────────────────────────────
class TransactionRepository(JsonlFile):
    """transactions.jsonl — (날짜, id) 오름차순을 항상 유지한다."""

    def iter_oldest_first(self) -> Iterator[Transaction]:
        for data in self.iter_dicts():
            yield _load(Transaction.from_dict, data, self.path)

    def iter_newest_first(self, block_size: int = BLOCK_SIZE) -> Iterator[Transaction]:
        """파일을 뒤에서부터 읽는다 = 최신순. 앞에서 몇 개만 꺼내면 파일 끝 블록만 읽고 멈춘다."""
        for data in self.iter_dicts_reversed(block_size):
            yield _load(Transaction.from_dict, data, self.path)

    def find(self, tx_id: str) -> Transaction | None:
        return next((tx for tx in self.iter_oldest_first() if tx.id == tx_id), None)

    def max_id_number(self) -> int:
        return max((tx_id_number(tx.id) for tx in self.iter_oldest_first()), default=0)

    def insert_many(self, new_items: Iterable[Transaction]) -> int:
        """새 거래들을 정렬 위치에 끼워 넣는다(병합 정렬의 병합 단계와 같다).

        옛 파일은 한 줄씩 읽어 흘려 쓰고, 새 거래(보통 1건, import 면 그 묶음)만 정렬해 둔다.
        """
        pending = sorted(new_items, key=lambda tx: tx.sort_key)
        if not pending:
            return 0

        def merged() -> Iterator[dict[str, Any]]:
            index = 0
            for old in self.iter_oldest_first():
                while index < len(pending) and pending[index].sort_key < old.sort_key:
                    yield pending[index].to_dict()
                    index += 1
                yield old.to_dict()
            for tx in pending[index:]:
                yield tx.to_dict()

        self.rewrite(merged())
        return len(pending)

    def replace(self, tx_id: str, updated: Transaction | None) -> bool:
        """tx_id 를 지우고(updated 가 None) 또는 updated 로 바꿔 정렬 위치에 다시 넣는다.

        없는 id 면 파일을 건드리지 않고 False.
        """
        if self.find(tx_id) is None:
            return False
        pending = [updated] if updated is not None else []

        def rewritten() -> Iterator[dict[str, Any]]:
            for old in self.iter_oldest_first():
                if old.id == tx_id:
                    continue
                while pending and pending[0].sort_key < old.sort_key:
                    yield pending.pop().to_dict()
                yield old.to_dict()
            while pending:
                yield pending.pop().to_dict()

        self.rewrite(rewritten())
        return True

    def rename_category(self, old: str, new: str) -> int:
        """category 가 old 인 거래를 new 로 바꾼다. 바뀐 건수를 돌려준다."""
        changed = 0

        def rewritten() -> Iterator[dict[str, Any]]:
            nonlocal changed
            for tx in self.iter_oldest_first():
                data = tx.to_dict()
                if tx.category == old:
                    data["category"] = new
                    changed += 1
                yield data

        self.rewrite(rewritten())
        return changed

    def count_category(self, name: str) -> int:
        return sum(1 for tx in self.iter_oldest_first() if tx.category == name)


# ── 카테고리·예산·메타 ──────────────────────────────────────────────────────
class CategoryStore(JsonlFile):
    """categories.jsonl — 비어 있으면 기본 카테고리를 만든다(안 A)."""

    def names(self) -> list[str]:
        return [_load(Category.from_dict, d, self.path).name for d in self.iter_dicts()]

    def seed_defaults_if_empty(self) -> bool:
        if self.names():
            return False
        self.rewrite(Category(name).to_dict() for name in DEFAULT_CATEGORIES)
        return True

    def add(self, name: str) -> bool:
        names = self.names()
        if name in names:
            return False
        self.rewrite(Category(n).to_dict() for n in [*names, name])
        return True

    def remove(self, name: str) -> bool:
        names = self.names()
        if name not in names:
            return False
        self.rewrite(Category(n).to_dict() for n in names if n != name)
        return True


class BudgetStore(JsonlFile):
    """budgets.jsonl — 월마다 1줄(같은 월을 다시 set 하면 덮어쓴다)."""

    def iter_budgets(self) -> Iterator[Budget]:
        for data in self.iter_dicts():
            yield _load(Budget.from_dict, data, self.path)

    def get(self, month: str) -> Budget | None:
        return next((b for b in self.iter_budgets() if b.month == month), None)

    def set(self, budget: Budget) -> None:
        others = (b for b in self.iter_budgets() if b.month != budget.month)
        rows = sorted([*others, budget], key=lambda b: b.month)
        self.rewrite(b.to_dict() for b in rows)


class MetaStore(JsonlFile):
    """meta.jsonl — 마지막으로 발급한 거래 번호. 지운 id 를 다시 쓰지 않으려고 둔다."""

    def last_id(self) -> int:
        last = 0
        for data in self.iter_dicts():
            if data.get("key") == "last_id" and isinstance(data.get("value"), int):
                last = data["value"]
        return last

    def save_last_id(self, number: int) -> None:
        self.rewrite([{"key": "last_id", "value": number}])


# ── 저장 폴더 전체 ─────────────────────────────────────────────────────────
class Storage:
    """데이터 폴더 하나 = 공책 세 권(+ 번호표 한 장)."""

    def __init__(self, data_dir: Path | str) -> None:
        self.data_dir = Path(data_dir)
        self.transactions = TransactionRepository(self.data_dir / TRANSACTIONS_FILE)
        self.categories = CategoryStore(self.data_dir / CATEGORIES_FILE)
        self.budgets = BudgetStore(self.data_dir / BUDGETS_FILE)
        self.meta = MetaStore(self.data_dir / META_FILE)

    def initialize(self) -> list[str]:
        """파일이 없으면 만들고, 카테고리가 비면 기본값을 넣는다. 안내 문구 목록을 돌려준다."""
        notices: list[str] = []
        if self.data_dir.exists() and not self.data_dir.is_dir():
            raise StorageError(
                f"데이터 폴더 자리에 파일이 있습니다: {self.data_dir}",
                "--data-dir 로 다른 폴더를 지정하세요",
            )
        created = [store.path.name for store in self._stores() if store.ensure()]
        if created:
            notices.append(f"저장 파일을 새로 만들었습니다: {self.data_dir} ({', '.join(created)})")
        if self.categories.seed_defaults_if_empty():
            notices.append(
                "카테고리가 비어 있어 기본 카테고리를 만들었습니다: " + ", ".join(DEFAULT_CATEGORIES)
            )
        return notices

    def next_tx_id(self) -> str:
        """다음 거래 id. 번호표와 실제 파일 중 큰 값 + 1 (번호표가 지워져도 겹치지 않게)."""
        number = max(self.meta.last_id(), self.transactions.max_id_number()) + 1
        return format_tx_id(number)

    def commit_tx_id(self, tx_id: str) -> None:
        self.meta.save_last_id(max(self.meta.last_id(), tx_id_number(tx_id)))

    def backup(self, now: datetime | None = None) -> Path:
        """데이터 파일들을 backups/<타임스탬프>/ 로 복사한다(보너스 1)."""
        stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
        target = self.data_dir / "backups" / stamp
        suffix = 1
        while target.exists():
            suffix += 1
            target = self.data_dir / "backups" / f"{stamp}-{suffix}"
        target.mkdir(parents=True)
        for store in self._stores():
            if store.path.exists():
                shutil.copy2(store.path, target / store.path.name)
        return target

    def managed_paths(self) -> set[Path]:
        """이 프로그램이 관리하는 저장 파일들의 실제 경로(export 가 덮어쓰지 않게)."""
        return {store.path.resolve() for store in self._stores()}

    def _stores(self) -> list[JsonlFile]:
        return [self.transactions, self.categories, self.budgets, self.meta]
