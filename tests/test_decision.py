import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from gtm_agent.decision import import_decision, mapped_role, show_decision
from gtm_agent.entities import sync_entities
from gtm_agent.storage import open_database, save_lead
from gtm_agent.zbj import parse_zbj


class DecisionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "decision.jsonl"
        self.db = self.enterContext(open_database(Path(folder.name) / "test.sqlite", "synthetic"))
        row = {"kind": "synthetic", "title": "模拟需要", "url": "https://www.zbj.com/xq/syntheticA.html",
               "employer": "示例企业"}
        save_lead(self.db, parse_zbj(row, "synthetic"), row)
        sync_entities(self.db, Namespace(kind="synthetic"))
        self.entity = self.db.execute("SELECT enterprise_id FROM enterprises").fetchone()[0]

    def test_public_roles_and_contact_intent(self):
        args = Namespace(kind="synthetic", enterprise_id=self.entity, input=self.path)
        url = "https://example.gov.cn/example"
        rows = [{"position": "技术总监"}, {"official_url": url, "purpose": "public_information"}]
        self.path.write_text("\n".join(json.dumps({
            **row, "enterprise_id": self.entity, "kind": "synthetic", "source_url": url,
        }) for row in rows), encoding="utf-8")
        self.assertEqual(import_decision(self.db, args)["recorded"], 2)
        result = show_decision(self.db, args)
        self.assertEqual(result["positions"][0]["decision_role"], "technical_evaluator")
        self.assertEqual(result["positions"][0]["decision_claim"], "inference")
        self.assertEqual(result["contacts"][0]["purpose"], "public_information")
        self.assertIn("final_approval", result["unconfirmed_functions"])

    def test_unknown_role_or_private_field(self):
        self.assertEqual(mapped_role("模拟职位"), "unknown")
        self.assertEqual(mapped_role("招投标管理中心"), "procurement_contact")
        self.path.write_text(json.dumps({
            "kind": "synthetic", "enterprise_id": self.entity, "position": "技术总监",
            "source_url": "https://example.gov.cn/example", "person_name": "example",
        }), encoding="utf-8")
        with self.assertRaises(ValueError):
            import_decision(self.db, Namespace(kind="synthetic", input=self.path))
