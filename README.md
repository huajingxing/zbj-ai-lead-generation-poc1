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
