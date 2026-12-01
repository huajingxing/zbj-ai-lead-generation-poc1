"""Map an authorized, reviewed Qichacha business export to POC evidence rows."""

from .records import required, source_url, verified_input


_FIELDS = {"enterprise_id", "source_url", "data"}
_BUSINESS_FIELDS = {
    "industry": "industry", "registered_location": "location", "business_scope": "business_scope",
    "status": "status", "established": "established", "website": "website",
}


def adapt_authorized_export(row, kind):
    verified_input(row, kind, _FIELDS)
    url = source_url(required(row, "source_url"), {"www.qcc.com", "qcc.com", "openapi.qcc.com"})
    entity_id = required(row, "enterprise_id")
    data = row.get("data")
    if not isinstance(data, dict) or data.keys() - _BUSINESS_FIELDS.keys():
        raise ValueError("Use the reviewed business-only Qichacha export schema")
    return [
        {"kind": kind, "usage_verified": row.get("usage_verified") is True,
         "enterprise_id": entity_id, "field": field, "value": required(data, key),
         "claim_type": "fact", "source_url": url}
        for key, field in _BUSINESS_FIELDS.items() if data.get(key)
    ]
