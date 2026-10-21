"""CLI 계층 — 명령어를 해석하고, 묻고, 보여 준다.

옵션은 `--month` 와 `-month` 두 모양을 모두 받는다(README 「옵션 표기 해석」 참고).
업무 규칙은 service, 파일은 repository 가 맡고, 여기서는 사람과 대화하는 일만 한다.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from collections.abc import Callable, Sequence
from typing import Any, NoReturn

from .decorators import handle_errors, log_execution, print_error, setup_logging
from .models import (
    AppError,
    UsageError,
    ValidationError,
    parse_amount,
    parse_category_name,
    parse_date,
    parse_month,
    parse_tags,
    parse_tx_id,
    parse_type,
)
from .repository import Storage
from .service import BudgetService, TxFilter
from .views import format_budget, format_budget_usage, format_summary, format_transaction

PROG = "python3 -m budget_app"
DEFAULT_DATA_DIR = "./data"
DEFAULT_LIMIT = 10
DEFAULT_TOP = 3

Handler = Callable[[BudgetService, argparse.Namespace], "int | None"]

_ARGPARSE_KO = {
    "the following arguments are required": "필수 옵션이 빠졌습니다",
    "unrecognized arguments": "알 수 없는 인자입니다",
    "invalid choice": "없는 명령입니다",
    "expected one argument": "옵션 뒤에 값이 하나 필요합니다",
}


# ── argparse 를 이 앱 규칙에 맞추기 ────────────────────────────────────────
class Parser(argparse.ArgumentParser):
    """argparse 오류도 「[오류] 원인 / [힌트] 해결」 모양으로 내보내려고 error() 를 바꾼다."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("add_help", False)
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)
        self.add_argument(
            "-h", "--help", "-help", action="help", help="이 사용법을 보여 주고 끝낸다"
        )

    def error(self, message: str) -> NoReturn:
        for english, korean in _ARGPARSE_KO.items():
            if english in message:
                message = f"{korean} ({message})"
                break
        raise UsageError(f"옵션 오류: {message}", f"{self.prog} --help 로 사용법을 확인하세요")


def opt(name: str) -> tuple[str, str]:
    """'month' → ('--month', '-month'): 두 모양을 다 받는다."""
    return (f"--{name}", f"-{name}")


def positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        value = 0
    if value <= 0:
        raise ValidationError(f"1 이상의 정수가 필요합니다: {text!r}", "예: --limit 5")
    return value


def _add_common(parser: argparse.ArgumentParser, *, top_level: bool) -> None:
    """--data-dir·--verbose 는 명령 앞에도 뒤에도 쓸 수 있게 양쪽에 둔다.

    하위 명령 쪽 기본값을 SUPPRESS 로 두면, 뒤에 안 썼을 때 앞의 값(또는 기본값)이 살아남는다.
    """
    default_dir: Any = DEFAULT_DATA_DIR if top_level else argparse.SUPPRESS
    default_verbose: Any = False if top_level else argparse.SUPPRESS
    parser.add_argument(
        *opt("data-dir"), dest="data_dir", default=default_dir, metavar="DIR",
        help=f"저장 폴더 (기본 {DEFAULT_DATA_DIR})",
    )
    parser.add_argument(
        *opt("verbose"), dest="verbose", action="store_true", default=default_verbose,
        help="실행 로그([로그] …)를 stderr 에 보여 준다",
    )


# ── 대화형 입력 ──────────────────────────────────────────────────────────
def ask(prompt: str, convert: Callable[[str], Any]) -> Any:
    """값을 받을 때까지 다시 묻는다. 틀리면 [오류]/[힌트] 를 보여 주고 같은 질문을 반복한다."""
    while True:
        raw = input(prompt)
        if not sys.stdin.isatty():
            print(raw)  # 파이프 입력이면 친 값이 화면에 안 보이므로 대신 보여 준다
        try:
            return convert(raw)
        except AppError as exc:
            print_error(exc.message, exc.hint)


