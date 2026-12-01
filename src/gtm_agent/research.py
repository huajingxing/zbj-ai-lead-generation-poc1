"""Evidence-backed dossiers for purchaser, awardee and marketplace employers."""

from types import SimpleNamespace

from .entities import sync_entities
from .records import read_jsonl, required, source_url, verified_input
from .storage import now


_FIELDS = {
    "industry", "location", "established", "status", "organization_type", "business_scope",
    "main_business", "website", "products", "customers", "direction", "ai_signal",
    "needs", "risk", "delivery_signal",
}
_RELATIONS = {"shareholder", "investment", "branch", "subsidiary", "parent_company",
              "affiliated_company", "business_partner"}
_INPUT = {"enterprise_id", "field", "value", "claim_type", "source_url", "target_id", "relation_value"}


def ensure_research_schema(connection):
    connection.execute(
        """CREATE TABLE IF NOT EXISTS research_findings (
        finding_id INTEGER PRIMARY KEY,
        enterprise_id TEXT NOT NULL REFERENCES enterprises(enterprise_id),
        field TEXT NOT NULL,
        value TEXT NOT NULL,
        claim_type TEXT NOT NULL CHECK (claim_type IN ('fact', 'inference')),
        source_url TEXT NOT NULL,
        captured_at TEXT NOT NULL,
        UNIQUE (enterprise_id, field, value, claim_type, source_url)
        )"""
    )


def require_enterprise(connection, identity):
    enterprise = connection.execute(
        "SELECT * FROM enterprises WHERE enterprise_id = ?", (identity,)
    ).fetchone()
    if enterprise is None:
        raise ValueError(f"Unknown enterprise: {identity}")
    return dict(enterprise)


def import_research(connection, args):
    sync_entities(connection, args)
    ensure_research_schema(connection)
    count = 0
    rows = read_jsonl(args.input)
    if getattr(args, "format", "manual") == "qichacha":
        from .qichacha import adapt_authorized_export
        rows = (finding for row in rows for finding in adapt_authorized_export(row, args.kind))
    for row in rows:
        verified_input(row, args.kind, _INPUT)
        entity = required(row, "enterprise_id")
        require_enterprise(connection, entity)
        field = required(row, "field")
        value = required(row, "value")
        claim_type = required(row, "claim_type")
        url = source_url(required(row, "source_url"))
        if claim_type not in {"fact", "inference"}:
            raise ValueError("claim_type must be fact or inference")
        if field == "relationship":
            if claim_type != "fact" or value not in _RELATIONS:
                raise ValueError("Relationship requires an evidenced fact and a supported type")
            target = required(row, "target_id")
            require_enterprise(connection, target)
            count += connection.execute(
                """INSERT INTO enterprise_relationships VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT (source_id, target_id, relation_type, source_url) DO UPDATE
                SET relation_value=excluded.relation_value""",
                (entity, target, value, row.get("relation_value"), url, now()),
            ).rowcount
        else:
            if field not in _FIELDS or row.keys() & {"target_id", "relation_value"}:
                raise ValueError("Unsupported research field")
            if field == "website":
                value = source_url(value)
            count += connection.execute(
                """INSERT INTO research_findings
                (enterprise_id, field, value, claim_type, source_url, captured_at) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT (enterprise_id, field, value, claim_type, source_url) DO NOTHING""",
                (entity, field, value, claim_type, url, now()),
            ).rowcount
    return {"kind": args.kind, "stored": count}


def dossier(connection, kind, identity):
    sync_entities(connection, SimpleNamespace(kind=kind))
    ensure_research_schema(connection)
    entity = require_enterprise(connection, identity)
    findings = [dict(row) for row in connection.execute(
        "SELECT * FROM research_findings WHERE enterprise_id = ? ORDER BY field, finding_id", (identity,)
    )]
    notices = [dict(row) for row in connection.execute(
        """SELECT m.role, l.lead_id, l.title, l.url, l.source, l.published_at, t.notice_type, m.is_current
        FROM lead_enterprises m JOIN leads l USING (lead_id)
        LEFT JOIN tender_projects t USING (lead_id)
        WHERE m.enterprise_id = ? ORDER BY l.lead_id, m.role""", (identity,)
    )]
    relationships = [dict(row) for row in connection.execute(
        "SELECT * FROM enterprise_relationships WHERE source_id = ? OR target_id = ?", (identity, identity)
    )]
    expected = {"main_business", "business_scope", "industry", "location", "website", "ai_signal"}
    covered = {row["field"] for row in findings if row["claim_type"] == "fact"} & expected
    return {"kind": kind, "enterprise": entity, "findings": findings, "notices": notices,
            "relationships": relationships, "unknown_fields": sorted(expected - covered),
            "evidence_coverage": {"fact_fields": len(covered), "tracked_fields": len(expected)}}


def show_research(connection, args):
    return dossier(connection, args.kind, args.enterprise_id)
