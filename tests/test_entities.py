import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from gtm_agent.entities import credit_code, export_data, reconcile, sync_entities
from gtm_agent.storage import open_database, save_lead
from gtm_agent.tender import import_tender
from gtm_agent.zbj import parse_zbj


class EntityTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.args = Namespace(kind="synthetic", input=self.folder / "links.jsonl")
        self.db = self.enterContext(open_database(self.folder / "test.sqlite", "synthetic"))
        self.row = {
            "kind": "synthetic", "url": "https://m.zbj.com/xq/syntheticA.html",
            "title": "模拟商机", "employer": "示例甲教育有限公司",
        }
        save_lead(self.db, parse_zbj(self.row, "synthetic"), self.row)
        fixture = Path(__file__).resolve().parents[1] / "datasets/fixtures/tender.synthetic.jsonl"
        import_tender(self.db, Namespace(kind="synthetic", input=fixture, keyword_file=None))

    def test_names_across_sources_require_reviewed_link(self):
        self.assertEqual(sync_entities(self.db, self.args)["mentions"], 7)
        report = export_data(self.db, self.args)
        mentions = [row for row in report["lead_enterprises"] if row["source_name"] == self.row["employer"]]
        self.assertEqual(len({row["enterprise_id"] for row in mentions}), 2)
        ids = [row["mention_id"] for row in mentions]
        self.args.input.write_text(json.dumps({
            "kind": "synthetic", "mention_ids": ids, "enterprise_name": self.row["employer"],
            "registry_id": "synthetic-company-1", "source_url": "https://example.gov.cn/synthetic/org",
        }), encoding="utf-8")
        self.assertEqual(reconcile(self.db, self.args)["reviewed_links"], 3)
        report = export_data(self.db, self.args)
        linked = [row for row in report["lead_enterprises"] if row["mention_id"] in ids]
        self.assertEqual(len({row["enterprise_id"] for row in linked}), 1)
        self.assertEqual(len(report["identity_evidence"]), 3)
        self.assertEqual(len(report["evidence"]), 3)

    def test_credit_checksum(self):
        self.assertEqual(credit_code("000000000000000000"), "000000000000000000")
        with self.assertRaises(ValueError):
            credit_code("000000000000000001")

    def test_corrected_awardee_is_retained_as_historical(self):
        sync_entities(self.db, self.args)
        self.db.execute(
            "UPDATE tender_parties SET name=? WHERE role='awardee' AND name=?",
            ("更正公司", "示例乙教育有限公司"),
        )
        self.assertEqual(sync_entities(self.db, self.args)["mentions"], 7)
        roles = export_data(self.db, self.args)["lead_enterprises"]
        actual = {row["source_name"]: row["is_current"] for row in roles if row["role"] == "awardee"}
        self.assertEqual(actual, {"示例乙教育有限公司": 0, "更正公司": 1, "示例丙技术有限公司": 1})
