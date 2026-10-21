"""화면 문자열 만들기(포매터). 계산은 하지 않고 「어떻게 보일까」만 정한다.

한글은 터미널에서 두 칸을 차지한다. 그래서 len() 대신 화면 폭(display_width)으로 맞춰
외부 라이브러리 없이 열을 정렬한다(보너스 3).
"""

from __future__ import annotations

import unicodedata

from .models import Budget, MonthlySummary, Transaction

CATEGORY_WIDTH = 10
AMOUNT_WIDTH = 9


def display_width(text: str) -> int:
    """터미널에서 차지하는 칸 수. 한글·전각 문자는 2칸."""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def pad(text: str, width: int) -> str:
    return text + " " * max(0, width - display_width(text))


def format_transaction(tx: Transaction) -> str:
    """TX-000012 | 2024-01-15 | expense | food       |     15000 | 점심 #meal"""
    note = " ".join([tx.memo, *(f"#{tag}" for tag in tx.tags)]).strip()
    cells = [
        tx.id,
        tx.date,
        pad(tx.type, 7),
        pad(tx.category, CATEGORY_WIDTH),
        str(tx.amount).rjust(AMOUNT_WIDTH),
        note,
    ]
    return " | ".join(cells).rstrip()


def format_summary(summary: MonthlySummary, top: int) -> list[str]:
    lines = [
        f"총 수입: {summary.income}원",
        f"총 지출: {summary.expense}원",
        f"잔액: {summary.balance}원",
    ]
    lines.extend(format_budget_usage(summary))
    lines.append("")
    lines.append(f"지출 TOP {top}")
    ranked = summary.top_categories(top)
    if not ranked:
        lines.append("(지출 없음)")
    for rank, (category, amount) in enumerate(ranked, start=1):
        lines.append(f"{rank}) {category} {amount}원")
    return lines


def format_budget_usage(summary: MonthlySummary) -> list[str]:
    """예산 줄 + (넘었으면) 경고 줄. 예산이 없으면 빈 목록."""
    if summary.budget is None or summary.usage_rate is None:
        return []
    lines = [f"예산: {summary.budget}원 (사용률 {summary.usage_rate:.1f}%)"]
    over = summary.expense - summary.budget
    if over > 0:
        lines.append(f"[경고] 예산을 {over}원 초과했습니다!")
    return lines


def format_budget(budget: Budget, spent: int) -> str:
    rate = spent / budget.amount * 100
    flag = "  [경고] 초과" if spent > budget.amount else ""
    return f"{budget.month} | 예산 {budget.amount}원 | 지출 {spent}원 | 사용률 {rate:.1f}%{flag}"