# ── 명령 함수들 (데코레이터: 실행 로그) ───────────────────────────────────
@log_execution("add")
def cmd_add(service: BudgetService, args: argparse.Namespace) -> int:
    date = ask("날짜(YYYY-MM-DD): ", parse_date)
    tx_type = ask("타입(income/expense): ", parse_type)
    category = ask("카테고리: ", service.require_category)
    amount = ask("금액(양수): ", parse_amount)
    memo = ask("메모(선택): ", str.strip)
    tags = ask("태그(쉼표로 구분, 없으면 엔터): ", parse_tags)
    tx = service.add_transaction(
        date=date, type=tx_type, category=category, amount=amount, memo=memo, tags=tags
    )
    print(f"[저장 완료] id={tx.id}")
    return 0


@log_execution("list")
def cmd_list(service: BudgetService, args: argparse.Namespace) -> int:
    return _print_transactions(service.latest(args.limit))


def _print_transactions(rows: Any) -> int:
    count = 0
    for tx in rows:  # 제너레이터에서 한 건씩 받아 바로 출력한다
        print(format_transaction(tx))
        count += 1
    if count == 0:
        print("데이터 없음")
    return 0


@log_execution("search")
def cmd_search(service: BudgetService, args: argparse.Namespace) -> int:
    flt = TxFilter(
        date_from=args.date_from,
        date_to=args.date_to,
        category=args.category.strip() if args.category else None,
        type=args.type,
        q=args.q,
        tag=args.tag.strip() if args.tag else None,
    )
    _check_range(flt.date_from, flt.date_to)
    return _print_transactions(service.search(flt, args.limit))


def _check_range(date_from: str | None, date_to: str | None) -> None:
    if date_from and date_to and date_from > date_to:
        raise ValidationError(
            f"기간이 거꾸로입니다: --from {date_from} > --to {date_to}", "시작 날짜를 앞에 두세요"
        )


@log_execution("update")
def cmd_update(service: BudgetService, args: argparse.Namespace) -> int:
    before = service.find(args.id)
    after = service.update_transaction(
        args.id, date=args.date, type=args.type, category=args.category,
        amount=args.amount, memo=args.memo, tags=args.tags,
    )
    print(f"[수정 완료] id={after.id}")
    print(f"  전: {format_transaction(before)}")
    print(f"  후: {format_transaction(after)}")
    return 0


@log_execution("delete")
def cmd_delete(service: BudgetService, args: argparse.Namespace) -> int:
    removed = service.delete_transaction(args.id)
    print(f"[삭제 완료] id={removed.id}")
    print(f"  {format_transaction(removed)}")
    return 0


@log_execution("summary")
def cmd_summary(service: BudgetService, args: argparse.Namespace) -> int:
    summary = service.summary(args.month)
    if summary.count == 0:
        print(f"{args.month}: 데이터 없음")
        for line in format_budget_usage(summary):
            print(line)
        return 0
    for line in format_summary(summary, args.top):
        print(line)
    return 0


@log_execution("budget set")
def cmd_budget_set(service: BudgetService, args: argparse.Namespace) -> int:
    budget = service.set_budget(args.month, args.amount)
    print(f"[저장 완료] {budget.month} 예산 {budget.amount}원")
    return 0


@log_execution("budget show")
def cmd_budget_show(service: BudgetService, args: argparse.Namespace) -> int:
    budgets = service.budgets(args.month)
    for budget in budgets:
        print(format_budget(budget, service.summary(budget.month).expense))
    if not budgets:
        print("데이터 없음")
    return 0


@log_execution("import")
def cmd_import(service: BudgetService, args: argparse.Namespace) -> int:
    result = service.import_csv(Path(args.csv_path))
    for problem in result.problems:
        print(f"[건너뜀] {problem}", file=sys.stderr)
    print(f"[완료] imported={result.imported}, skipped={result.skipped}")
    return 0


@log_execution("export")
def cmd_export(service: BudgetService, args: argparse.Namespace) -> int:
    _check_range(args.date_from, args.date_to)
    flt = TxFilter(date_from=args.date_from, date_to=args.date_to, month=args.month)
    count = service.export_csv(Path(args.out), flt)
    print(f"[완료] {args.out} ({count} records)")
    return 0


@log_execution("backup")
def cmd_backup(service: BudgetService, args: argparse.Namespace) -> int:
    target = service.backup()
    files = sorted(p.name for p in target.iterdir())
    print(f"[완료] 백업 {target} ({len(files)} files: {', '.join(files)})")
    return 0


