import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from gtm_agent.entities import sync_entities
from gtm_agent.qualification import qualify
from gtm_agent.storage import open_database
from gtm_agent.tender import import_tender


class QualificationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = self.enterContext(open_database(Path(directory.name) / "test.sqlite", "synthetic"))
        fixture = Path(__file__).resolve().parents[1] / "datasets/fixtures/tender.synthetic.jsonl"
        import_tender(self.db, Namespace(input=fixture, kind="synthetic", keyword_file=None))
        sync_entities(self.db, Namespace(kind="synthetic"))

    def test_missing_dimensions_are_unknown(self):
        report = qualify(self.db, Namespace(kind="synthetic", lead_id=1, mention=None, review=None))
        self.assertEqual(report["service_matches"], {"ai_training": ["AI 培训"]})
        self.assertEqual(report["score_range"], [35, 95])
        self.assertIsNone(report["score_out_of_100"])
        self.assertIsNone(report["dimensions"]["urgency"]["points"])

    def test_awardee_is_unconfirmed_even_with_project_award(self):
        mention = self.db.execute("SELECT mention_id FROM lead_enterprises WHERE role = 'awardee'").fetchone()[0]
        report = qualify(self.db, Namespace(kind="synthetic", lead_id=2, mention=mention, review=None))
        self.assertEqual(report["awardee_classification"]["classification"], "unconfirmed")
        self.assertIsNone(report["dimensions"]["budget"]["points"])
        self.assertEqual(report["score_range"], [0, 100])
