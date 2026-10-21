"""데이터 구조(모델)와 입력 검증.

이 모듈은 파일·화면을 모른다. 「올바른 거래 한 건이 무엇인가」만 정한다.
검증 함수는 실패하면 ValidationError(원인 + 힌트)를 던지고, 화면 출력은 CLI 가 맡는다.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date as _date
from typing import Any

TX_TYPES: tuple[str, ...] = ("income", "expense")
DEFAULT_CATEGORIES: tuple[str, ...] = ("food", "transport", "rent", "salary", "etc")

_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_MONTH_RE = re.compile(r"\d{4}-\d{2}")
_TX_ID_RE = re.compile(r"TX-(\d{6,})")
_CATEGORY_RE = re.compile(r"[\w-]{1,20}")


# ── 오류 ────────────────────────────────────────────────────────────────
class AppError(Exception):
    """사용자에게 보여 줄 오류. 원인(message)·해결 힌트(hint)·종료 코드를 함께 든다."""

    exit_code = 1

    def __init__(self, message: str, hint: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint


class ValidationError(AppError):
    """입력값이 규칙에 맞지 않음(날짜 형식, 음수 금액 등)."""


class NotFoundError(AppError):
    """없는 데이터(없는 id, 없는 카테고리)."""


class UsageError(AppError):
    """명령·옵션을 잘못 씀(argparse 오류). 관례대로 종료 코드 2."""

    exit_code = 2


class StorageError(AppError):
    """저장 파일이 깨졌거나 읽고 쓸 수 없음."""


# ── 검증 함수: 문자열 → 올바른 값 ─────────────────────────────────────────
def parse_date(text: str) -> str:
    """'YYYY-MM-DD' 이고 실제로 있는 날짜면 그대로 돌려준다(2024-13-40 은 거부)."""
    value = text.strip()
    if _DATE_RE.fullmatch(value):
        try:
            _date.fromisoformat(value)
            return value
        except ValueError:
            pass
    raise ValidationError("날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).", "예: 2024-01-15")


def parse_month(text: str) -> str:
    value = text.strip()
    if _MONTH_RE.fullmatch(value) and 1 <= int(value[5:]) <= 12:
        return value
    raise ValidationError("월 형식이 올바르지 않습니다 (YYYY-MM).", "예: 2024-01")


def parse_type(text: str) -> str:
    value = text.strip().lower()
    if value in TX_TYPES:
        return value
    raise ValidationError(
        f"허용되지 않은 타입입니다: {text.strip()!r}", "income(수입) 또는 expense(지출) 중 하나"
    )


def parse_amount(text: str | int) -> int:
    """양의 정수 금액. '15,000' 처럼 쉼표가 섞여도 받아 준다."""
    raw = str(text).strip().replace(",", "")
    if not re.fullmatch(r"[+-]?\d+", raw):
        raise ValidationError(f"금액은 정수여야 합니다: {str(text).strip()!r}", "예: 15000")
    value = int(raw)
    if value <= 0:
        raise ValidationError(f"금액은 0보다 커야 합니다: {value}", "양수만 입력 (예: 15000)")
    return value


def parse_category_name(text: str) -> str:
    value = text.strip()
    if _CATEGORY_RE.fullmatch(value):
        return value
    raise ValidationError(
        f"카테고리 이름이 올바르지 않습니다: {value!r}",
        "글자·숫자·_·- 로 1~20자 (공백·쉼표 불가, 예: hobby)",
    )


def parse_tags(text: str | list[str] | tuple[str, ...] | None) -> list[str]:
    """'meal, lunch' → ['meal', 'lunch'] (빈 값·중복 제거, 순서 유지)."""
    if text is None:
        return []
    parts = list(text) if isinstance(text, (list, tuple)) else str(text).split(",")
    tags: list[str] = []
    for part in parts:
        tag = part.strip()
        if tag and tag not in tags:
            tags.append(tag)
    return tags


def parse_tx_id(text: str) -> str:
    value = text.strip().upper()
    if _TX_ID_RE.fullmatch(value):
        return value
    raise ValidationError(f"id 형식이 올바르지 않습니다: {text.strip()!r}", "예: TX-000012")


def format_tx_id(number: int) -> str:
    return f"TX-{number:06d}"


def tx_id_number(tx_id: str) -> int:
    match = _TX_ID_RE.fullmatch(tx_id)
    return int(match.group(1)) if match else 0


# ── 데이터 구조 ─────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Transaction:
    """거래 한 건. frozen 이라 한번 만든 뒤에는 바꿀 수 없다(수정은 새 객체로)."""

    id: str
    type: str
    date: str
    amount: int
    category: str
    memo: str = ""
    tags: tuple[str, ...] = ()  # tuple 이라 제자리 수정도 안 된다(list 면 frozen 이어도 append 가 됐다)

    @property
    def month(self) -> str:
        return self.date[:7]

    @property
    def sort_key(self) -> tuple[str, int]:
        """파일 안 정렬 기준: 날짜, 같은 날이면 먼저 만든 것(id 번호) 순."""
        return (self.date, tx_id_number(self.id))

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["tags"] = list(self.tags)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Transaction:
        """파일에서 읽은 dict → Transaction. 필드가 빠졌거나 값이 틀리면 ValidationError."""
        try:
            return cls(
                id=parse_tx_id(str(data["id"])),
                type=parse_type(str(data["type"])),
                date=parse_date(str(data["date"])),
                amount=parse_amount(data["amount"]),
                category=str(data["category"]),
                memo=str(data.get("memo") or ""),
                tags=tuple(parse_tags(data.get("tags") or [])),
            )
        except KeyError as exc:
            raise ValidationError(f"필수 필드가 없습니다: {exc.args[0]}") from None


@dataclass(frozen=True)
class Budget:
    month: str
    amount: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Budget:
        return cls(month=parse_month(str(data["month"])), amount=parse_amount(data["amount"]))


@dataclass(frozen=True)
class Category:
    name: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Category:
        return cls(name=parse_category_name(str(data["name"])))


@dataclass
class MonthlySummary:
    """summary 명령의 계산 결과. 화면 모양은 views 가 정한다."""

    month: str
    income: int = 0
    expense: int = 0
    count: int = 0
    by_category: dict[str, int] = field(default_factory=dict)
    budget: int | None = None

    @property
    def balance(self) -> int:
        return self.income - self.expense

    @property
    def usage_rate(self) -> float | None:
        """예산 대비 지출 비율(%) — 예산이 없으면 None."""
        if not self.budget:
            return None
        return self.expense / self.budget * 100

    def top_categories(self, n: int) -> list[tuple[str, int]]:
        """지출 합계가 큰 순(같으면 이름순)으로 n 개."""
        ranked = sorted(self.by_category.items(), key=lambda item: (-item[1], item[0]))
        return ranked[:n]
