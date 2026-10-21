"""`python3 -m budget_app <command>` 진입점. 종료 코드는 main() 이 돌려준 값이다."""

import sys

from .cli import main

sys.exit(main())
