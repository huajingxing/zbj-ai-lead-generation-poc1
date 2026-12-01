"""Reproducible qualification, with an interval when evidence is incomplete."""

import json

from .entities import sync_entities
from .records import keyword_hits, required, source_url, verified_input


WEIGHTS = {
    "business_fit": 25, "need": 20, "budget": 15, "urgency": 15,
    "feasibility": 10, "commercial_value": 15,
}
SERVICES = {
    "ai_training": ("人工智能培训", "AI 培训", "AI培训", "大模型培训", "智能体培训", "专题培训", "人工智能训练师"),
    "domestic_b2b": ("国内获客", "营销自动化", "销售自动化", "企业获客", "B2B获客"),
    "international_gtm": ("海外获客", "出海", "海外 GTM", "跨境电商", "国际营销"),
    "custom_agents": ("智能体", "企业知识库", "RAG", "大模型", "AI客服", "AI 客服", "AI数字人"),
}
_ROLES = {"prospective_customer", "delivery_partner", "subcontract_partner", "supplier",
          "competitor", "reference", "no_fit", "unconfirmed"}


def criterion(points, reason, url, claim_type):
    return {"points": points, "reason": reason, "source_url": url, "claim_type": claim_type}


def apply_review(report, review, kind):
    verified_input(review, kind, {"dimensions", "awardee_classification"})
    dimensions = review.get("dimensions", {})
    if not isinstance(dimensions, dict):
        raise ValueError("dimensions must be an object")
    for axis, detail in dimensions.items():
        if axis not in WEIGHTS or not isinstance(detail, dict):
            raise ValueError(f"Unsupported dimension: {axis}")
        points = detail.get("points")
        if type(points) is not int or not 0 <= points <= WEIGHTS[axis]:
            raise ValueError(f"Points outside valid range for {axis}")
        claim = required(detail, "claim_type")
        if claim not in {"fact", "inference"}:
            raise ValueError("Reviewed dimension requires fact or inference")
        report["dimensions"][axis] = criterion(
            points, required(detail, "reason"), source_url(required(detail, "source_url")), claim
        )
    if "awardee_classification" in review:
        detail = review["awardee_classification"]
        if report["project_role"] != "awardee" or not isinstance(detail, dict):
            raise ValueError("Awardee classification requires an awardee mention")
        role = required(detail, "classification")
        if role not in _ROLES:
            raise ValueError("Unsupported awardee classification")
        report["awardee_classification"] = {
            "classification": role, "claim_type": "inference",
            "source_url": source_url(required(detail, "source_url")),
            "reason": required(detail, "reason"),
        }


def qualify(connection, args):
    sync_entities(connection, args)
    lead = connection.execute("SELECT * FROM leads WHERE lead_id = ?", (args.lead_id,)).fetchone()
    if lead is None:
        raise ValueError(f"Unknown lead: {args.lead_id}")
    mention = None
    if args.mention:
        mention = connection.execute(
            "SELECT * FROM lead_enterprises WHERE mention_id = ? AND lead_id = ? AND is_current=1",
            (args.mention, args.lead_id),
        ).fetchone()
        if mention is None:
            raise ValueError("Mention must belong to this lead")
    tender = connection.execute(
        "SELECT notice_type FROM tender_projects WHERE lead_id = ?", (args.lead_id,)
    ).fetchone()
    role = mention["role"] if mention else "project"
    dimensions = {axis: criterion(None, "待补充证据", None, "unknown") for axis in WEIGHTS}
    matches = {}
    historical = tender is not None and tender["notice_type"] == "award"
    if role in {"project", "employer", "purchaser"}:
        text = f"{lead['title']} {lead['description'] or ''}"
        matches = {name: hits for name, terms in SERVICES.items() if (hits := keyword_hits(text, terms))}
        if matches:
            dimensions["business_fit"] = criterion(20, "商机内容命中服务关键词", lead["url"], "inference")
        if lead["description"] and not historical:
            dimensions["need"] = criterion(10, "已公开描述需求，验收与实际可行性待核", lead["url"], "inference")
        if lead["budget_min"] is not None and not historical:
            dimensions["budget"] = criterion(15, "来源列有项目预算金额", lead["url"], "fact")
    report = {
        "kind": args.kind, "lead_id": args.lead_id, "mention_id": args.mention,
        "project_role": role, "historical_award": historical, "service_matches": matches,
        "awardee_classification": {"classification": "unconfirmed", "claim_type": "unknown"}
        if role == "awardee" else None,
        "dimensions": dimensions,
    }
    if args.review:
        review = json.loads(args.review.read_text(encoding="utf-8-sig"))
        if not isinstance(review, dict):
            raise ValueError("Review requires a JSON object")
        apply_review(report, review, args.kind)
    unknown = [axis for axis, detail in dimensions.items() if detail["points"] is None]
    confirmed = sum(detail["points"] for detail in dimensions.values() if detail["points"] is not None)
    covered = 100 - sum(WEIGHTS[axis] for axis in unknown)
    report.update({
        "score_out_of_100": confirmed if not unknown else None,
        "score_range": [confirmed, confirmed + 100 - covered],
        "unknown_dimensions": unknown, "evidence_coverage_weight": covered,
        "confidence": "low" if covered < 50 else "medium" if unknown else "reviewable",
    })
    return report
