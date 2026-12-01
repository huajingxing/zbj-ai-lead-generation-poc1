"""Validation and normalization shared by the discovery channels."""

import json
import re
import unicodedata
from datetime import datetime
from decimal import Decimal
from urllib.parse import urlsplit, urlunsplit


def required(row, field):
    value = row.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a nonempty string")
    return value.strip()


def source_url(value, hosts=None, strip_query=False):
    parts = urlsplit(value)
    host = parts.hostname
    if parts.scheme not in {"https", "http"} or not host or parts.username or parts.password:
        raise ValueError("Expected a public HTTP(S) source URL")
    if hosts is not None and host not in hosts:
        raise ValueError("URL does not belong to the selected source")
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path or "/",
                       "" if strip_query else parts.query, ""))


def published_at(value):
    if not value:
        return None
    cleaned = unicodedata.normalize("NFKC", value.strip())
    match = re.fullmatch(r"(\d{4})[-/年](\d{1,2})[-/月](\d{1,2})日?(.*)", cleaned)
    if not match:
        raise ValueError("Publication date requires an absolute year, month and day")
    year, month, day, tail = match.groups()
    date = f"{year}-{int(month):02d}-{int(day):02d}"
    if tail.strip():
        time = tail.strip().removeprefix("T")
        return datetime.fromisoformat(f"{date}T{time}").isoformat(timespec="seconds")
    return datetime.strptime(date, "%Y-%m-%d").date().isoformat()


_AMOUNT = re.compile(r"(\d+(?:\.\d+)?)\s*(万元|万|元)?")


def budget(value):
    if not value or value.strip() in {"待报价", "待服务商报价", "需人才报价", "面议", "未知", "-"}:
        return None, None
    cleaned = unicodedata.normalize("NFKC", value).replace(",", "").replace("人民币", "")
    cleaned = cleaned.replace("¥", "").replace("￥", "").strip().removeprefix("RMB").strip()
    pieces = re.split(r"\s*(?:-|–|—|~|至|到)\s*", cleaned)
    matches = [_AMOUNT.fullmatch(piece) for piece in pieces]
    if len(matches) > 2 or not all(matches):
        raise ValueError("Unsupported CNY amount format")
    last_unit = matches[-1][2]
    values = [
        Decimal(match[1]) * (10_000 if (match[2] or last_unit) in {"万", "万元"} else 1)
        for match in matches
    ]
    if values[0] > values[-1]:
        raise ValueError("Budget minimum exceeds maximum")
    return format(values[0], "f"), format(values[-1], "f")


def read_jsonl(path):
    with path.open(encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError("Expected a JSON object")
                yield row
            except ValueError as error:
                raise ValueError(f"Line {number}: {error}") from error


def verified_input(row, kind, allowed):
    unknown = row.keys() - allowed - {"kind", "usage_verified"}
    if unknown:
        raise ValueError(f"Unsupported fields: {', '.join(sorted(unknown))}")
    if row.get("kind") != kind:
        raise ValueError("Input kind must match the selected database")
    if kind == "observed" and row.get("usage_verified") is not True:
        raise ValueError("Observed records require a confirmed source and use")


def keyword_hits(text, keywords):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return sorted({
        word for word in keywords
        if word and unicodedata.normalize("NFKC", word).casefold() in normalized
    })


def search(records, keywords):
    for record in records:
        hits = keyword_hits(
            f"{record['title']} {record.get('description') or ''}", keywords
        )
        if hits or not keywords:
            yield {**record, "matched_keywords": hits}
