import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from gtm_agent.outreach import record_outreach, review_drafts, show_history
from gtm_agent.storage import open_database, save_lead
from gtm_agent.zbj import parse_zbj


class OutreachTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "event.jsonl"
        self.db = self.enterContext(open_database(Path(directory.name) / "db.sqlite", "synthetic"))
        row = {"kind": "synthetic", "title": "模拟需要", "url": "https://www.zbj.com/xq/syntheticA.html"}
        lead_id = save_lead(self.db, parse_zbj(row, "synthetic"), row)
        self.args = Namespace(kind="synthetic", input=self.path, lead_id=lead_id)
        self.review = {"lead_id": lead_id, "channel": "platform_inbox", "body": "模拟草稿",
                       "decision": "approved", "reviewer": "test"}
        self.event = {"event_type": "sent", "channel": "platform_inbox", "content": "模拟草稿",
                      "operator": "test", "human_confirmed": True, "occurred_at": "2026-11-20T10:00:00+08:00"}

    def put(self, row):
        self.path.write_text(json.dumps({"kind": "synthetic", **row}), encoding="utf-8")

    def test_approval_body_channel_and_reply_validation(self):
        self.put(self.review)
        approved = review_drafts(self.db, self.args)["approval_ids"][0]
        event = {**self.event, "approval_id": approved}
        for modified in ({"content": "new"}, {"channel": "official_business_email"},
                         {"human_confirmed": False}, {"event_type": "reply"}):
            self.put({**event, **modified})
            with self.assertRaises(ValueError):
                record_outreach(self.db, self.args)
        self.put(event)
        self.assertEqual(record_outreach(self.db, self.args)["recorded_events"], 1)
        self.assertEqual(record_outreach(self.db, self.args)["recorded_events"], 0)
        self.put({**event, "event_type": "reply", "content": "模拟答复"})
        self.assertEqual(record_outreach(self.db, self.args)["recorded_events"], 1)
        self.assertEqual(len(show_history(self.db, self.args)["events"]), 2)

    def test_rejected_draft_cannot_record_send(self):
        self.put({**self.review, "decision": "rejected"})
        approval_id = review_drafts(self.db, self.args)["approval_ids"][0]
        self.put({**self.event, "approval_id": approval_id})
        with self.assertRaises(ValueError):
            record_outreach(self.db, self.args)
