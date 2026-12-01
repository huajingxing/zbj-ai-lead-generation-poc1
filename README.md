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
