"""Exercise both channels through the CLI using synthetic fixtures only."""

import contextlib
import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from gtm_agent.cli import main


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "datasets" / "fixtures"


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.db = self.path / "workflow.sqlite"

    def invoke(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            main(["--db", str(self.db), "--kind", "synthetic", *map(str, args)])
        return json.loads(output.getvalue())

    def test_two_source_workflow(self):
        for _ in range(2):
            self.invoke("import-zbj", FIXTURES / "zbj.synthetic.jsonl")
            self.invoke("import-tender", FIXTURES / "tender.synthetic.jsonl", "--keyword-file",
                        ROOT / "config" / "tender_keywords.yaml")
        data = self.invoke("export")
        self.assertEqual(len(data["leads"]), 3)
        self.assertEqual(len(data["evidence"]), 3)
        awardee = next(row for row in data["lead_enterprises"] if row["role"] == "awardee")
        result = self.invoke("solution", awardee["lead_id"], "--mention", awardee["mention_id"])
        self.assertEqual(result["status"], "pending_review")
        self.assertEqual(self.invoke("outreach-history", awardee["lead_id"])["events"], [])
        stats = self.invoke("metrics")["channels"]
        self.assertEqual(stats["tender"]["organizations_by_role"]["awardee"], 2)
        self.assertEqual(stats["tender"]["sent"], 0)
        with contextlib.closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_invalid_batch_rolls_back(self):
        valid = (FIXTURES / "zbj.synthetic.jsonl").read_text(encoding="utf-8")
        sample = self.path / "invalid.jsonl"
        sample.write_text(valid + "{}\n", encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as process:
                self.invoke("import-zbj", sample)
        self.assertEqual(process.exception.code, 2)
        self.assertEqual(self.invoke("export")["leads"], [])
