"""공통 관심사 데코레이터 — 모든 명령에 똑같이 필요한 일을 한곳에 모은다.

- handle_errors : 예외 → 「[오류] 원인 / [힌트] 해결 방법」 출력 + 종료 코드(스택트레이스 금지)
- log_execution : 명령 이름·걸린 시간·종료 코드를 로그로 남긴다(--verbose 일 때만 보인다)

명령 함수 안에는 try/except 도, 시간 재는 코드도 없다. 그래서 명령 함수는 「할 일」만 읽힌다.
"""

from __future__ import annotations

import functools
import logging
import sys
import time
from collections.abc import Callable
from typing import ParamSpec

from .models import AppError

P = ParamSpec("P")

logger = logging.getLogger("budget_app")

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_INTERRUPTED = 130


def print_error(message: str, hint: str = "") -> None:
    """오류는 stderr 로. 앞서 stdout 에 쓴 내용이 먼저 보이도록 stdout 을 비운 뒤 쓴다."""
    sys.stdout.flush()
    print(f"[오류] {message}", file=sys.stderr)
    if hint:
        print(f"[힌트] {hint}", file=sys.stderr)
    sys.stderr.flush()


def handle_errors(func: Callable[P, int | None]) -> Callable[P, int]:
    """함수가 던진 예외를 사람이 읽을 문장 + 종료 코드로 바꾼다.

    --help 가 내는 SystemExit(0) 은 Exception 이 아니라서 그대로 지나간다(정상 종료).
    """

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> int:
        try:
            result = func(*args, **kwargs)
            return EXIT_OK if result is None else result
        except AppError as exc:
            print_error(exc.message, exc.hint)
            return exc.exit_code
        except KeyboardInterrupt:
            print()
            print_error("사용자가 입력을 중단했습니다(Ctrl+C).", "처음부터 다시 실행하세요")
            return EXIT_INTERRUPTED
        except EOFError:
            print()
            print_error("입력이 끝나 버렸습니다(EOF).", "값을 모두 입력하거나 처음부터 다시 실행하세요")
            return EXIT_ERROR
        except OSError as exc:
            where = f": {exc.filename}" if exc.filename else ""
            print_error(
                f"파일을 읽거나 쓸 수 없습니다{where} ({exc.strerror or exc})",
                "경로가 맞는지, 쓰기 권한이 있는지 확인하세요",
            )
            return EXIT_ERROR
        except Exception as exc:  # 마지막 그물: 그래도 스택트레이스는 보여 주지 않는다
            logger.debug("예상하지 못한 오류", exc_info=True)
            print_error(
                f"예상하지 못한 오류가 났습니다: {type(exc).__name__}: {exc}",
                "--verbose 를 붙여 다시 실행하면 자세한 로그가 나옵니다",
            )
            return EXIT_ERROR

    return wrapper


def log_execution(name: str) -> Callable[[Callable[P, int | None]], Callable[P, int | None]]:
    """명령 실행을 로그로 남긴다: 시작, 끝, 걸린 시간(ms). 예외가 나도 끝 로그는 남긴다."""

    def decorator(func: Callable[P, int | None]) -> Callable[P, int | None]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> int | None:
            logger.info("명령 %s 시작", name)
            started = time.perf_counter()
            status = "실패"
            try:
                result = func(*args, **kwargs)
                status = f"rc={0 if result is None else result}"
                return result
            finally:
                elapsed = (time.perf_counter() - started) * 1000
                logger.info("명령 %s 끝 (%s, %.1fms)", name, status, elapsed)

        return wrapper

    return decorator


class _OrderedStderrHandler(logging.StreamHandler):
    """로그를 쓰기 전에 stdout 을 비운다 — 파이프로 받아도 출력 순서가 화면과 같게."""

    def emit(self, record: logging.LogRecord) -> None:
        sys.stdout.flush()
        super().emit(record)


def setup_logging(verbose: bool) -> None:
    """--verbose 면 로그를 stderr 에 「[로그] …」 모양으로 보여 준다."""
    if logger.handlers:
        logger.handlers.clear()
    handler = _OrderedStderrHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("[로그] %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG if verbose else logging.WARNING)
    logger.propagate = False
