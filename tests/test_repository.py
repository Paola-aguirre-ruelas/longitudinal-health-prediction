"""Checks on the repository itself: synthetic output stays apart from the released empirical tables, the report keeps
the released values, and no data file is present. Uses the released tables only."""
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "results" / "authorised"
FILES = [p for p in ROOT.rglob("*") if p.is_file() and not {".git", ".venv", "output", "__pycache__"} & set(p.relative_to(ROOT).parts)]


def rows(name):
    with (A / name).open(newline="") as fh:
        return list(csv.DictReader(fh))


class Repository(unittest.TestCase):
    def test_released_tables_are_byte_identical_to_their_recorded_hash(self):
        rec = dict(reversed(line.split("  ")) for line in (A / "SHA256SUMS.txt").read_text().splitlines())
        self.assertEqual(set(rec), {p.name for p in A.glob("*.csv")})
        for name, h in rec.items():
            self.assertEqual(hashlib.sha256((A / name).read_bytes()).hexdigest(), h)

    def test_only_authorised_tables(self):
        self.assertFalse([p.name for p in A.glob("*.csv") if re.match(r"table[67]", p.name)])

    def test_report_body_is_preserved(self):
        t = (ROOT / "SCIENTIFIC_REPORT.md").read_text()
        body = t.split("<!-- REPORT v0.2 BEGIN -->\n")[1].split("\n<!-- REPORT v0.2 END -->")[0]
        self.assertEqual(hashlib.sha256(body.encode()).hexdigest(), "98a773d244871cbb4057e595fba57e07dd2ee0da427f7c3b654905d22627281e")

    def test_every_delta_in_the_report_is_a_released_value(self):
        t = (ROOT / "SCIENTIFIC_REPORT.md").read_text().replace("−", "-")
        for n in ("table2a_primary.csv", "table3_sensitivity.csv", "table4_secondary_endpoints.csv"):
            for r in rows(n):
                self.assertIn(r["delta_brier"], t)

    def test_readme_numbers_are_released_values(self):
        t = (ROOT / "README.md").read_text().replace("−", "-")
        released = " ".join(p.read_text() for p in A.glob("*.csv"))
        for v in re.findall(r"-?0\.\d{3,4}", t):
            self.assertIn(v, released + " 0.002")

    def test_no_data_files_or_private_paths(self):
        bad = {".dta", ".sav", ".por", ".xpt", ".parquet", ".pkl", ".npy", ".npz", ".rds", ".zip", ".h5"}
        for p in FILES:
            self.assertNotIn(p.suffix, bad)
            if p.suffix in {".py", ".md", ".csv", ".txt", ".toml", ".cff", ".svg"}:
                self.assertIsNone(re.search(r"/Users/[a-z]|[\w.]+@[\w]+\.com", p.read_text()), p)

    def test_synthetic_code_reads_no_released_result(self):
        for p in (ROOT / "demo").glob("*.py"):
            self.assertNotRegex(p.read_text(), r"results|authorised")
        self.assertNotRegex((ROOT / "figures" / "make_figures.py").read_text(), r"synthetic|run_demo")

    def test_demo_runs_and_labels_its_output(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            code = ("import sys,json;sys.path[:0]=sys.argv[1:3];import run_demo;"
                    "r=run_demo.run(250,3,4,500,50);json.dump(r,open(sys.argv[3],'w'))")
            subprocess.run([sys.executable, "-B", "-c", code, str(ROOT / "src"), str(ROOT / "demo"), tmp + "/r.json"], check=True)
            r = json.loads(Path(tmp, "r.json").read_text())
        self.assertIn("NOT A SWAN RESULT", r["label"])
        self.assertEqual(r["endpoints"]["B"]["status"], "ok")


if __name__ == "__main__":
    unittest.main()
