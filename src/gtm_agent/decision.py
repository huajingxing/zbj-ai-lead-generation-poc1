"""S09 records public functional positions and infers possible decision roles."""

from urllib.parse import urlsplit

from .entities import sync_entities
from .records import read_jsonl, required, source_url, verified_input
from .research import require_enterprise
from .storage import now


_ROLES = {
    "technical_evaluator": ("CTO", "技术总监", "IT负责人", "信息化负责人", "AI业务负责人", "智慧融合部"),
    "budget_owner_candidate": ("CEO", "董事长", "总经理", "企业负责人"),
    "business_initiator": ("市场总监", "营销负责人", "品牌负责人", "销售总监", "销售负责人",
                           "商务负责人", "渠道负责人", "教师培训部"),
    "procurement_contact": ("采购负责人", "采购部", "招投标管理中心"),
    "implementation_owner": ("项目负责人", "项目管理负责人", "运营总监", "数字化转型负责人"),
}
_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS decision_roles (
        enterprise_id TEXT NOT NULL REFERENCES enterprises(enterprise_id),
        position TEXT NOT NULL,
        decision_role TEXT NOT NULL,
        source_url TEXT NOT NULL,
        captured_at TEXT NOT NULL,
        PRIMARY KEY (enterprise_id, position, source_url)
    )""",
    """CREATE TABLE IF NOT EXISTS business_contacts (
        enterprise_id TEXT NOT NULL REFERENCES enterprises(enterprise_id),
        official_url TEXT NOT NULL,
        purpose TEXT NOT NULL,
        source_url TEXT NOT NULL,
        verified_at TEXT NOT NULL,
        PRIMARY KEY (enterprise_id, official_url, purpose)
    )""",
)


def prepare(connection, args):
    sync_entities(connection, args)
    for statement in _SCHEMA:
        connection.execute(statement)


def mapped_role(position):
    normalized = "".join(position.split()).casefold()
    return next((
        category for category, positions in _ROLES.items()
        if normalized in {item.casefold() for item in positions}
    ), "unknown")


def import_decision(connection, args):
    prepare(connection, args)
    recorded = 0
    for row in read_jsonl(args.input):
        allowed = {"enterprise_id", "source_url", "position", "official_url", "purpose"}
        verified_input(row, args.kind, allowed)
        entity = required(row, "enterprise_id")
        require_enterprise(connection, entity)
        source = source_url(required(row, "source_url"))
        if "position" in row and not {"official_url", "purpose"} & row.keys():
            position = required(row, "position")
            recorded += connection.execute(
                """INSERT INTO decision_roles VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (enterprise_id, position, source_url) DO NOTHING""",
                (entity, position, mapped_role(position), source, now()),
            ).rowcount
        elif "official_url" in row and "position" not in row:
            official = source_url(required(row, "official_url"), {urlsplit(source).hostname})
            purpose = required(row, "purpose")
            if purpose not in {"business_inquiry", "procurement_inquiry", "public_information"}:
                raise ValueError("Unsupported official contact purpose")
            recorded += connection.execute(
                """INSERT INTO business_contacts VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (enterprise_id, official_url, purpose) DO NOTHING""",
                (entity, official, purpose, source, now()),
            ).rowcount
        else:
            raise ValueError("Enter one public position or official organization URL")
    return {"kind": args.kind, "recorded": recorded}


def show_decision(connection, args):
    prepare(connection, args)
    identity = args.enterprise_id
    require_enterprise(connection, identity)
    positions = [
        {**dict(row), "position_claim": "fact",
         "decision_claim": "unknown" if row["decision_role"] == "unknown" else "inference"}
        for row in connection.execute(
            "SELECT * FROM decision_roles WHERE enterprise_id = ? ORDER BY position", (identity,)
        )
    ]
    contacts = [dict(row) for row in connection.execute(
        "SELECT * FROM business_contacts WHERE enterprise_id = ? ORDER BY official_url", (identity,)
    )]
    known = {row["decision_role"] for row in positions}
    return {"kind": args.kind, "enterprise_id": identity, "positions": positions, "contacts": contacts,
            "unconfirmed_functions": sorted((set(_ROLES) | {"final_approval"}) - known)}
