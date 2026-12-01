---
name: zbj-prospect-discovery
description: 按关键词整理猪八戒公开需求，使用核实后的本地记录去重与保存证据。
---

在平台允许的公开界面或授权导出中查找 AI 智能体、AI 培训、RAG、获客和企业知识库等需求。只记录已核对用途的项目字段。使用 README 的 JSONL 格式和 `import-zbj`，通过 `search --keyword` 查找。预算面议和未披露日期保持为空。检验 URL、预算和日期，格式不符时先复核输入。保留来源链接，避免保存私人联系方式。用 synthetic 示例验证解析和重复导入。
