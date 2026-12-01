"""S07 imports selected public notice fields and keeps procurement roles distinct."""

import hashlib
import json
import re
from urllib.parse import urlsplit

from .records import budget, keyword_hits, published_at, read_jsonl, required, source_url, verified_input
from .storage import save_lead


_FIELDS = {"url", "title", "notice_type", "excerpt", "description", "province", "city"}
_LABELS = {
    "项目编号": "project_code", "采购编号": "project_code",
    "采购单位": "purchaser", "采购人名称": "purchaser", "招标单位": "purchaser",
    "中标单位": "awardee", "中标供应商名称": "awardee", "供应商名称": "awardee",
    "成交供应商名称": "awardee",
    "代理机构名称": "agency", "采购代理机构": "agency",
    "预算金额": "budget", "采购预算": "budget",
    "中标金额": "award", "成交金额": "award",
    "发布日期": "published_at", "公告时间": "published_at", "中标时间": "awarded_at",
}
_AMOUNT_ONLY = re.compile(r"(?:人民币)?[￥¥]?\s*[\d,.]+\s*(?:万元|万|元)?")
_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS tender_projects (
        lead_id INTEGER PRIMARY KEY REFERENCES leads(lead_id),
        project_code TEXT,
        project_group TEXT,
        notice_type TEXT NOT NULL,
        project_type TEXT,
        source_platform TEXT NOT NULL,
        province TEXT,
        city TEXT,
        award_amount TEXT,
        awarded_at TEXT,
        keywords TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS tender_parties (
        lead_id INTEGER NOT NULL REFERENCES tender_projects(lead_id),
        role TEXT NOT NULL CHECK (role IN ('purchaser', 'awardee', 'agency')),
        name TEXT NOT NULL,
        PRIMARY KEY (lead_id, role, name)
    )""",
)


def load_keywords(path):
    if path is None:
        return []
    values = []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if not re.fullmatch(r"- [\w\u3400-\u9fff][\w\u3400-\u9fff +./-]*", line):
            raise ValueError(f"Keyword YAML line {number}: expected '- keyword'")
        values.append(line[2:])
    return values


def fields_from_excerpt(excerpt):
    fields = {}
    for line in excerpt.splitlines():
        if not line.strip():
            continue
        chunks = re.split(r"\s*[:：]\s*", line.strip(), maxsplit=1)
        if len(chunks) != 2 or chunks[0] not in _LABELS or not chunks[1].strip():
            raise ValueError("Excerpt requires approved labeled fields, one per line")
        field = _LABELS[chunks[0]]
        value = chunks[1].strip()
        if field == "awardee":
            fields.setdefault(field, []).append(value)
        elif field in fields and fields[field] != value:
            raise ValueError(f"Ambiguous value for {field}")
        else:
            fields[field] = value
    return fields


def parse_notice(row, kind, keywords=()):
    verified_input(row, kind, _FIELDS)
    url = source_url(required(row, "url"))
    platform = urlsplit(url).hostname.removeprefix("www.")
    if not (platform.endswith(".gov.cn") or platform == "cebpubservice.com"):
        raise ValueError("Expected a supported official procurement source")
    notice_type = required(row, "notice_type")
    if notice_type not in {"tender", "award"}:
        raise ValueError("notice_type must be tender or award")
    fields = fields_from_excerpt(required(row, "excerpt"))
    if notice_type == "tender" and ({"awardee", "award", "awarded_at"} & fields.keys()):
        raise ValueError("Award information requires an award notice")
    title = required(row, "title")
    description = row.get("description")
    for field in ("description", "province", "city"):
        if row.get(field) is not None and not isinstance(row[field], str):
            raise ValueError(f"{field} must be a string")
    published = published_at(fields.get("published_at"))
    if not published:
        raise ValueError("Expected an announcement publication date")
    low, high = budget(fields.get("budget"))
    award = fields.get("award")
    if award:
        award = re.split(r"[（(]", award, maxsplit=1)[0].strip()
        if not _AMOUNT_ONLY.fullmatch(award):
            raise ValueError("Expected one numeric CNY award amount")
    award_amount, _ = budget(award)
    parties = {
        role: list(dict.fromkeys(fields.get(role, []) if role == "awardee" else [fields[role]]))
        for role in ("purchaser", "awardee", "agency") if role in fields
    }
    project_code = fields.get("project_code")
    group = (
        hashlib.sha256(f"{platform}|{fields['purchaser']}|{project_code}".encode()).hexdigest()
        if project_code and fields.get("purchaser") else None
    )
    text = f"{title} {description or ''}"
    matches = keyword_hits(text, keywords)
    project_type = next((
        category for category, terms in (
            ("training", ("培训", "实训")),
            ("software", ("软件", "智能体", "信息化", "大模型")),
            ("marketing", ("营销", "获客", "运营")),
            ("consulting", ("咨询",)),
        ) if keyword_hits(text, terms)
    ), None)
    return {
        "source": "tender",
        "source_record_id": hashlib.sha256(url.encode()).hexdigest(),
        "title": title,
        "description": description,
        "enterprise_name": fields.get("purchaser"),
        "location": " ".join(filter(None, [row.get("province"), row.get("city")])) or None,
        "budget_min": low,
        "budget_max": high,
        "published_at": published,
        "url": url,
    }, {
        "notice_type": notice_type, "project_code": project_code, "project_group": group,
        "source_platform": platform, "province": row.get("province"), "city": row.get("city"),
        "project_type": project_type, "award_amount": award_amount,
        "awarded_at": published_at(fields.get("awarded_at")), "keywords": json.dumps(matches, ensure_ascii=False),
    }, parties


def ensure_tender_schema(connection):
    for statement in _SCHEMA:
        connection.execute(statement)


def import_tender(connection, args):
    ensure_tender_schema(connection)
    keywords = load_keywords(args.keyword_file)
    ids = set()
    for row in read_jsonl(args.input):
        record, detail, parties = parse_notice(row, args.kind, keywords)
        if keywords and not json.loads(detail["keywords"]):
            continue
        lead_id = save_lead(connection, record, row)
        columns = tuple(detail)
        updates = ", ".join(f"{column}=excluded.{column}" for column in columns)
        connection.execute(
            f"""INSERT INTO tender_projects (lead_id, {", ".join(columns)})
            VALUES (:lead_id, {", ".join(":" + column for column in columns)})
            ON CONFLICT (lead_id) DO UPDATE SET {updates}""",
            {"lead_id": lead_id, **detail},
        )
        connection.execute("DELETE FROM tender_parties WHERE lead_id = ?", (lead_id,))
        connection.executemany(
            "INSERT INTO tender_parties (lead_id, role, name) VALUES (?, ?, ?)",
            ((lead_id, role, name) for role, names in parties.items() for name in names),
        )
        ids.add(lead_id)
    return {"kind": args.kind, "unique_notices_imported": len(ids)}
