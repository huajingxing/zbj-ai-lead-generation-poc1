"""Approval records and manually attested external activity. No sending transport."""

from datetime import UTC, datetime

from .entities import stable_id, sync_entities
from .records import read_jsonl, required, verified_input
from .storage import now


_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS approvals (
        approval_id TEXT PRIMARY KEY,
        lead_id INTEGER NOT NULL REFERENCES leads(lead_id),
        mention_id TEXT REFERENCES lead_enterprises(mention_id),
        channel TEXT NOT NULL,
        body TEXT NOT NULL,
        decision TEXT NOT NULL CHECK (decision IN ('approved', 'rejected')),
        reviewer TEXT NOT NULL,
        recorded_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS outreach_events (
        event_id TEXT PRIMARY KEY,
        approval_id TEXT NOT NULL REFERENCES approvals(approval_id),
        event_type TEXT NOT NULL CHECK (event_type IN ('sent', 'reply')),
        operator TEXT NOT NULL,
        occurred_at TEXT NOT NULL,
        content TEXT NOT NULL,
        next_action TEXT,
        recorded_at TEXT NOT NULL
    )""",
    """CREATE UNIQUE INDEX IF NOT EXISTS one_send_per_approval
    ON outreach_events(approval_id) WHERE event_type = 'sent'""",
)


def ensure_outreach_schema(connection):
    for statement in _SCHEMA:
        connection.execute(statement)


def review_drafts(connection, args):
    sync_entities(connection, args)
    ensure_outreach_schema(connection)
    identifiers = []
    for row in read_jsonl(args.input):
        verified_input(row, args.kind, {"lead_id", "mention_id", "channel", "body", "decision", "reviewer"})
        lead = row.get("lead_id")
        if type(lead) is not int or not connection.execute("SELECT 1 FROM leads WHERE lead_id=?", (lead,)).fetchone():
            raise ValueError("Review requires a known lead ID")
        mention = row.get("mention_id")
        if mention is not None and not connection.execute(
            "SELECT 1 FROM lead_enterprises WHERE lead_id=? AND mention_id=? AND is_current=1", (lead, mention)
        ).fetchone():
            raise ValueError("Mention must belong to this lead")
        channel = required(row, "channel")
        if channel not in {"platform_inbox", "official_business_form", "official_business_email"}:
            raise ValueError("Unsupported outreach channel")
        reviewer = required(row, "reviewer")
        body = required(row, "body")
        decision = required(row, "decision")
        if decision not in {"approved", "rejected"}:
            raise ValueError("Review decision must be approved or rejected")
        approval = stable_id("approval", str(lead), mention or "", channel, body, decision, reviewer)
        connection.execute(
            "INSERT OR IGNORE INTO approvals VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (approval, lead, mention, channel, body, decision, reviewer, now()),
        )
        identifiers.append(approval)
    return {"kind": args.kind, "approval_ids": identifiers}


def record_outreach(connection, args):
    sync_entities(connection, args)
    ensure_outreach_schema(connection)
    count = 0
    for row in read_jsonl(args.input):
        allowed = {"approval_id", "channel", "event_type", "operator", "occurred_at", "content", "next_action",
                   "human_confirmed"}
        verified_input(row, args.kind, allowed)
        if row.get("human_confirmed") is not True:
            raise ValueError("A human must confirm the external event before recording it")
        approval_id = required(row, "approval_id")
        approval = connection.execute("SELECT * FROM approvals WHERE approval_id=?", (approval_id,)).fetchone()
        if not approval or approval["decision"] != "approved":
            raise ValueError("An approved draft is required")
        if required(row, "channel") != approval["channel"]:
            raise ValueError("The channel differs from the approved channel")
        event_type = required(row, "event_type")
        content = required(row, "content")
        operator = required(row, "operator")
        next_action = row.get("next_action")
        if next_action is not None and not isinstance(next_action, str):
            raise ValueError("next_action must be text")
        timestamp = datetime.fromisoformat(required(row, "occurred_at"))
        if timestamp.utcoffset() is None:
            raise ValueError("Use an explicit timezone offset")
        timestamp = timestamp.astimezone(UTC)
        if timestamp > datetime.now(UTC):
            raise ValueError("Cannot record a future event as already completed")
        if args.kind == "observed" and timestamp < datetime.fromisoformat(approval["recorded_at"]):
            raise ValueError("Observed events must occur after approval")
        if event_type not in {"sent", "reply"}:
            raise ValueError("Unsupported event type")
        if event_type == "sent" and content != approval["body"]:
            raise ValueError("The sent body differs from the approved draft")
        prior = connection.execute(
            "SELECT occurred_at FROM outreach_events WHERE approval_id=? AND event_type='sent'", (approval_id,)
        ).fetchone()
        iso_timestamp = timestamp.isoformat(timespec="microseconds")
        if event_type == "reply" and (not prior or timestamp < datetime.fromisoformat(prior[0])):
            raise ValueError("A reply requires an earlier recorded send")
        event_id = stable_id("outreach", approval_id, event_type, iso_timestamp, content)
        count += connection.execute(
            """INSERT INTO outreach_events VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (event_id) DO NOTHING""",
            (event_id, approval_id, event_type, operator, iso_timestamp, content, next_action, now()),
        ).rowcount
        connection.execute(
            """UPDATE leads SET status=? WHERE lead_id=? AND status IN ('discovered', 'sent')""",
            ("sent" if event_type == "sent" else "replied", approval["lead_id"]),
        )
    return {"kind": args.kind, "recorded_events": count}


def show_history(connection, args):
    ensure_outreach_schema(connection)
    return {
        "kind": args.kind,
        "approvals": [dict(row) for row in connection.execute(
            "SELECT * FROM approvals WHERE lead_id=? ORDER BY recorded_at", (args.lead_id,)
        )],
        "events": [dict(row) for row in connection.execute(
            """SELECT o.* FROM outreach_events o JOIN approvals a USING (approval_id)
            WHERE lead_id=? ORDER BY occurred_at""", (args.lead_id,)
        )],
    }
