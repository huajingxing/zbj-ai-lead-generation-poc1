"""Conservative organization identity with explicit evidence for cross-source links."""

import hashlib
import re
import unicodedata
from urllib.parse import urlsplit

from .records import read_jsonl, required, source_url, verified_input
from .storage import now
from .tender import ensure_tender_schema


_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS enterprises (
        enterprise_id TEXT PRIMARY KEY,
        enterprise_name TEXT NOT NULL,
        normalized_name TEXT NOT NULL,
        identity_key TEXT UNIQUE NOT NULL,
        credit_code TEXT,
        identity_status TEXT NOT NULL CHECK (identity_status IN ('provisional', 'reviewed')),
        source_url TEXT,
        created_at TEXT NOT NULL
    )""",
    """CREATE INDEX IF NOT EXISTS enterprise_name_lookup ON enterprises(normalized_name)""",
    """CREATE TABLE IF NOT EXISTS lead_enterprises (
        mention_id TEXT PRIMARY KEY,
        lead_id INTEGER NOT NULL REFERENCES leads(lead_id),
        role TEXT NOT NULL CHECK (role IN ('employer', 'purchaser', 'awardee', 'agency')),
        source_name TEXT NOT NULL,
        enterprise_id TEXT NOT NULL REFERENCES enterprises(enterprise_id),
        is_current INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0, 1))
    )""",
    """CREATE TABLE IF NOT EXISTS identity_evidence (
        mention_id TEXT NOT NULL REFERENCES lead_enterprises(mention_id),
        enterprise_id TEXT NOT NULL REFERENCES enterprises(enterprise_id),
        source_url TEXT NOT NULL,
        captured_at TEXT NOT NULL,
        PRIMARY KEY (mention_id, enterprise_id, source_url)
    )""",
    """CREATE TABLE IF NOT EXISTS enterprise_relationships (
        source_id TEXT NOT NULL REFERENCES enterprises(enterprise_id),
        target_id TEXT NOT NULL REFERENCES enterprises(enterprise_id),
        relation_type TEXT NOT NULL,
        relation_value TEXT,
        source_url TEXT NOT NULL,
        captured_at TEXT NOT NULL,
        PRIMARY KEY (source_id, target_id, relation_type, source_url),
        CHECK (source_id <> target_id)
    )""",
)
_CODE_ALPHABET = "0123456789ABCDEFGHJKLMNPQRTUWXY"
_CODE_WEIGHTS = (1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, 28)


def normalize_name(name):
    return " ".join(unicodedata.normalize("NFKC", name).split()).casefold()


def credit_code(value):
    code = unicodedata.normalize("NFKC", value).strip().upper()
    if len(code) != 18 or any(letter not in _CODE_ALPHABET for letter in code):
        raise ValueError("Invalid unified social credit code format")
    total = sum(_CODE_ALPHABET.index(letter) * weight for letter, weight in zip(code, _CODE_WEIGHTS))
    if _CODE_ALPHABET[-total % 31] != code[-1]:
        raise ValueError("Invalid unified social credit code checksum")
    return code


def stable_id(prefix, *parts):
    key = "\x1f".join(parts)
    return f"{prefix}_{hashlib.sha256(key.encode()).hexdigest()[:24]}"


def ensure_entity_schema(connection):
    ensure_tender_schema(connection)
    for statement in _SCHEMA:
        connection.execute(statement)
    columns = {row["name"] for row in connection.execute("PRAGMA table_info(lead_enterprises)")}
    if "is_current" not in columns:
        connection.execute(
            "ALTER TABLE lead_enterprises ADD COLUMN is_current INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0, 1))"
        )


def source_mentions(connection):
    return connection.execute(
        """SELECT lead_id, source_record_id AS reference, 'zbj' AS source,
                  'employer' AS role, enterprise_name AS name
           FROM leads WHERE source = 'zbj' AND trim(enterprise_name) <> ''
           UNION ALL
           SELECT p.lead_id, coalesce(t.project_group, l.source_record_id),
                  t.source_platform, p.role, p.name
           FROM tender_parties p JOIN tender_projects t USING (lead_id)
           JOIN leads l USING (lead_id)
           ORDER BY lead_id, role, name"""
    )


def sync_entities(connection, args):
    ensure_entity_schema(connection)
    current_ids = set()
    for row in source_mentions(connection):
        key = normalize_name(row["name"])
        if not key:
            continue
        identity = stable_id("provisional", row["source"], row["reference"], key)
        entity_id = stable_id("ent", identity)
        connection.execute(
            """INSERT OR IGNORE INTO enterprises
            VALUES (?, ?, ?, ?, NULL, 'provisional', NULL, ?)""",
            (entity_id, row["name"], key, identity, now()),
        )
        mention_id = stable_id("mention", str(row["lead_id"]), row["role"], key)
        current_ids.add(mention_id)
        connection.execute(
            """INSERT INTO lead_enterprises (mention_id, lead_id, role, source_name, enterprise_id) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT (mention_id) DO UPDATE SET source_name=excluded.source_name, is_current=1""",
            (mention_id,
             row["lead_id"], row["role"], row["name"], entity_id),
        )
    persisted = connection.execute("SELECT mention_id FROM lead_enterprises WHERE is_current=1").fetchall()
    connection.executemany(
        "UPDATE lead_enterprises SET is_current=0 WHERE mention_id=?",
        ((row[0],) for row in persisted if row[0] not in current_ids),
    )
    return {"kind": args.kind, "mentions": len(current_ids)}


def reconcile(connection, args):
    sync_entities(connection, args)
    linked = 0
    allowed = {"mention_ids", "enterprise_name", "credit_code", "registry_id", "source_url"}
    for row in read_jsonl(args.input):
        verified_input(row, args.kind, allowed)
        url = source_url(required(row, "source_url"))
        name = required(row, "enterprise_name")
        code = None
        if bool(row.get("credit_code")) == bool(row.get("registry_id")):
            raise ValueError("Provide exactly one reviewed credit_code or registry_id")
        if row.get("credit_code"):
            code = credit_code(required(row, "credit_code"))
            key = f"uscc:{code}"
        else:
            registry_id = required(row, "registry_id")
            if not re.fullmatch(r"[\w.-]+", registry_id):
                raise ValueError("Invalid registry identifier")
            key = f"registry:{urlsplit(url).hostname}:{registry_id}"
        identifiers = row.get("mention_ids")
        if not isinstance(identifiers, list) or not identifiers or not all(isinstance(i, str) for i in identifiers):
            raise ValueError("mention_ids must be a nonempty list of source mention IDs")
        entity_id = stable_id("ent", key)
        connection.execute(
            """INSERT OR IGNORE INTO enterprises VALUES (?, ?, ?, ?, ?, 'reviewed', ?, ?)""",
            (entity_id, name, normalize_name(name), key, code, url, now()),
        )
        for mention_id in dict.fromkeys(identifiers):
            current = connection.execute(
                """SELECT e.enterprise_id, e.identity_status FROM lead_enterprises m
                JOIN enterprises e USING (enterprise_id) WHERE m.mention_id = ? AND m.is_current=1""",
                (mention_id,),
            ).fetchone()
            if current is None:
                raise ValueError(f"Unknown mention: {mention_id}")
            if current["identity_status"] == "reviewed" and current["enterprise_id"] != entity_id:
                raise ValueError("Mention is linked to another reviewed identity")
            connection.execute(
                "UPDATE lead_enterprises SET enterprise_id = ? WHERE mention_id = ?",
                (entity_id, mention_id),
            )
            connection.execute(
                "INSERT OR IGNORE INTO identity_evidence VALUES (?, ?, ?, ?)",
                (mention_id, entity_id, url, now()),
            )
            linked += 1
    return {"kind": args.kind, "reviewed_links": linked}


def export_data(connection, args):
    sync_entities(connection, args)
    tables = (
        "leads", "tender_projects", "tender_parties", "lead_enterprises", "enterprises",
        "enterprise_relationships", "evidence", "identity_evidence",
    )
    known_tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
    extra = ("research_findings", "decision_roles", "business_contacts", "cost_events")
    tables += tuple(table for table in extra if table in known_tables)
    return {
        "kind": args.kind,
        **{table: [dict(row) for row in connection.execute(f"SELECT * FROM {table}")] for table in tables},
    }
