import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from gtm_agent.entities import sync_entities
from gtm_agent.solution import generate_solution
from gtm_agent.storage import open_database
from gtm_agent.tender import import_tender


class SolutionTests(unittest.TestCase):
    def test_awardee_draft_preserves_project_role(self):
        with tempfile.TemporaryDirectory() as folder:
            fixture = Path(__file__).resolve().parents[1] / "datasets/fixtures/tender.synthetic.jsonl"
            with open_database(Path(folder) / "test.sqlite", "synthetic") as db:
                import_tender(db, Namespace(kind="synthetic", input=fixture, keyword_file=None))
                sync_entities(db, Namespace(kind="synthetic"))
                mention = db.execute("SELECT mention_id FROM lead_enterprises WHERE role='awardee'").fetchone()[0]
                result = generate_solution(db, Namespace(kind="synthetic", lead_id=2, mention=mention, review=None))
        self.assertEqual(result["status"], "pending_review")
        self.assertIn("项目承接角色", result["draft"])
        self.assertEqual(result["pilot_options"], [])
        self.assertTrue(result["source_context"][0]["source_url"])
