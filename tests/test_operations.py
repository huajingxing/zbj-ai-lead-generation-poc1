import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from gtm_agent.operations import import_costs, show_metrics
from gtm_agent.storage import open_database


class OperationsTests(unittest.TestCase):
    def test_costs_preserve_unknown_and_deduplicate_run(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            data = path / "costs.jsonl"
            data.write_text(json.dumps({
                "kind": "synthetic", "run_id": "simulation-1", "channel": "zbj",
                "input_tokens": 200, "api_cost": "0", "labor_minutes": "12.5",
            }), encoding="utf-8")
            args = Namespace(kind="synthetic", input=data)
            with open_database(path / "db.sqlite", "synthetic") as db:
                import_costs(db, args)
                import_costs(db, args)
                report = show_metrics(db, args)["channels"]["zbj"]
        self.assertEqual(report["cost"]["events"], 1)
        self.assertEqual(report["cost"]["input_tokens"]["known_total"], 200)
        self.assertEqual(report["cost"]["output_tokens"], {"known_total": None, "missing_events": 1})
        self.assertEqual(report["cost"]["api_cost"]["known_total"], "0")
        self.assertIsNone(report["reply_rate"])
        self.assertIsNone(report["recorded_cost_per_lead_cny"])
