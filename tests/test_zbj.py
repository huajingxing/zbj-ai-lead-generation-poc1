import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from gtm_agent.cli import main
from gtm_agent.records import budget, published_at
from gtm_agent.storage import open_database, save_lead
from gtm_agent.zbj import parse_zbj


FIXTURE = Path(__file__).resolve().parents[1] / "datasets/fixtures/zbj.synthetic.jsonl"


class ZbjTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "test.sqlite"
        self.row = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_date_and_budget(self):
        self.assertEqual(budget("￥1.5万至20,000元"), ("15000.0", "20000"))
        self.assertEqual(budget("待服务商报价"), (None, None))
        self.assertEqual(published_at("2026年9月8日 13:40"), "2026-09-08T13:40:00")
        with self.assertRaises(ValueError):
            published_at("昨天")

    def test_canonical_record_and_evidence(self):
        with open_database(self.db, "synthetic") as db:
            original = parse_zbj(self.row, "synthetic")
            first = save_lead(db, original, self.row)
            edited = {**self.row, "title": "模拟更新", "url": original["url"] + "?track=abc"}
            alternate = parse_zbj(edited, "synthetic")
            self.assertEqual(first, save_lead(db, alternate, edited))
            save_lead(db, alternate, edited)
            self.assertEqual(db.execute("SELECT count(*) FROM leads").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM evidence").fetchone()[0], 2)

    def test_input_guards(self):
        with self.assertRaises(ValueError):
            parse_zbj({**self.row, "url": "https://zbj.com.example/xq/fake.html"}, "synthetic")
        with self.assertRaises(ValueError):
            parse_zbj({**self.row, "kind": "observed"}, "observed")
        with self.assertRaises(ValueError):
            parse_zbj({**self.row, "private_phone": "test"}, "synthetic")

    def test_cli_and_dataset_isolation(self):
        base = ["--db", str(self.db), "--kind", "synthetic"]
        with contextlib.redirect_stdout(io.StringIO()) as output:
            main([*base, "import-zbj", str(FIXTURE)])
            output.truncate(0)
            output.seek(0)
            main([*base, "search", "--keyword", "rag", "--keyword", "不相关"])
        results = json.loads(output.getvalue())
        self.assertEqual(results["leads"][0]["matched_keywords"], ["rag"])
        with self.assertRaisesRegex(ValueError, "synthetic"):
            with open_database(self.db, "observed"):
                pass
