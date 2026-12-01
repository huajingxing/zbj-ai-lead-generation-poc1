"""Record actual costs and calculate comparable activity counts by channel."""

from decimal import Decimal, InvalidOperation

from .entities import sync_entities
from .outreach import ensure_outreach_schema
from .records import read_jsonl, required, verified_input
from .research import ensure_research_schema
from .storage import now


_METRICS = ("input_tokens", "output_tokens", "model_cost", "api_cost", "platform_cost", "labor_minutes")
_CHANNELS = ("zbj", "tender", "shared")


def ensure_cost_schema(connection):
    connection.execute(
        """CREATE TABLE IF NOT EXISTS cost_events (
        run_id TEXT NOT NULL,
        channel TEXT NOT NULL,
        model TEXT,
        input_tokens INTEGER,
        output_tokens INTEGER,
        model_cost TEXT,
        api_cost TEXT,
        platform_cost TEXT,
        labor_minutes TEXT,
        recorded_at TEXT NOT NULL,
        PRIMARY KEY (run_id, channel)
    )"""
    )


def parse_cost(metric, raw):
    if raw is None:
        return None
    if metric.endswith("_tokens"):
        if type(raw) is not int or not 0 <= raw < 2**63:
            raise ValueError(f"{metric} must be a nonnegative integer or null")
        return raw
    try:
        number = Decimal(str(raw))
    except InvalidOperation as error:
        raise ValueError(f"{metric} must be a nonnegative decimal or null") from error
    if not number.is_finite() or number < 0 or number > Decimal("1000000000000"):
        raise ValueError(f"{metric} must be a finite nonnegative decimal in range")
    return str(number)


def import_costs(connection, args):
    ensure_cost_schema(connection)
    recorded = 0
    for row in read_jsonl(args.input):
        verified_input(row, args.kind, {"run_id", "channel", "model", *_METRICS})
        run_id = required(row, "run_id")
        channel = required(row, "channel")
        if channel not in _CHANNELS:
            raise ValueError("Invalid cost channel")
        model = required(row, "model") if row.get("model") is not None else None
        params = [parse_cost(metric, row.get(metric)) for metric in _METRICS]
        values = (run_id, channel, model, *params, now())
        connection.execute(
            """INSERT INTO cost_events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (run_id, channel) DO UPDATE SET
              model=excluded.model, input_tokens=excluded.input_tokens,
              output_tokens=excluded.output_tokens, model_cost=excluded.model_cost,
              api_cost=excluded.api_cost, platform_cost=excluded.platform_cost,
              labor_minutes=excluded.labor_minutes, recorded_at=excluded.recorded_at""",
            values,
        )
        recorded += 1
    return {"kind": args.kind, "upserted": recorded, "currency": "CNY"}


def summarize_cost(rows):
    totals = {}
    for metric in _METRICS:
        known = [row[metric] for row in rows if row[metric] is not None]
        total = (
            sum(known) if metric.endswith("_tokens")
            else str(sum((Decimal(entry) for entry in known), Decimal(0)))
        )
        totals[metric] = {"known_total": total if known else None, "missing_events": len(rows) - len(known)}
    return {"events": len(rows), **totals}


def show_metrics(connection, args):
    sync_entities(connection, args)
    ensure_outreach_schema(connection)
    ensure_research_schema(connection)
    ensure_cost_schema(connection)
    channels = {}
    for channel in _CHANNELS:
        rows = connection.execute("SELECT * FROM cost_events WHERE channel=?", (channel,)).fetchall()
        channels[channel] = {"cost": summarize_cost(rows)}
    for channel in ("zbj", "tender"):
        projects = connection.execute(
            """SELECT count(*) AS leads FROM leads WHERE source=?""", (channel,)
        ).fetchone()
        organizations = connection.execute(
            """SELECT count(DISTINCT m.enterprise_id) AS distinct_entities,
            count(DISTINCT CASE WHEN f.finding_id IS NOT NULL THEN m.enterprise_id END) AS researched_entities
            FROM lead_enterprises m JOIN leads l USING (lead_id)
            LEFT JOIN research_findings f ON f.enterprise_id=m.enterprise_id AND f.claim_type='fact'
            WHERE l.source=? AND m.is_current=1""", (channel,)
        ).fetchone()
        by_role = connection.execute(
            """SELECT role, count(DISTINCT enterprise_id) FROM lead_enterprises
            JOIN leads USING (lead_id) WHERE source=? AND is_current=1 GROUP BY role""", (channel,)
        ).fetchall()
        events = connection.execute(
            """SELECT count(DISTINCT CASE WHEN e.event_type='sent' THEN a.approval_id END) AS sent,
            count(DISTINCT CASE WHEN e.event_type='reply' THEN a.approval_id END) AS replied
            FROM outreach_events e JOIN approvals a USING (approval_id)
            JOIN leads l USING (lead_id) WHERE l.source=?""", (channel,)
        ).fetchone()
        notices = connection.execute(
            """SELECT notice_type, count(*) FROM tender_projects JOIN leads USING (lead_id)
            WHERE source=? GROUP BY notice_type""", (channel,)
        ).fetchall()
        channels[channel].update(projects)
        channels[channel].update(organizations)
        channels[channel].update(events)
        channels[channel]["organizations_by_role"] = dict(by_role)
        channels[channel]["notices_by_type"] = dict(notices)
        channels[channel]["reply_rate"] = events["replied"] / events["sent"] if events["sent"] else None
        cost = channels[channel]["cost"]
        amounts = [cost[metric] for metric in ("model_cost", "api_cost", "platform_cost")]
        complete = cost["events"] and all(entry["missing_events"] == 0 for entry in amounts)
        channels[channel]["recorded_cost_per_lead_cny"] = (
            str(sum(Decimal(entry["known_total"]) for entry in amounts) / projects["leads"])
            if complete and projects["leads"] else None
        )
    return {"kind": args.kind, "currency": "CNY", "channels": channels}