@log_execution("category add")
def cmd_category_add(service: BudgetService, args: argparse.Namespace) -> int:
    name = args.name if args.name is not None else ask("카테고리명: ", parse_category_name)
    added = service.add_category(name)
    print(f"[저장 완료] category={added}")
    return 0


@log_execution("category list")
def cmd_category_list(service: BudgetService, args: argparse.Namespace) -> int:
    names = service.categories()
    for name in names:
        print(f"- {name}")
    if not names:
        print("데이터 없음")
    return 0


@log_execution("category remove")
def cmd_category_remove(service: BudgetService, args: argparse.Namespace) -> int:
    name = args.name if args.name is not None else ask("삭제할 카테고리명: ", str.strip)
    moved = service.remove_category(name, args.replace)
    if moved:
        print(f"[변경] 거래 {moved}건의 카테고리 {name} → {args.replace}")
    print(f"[삭제 완료] category={name.strip()}")
    return 0


# ── 파서 조립 ───────────────────────────────────────────────────────────
def build_parser() -> Parser:
    parser = Parser(
        prog=PROG,
        description="용돈 기입장 — 수입·지출을 JSONL 파일 3개(+번호표 1개)에 저장하는 콘솔 가계부",
        epilog="명령마다 --help(또는 -help)를 붙이면 자세한 사용법이 나온다. 예: list --help",
    )
    _add_common(parser, top_level=True)
    sub = parser.add_subparsers(dest="command", metavar="<command>", parser_class=Parser)

    def command(name: str, handler: Handler, help_text: str, **kw: Any) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=help_text, description=help_text, **kw)
        _add_common(p, top_level=False)
        p.set_defaults(handler=handler)
        return p

    command("add", cmd_add, "거래 추가 (대화형: 날짜·타입·카테고리·금액·메모·태그를 차례로 묻는다)")

    p = command("list", cmd_list, "거래 목록 — 최신순 (파일을 뒤에서부터 스트리밍)")
    p.add_argument(*opt("limit"), type=positive_int, default=DEFAULT_LIMIT, metavar="N",
                   help=f"최대 몇 건 (기본 {DEFAULT_LIMIT})")

    p = command("search", cmd_search, "거래 검색 — 조건을 모두 만족하는 거래를 최신순으로")
    p.add_argument(*opt("from"), dest="date_from", type=parse_date, metavar="YYYY-MM-DD",
                   help="이 날짜부터(포함)")
    p.add_argument(*opt("to"), dest="date_to", type=parse_date, metavar="YYYY-MM-DD",
                   help="이 날짜까지(포함)")
    p.add_argument(*opt("category"), metavar="NAME", help="카테고리가 정확히 같은 것")
    p.add_argument(*opt("type"), type=parse_type, metavar="income|expense", help="수입/지출")
    p.add_argument(*opt("q"), metavar="WORD", help="메모에 이 글자가 들어간 것(대소문자 무시)")
    p.add_argument(*opt("tag"), metavar="TAG", help="이 태그가 붙은 것")
    p.add_argument(*opt("limit"), type=positive_int, default=None, metavar="N",
                   help="최대 몇 건 (생략 = 전부)")

    p = command("update", cmd_update,
                "거래 수정 — 옵션 방식(안 A). 준 필드만 바뀌고 나머지는 그대로")
    p.add_argument(*opt("id"), required=True, type=parse_tx_id, metavar="TX-000000",
                   help="바꿀 거래 id")
    p.add_argument(*opt("date"), metavar="YYYY-MM-DD", help="새 날짜")
    p.add_argument(*opt("type"), metavar="income|expense", help="새 타입")
    p.add_argument(*opt("category"), metavar="NAME", help="새 카테고리(등록된 것만)")
    p.add_argument(*opt("amount"), metavar="N", help="새 금액(양의 정수)")
    p.add_argument(*opt("memo"), metavar="TEXT", help="새 메모 (\"\" 를 주면 지운다)")
    p.add_argument(*opt("tags"), metavar="a,b", help="새 태그 전체 (\"\" 를 주면 지운다)")

    p = command("delete", cmd_delete, "거래 삭제")
    p.add_argument(*opt("id"), required=True, type=parse_tx_id, metavar="TX-000000",
                   help="지울 거래 id")

    p = command("summary", cmd_summary, "월별 요약 — 총수입·총지출·잔액·예산 사용률·지출 TOP N")
    p.add_argument(*opt("month"), required=True, type=parse_month, metavar="YYYY-MM",
                   help="요약할 달")
    p.add_argument(*opt("top"), type=positive_int, default=DEFAULT_TOP, metavar="N",
                   help=f"카테고리별 지출 상위 몇 개 (기본 {DEFAULT_TOP})")

    bud = command("budget", _missing_action("budget"), "월 예산 (set / show)")
    bud_sub = bud.add_subparsers(dest="action", metavar="<action>", parser_class=Parser)
    p = bud_sub.add_parser("set", help="월 예산 저장(같은 달이면 덮어쓴다)",
                           description="월 예산 저장(같은 달이면 덮어쓴다)")
    _add_common(p, top_level=False)
    p.set_defaults(handler=cmd_budget_set)
    p.add_argument(*opt("month"), required=True, type=parse_month, metavar="YYYY-MM",
                   help="예산을 정할 달")
    p.add_argument(*opt("amount"), required=True, metavar="N", help="예산 금액(양의 정수)")
    p = bud_sub.add_parser("show", help="저장된 예산과 사용률",
                           description="저장된 예산과 사용률")
    _add_common(p, top_level=False)
    p.set_defaults(handler=cmd_budget_show)
    p.add_argument(*opt("month"), type=parse_month, metavar="YYYY-MM", help="이 달만 (생략 = 전부)")

    p = command("import", cmd_import, "CSV 가져오기 — 올바른 행만 등록, 틀린 행은 이유와 함께 건너뜀")
    p.add_argument(*opt("from"), dest="csv_path", required=True, metavar="CSV",
                   help="가져올 CSV 파일 (UTF-8, 헤더: date,type,category,amount,memo,tags)")

    p = command("export", cmd_export,
                "CSV 내보내기 — --month 또는 --from/--to 중 하나 이상 필수")
    p.add_argument(*opt("out"), required=True, metavar="CSV", help="만들 CSV 파일 경로")
    p.add_argument(*opt("month"), type=parse_month, metavar="YYYY-MM", help="이 달의 거래")
    p.add_argument(*opt("from"), dest="date_from", type=parse_date, metavar="YYYY-MM-DD",
                   help="이 날짜부터(포함)")
    p.add_argument(*opt("to"), dest="date_to", type=parse_date, metavar="YYYY-MM-DD",
                   help="이 날짜까지(포함)")

    command("backup", cmd_backup, "백업 — 데이터 파일을 backups/<타임스탬프>/ 로 복사 (보너스)")

    cat = command("category", _missing_action("category"), "카테고리 관리 (add / list / remove)")
    cat_sub = cat.add_subparsers(dest="action", metavar="<action>", parser_class=Parser)
    for name, handler, help_text in (
        ("add", cmd_category_add, "카테고리 추가 (--name 이 없으면 대화형으로 묻는다)"),
        ("list", cmd_category_list, "카테고리 목록"),
        ("remove", cmd_category_remove, "카테고리 삭제 (사용 중이면 --replace 로 대체 필수)"),
    ):
        p = cat_sub.add_parser(name, help=help_text, description=help_text)
        _add_common(p, top_level=False)
        p.set_defaults(handler=handler)
        if name in ("add", "remove"):
            p.add_argument(*opt("name"), metavar="NAME", help="카테고리 이름")
        if name == "remove":
            p.add_argument(*opt("replace"), metavar="NEW",
                           help="이 카테고리를 쓰던 거래를 NEW 로 옮긴 뒤 삭제")
    return parser


def _missing_action(group: str) -> Handler:
    def handler(service: BudgetService, args: argparse.Namespace) -> int:
        raise UsageError(
            f"{group} 뒤에 할 일을 적어야 합니다.", f"{PROG} {group} --help 로 목록을 확인하세요"
        )

    return handler


# ── 진입점 ─────────────────────────────────────────────────────────────
@handle_errors
def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(args.verbose)
    if not getattr(args, "handler", None):
        parser.print_help()
        return 2
    storage = Storage(args.data_dir)
    for notice in storage.initialize():
        print(f"[안내] {notice}", file=sys.stderr)
    handler: Handler = args.handler
    return handler(BudgetService(storage), args) or 0
