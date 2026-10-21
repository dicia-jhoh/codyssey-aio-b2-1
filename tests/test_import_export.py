"""import · export · backup."""

from __future__ import annotations

import csv
import json

from tests.helpers import ROOT, CliTestCase

EXAMPLE = str(ROOT / "examples" / "import.csv")
EXAMPLE_BAD = str(ROOT / "examples" / "import-bad.csv")


class ImportExportTest(CliTestCase):
    def test_import_example(self) -> None:
        self.assertEqual(self.ok("import", "--from", EXAMPLE), "[완료] imported=5, skipped=0\n")
        first = self.ok("list", "--limit", "1")
        self.assertTrue(first.startswith("TX-000005 | 2024-02-02 | expense | food"), first)

    def test_import_skips_bad_rows_with_reasons(self) -> None:
        result = self.run_app("import", "-from", EXAMPLE_BAD)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "[완료] imported=2, skipped=4\n")
        for reason in ("3행: 날짜 형식", "4행: 허용되지 않은 타입", "5행: 등록되지 않은 카테고리 'game'",
                       "6행: 금액은 0보다 커야"):
            self.assertIn(f"[건너뜀] {reason}", result.stderr)

    def test_import_bom_and_missing_columns(self) -> None:
        bom = self.tmp / "bom.csv"
        bom.write_text("date,type,category,amount\n2024-01-01,income,salary,10\n", encoding="utf-8-sig")
        self.assertIn("imported=1", self.ok("import", "--from", str(bom)))
        bad = self.tmp / "bad.csv"
        bad.write_text("day,kind,amount\n2024-01-01,income,10\n", encoding="utf-8")
        self.assertIn("필수 열이 없습니다: date, type, category", self.err("import", "--from", str(bad)).stderr)

    def test_import_missing_file_and_non_utf8(self) -> None:
        self.assertIn("가져올 파일이 없습니다", self.err("import", "--from", "nope.csv").stderr)
        cp949 = self.tmp / "cp949.csv"
        cp949.write_bytes("date,type,category,amount,memo\n2024-01-01,expense,food,1,점심\n".encode("cp949"))
        self.assertIn("UTF-8", self.err("import", "--from", str(cp949)).stderr)
        self.err("import", code=2)  # --from 빠짐

    def test_export_month_and_range(self) -> None:
        self.ok("import", "--from", EXAMPLE)
        out = self.tmp / "export.csv"
        self.assertEqual(self.ok("export", "--out", str(out), "--month", "2024-01"),
                         f"[완료] {out} (4 records)\n")
        with out.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.reader(fh))
        self.assertEqual(rows[0], ["date", "type", "category", "amount", "memo", "tags"])
        self.assertEqual(rows[4], ["2024-01-20", "expense", "food", "30000", "장보기", "meal,market"])
        self.assertIn("(3 records)", self.ok("export", "-out", str(out), "-from", "2024-01-14", "-to", "2024-02-28"))

    def test_export_requires_period(self) -> None:
        result = self.err("export", "--out", str(self.tmp / "x.csv"))
        self.assertIn("기간 조건이 꼭 필요", result.stderr)
        self.assertFalse((self.tmp / "x.csv").exists())

    def test_round_trip(self) -> None:
        self.ok("import", "--from", EXAMPLE)
        out = self.tmp / "all.csv"
        self.ok("export", "--out", str(out), "--from", "2000-01-01", "--to", "2099-12-31")
        other = self.tmp / "other"
        result = self.run_app("import", "--from", str(out), data_dir=other)
        self.assertIn("imported=5, skipped=0", result.stdout)

        def strip_ids(path):  # id 만 빼면 두 저장소 내용이 같아야 한다
            return [{k: v for k, v in json.loads(line).items() if k != "id"}
                    for line in path.read_text(encoding="utf-8").splitlines()]

        self.assertEqual(strip_ids(self.data_dir / "transactions.jsonl"),
                         strip_ids(other / "transactions.jsonl"))


class BackupTest(CliTestCase):
    def test_backup_copies_data_files(self) -> None:
        self.add("2024-01-15", "expense", "food", "15000")
        out = self.ok("backup")
        self.assertTrue(out.startswith("[완료] 백업 "), out)
        folders = list((self.data_dir / "backups").iterdir())
        self.assertEqual(len(folders), 1)
        self.assertRegex(folders[0].name, r"^\d{8}-\d{6}")
        names = sorted(p.name for p in folders[0].iterdir())
        self.assertEqual(names, ["budgets.jsonl", "categories.jsonl", "meta.jsonl", "transactions.jsonl"])
        self.assertEqual((folders[0] / "transactions.jsonl").read_bytes(),
                         (self.data_dir / "transactions.jsonl").read_bytes())
        self.ok("backup")  # 같은 초에 두 번 해도 덮어쓰지 않는다
        self.assertEqual(len(list((self.data_dir / "backups").iterdir())), 2)
