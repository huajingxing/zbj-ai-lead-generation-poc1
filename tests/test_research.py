import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from gtm_agent.entities import sync_entities
from gtm_agent.qichacha import adapt_authorized_export
from gtm_agent.research import dossier, import_research
from gtm_agent.storage import open_database
from gtm_agent.tender import import_tender


class ResearchTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "research.jsonl"
        self.connection = self.enterContext(open_database(Path(directory.name) / "db.sqlite", "synthetic"))
        fixture = Path(__file__).resolve().parents[1] / "datasets/fixtures/tender.synthetic.jsonl"
        import_tender(self.connection, Namespace(input=fixture, kind="synthetic", keyword_file=None))
        sync_entities(self.connection, Namespace(kind="synthetic"))
        self.purchaser = self.connection.execute(
            "SELECT enterprise_id FROM lead_enterprises WHERE role = 'purchaser' LIMIT 1"
        ).fetchone()[0]
        self.awardee = self.connection.execute(
            "SELECT enterprise_id FROM lead_enterprises WHERE role = 'awardee' LIMIT 1"
        ).fetchone()[0]

    def test_dossier_separates_facts_roles_and_gaps(self):
        rows = [
            {"field": "main_business", "value": "模拟培训", "claim_type": "fact"},
            {"field": "ai_signal", "value": "模拟推测", "claim_type": "inference"},
        ]
        self.path.write_text("\n".join(json.dumps({
            **row, "kind": "synthetic", "enterprise_id": self.awardee,
            "source_url": "https://example.gov.cn/synthetic/org",
        }) for row in rows), encoding="utf-8")
        args = Namespace(input=self.path, kind="synthetic")
        self.assertEqual(import_research(self.connection, args)["stored"], 2)
        self.assertEqual(import_research(self.connection, args)["stored"], 0)
        report = dossier(self.connection, "synthetic", self.awardee)
        self.assertEqual(report["notices"][0]["role"], "awardee")
        self.assertIn("ai_signal", report["unknown_fields"])
        self.assertEqual(report["evidence_coverage"]["fact_fields"], 1)
        self.assertEqual(dossier(self.connection, "synthetic", self.purchaser)["findings"], [])

    def test_qichacha_file_boundary(self):
        row = {"kind": "observed", "usage_verified": True, "enterprise_id": self.awardee,
               "source_url": "https://www.qcc.com/firm/sample.html", "data": {"industry": "example"}}
        self.assertEqual(adapt_authorized_export(row, "observed")[0]["field"], "industry")
        with self.assertRaises(ValueError):
            adapt_authorized_export({**row, "usage_verified": False}, "observed")
        with self.assertRaises(ValueError):
            adapt_authorized_export({**row, "data": {"private_phone": "example"}}, "observed")
