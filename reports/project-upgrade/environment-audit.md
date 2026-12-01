# GTM-Agent 环境审计

审计于 2026-12-01 完成。GitHub `origin/main` 指向 `dc3d96f050996f29b6182b36f79ecc69ddf314fe`，与 V2.1 提供的基线一致。原工作区没有 Git 元数据，仅有一份 V2.0 任务书。目标仓库克隆到独立子目录，两份任务书内容一致。

| 检查项 | 基线实际状态 |
| --- | --- |
| Git、README、需求 | 远端两次提交。树中只有 README 与 [V2.0 任务书](../../gtm-agent-poc-v2.md) |
| AGENTS、pyproject、.gitignore、docs | 缺失 |
| .agents/skills、src、tests、evals、data | 缺失 |
| MCP、浏览器工作流 | 仓库无配置。当前桌面提供浏览和 GitHub 连接器 |
| 猪八戒、企业研究、招投标、客户管理 | 都只有需求说明。无可运行实现 |
| 数据存储、测试 | 无数据库、迁移、测试入口或测试数据 |
| 可用运行时 | Windows PowerShell，Codex 自带 Python 3.12.14，SQLite 3.53.1。无 pytest 或 Ruff 配置 |
| GitHub 发布 | HTTPS 可读。CLI 缺少凭证。GitHub 连接器报告有 push 权限 |

运行 `git ls-tree -r --name-only origin/main` 核对文件树，并以 Python 实际导入 `sqlite3`。基线缺少可调用入口，应用级测试为零。项目功能差异见 [Skill 盘点](skill-reuse-analysis.md)。

P0 在当前主仓库补齐最小实现。先交付有来源的猪八戒导入与关键词搜索，然后接入招投标公告，最后统一实体、存储和研究评分。采用可审计的本地导入作为无授权时的入口。开放平台授权、公开浏览可访问性、实际数据验证分别登记。
