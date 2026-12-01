"""Create a project-specific, unsent proposal from observed needs and reviewed evidence."""

from .qualification import qualify
from .research import dossier


_SERVICE_PLANS = {
    "ai_training": ("AI 培训", "用实际业务案例演练，从任务演示到学员独立完成。",
                    "核对参训对象、场景与学习成效评估方式。"),
    "domestic_b2b": ("国内 B2B 获客", "选一个细分客群验证线索质量与跟进流程。",
                     "核对 ICP、合法来源和当前转化口径。"),
    "international_gtm": ("海外 GTM", "以单个目标市场验证客户画像、价值主张与渠道。",
                          "核对目标市场、语言与合规要求。"),
    "custom_agents": ("企业智能体", "以一个业务场景和脱敏样本验证回答质量、权限及人工复核。",
                      "核对数据边界、系统接口和验收指标。"),
}


def generate_solution(connection, args):
    assessment = qualify(connection, args)
    lead = connection.execute("SELECT * FROM leads WHERE lead_id=?", (args.lead_id,)).fetchone()
    mention = connection.execute(
        "SELECT * FROM lead_enterprises WHERE mention_id=?", (args.mention,)
    ).fetchone()
    company = None
    facts = []
    if mention:
        report = dossier(connection, args.kind, mention["enterprise_id"])
        company = report["enterprise"]["enterprise_name"]
        facts = [row for row in report["findings"] if row["claim_type"] == "fact"]
    plans = [
        {"service": _SERVICE_PLANS[service][0], "pilot": _SERVICE_PLANS[service][1],
         "open_question": _SERVICE_PLANS[service][2]}
        for service in assessment["service_matches"]
    ]
    opening = f"您好，我看到公开发布的《{lead['title']}》。"
    if assessment["project_role"] == "awardee":
        opening += "公开结果列出了贵方的项目承接角色。想先确认贵方是否有联合交付或能力互补的合作意向。"
    elif assessment["historical_award"]:
        opening += "该公告是历史项目结果。想了解后续是否有相关培训或服务需求。"
    else:
        opening += "想确认该需求当前是否仍在推进，以及最优先验证的场景。"
    if plans:
        opening += f"如有推进计划，可以先围绕{plans[0]['service']}讨论一个小范围试点。"
    context = [{"claim": lead["title"], "source_url": lead["url"], "claim_type": "fact"}]
    context.extend({"claim": row["value"], "source_url": row["source_url"], "claim_type": "fact"} for row in facts)
    return {
        "kind": args.kind, "lead_id": args.lead_id, "mention_id": args.mention, "enterprise": company,
        "status": "pending_review", "project_role": assessment["project_role"], "project": lead["title"],
        "public_scope": lead["description"], "source_context": context, "pilot_options": plans,
        "evidence_gaps": assessment["unknown_dimensions"], "draft": opening,
    }
