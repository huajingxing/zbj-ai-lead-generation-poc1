# 数据字典

| 数据 | 职责 |
| --- | --- |
| leads | 渠道、原始记录标识、标题、链接、预算、日期、研究状态 |
| enterprises | 统一企业 ID、标准名称、信用代码与身份复核状态 |
| tender_projects | 来源平台、项目编号、公告类型、金额、发布日期 |
| enterprise_relationships | 证据支持的企业关系。公告角色使用独立关联 |
| evidence | 来源、事实或推断、观察时间和记录标识 |
| research_reports、decision_roles、business_contacts | 研究、职务、官方商务入口 |
| outreach_events、cost_events | 审批、实际沟通记录及运营成本 |

字段以各阶段 SQLite 表和 CLI 输入规范为准。

S07 将每个公告作为独立商机，按规范 URL 生成渠道记录号。同平台、同采购单位、同项目编号的不同公告共享 `project_group`。缺少标识时保留空值。项目角色放在 `tender_parties`，支持多家中标单位。成交金额与预算各自存储。

`lead_enterprises` 保存来源名称、商机、公告角色和企业 ID。项目内同源角色提及可共用临时 ID，跨源身份用人工核实的统一信用代码或来源登记标识，凭证保存在 `identity_evidence`。原临时实体保留，供追溯来源使用。

`approvals` 记录被审的完整正文、操作人员、决定、渠道和可选企业角色。`outreach_events` 保存人工确认的发送或回复和时间，通用导出排除沟通正文。

`cost_events` 在同一运行和渠道下保留一组实际或未知成本。以人民币记录费用，汇总中的 `missing_events` 表示字段未知的事件数。

公告或项目更正时，旧角色提及保留为 `is_current=0`。当前筛选、审批和渠道统计使用活跃角色。企业档案和通用导出显示历史标记。
