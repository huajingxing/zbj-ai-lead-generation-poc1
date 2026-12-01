"""S01 accepts a reviewed local record from an official demand detail page."""

import re
from urllib.parse import urlsplit

from .records import budget, published_at, required, source_url, verified_input


_FIELDS = {"url", "title", "description", "employer", "location", "budget", "published_at"}
_HOSTS = {"www.zbj.com", "m.zbj.com", "zbj.com"}


def parse_zbj(row, kind):
    verified_input(row, kind, _FIELDS)
    url = source_url(required(row, "url"), _HOSTS, strip_query=True)
    project = re.fullmatch(r"/xq/([A-Za-z0-9_-]+)\.html", urlsplit(url).path)
    if not project:
        raise ValueError("Expected a ZBJ demand detail URL")
    for field in _FIELDS - {"url", "title"}:
        if row.get(field) is not None and not isinstance(row[field], str):
            raise ValueError(f"{field} must be a string")
    low, high = budget(row.get("budget"))
    return {
        "source": "zbj",
        "source_record_id": project[1],
        "title": required(row, "title"),
        "description": row.get("description"),
        "enterprise_name": row.get("employer"),
        "location": row.get("location"),
        "budget_min": low,
        "budget_max": high,
        "published_at": published_at(row.get("published_at")),
        "url": url,
    }
