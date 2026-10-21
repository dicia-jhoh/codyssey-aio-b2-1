<div align="center">

# 💰 용돈 기입장 (budget_app)

### 터미널에서 쓰는 작은 가계부 — 고장 나도 데이터가 안전한 「작은 서비스」

![Mission](https://img.shields.io/badge/Mission-B2--1%20%C2%B7%20185006-222222)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Stdlib](https://img.shields.io/badge/Dependencies-standard%20library%20only-6A6A6A)
![Storage](https://img.shields.io/badge/Storage-JSONL%20%C3%97%203%20(%2Bmeta)-FF385C)
![Tests](https://img.shields.io/badge/tests-69%20passed-2EA44F)
![Bonus](https://img.shields.io/badge/Bonus-3%2F4-FF385C)

AI/SW 기초 · Python과 Git 심화

| 📗 내역 공책 | 📘 분류 공책 | 📙 예산 공책 |
|:---:|:---:|:---:|
| `transactions.jsonl`<br>언제·얼마·어디에 | `categories.jsonl`<br>food · transport · rent … | `budgets.jsonl`<br>2024-01 → 500000원 |

</div>

---

## 🧒 쉽게 말하면

> 책상 위에 **공책 세 권**이 있다. 📗 **내역 공책**에는 「1월 15일, 점심, 15000원」처럼 돈이 들어오고 나간 일을 한 줄씩 적고,
> 📘 **분류 공책**에는 쓸 수 있는 분류 이름(food, transport …)을, 📙 **예산 공책**에는 「1월엔 50만 원까지만 쓰자」를 적는다.
> 공책을 직접 펴는 사람은 **서랍 정리 담당자** 한 명뿐이다. 나는 창구 직원에게 말만 하고, 창구 직원은 규칙 담당에게 「이거 적어도 되나?」 묻고,
> 규칙 담당이 정리 담당자에게 「적어 줘」라고 시킨다. 이 프로그램은 그 사무실을 파이썬으로 만든 것이다.

| 사무실의 사람 | 이 프로그램의 파일 | 하는 일 |
|---|---|---|
| 🙋 창구 직원 | `budget_app/cli.py` | 명령을 알아듣고, 빠진 값을 물어보고, 결과를 보여 준다 |
| 🧑‍⚖️ 규칙 담당 | `budget_app/service.py` | 「없는 분류엔 못 적는다」「쓰는 분류는 못 지운다」 같은 규칙을 지킨다 |
| 🗄️ 서랍 정리 담당자 | `budget_app/repository.py` | 공책(파일)을 펴서 읽고 쓴다. 고쳐 쓸 땐 **새 종이에 깨끗이 옮겨 적은 뒤 한 번에 바꿔 끼운다** |
| 📐 양식지 | `budget_app/models.py` | 한 줄에 무엇을 어떤 모양으로 적는지(날짜는 YYYY-MM-DD, 금액은 양수 …) |
| 🖨️ 인쇄 담당 | `budget_app/views.py` | 표를 보기 좋게 줄 맞춰 찍는다 |
| 🛎️ 비상벨 | `budget_app/decorators.py` | 무슨 일이 터져도 「무엇이 잘못됐고 어떻게 고치나」 두 줄로 알려 준다 |

> [!TIP]
> **처음이면 [준비물](#-준비물) → [따라 하기](#-따라-하기) 두 절만 보면 된다.** 그 아래 1~14절은 과제 채점용 기록(요구사항별 구현·근거)이다.

## 📚 목차
- 처음 하는 사람: [쉽게 말하면](#-쉽게-말하면) · [준비물](#-준비물) · [따라 하기](#-따라-하기) · [명령 한눈에](#-명령-한눈에) · [용어 사전](#-용어-사전)
- 과제 기록: [1. 실행·입력](#1-실행-및-입력-방식) · [2. 모델](#2-데이터-모델) · [3. 저장](#3-저장-정책) · [4. add](#4-add거래-추가) · [5. list](#5-list목록-조회) · [6. update/delete](#6-updatedelete수정삭제) · [7. search](#7-search검색) · [8. summary](#8-summary월별-요약) · [9. budget](#9-budget예산) · [10. category](#10-category카테고리-관리) · [11. import/export](#11-importexport가져오기내보내기) · [12. 데코레이터](#12-데코레이터) · [13. 예외·종료 코드](#13-예외-처리-및-종료-코드) · [14. 모듈화](#14-모듈화구조화) · [보너스](#-보너스) · [테스트](#-테스트) · [설명](#-설명) · [파일 구성](#-파일-구성)

## 🧰 준비물
아무것도 몰라도 된다. 아래 세 가지만 있으면 된다.

| 필요한 것 | 어떻게 확인하나 | 없으면 |
|---|---|---|
| 💻 컴퓨터 1대 | Windows · macOS · Linux 아무거나 | — |
| ⌨️ 터미널(글자로 명령을 치는 창) | Windows: 시작 메뉴에서 `PowerShell` 검색 · macOS: `⌘ + Space` → `터미널` · Linux: `Ctrl + Alt + T` | 모든 컴퓨터에 이미 들어 있다 |
| 🐍 Python 3.10 이상 | 터미널에 `python3 --version`(Windows 는 `python --version`) → `Python 3.12.4` 처럼 **3.10 이상** 숫자가 나오면 OK | [python.org](https://www.python.org/downloads/) 에서 받아 설치. Windows 는 설치 첫 화면의 **「Add python.exe to PATH」를 꼭 체크** |

- 추가로 설치할 것(라이브러리)은 **없다**. `pip install` 을 한 번도 하지 않는다 — 파이썬에 처음부터 들어 있는 기능만 쓴다.
- 이 문서의 명령은 macOS·Linux 기준으로 `python3` 라고 썼다. **Windows 에서는 `python3` 대신 `python` 이라고 친다.**
- 실행하면 지금 폴더 안에 `data` 폴더가 생기고 거기에 가계부가 저장된다. 지우고 싶으면 그 폴더만 지우면 된다(16단계).

## 🚶 따라 하기
천천히 해도 15분이면 끝난다. 각 단계마다 **칠 것 → 👀 나와야 하는 화면 → 💬 무슨 뜻 → 🆘 안 되면** 순서로 적었다.
아래 화면은 전부 이 순서대로 **실제로 실행해서 받은 출력**이다.

1. **파일을 받는다.** GitHub 저장소 페이지에서 초록색 **[Code]** 버튼 → **[Download ZIP]** 을 누르고, 받은 ZIP 의 압축을 푼다.
   Git 을 쓸 줄 알면 `git clone <저장소 주소>` 도 된다. (지금은 GitHub 에 올리기 전 초안이라, 올린 뒤 이 자리에 주소가 들어간다.)
2. **터미널에서 그 폴더로 들어간다.** `cd ` 까지 치고(뒤에 빈칸 하나), 압축을 푼 폴더를 터미널 창으로 **끌어다 놓으면** 경로가 써진다. 그다음 Enter. 들어왔는지 파일 목록으로 확인한다.
   ```bash
   # 파일 목록 보기 (Windows PowerShell 에서도 ls 가 된다)
   ls
   ```
   👀 아래 네 이름이 보이면 성공이다.
   ```text
   budget_app
   examples
   README.md
   tests
   ```
   🆘 `budget_app` 이 안 보이면 한 단계 바깥이나 안쪽 폴더에 있는 것이다. 1단계에서 압축 푼 폴더를 다시 끌어다 놓는다.

3. **사용법을 본다.** 모든 명령은 `--help`(또는 `-help`)를 붙이면 사용법이 나온다.
   ```bash
   # 전체 명령 목록 (Windows 는 python -m budget_app --help)
   python3 -m budget_app --help
   ```
   👀 명령 11개가 나오면 성공이다(앞부분만 옮겼다).
   ```text
   usage: python3 -m budget_app [-h] [--data-dir DIR] [--verbose] <command> ...

   용돈 기입장 — 수입·지출을 JSONL 파일 3개(+번호표 1개)에 저장하는 콘솔 가계부

   positional arguments:
     <command>
       add                 거래 추가 (대화형: 날짜·타입·카테고리·금액·메모·태그를 차례로 묻는다)
       list                거래 목록 — 최신순 (파일을 뒤에서부터 스트리밍)
       search              거래 검색 — 조건을 모두 만족하는 거래를 최신순으로
   ```
   💬 `python3 -m budget_app` = 「`budget_app` 폴더를 프로그램으로 실행해 줘」. 그 뒤에 할 일(명령)을 붙인다.
   🆘 `No module named budget_app` 이 나오면 2단계 폴더가 아니다. `ls` 로 `budget_app` 이 보이는 곳에서 친다.

4. **처음 실행 — 공책 세 권이 생긴다.** 카테고리 목록을 본다.
   ```bash
   # 카테고리 목록 (첫 실행이면 저장 파일과 기본 카테고리를 만든다)
   python3 -m budget_app category list
   ```
   👀 처음 한 번만 `[안내]` 두 줄이 나온다.
   ```text
   [안내] 저장 파일을 새로 만들었습니다: data (transactions.jsonl, categories.jsonl, budgets.jsonl, meta.jsonl)
   [안내] 카테고리가 비어 있어 기본 카테고리를 만들었습니다: food, transport, rent, salary, etc
   - food
   - transport
   - rent
   - salary
   - etc
   ```
   💬 `data` 폴더에 공책 세 권(+번호표 한 장)이 생겼고, 분류 공책이 비어 있어서 기본 분류 5개를 적어 넣었다(안 A).

5. **카테고리를 하나 추가한다.** 아래를 치면 `카테고리명:` 이라고 묻는다. `hobby` 를 치고 Enter.
   ```bash
   # 카테고리 추가 — 이름을 물어본다
   python3 -m budget_app category add
   ```
   👀 이렇게 나오면 성공이다.
   ```text
   카테고리명: hobby
   [저장 완료] category=hobby
   ```
   🆘 `[오류] 이미 있는 카테고리입니다` 는 같은 이름이 벌써 있다는 뜻이다. 다른 이름으로 다시 한다.
   💬 원문 결과 예시는 여기서 `food` 를 추가하지만, 이 프로그램은 빈 카테고리 처리로 안 A(기본 카테고리 자동 생성)를 골라 `food` 가 이미 있다. 그래서 따라 하기에서는 `hobby` 를 쓴다.

6. **거래를 하나 적는다(대화형).** 아래를 치면 질문이 하나씩 나온다. 오른쪽 값을 차례로 치고 Enter.
   ```bash
   # 거래 추가 — 날짜·타입·카테고리·금액·메모·태그를 차례로 묻는다
   python3 -m budget_app add
   ```
   👀 마지막 줄에 id 가 나오면 성공이다(태그는 `meal` 을 쳤다).
   ```text
   날짜(YYYY-MM-DD): 2024-01-15
   타입(income/expense): expense
   카테고리: food
   금액(양수): 15000
   메모(선택): 점심
   태그(쉼표로 구분, 없으면 엔터): meal
   [저장 완료] id=TX-000001
   ```
   💬 `TX-000001` 이 이 거래의 번호표다. 나중에 고치거나 지울 때 이 번호로 찾는다.

7. **CSV 파일로 여러 건을 한 번에 넣는다.** 저장소에 들어 있는 예제 `examples/import.csv`(5건)를 가져온다.
   ```bash
   # CSV 가져오기 — 올바른 행만 등록한다
   python3 -m budget_app import --from examples/import.csv
   ```
   👀 이렇게 나오면 성공이다.
   ```text
   [완료] imported=5, skipped=0
   ```
   🆘 `[오류] 가져올 파일이 없습니다` 면 2단계 폴더가 아니다(`examples` 폴더가 보이는 곳에서 친다).

8. **목록을 최신순으로 3건만 본다.**
   ```bash
   # 최근 거래 3건 (날짜가 늦은 것부터)
   python3 -m budget_app list --limit 3
   ```
   👀 날짜가 **늦은 것부터** 나오면 성공이다.
   ```text
   TX-000006 | 2024-02-02 | expense | food       |      8000 | 떡볶이 #meal
   TX-000005 | 2024-01-20 | expense | food       |     30000 | 장보기 #meal #market
   TX-000001 | 2024-01-15 | expense | food       |     15000 | 점심 #meal
   ```
   💬 칸 순서는 `id | 날짜 | 타입 | 카테고리 | 금액 | 메모 #태그`. 6단계에서 먼저 적은 거래(1월 15일)라도 날짜가 늦은 2월 거래가 위에 온다.

9. **1월 예산을 정하고 월별 요약을 본다.**
   ```bash
   # 1월 예산 50만 원 저장 → 1월 요약
   python3 -m budget_app budget set --month 2024-01 --amount 500000
   python3 -m budget_app summary --month 2024-01 --top 3
   ```
   👀 과제 결과 예시와 **숫자까지 똑같이** 나온다.
   ```text
   [저장 완료] 2024-01 예산 500000원
   총 수입: 3000000원
   총 지출: 215000원
   잔액: 2785000원
   예산: 500000원 (사용률 43.0%)

   지출 TOP 3
   1) rent 150000원
   2) food 45000원
   3) transport 20000원
   ```
   💬 food 45000원 = 6단계 점심 15000 + 장보기 30000. 2월 떡볶이(8000)는 2월이라 빠졌다. 사용률 = 215000 ÷ 500000 = 43.0%.

10. **일부러 틀리게 적어 본다.** `python3 -m budget_app add` 를 치고 아래 왼쪽 「친 값」을 차례로 친다.

    | 질문 | 친 값 | 결과 |
    |---|---|---|
    | 날짜 | `2024-13-40` → `2024-01-16` | 13월은 없어서 다시 묻는다 |
    | 카테고리 | `game` → `hobby` | 없는 카테고리라 다시 묻는다 |
    | 금액 | `-500` → `5000` | 음수라 다시 묻는다 |
    | 메모 / 태그 | `만화책` / 그냥 Enter | 태그 없음 |

    👀 틀릴 때마다 `[오류]`(무엇이 틀렸나)와 `[힌트]`(어떻게 고치나)가 나오고 **같은 질문을 다시** 한다.
    ```text
    날짜(YYYY-MM-DD): 2024-13-40
    [오류] 날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).
    [힌트] 예: 2024-01-15
    날짜(YYYY-MM-DD): 2024-01-16
    타입(income/expense): expense
    카테고리: game
    [오류] 등록되지 않은 카테고리입니다: 'game'
    [힌트] 사용 가능: food, transport, rent, salary, etc, hobby · 새로 만들려면 category add
    카테고리: hobby
    금액(양수): -500
    [오류] 금액은 0보다 커야 합니다: -500
    [힌트] 양수만 입력 (예: 15000)
    금액(양수): 5000
    메모(선택): 만화책
    태그(쉼표로 구분, 없으면 엔터): 
    [저장 완료] id=TX-000007
    ```
    🆘 중간에 그만두고 싶으면 `Ctrl + C`. 오류 화면(Traceback) 없이 `[오류] 사용자가 입력을 중단했습니다` 를 보여 주고 끝난다.

11. **조건으로 찾는다.** 1월의 food 지출만, 그리고 메모에 「만화」가 들어간 것을 찾는다.
    ```bash
    # 검색 — 조건을 여러 개 주면 전부 맞는 것만
    python3 -m budget_app search --category food --from 2024-01-01 --to 2024-01-31
    python3 -m budget_app search -q 만화
    ```
    👀 이렇게 나오면 성공이다.
    ```text
    TX-000005 | 2024-01-20 | expense | food       |     30000 | 장보기 #meal #market
    TX-000001 | 2024-01-15 | expense | food       |     15000 | 점심 #meal
    TX-000007 | 2024-01-16 | expense | hobby      |      5000 | 만화책
    ```
    💬 `-q 만화` 처럼 **빼기 하나**(`-q`)로 써도, `--q` 처럼 둘로 써도 똑같이 알아듣는다.

12. **고치고 지운다.** 점심값을 18000원으로 고치고, 10단계에서 적은 만화책(TX-000007)을 지운다. 같은 번호를 한 번 더 지워 본다.
    ```bash
    # 수정은 옵션 방식: 바꿀 칸만 적는다
    python3 -m budget_app update --id TX-000001 --amount 18000 --memo "점심(곱빼기)"
    python3 -m budget_app delete --id TX-000007
    python3 -m budget_app delete --id TX-000007
    ```
    👀 고치기 전·후가 나오고, 두 번째 삭제는 「없는 데이터」라고 알려 준다.
    ```text
    [수정 완료] id=TX-000001
      전: TX-000001 | 2024-01-15 | expense | food       |     15000 | 점심 #meal
      후: TX-000001 | 2024-01-15 | expense | food       |     18000 | 점심(곱빼기) #meal
    [삭제 완료] id=TX-000007
      TX-000007 | 2024-01-16 | expense | hobby      |      5000 | 만화책
    [오류] 없는 데이터입니다: id=TX-000007
    [힌트] list 또는 search 로 id 를 확인하세요
    ```

13. **쓰고 있는 카테고리는 못 지운다.**
    ```bash
    # food 를 쓰는 거래가 있으니 막힌다
    python3 -m budget_app category remove --name food
    ```
    👀 막히고, 대신 어떻게 하면 되는지 힌트가 나온다.
    ```text
    [오류] 사용 중인 카테고리는 삭제할 수 없습니다: food (거래 3건)
    [힌트] --replace <다른 카테고리> 를 주면 거래 3건을 옮긴 뒤 삭제합니다
    ```
    💬 정말 지우려면 `--replace etc` 처럼 옮겨 갈 카테고리를 같이 준다. 거래 3건이 etc 로 바뀐 뒤 food 가 지워진다.

14. **1월 거래를 CSV 로 내보낸다.** 엑셀에서 열 수 있는 파일이 생긴다.
    ```bash
    # 내보내기 — 기간(--month 또는 --from/--to)을 꼭 줘야 한다
    python3 -m budget_app export --out export.csv --month 2024-01
    ```
    👀 이렇게 나오고 `export.csv` 가 생기면 성공이다.
    ```text
    [완료] export.csv (5 records)
    ```
    <details><summary>export.csv 내용 보기</summary>

    파일을 열면 이렇게 들어 있다(12단계에서 고친 18000원이 반영됐다).
    ```text
    date,type,category,amount,memo,tags
    2024-01-01,expense,rent,150000,1월 월세,
    2024-01-12,expense,transport,20000,교통카드 충전,commute
    2024-01-14,income,salary,3000000,1월 용돈,
    2024-01-15,expense,food,18000,점심(곱빼기),meal
    2024-01-20,expense,food,30000,장보기,"meal,market"
    ```
    </details>

    🆘 기간을 빼먹으면 `[오류] export 에는 기간 조건이 꼭 필요합니다.` 가 나온다.

15. **백업을 만든다(보너스).**
    ```bash
    # 지금 공책 세 권(+번호표)을 통째로 복사해 둔다
    python3 -m budget_app backup
    ```
    👀 시각이 들어간 폴더 이름이 나오면 성공이다(숫자는 실행한 시각이라 다르다).
    ```text
    [완료] 백업 data/backups/20261021-210838 (4 files: budgets.jsonl, categories.jsonl, meta.jsonl, transactions.jsonl)
    ```

16. **끝! 정리한다.** 연습한 가계부를 지우려면 `data` 폴더와 `export.csv` 를 지운다.
    ```bash
    # 연습 데이터 지우기 (Windows PowerShell: Remove-Item -Recurse data, export.csv)
    rm -rf data export.csv
    ```
    다른 폴더에 따로 가계부를 두고 싶으면 명령마다 `--data-dir 폴더이름` 을 붙인다(예: `python3 -m budget_app list --data-dir my-money`).

## 🧾 명령 한눈에

모든 옵션은 `--이름` 과 `-이름` 두 모양을 다 받는다(예: `--month 2024-01` = `-month 2024-01`). 아래 표는 `python3 -m budget_app` 뒤에 붙이는 부분이다.

| 하고 싶은 일 | 명령 | 입력 방식 |
|---|---|---|
| 거래 추가 | `add` | 대화형(질문에 답하기) |
| 최근 목록 | `list [--limit N]` (기본 10건) | 옵션 |
| 검색 | `search [--from D] [--to D] [--category C] [--type T] [--q WORD] [--tag TAG] [--limit N]` | 옵션 |
| 수정 | `update --id TX-… [--date] [--type] [--category] [--amount] [--memo] [--tags]` | 옵션(안 A로 고정) |
| 삭제 | `delete --id TX-…` | 옵션 |
| 월별 요약 | `summary --month YYYY-MM [--top N]` (기본 3) | 옵션 |
| 예산 | `budget set --month YYYY-MM --amount N` · `budget show [--month YYYY-MM]` | 옵션 |
| 카테고리 | `category add [--name N]` · `category list` · `category remove [--name N] [--replace NEW]` | 이름이 없으면 대화형 |
| CSV 가져오기 | `import --from 파일.csv` | 옵션 |
| CSV 내보내기 | `export --out 파일.csv (--month YYYY-MM \| --from D --to D)` | 옵션 |
| 백업(보너스) | `backup` | — |
| 공통 | `--data-dir DIR`(저장 폴더, 기본 `./data`) · `--verbose`(실행 로그) · `--help`/`-help` | 명령 앞·뒤 어디든 |

---

# 📋 과제 기록

원문 「기능 요구 사항」 번호를 그대로 절 번호로 썼다. 원문은 11번 뒤에 번호가 다시 1부터 시작해서(데코레이터·예외·모듈화), 여기서는 이어서 **12·13·14** 로 붙였다.

```mermaid
flowchart LR
    U["🙋 사용자<br/>python3 -m budget_app …"] --> C["cli.py<br/>명령 해석·질문·출력"]
    C -->|"@handle_errors<br/>@log_execution"| S["service.py<br/>BudgetService<br/>업무 규칙"]
    S --> R["repository.py<br/>Storage · TransactionRepository<br/>CategoryStore · BudgetStore"]
    R --> F[("data/<br/>transactions.jsonl<br/>categories.jsonl<br/>budgets.jsonl<br/>meta.jsonl")]
    M["models.py<br/>Transaction · Budget · Category<br/>검증 함수 · AppError"] -.-> C & S & R
    V["views.py<br/>표 정렬 포매터"] -.-> C
```

## 1. 실행 및 입력 방식
> 🧒 「`python3 -m budget_app` + 할 일 + 옵션」 한 줄이 기본이고, `add` 처럼 적을 게 많은 일은 질문을 하나씩 던진다.

- 실행: `python3 -m budget_app <command> [options]` — `budget_app/__main__.py` 가 `cli.main()` 의 반환값을 종료 코드로 넘긴다.
- **모든 명령에 `--help`·`-help`·`-h`**: `cli.Parser` 가 모든 하위 파서에 세 모양을 한 번에 단다. 테스트 `HelpAndUsageTest.test_every_command_has_help_in_both_forms` 가 최상위 + 하위 명령 16개 × 3모양을 전부 실행해 확인한다.
- **대화형 기본**: `add` 는 `input()` 으로 6개 필드를 차례로 묻는다(`cli.ask`). `category add/remove` 도 `--name` 이 없으면 묻는다.
- **옵션 방식**: 원문이 허용한 `search`·`list`·`summary`·`export`·`import`·`delete` 와 `update`(안 A) 는 옵션으로 받는다.

> [!NOTE]
> **옵션 표기 해석.** 원문은 「옵션 표기는 리눅스 표준인 `-`로 통일」이라 하면서 예시는 `-limit`·`-month` 와 `--to`·`--month` 를 섞어 쓴다.
> 문서를 옮기는 과정에서 `--` 가 `-` 로 바뀐 것으로 보고, **두 모양을 모두 받도록** 했다. `cli.opt("month")` 가 `("--month", "-month")` 두 이름을 한 옵션에 붙인다.
> 그래서 `summary --month 2024-01` 과 `summary -month 2024-01` 이 똑같이 동작한다(테스트가 둘 다 실행한다). 줄임말 추측(`--mon`)은 `allow_abbrev=False` 로 막아 오타가 다른 옵션으로 해석되지 않게 했다.

## 2. 데이터 모델
> 🧒 거래 한 줄에 무엇을 적는지 「양식지」를 정했다. 양식에 안 맞으면 공책에 적기 전에 돌려보낸다.

- `models.Transaction` — `@dataclass(frozen=True)`, 필드 `id`(TX-000001 꼴, 유일) · `type`(income/expense) · `date`(YYYY-MM-DD) · `amount`(양의 정수) · `category` · `memo`(선택) · `tags`(선택, 목록).
- 클래스는 2개를 훨씬 넘는다: 모델 `Transaction`·`Budget`·`Category`·`MonthlySummary`, 저장소 `JsonlFile`·`TransactionRepository`·`CategoryStore`·`BudgetStore`·`MetaStore`·`Storage`, 서비스 `BudgetService`·`TxFilter`·`ImportResult`, CLI `Parser`, 오류 `AppError` 계열 5개.
- 입력 검증은 `models.parse_*` 함수 한곳에 모았다. 대화형은 **재입력 요구**, 옵션·CSV 는 **오류 메시지**로 처리한다.

| 잘못된 입력 | 검사 함수 | 메시지 |
|---|---|---|
| `2024-13-40`, `2024/01/01`, `2024-02-30` | `parse_date` (정규식 + 실제 달력 확인) | `날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).` |
| `0`, `-500`, `abc` | `parse_amount` | `금액은 0보다 커야 합니다` / `금액은 정수여야 합니다` |
| `spend` | `parse_type` | `허용되지 않은 타입입니다` |
| `game`(미등록) | `BudgetService.require_category` | `등록되지 않은 카테고리입니다` + 사용 가능 목록 |

## 3. 저장 정책
> 🧒 공책은 세 권(+번호표 한 장)이고, 고칠 때는 **새 종이에 처음부터 옮겨 적은 다음 한 번에 바꿔 끼운다.** 옮겨 적다 정전이 나도 옛 공책은 멀쩡하다.

- **포맷: JSONL**(한 줄 = JSON 객체 하나). 한 줄씩 읽을 수 있어서 스트리밍에 맞다.
- **저장 위치**: 기본 `./data`(명령을 실행한 폴더 기준), `--data-dir DIR` 로 바꾼다. 명령 앞에 써도 뒤에 써도 된다.

| 파일 | 한 줄 예 | 내용 |
|---|---|---|
| `transactions.jsonl` | `{"id":"TX-000001","type":"expense","date":"2024-01-15","amount":15000,"category":"food","memo":"점심","tags":["meal"]}` | 거래. **(날짜, id) 오름차순을 항상 유지** |
| `categories.jsonl` | `{"name":"food"}` | 카테고리 |
| `budgets.jsonl` | `{"month":"2024-01","amount":500000}` | 월 예산(월마다 1줄, 다시 set 하면 덮어씀) |
| `meta.jsonl` | `{"key":"last_id","value":7}` | 마지막으로 준 번호. 지운 번호를 다시 쓰지 않으려고 둔 4번째 파일 |

- **초기 실행**: 파일이 없으면 자동으로 만들고 `[안내] 저장 파일을 새로 만들었습니다` 를 stderr 로 알린다(`Storage.initialize`).
- **빈 카테고리 → 안 A(기본 카테고리 자동 생성)로 고정**: `categories.jsonl` 에 한 줄도 없으면 `food, transport, rent, salary, etc` 를 넣고 안내한다. 카테고리를 전부 지워도 다음 실행에 다시 생긴다(`test_remove_all_then_defaults_come_back`).
- **원자적 쓰기**: 모든 쓰기는 `repository.atomic_write_lines` 하나를 거친다 — 같은 폴더의 임시 파일에 쓰고 → `flush`+`fsync` → `os.replace` 로 교체. 쓰는 도중 예외가 나면 임시 파일만 지우고 원래 파일은 그대로다(`AtomicWriteTest.test_crash_during_write_keeps_original`).
- `add` 도 끝에 덧붙이기(append) 대신 같은 방식으로 다시 쓴다. 정렬 위치에 끼워 넣어야 하고, 반쯤 쓴 줄이 남을 위험도 없어진다. 대가는 추가 1건마다 파일을 한 번 훑는 것(O(n))인데, 한 줄씩 흘려 쓰므로 메모리는 늘지 않는다.

## 4. add(거래 추가)
> 🧒 질문 6개에 답하면 한 줄이 적히고 번호표를 받는다. 틀리게 답하면 그 질문만 다시 묻는다.

- `cli.cmd_add` → `ask(질문, 검사함수)` 를 6번. 검사함수가 `AppError` 를 던지면 `[오류]`/`[힌트]` 를 찍고 같은 질문을 반복한다(따라 하기 10단계).
- 카테고리 질문의 검사함수는 `service.require_category` — 등록 목록에 없으면 힌트에 사용 가능 목록과 `category add` 를 보여 준다.
- 저장 후 `[저장 완료] id=TX-000012` 모양으로 id 를 출력한다. id 는 `max(번호표, 파일 안 최대 번호) + 1` 이라 번호표가 지워져도 겹치지 않는다.
- 입력을 파이프로 넣으면(테스트·자동화) 친 값이 화면에 안 보이므로 `ask` 가 그 값을 대신 찍는다. 그래서 테스트 출력이 사람이 친 화면과 같다.

## 5. list(목록 조회)
> 🧒 공책을 **마지막 장부터 거꾸로** 한 줄씩 읽는다. 공책이 날짜순으로 적혀 있으니 거꾸로 읽으면 그게 바로 최신순이다.

**「최신순」과 「전체를 한 번에 읽지 않기」가 부딪히는 문제를 이렇게 풀었다.** 최신순으로 줄 세우려면 보통 전부 읽어서 정렬해야 한다. 그러면 스트리밍이 아니다.

1. **파일을 항상 날짜순으로 저장한다.** `TransactionRepository.insert_many` 가 새 거래를 정렬 위치에 끼워 넣는다(병합 정렬의 「병합」처럼 옛 파일을 한 줄씩 흘리며 끼움). 날짜를 바꾸는 `update` 도 지우고 제자리에 다시 끼운다.
2. **뒤에서부터 읽는다.** `repository.iter_lines_reversed` 가 파일 끝에서 64KB 블록씩 앞으로 읽고 줄바꿈으로 잘라 한 줄씩 `yield` 한다. 메모리에는 블록 1개 + 덜 끝난 줄 1개만 있다. UTF-8 에서 줄바꿈 바이트는 한글의 일부가 될 수 없으므로 블록 경계가 한글 중간에 걸려도 안 깨진다(블록 1바이트까지 테스트).
3. **필요한 만큼만 꺼낸다.** `service.latest` 는 `itertools.islice(…, limit)` 라서 3건을 꺼내면 제너레이터가 거기서 멈추고 파일도 더 읽지 않는다.

```mermaid
flowchart RL
    subgraph F["transactions.jsonl (날짜 오름차순)"]
        direction TB
        L1["2024-01-01 rent"] --- L2["2024-01-12 transport"] --- L3["…"] --- L4["2024-01-20 food"] --- L5["2024-02-02 food"]
    end
    L5 -->|"① 끝 블록부터 읽기"| G["iter_lines_reversed<br/>(yield 한 줄씩)"]
    G -->|"② islice(limit=3)"| O["화면: 02-02 → 01-20 → 01-15"]
```

실행 증거(테스트 `StreamingTest`, 10만 건 · 약 18MB 파일):
- 최신 5건을 꺼낼 때 실제로 읽은 바이트 수 ≤ 8KB(블록 4KB 두 개) — 파일 전체를 읽지 않았다.
- 10만 건을 끝까지 거꾸로 훑어도 메모리 최고치가 파일 크기의 1/10 보다 작다(`tracemalloc`).

- `--limit N` 기본값 10, 1 미만·숫자 아님은 오류. 한 건도 없으면 `데이터 없음`.

## 6. update/delete(수정/삭제)
> 🧒 번호표(id)로 한 줄을 찾아 고치거나 지운다. 없는 번호면 「없는 데이터」라고 말해 준다.

- **update 는 안 A(옵션 방식)로 고정**: `update --id <id> [--date ...] [--type ...] [--category ...] [--amount ...] [--memo ...] [--tags ...]`. 준 옵션만 바뀌고 나머지는 그대로다. `--memo ""`·`--tags ""` 는 비운다. 아무 필드도 없으면 `[오류] 바꿀 필드가 없습니다.`
- 수정 전·후 줄을 같이 보여 준다(따라 하기 12단계). 값 검증은 add 와 같은 `parse_*` 를 쓴다.
- **delete**: `delete --id <id>`. 없는 id 는 `[오류] 없는 데이터입니다: id=TX-000099` + `[힌트] list 또는 search 로 id 를 확인하세요`, 종료 코드 1.
- 안정성: 두 명령 모두 `TransactionRepository.replace` → 옛 파일을 한 줄씩 읽으며 임시 파일에 새로 쓰고 `os.replace`. 검증에 실패하면 파일을 열지도 않는다(`test_failed_update_does_not_touch_file` 이 바이트 단위로 확인). id 는 소문자(`tx-000002`)로 줘도 된다.

## 7. search(검색)
> 🧒 「1월에, food 로, 메모에 '점심'이 들어간」처럼 체를 여러 개 겹쳐서 거른다. 결과는 역시 최신순.

| 옵션 | 뜻 | 예 |
|---|---|---|
| `--from D` / `--to D` | 이 날짜부터 / 까지(둘 다 포함) | `--from 2024-01-01 --to 2024-01-31` |
| `--category C` | 카테고리가 정확히 C | `--category food` |
| `--type T` | income 또는 expense | `--type income` |
| `--q WORD` | 메모에 WORD 가 들어감(대소문자 무시) | `-q 만화` |
| `--tag TAG` | 태그 목록에 TAG 가 있음 | `--tag meal` |
| `--limit N` | 최대 N 건(생략 = 전부) | `--limit 5` |

- 조건은 전부 AND. 조건 객체 `service.TxFilter.matches` 하나를 search 와 export 가 같이 쓴다.
- 스트리밍 유지: `service.search` 는 `(tx for tx in iter_newest_first() if flt.matches(tx))` — 거꾸로 읽는 제너레이터 위에 거르는 제너레이터를 한 겹 더 씌운 것이다. 한 건씩 출력되므로 결과가 많아도 메모리가 늘지 않는다.
- `--from` 이 `--to` 보다 늦으면 `[오류] 기간이 거꾸로입니다`.

## 8. summary(월별 요약)
> 🧒 그 달 공책 장만 넘겨 보며 들어온 돈·나간 돈을 더하고, 어디에 제일 많이 썼는지 순위를 매긴다.

- `summary --month YYYY-MM [--top N]`(기본 3). 출력 항목: 총 수입, 총 지출, 잔액(총수입−총지출), 지출 TOP N(`1) rent 150000원` 꼴, 금액이 같으면 이름순).
- 계산은 `service.summary` — 앞에서부터 한 줄씩 읽다가 **그 달을 지나면 멈춘다**(파일이 날짜순이라 가능). 결과는 `models.MonthlySummary` dataclass, 모양은 `views.format_summary`.
- 따라 하기 9단계 출력이 원문 결과 예시(총 지출 215000원 · 사용률 43.0% · rent/food/transport)와 같다. 테스트 `test_summary_matches_mission_example` 가 출력 전체를 문자열로 비교한다.
- **데이터가 없는 달**은 `2024-03: 데이터 없음` 을 출력한다.

## 9. budget(예산)
> 🧒 「이번 달엔 얼마까지」를 예산 공책에 적어 두면, 요약할 때 「얼마나 썼나(%)」와 「넘었나」를 같이 알려 준다.

- `budget set --month 2024-01 --amount 500000` → `[저장 완료] 2024-01 예산 500000원`. 같은 달을 다시 set 하면 덮어쓴다. `budgets.jsonl` 에 영구 저장.
- `summary` 에 예산이 있으면 `예산: 500000원 (사용률 43.0%)` 줄이 붙고, 넘으면 경고 줄이 하나 더 붙는다. 테스트에서 예산 200000원으로 실행한 실제 출력:

  예산을 넘긴 달의 요약은 이렇게 나온다.
  ```text
  예산: 200000원 (사용률 107.5%)
  [경고] 예산을 15000원 초과했습니다!
  ```
- `budget show [--month]` 는 저장된 예산마다 실제 지출과 사용률을 한 줄로 보여 준다(넘었으면 `[경고] 초과`).

## 10. category(카테고리 관리)
> 🧒 분류 공책에 이름을 더하고, 보고, 지운다. 그 분류를 쓰는 거래가 남아 있으면 그냥은 못 지운다.

- `category add`(이름을 물어봄, `--name` 으로 바로 줄 수도 있음) → `[저장 완료] category=hobby`. 이름 규칙: 글자·숫자·`_`·`-` 1~20자(공백·쉼표 불가 — CSV 와 태그 구분자와 섞이지 않게). 중복은 오류.
- `category list` → `- food` 꼴 목록.
- `category remove --name food`:
  - 쓰는 거래가 **없으면** 바로 삭제.
  - 쓰는 거래가 **있으면 삭제를 막고**, `--replace NEW` 를 주면 **대체 카테고리로 옮긴 뒤** 삭제한다(원문의 두 방법을 모두 제공).

  쓰는 거래가 있을 때 `--replace` 로 옮기면 이렇게 나온다(테스트 `test_remove_in_use_is_blocked_then_replaced` 의 실행값).
  ```text
  [변경] 거래 1건의 카테고리 food → etc
  [삭제 완료] category=food
  ```

## 11. import/export(가져오기/내보내기)
> 🧒 엑셀로 열 수 있는 CSV 파일에서 거래를 한꺼번에 넣거나(import), 기간을 정해 꺼낸다(export).

**CSV 스키마(고정)** — UTF-8, 첫 줄은 헤더. import 와 export 가 같은 열을 쓰므로 내보낸 파일을 그대로 다시 가져올 수 있다(`test_round_trip`).

| column | required | 설명 |
|---|---|---|
| `date` | Y | YYYY-MM-DD |
| `type` | Y | income / expense |
| `category` | Y | 등록된 카테고리 |
| `amount` | Y | 양수 정수 |
| `memo` | N | 문자열 |
| `tags` | N | 쉼표(,) 구분 문자열 — 쉼표가 들어가므로 CSV 에서는 `"meal,market"` 처럼 따옴표로 감싼다 |

- `import --from <csv>`: 행마다 검증해 **올바른 행만 등록**하고, 틀린 행은 `[건너뜀] 3행: 날짜 형식이 …` 처럼 이유를 stderr 에 적고 넘어간다. 끝에 `[완료] imported=N, skipped=M`. id 는 새로 발급한다.
  - 엑셀이 붙이는 BOM 이 있어도 읽는다(`utf-8-sig`). 필수 열이 없거나 UTF-8 이 아니거나 파일이 없으면 하나도 넣지 않고 오류로 끝낸다(종료 코드 1).
- `export --out <csv>` + **`--month YYYY-MM` 또는 `--from D --to D` 중 하나 이상 필수**. 날짜순으로 쓰고, 출력 파일도 임시 파일 → `os.replace` 로 만든다.

틀린 행이 섞인 예제 `examples/import-bad.csv` 를 넣으면 실제로 이렇게 나온다(6행 중 2행만 등록).

```text
[건너뜀] 3행: 날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).
[건너뜀] 4행: 허용되지 않은 타입입니다: 'spend'
[건너뜀] 5행: 등록되지 않은 카테고리 'game'
[건너뜀] 6행: 금액은 0보다 커야 합니다: -7000
[완료] imported=2, skipped=4
```

## 12. 데코레이터
> 🧒 모든 명령에 똑같이 필요한 「사고 수습」과 「시간 기록」을 명령마다 쓰지 않고, 명령 위에 **스티커처럼 한 줄** 붙였다.

`budget_app/decorators.py` 에 두 개를 만들고 실제로 붙였다.

| 데코레이터 | 붙인 곳 | 하는 일 |
|---|---|---|
| `@handle_errors` | `cli.main` (모든 명령의 입구) | `AppError`·`OSError`·`EOFError`·`KeyboardInterrupt`·그 밖의 예외 → `[오류] 원인` + `[힌트] 해결` + 종료 코드. 스택트레이스를 절대 찍지 않는다 |
| `@log_execution(name)` | `cmd_add`·`cmd_list`·… 명령 함수 14개 전부 | 시작·끝·걸린 시간(ms)·종료 코드를 로그로. `--verbose` 일 때만 화면에 보인다 |

`--verbose` 를 붙여 실행하면 데코레이터가 남긴 로그가 보인다(시간은 실행마다 다르다).

```text
$ python3 -m budget_app list --limit 1 --verbose
[로그] 명령 list 시작
TX-000006 | 2024-02-02 | expense | food       |      8000 | 떡볶이 #meal
[로그] 명령 list 끝 (rc=0, 0.1ms)
```

덕분에 명령 함수 안에는 `try/except` 도, 시간 재는 코드도 없다. 예를 들어 삭제 명령 전체가 이것이다.

```python
@log_execution("delete")
def cmd_delete(service: BudgetService, args: argparse.Namespace) -> int:
    removed = service.delete_transaction(args.id)
    print(f"[삭제 완료] id={removed.id}")
    print(f"  {format_transaction(removed)}")
    return 0
```

## 13. 예외 처리 및 종료 코드
> 🧒 무슨 일이 터져도 빨간 글씨 덩어리(스택트레이스) 대신 「무엇이 / 어떻게」 두 줄만 보여 주고, 실패했다는 표시(0 아닌 숫자)를 남긴다.

| 상황 | 예 | 종료 코드 |
|---|---|---|
| 정상 | 모든 성공, `--help` | 0 |
| 입력·데이터 오류 | 없는 id, 사용 중 카테고리 삭제, export 기간 누락, 손상된 저장 파일, EOF | 1 |
| 명령·옵션을 잘못 씀 | 없는 명령, 모르는 옵션, 필수 옵션 누락, 명령 없이 실행 | 2 |
| Ctrl+C | 대화형 입력 중 중단 | 130 |

- 오류 클래스: `AppError(message, hint)` 를 부모로 `ValidationError`·`NotFoundError`·`StorageError`(1)·`UsageError`(2). 서비스·저장소는 이걸 던지기만 하고, 출력은 `handle_errors` 한 곳이 한다.
- argparse 가 원래 영어 오류를 찍고 바로 끝내는 것을 `cli.Parser.error` 에서 `UsageError` 로 바꿔 같은 모양(`[오류] 옵션 오류: 알 수 없는 인자입니다 (…)` / `[힌트] … --help`)으로 낸다.
- 저장 파일이 손으로 고치다 깨졌으면 `[오류] 저장 파일이 손상되었습니다: data/transactions.jsonl (…)` + `[힌트] backup 폴더의 사본으로 되돌리거나 …`.
- 모든 오류 테스트가 `"Traceback" not in stderr` 와 종료 코드를 같이 확인한다.

## 14. 모듈화(구조화)
> 🧒 한 사람이 다 하지 않고 창구·규칙·서랍·양식·인쇄·비상벨로 일을 나눴다. 한 사람을 바꿔도 다른 사람은 그대로다.

| 모듈 | 계층 | 책임 | 모르는 것 |
|---|---|---|---|
| `cli.py` | CLI | 명령 해석, 질문(`input`), 출력(`print`) | 파일 형식 |
| `service.py` | 서비스 | 업무 규칙(카테고리 등록 확인, 사용 중 삭제 막기, export 기간 필수, 요약 계산) | 화면 모양 |
| `repository.py` | 저장소 | JSONL 스트리밍 읽기, 원자적 쓰기, 정렬 유지, 백업 | 업무 규칙, 화면 |
| `models.py` | 모델 | dataclass, 검증 함수, 오류 클래스 | 파일·화면 전부 |
| `views.py` | 표시 | 줄 맞춤 포매터 | 계산 |
| `decorators.py` | 공통 관심사 | 예외 → 메시지·종료 코드, 실행 로그 | 개별 명령 내용 |

의존 방향은 한쪽뿐이다: `cli → service → repository → models`. 예를 들어 저장 형식을 CSV 로 바꾸려면 `repository.py` 만 고치면 된다.

## 🎁 보너스

| # | 보너스 | 했나 | 근거 |
|---|---|---|---|
| 1 | 백업 기능 | ✅ | `backup` → `data/backups/YYYYMMDD-HHMMSS/` 에 4개 파일 복사. 같은 초에 두 번 하면 `-2` 를 붙여 덮어쓰지 않는다(`BackupTest`). 복구는 그 폴더의 파일을 `data/` 로 복사하면 된다 |
| 2 | 반복 내역 기능 | ❌ 안 함 | — |
| 3 | 출력 포맷 테이블 정렬 | ✅ | `views.py` 로 포매터를 분리. 한글을 2칸으로 세는 `display_width`(표준 `unicodedata`)로 카테고리 칸을 맞추고 금액은 오른쪽 정렬 |
| 4 | 저장 원자성 강화 | ✅ | add·update·delete·category·budget·import 의 모든 쓰기와 export 파일이 임시 파일 → `fsync` → `os.replace`(3절) |

## 🧪 테스트

표준 `unittest` 만 쓴다. 테스트마다 새 임시 폴더를 `--data-dir` 로 주고 `python3 -m budget_app` 을 실제로 실행한다(대화형 입력은 stdin 으로 넣는다).

```bash
# 저장소 폴더에서 전체 테스트 실행
python3 -m unittest
```

👀 마지막 줄이 `OK` 면 전부 통과다.

```text
.....................................................................
----------------------------------------------------------------------
Ran 69 tests in 16.023s

OK
```

| 파일 | 확인하는 것 |
|---|---|
| `tests/test_core.py` | 첫 실행 초기화, add(원문 예시 화면 그대로·재입력·EOF), list(최신순·limit·`-limit`), category(추가·중복·사용 중 삭제 차단·대체), 최상위·하위 명령 17개 `--help`/`-help`/`-h`, 사용법 오류 종료 코드 2 |
| `tests/test_edit_search.py` | update(일부 필드·날짜 바꾸면 순서 유지·비우기·오류 7종·실패 시 파일 불변), delete(없는 id), id 재사용 안 함, search 조건 6종·AND·최신순 |
| `tests/test_summary_budget.py` | summary 가 원문 예시와 글자까지 같음, 예산 초과 경고, 같은 달 덮어쓰기·영구 저장, 데이터 없음 |
| `tests/test_import_export.py` | import 정상·틀린 행 건너뜀·BOM·필수 열 누락·UTF-8 아님, export 월/기간·기간 필수, 왕복(export → import), backup |
| `tests/test_storage.py` | 역방향 읽기(블록 1바이트·한글 경계), 10만 건에서 끝 블록만 읽기·메모리 상한, 쓰기 중 예외 시 원본 보존, 손상 파일 메시지, 데코레이터 종료 코드·로그 |

## 📝 설명

원문 「과제 목표」 다섯 가지를 이 코드로 답한다.

| 과제 목표 | 설명 (이 저장소의 실제 예) |
|---|---|
| 파일 기반 저장으로 영구 저장하고 CRUD/검색/요약/입출력 구현 | 프로그램이 끝나도 `data/*.jsonl` 에 남는다. Create=`add`·`import`, Read=`list`·`search`, Update=`update`, Delete=`delete`, 요약=`summary`, 입출력=`import`/`export`. JSONL 은 한 줄이 한 건이라 한 줄씩 읽고(스트리밍) 사람이 열어 봐도 읽힌다. 고칠 때는 임시 파일 + `os.replace` 로 「다 쓰거나, 하나도 안 쓰거나」를 보장한다 |
| 클래스/모듈로 구조화하고 각 계층의 책임 설명 | 모델(`models.py`: 무엇이 올바른 데이터인가) → 저장소(`repository.py`: 어떻게 파일에 두나) → 서비스(`service.py`: 무엇을 해도 되나) → CLI(`cli.py`: 사람에게 어떻게 묻고 보여 주나). 예: 「사용 중 카테고리 삭제 금지」는 `BudgetService.remove_category` 에만 있고, CLI 는 그 결과를 찍기만 한다. 그래서 규칙을 바꿔도 화면 코드는 그대로다(14절 표) |
| `yield` 제너레이터로 대용량 파일을 스트리밍 처리하는 이유와 동작 | 제너레이터는 값을 **요청받을 때 하나씩** 만든다. `iter_lines_reversed` 는 블록을 읽어 줄을 하나 `yield` 하고 거기서 멈춰 있다가, 다음 값을 달라고 하면 이어서 읽는다. 그래서 `list --limit 3` 은 파일 끝 블록만 읽고 끝난다 — 10만 건 파일에서 8KB 만 읽은 것을 테스트로 확인했다. 전부 `list` 로 올리면 파일 크기만큼 메모리가 들고, 파일이 메모리보다 크면 아예 못 연다 |
| 데코레이터로 공통 관심사를 분리한 구조와 이유 | 예외 처리·로그·시간 측정은 모든 명령에 똑같이 필요하다. 명령마다 `try/except` 와 `time.perf_counter()` 를 쓰면 14번 반복되고, 한 곳만 빠뜨려도 그 명령만 스택트레이스를 낸다. `@handle_errors` 를 입구(`main`) 한 곳에, `@log_execution` 을 명령마다 한 줄 붙이면 규칙이 한곳에 모이고 명령 함수는 「할 일」만 남는다(12절의 `cmd_delete` 6줄) |
| 타입 힌트로 입출력 계약을 명확히 했을 때의 이점 | `def search(self, flt: TxFilter, limit: int \| None = None) -> Iterator[Transaction]` 한 줄만 봐도 「조건 객체를 주면 거래를 하나씩 내주는 제너레이터를 돌려준다, limit 은 없어도 된다」를 안다. `MonthlySummary.usage_rate -> float \| None` 은 「예산이 없으면 None」이라는 약속이라, 쓰는 쪽(`views.format_budget_usage`)이 None 확인을 빠뜨리지 않게 된다. `parse_amount(text: str \| int) -> int` 는 문자열이 들어가도 나올 땐 반드시 int 라는 계약이다. 편집기·검사기(pyright 등)가 이 계약으로 실수를 실행 전에 찾아 준다 |

## 📖 용어 사전
쉬운 말 순서로 적었다. 모르는 말이 나오면 여기서 찾는다.

- **터미널**: 마우스 대신 글자로 컴퓨터에 일을 시키는 창. 명령을 치고 Enter 를 누르면 실행된다.
- **명령 / 옵션**: `list --limit 3` 에서 `list` 가 명령(할 일), `--limit 3` 이 옵션(어떻게 할지). 옵션은 `-limit 3` 처럼 빼기 하나로 써도 된다.
- **`python3 -m budget_app`**: 「budget_app 폴더를 프로그램으로 실행해 줘」. Windows 는 `python -m budget_app`.
- **대화형 입력**: 프로그램이 질문하고 내가 답을 치는 방식(`add`).
- **거래(transaction)**: 돈이 들어오거나(income, 수입) 나간(expense, 지출) 일 한 건.
- **카테고리**: 거래의 분류 이름(food, transport …). 미리 등록한 것만 쓸 수 있다.
- **id(번호표)**: 거래마다 붙는 고유 번호 `TX-000001`. 지운 번호는 다시 쓰지 않는다.
- **예산 / 사용률**: 한 달에 쓰기로 정한 돈 / 그중 실제로 쓴 비율(지출 ÷ 예산 × 100).
- **JSON / JSONL**: 데이터를 `{"이름": 값}` 꼴 글자로 적는 형식 / 그런 줄을 한 줄에 하나씩 적은 파일. 공책 한 줄 = 거래 한 건.
- **CSV**: 쉼표로 칸을 나눈 표 파일. 엑셀로 열 수 있다.
- **UTF-8 / BOM**: 한글을 글자 코드로 저장하는 표준 방식 / 엑셀이 파일 맨 앞에 몰래 붙이는 표식(있어도 읽는다).
- **스트리밍**: 파일을 통째로 올리지 않고 한 줄씩 흘려 보내며 처리하는 것. 수도꼭지처럼 필요한 만큼만 받는다.
- **제너레이터 / `yield`**: 값을 하나 내주고 멈췄다가, 다음 값을 달라고 하면 이어서 만드는 함수 / 그 「하나 내주기」 문법.
- **원자적 교체(`os.replace`)**: 새 파일을 다 쓴 뒤 옛 파일과 **한 번에** 바꿔치기. 도중에 꺼져도 반쯤 쓴 파일이 남지 않는다.
- **임시 파일**: 바꿔치기 전에 잠깐 쓰는 숨은 파일(`.transactions.jsonl.xxxx.tmp`). 끝나면 사라진다.
- **dataclass**: 필드 이름만 적으면 생성자 등을 파이썬이 만들어 주는 「양식지」 클래스.
- **타입 힌트**: `amount: int` 처럼 「여기엔 이런 값이 온다」고 적어 둔 약속. 실행에는 영향이 없고 사람과 도구가 읽는다.
- **데코레이터**: 함수 위에 `@이름` 한 줄로 붙여 앞뒤에 공통 동작을 끼워 넣는 장치. 스티커처럼 붙였다 뗄 수 있다.
- **예외 / 스택트레이스**: 실행 중 생긴 문제 / 그 문제가 어디서 났는지 줄줄이 찍은 개발자용 기록. 이 프로그램은 대신 `[오류]`/`[힌트]` 를 보여 준다.
- **종료 코드(exit code)**: 프로그램이 끝나며 남기는 숫자. 0 = 성공, 그 밖 = 실패. 다른 프로그램이 이 숫자로 성공 여부를 안다.
- **stdout / stderr**: 결과를 내보내는 통로 / 안내·오류를 내보내는 통로. 화면에는 둘 다 보인다.
- **계층(레이어)**: 일을 층으로 나눈 것. CLI → 서비스 → 저장소 → 모델 순서로 위층이 아래층에만 부탁한다.
- **백업**: 지금 파일을 다른 곳에 복사해 두는 것. 잘못 고쳤을 때 되돌릴 수 있다.
- **`Ctrl + C`**: 실행 중인 프로그램을 멈추는 단축키.

## 📁 파일 구성

저장소에 들어 있는 파일은 이렇다(`data/` 와 `export.csv` 는 실행하면 생기고 git 에는 올리지 않는다).

```text
.
├── budget_app/
│   ├── __init__.py      # 패키지 소개 · 버전
│   ├── __main__.py      # python3 -m budget_app 진입점
│   ├── cli.py           # CLI 계층: argparse(--x/-x 두 모양), 대화형 질문, 출력
│   ├── service.py       # 서비스 계층: BudgetService, TxFilter, CSV import/export
│   ├── repository.py    # 저장소 계층: JSONL 스트리밍·역방향 읽기·원자적 쓰기·백업
│   ├── models.py        # 모델: dataclass 4개, 검증 함수, 오류 클래스
│   ├── views.py         # 표 정렬 포매터(한글 폭 계산)
│   └── decorators.py    # @handle_errors, @log_execution
├── examples/
│   ├── import.csv       # 따라 하기 7단계용 5건
│   └── import-bad.csv   # 틀린 행이 섞인 예(11절)
├── tests/               # unittest 5개 파일
└── README.md
```
