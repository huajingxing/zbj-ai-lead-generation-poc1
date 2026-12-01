import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from gtm_agent.storage import open_database
from gtm_agent.tender import import_tender, parse_notice


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "datasets/fixtures/tender.synthetic.jsonl"


class TenderTests(unittest.TestCase):
    def test_two_awardees_and_unknown_award_date(self):
        award = json.loads(FIXTURE.read_text(encoding="utf-8").splitlines()[1])
        lead, detail, parties = parse_notice(award, "synthetic", ["ai 培训"])
        self.assertEqual(len(parties["awardee"]), 2)
        self.assertEqual(parties["purchaser"], ["示例甲教育有限公司"])
        self.assertEqual(parties["agency"], ["示例采购代理有限公司"])
        self.assertEqual(detail["award_amount"], "48000.0")
        self.assertIsNone(detail["awarded_at"])
        self.assertIsNone(lead["budget_min"])
        self.assertEqual(json.loads(detail["keywords"]), ["ai 培训"])

    def test_upsert_keeps_notices_and_groups_project(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tender.sqlite"
            args = Namespace(input=FIXTURE, kind="synthetic", keyword_file=ROOT / "config/tender_keywords.yaml")
            with open_database(path, "synthetic") as connection:
                for _ in range(2):
                    self.assertEqual(import_tender(connection, args)["unique_notices_imported"], 2)
                result = connection.execute("SELECT count(DISTINCT project_group), count(*) FROM tender_projects")
                self.assertEqual(tuple(result.fetchone()), (1, 2))
                self.assertEqual(connection.execute("SELECT count(*) FROM evidence").fetchone()[0], 2)
                self.assertEqual(connection.execute("SELECT count(*) FROM tender_parties").fetchone()[0], 6)

    def test_reject_unapproved_labels_and_mixed_notice_type(self):
        tender, award = map(json.loads, FIXTURE.read_text(encoding="utf-8").splitlines())
        with self.assertRaises(ValueError):
            parse_notice({**tender, "excerpt": tender["excerpt"] + "\n联系人：示例"}, "synthetic")
        with self.assertRaises(ValueError):
            parse_notice({**award, "notice_type": "tender"}, "synthetic")
