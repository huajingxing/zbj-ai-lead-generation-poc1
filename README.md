# GTM-Agent

企业主动精准获客 POC。业务范围见 [V2.0 任务书](gtm-agent-poc-v2.md)，当前进度见 [Skill 登记](docs/skill-registry.md) 和 [开发日志](docs/development-log.md)。

## 快速验证

Python 3.11+，SQLite 3.35+。运行无第三方依赖。通过 `python -m pip install -e .` 安装入口，或设置 `PYTHONPATH=src` 后运行 `python -m gtm_agent.cli`。

```powershell
$env:PYTHONPATH = "src"
python -m gtm_agent.cli --db data/poc-synthetic.sqlite --kind synthetic import-zbj datasets/fixtures/zbj.synthetic.jsonl
python -m gtm_agent.cli --db data/poc-synthetic.sqlite --kind synthetic search --source zbj --keyword "知识库" --keyword RAG
python -m unittest discover -s tests -v
```

`import-zbj` 接受 UTF-8 JSONL。每行提供 `kind`、`url`（需求详情）和 `title`，可加 `description`、`employer`、`location`、`budget`、`published_at`。真实导入使用独立数据库、`--kind observed` 和每行 `"usage_verified":true`。日期须为绝对日期，预算按人民币解析，面议保留为空。搜索在本地标题和描述匹配任一关键词。平台发现使用允许的人工浏览或授权导出。更多见 [来源登记](docs/source-registry.md)。

## 招投标公告

```powershell
python -m gtm_agent.cli --db data/poc-synthetic.sqlite --kind synthetic import-tender datasets/fixtures/tender.synthetic.jsonl --keyword-file config/tender_keywords.yaml
python -m gtm_agent.cli --db data/poc-synthetic.sqlite --kind synthetic search --source tender
```

每行填写 `kind`、`url`、`title`、`notice_type`（`tender` 或 `award`）与 `excerpt`，可加 `description`、`province`、`city`。摘录每行是一个批准的中文字段和冒号分隔的值，参见 synthetic 示例。每家中标企业一行。支持手工转录官方表格，并保留公告链接。真实数据需要 `usage_verified`。关键词文件使用简单 YAML 字符串列表。

## 统一企业与导出

运行 `sync-entities` 或 `export` 从两渠道提取企业角色。导出 JSON 含 `leads`、公告、企业、角色和证据。通过 PowerShell 的 `Out-File -Encoding utf8` 保存到受控的 `data/` 子目录。

`reconcile <JSONL>` 用于有证据的关联。每行有 `kind`、`mention_ids`、`enterprise_name`、`source_url`，以及 `credit_code` 或来源域名下的 `registry_id`。真实记录要求 `usage_verified`。同名只提供比对线索，跨源统一需要人工核实并给出证据。

## 企业研究

`import-research <JSONL>` 每行字段为 `kind`、`enterprise_id`、`field`、`value`、`claim_type`、`source_url`。可填写 `industry`、`location`、`established`、`status`、`organization_type`、`business_scope`、`main_business`、`website`、`products`、`customers`、`direction`、`ai_signal`、`needs`、`risk` 或 `delivery_signal`。事实用 `fact`，推断用 `inference`，缺失字段在档案中显示。企业关系为 `field=relationship`，提供 `target_id`、关系类型作为 `value` 以及可选 `relation_value`。

`research <enterprise_id>` 输出证据、公告角色和缺口。`import-research --format qichacha <JSONL>` 使用公司已授权并审核的业务字段导出，输入为 `kind`、`enterprise_id`、`source_url` 和 `data`，其中 `data` 支持 `industry`、`registered_location`、`business_scope`、`status`、`established`、`website`。

## 线索筛选

`qualify <lead_id> [--mention <mention_id>] [--review <JSON>]` 输出四类服务关键词、六项依据、百分制区间和缺口。缺失维度保留未知，证据完整时才给单一分值。人工复核 JSON 提供 `kind` 和 `dimensions`，按 `business_fit`、`need`、`budget`、`urgency`、`feasibility`、`commercial_value` 填写 `points`、`reason`、`source_url` 和 `claim_type`。中标方可另填 `awardee_classification`，附 `classification`、`reason` 和 `source_url`。

## 决策岗位和官方入口

`import-decision <JSONL>` 每行提供 `kind`、`enterprise_id`、`source_url` 与 `position`，或提供同一官方域名下的 `official_url` 和 `purpose`（`business_inquiry`、`procurement_inquiry` 或 `public_information`）。`decision <enterprise_id>` 输出已核对岗位、可能的决策功能、来源和未知项。

## 商务方案

`solution <lead_id> [--mention <mention_id>] [--review <JSON>]` 复用筛选和档案，输出公开依据、试点选项、待确认项及待审核草稿。历史采购与中标方使用各自措辞。

## 审批与触达记录

`review-drafts <JSONL>` 每行填写 `kind`、`lead_id`、`channel`、`body`、`decision`（`approved` 或 `rejected`）、`reviewer`，可填 `mention_id`。支持 `platform_inbox`、`official_business_form` 和 `official_business_email`。

`record-outreach <JSONL>` 每行填写 `kind`、`approval_id`、`channel`、`event_type`（`sent` 或 `reply`）、`operator`、`occurred_at`（含时区）、`content`、`human_confirmed: true`，可填 `next_action`。命令只处理人工已确认的事件。用 `outreach-history <lead_id>` 在本地核对。

## 成本和渠道统计

`import-costs <JSONL>` 每行填写 `kind`、`run_id`、`channel`（`zbj`、`tender`、`shared`），可填 `model`、`input_tokens`、`output_tokens`、人民币 `model_cost`、`api_cost`、`platform_cost` 及 `labor_minutes`。缺失数据用 `null`。用 `metrics` 汇总渠道和角色，包括有效记录中的已发送及已回复、成本已知值与缺失事件。共享费用单列。

[首轮 POC 验收报告](reports/poc/final-poc-report.md) 记录真实样本规模、测试结果、权限和成本。真实材料由执行环境保存在本地 `data/observed/`。
