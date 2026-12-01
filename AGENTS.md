# GTM-Agent 开发约定

以 [V2.0 任务书](gtm-agent-poc-v2.md) 为业务基线，按 [POC 顺序](docs/poc-plan.md) 交付可独立验证的模块。每次改动运行关联测试和必要回归，检查 Git 差异、暂存内容及敏感数据，更新 [开发日志](docs/development-log.md)，提交后推送并核对远端 SHA。

测试使用明确标记的 synthetic 数据。真实数据、原始文件、日志、SQLite 和导出物保存在本地受控目录。渠道使用和人工审核遵循 [合规约定](docs/compliance.md)。
