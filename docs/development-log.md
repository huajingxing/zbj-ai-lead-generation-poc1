# 开发日志

本日志随模块提交。可用 `git log --format="%h %s" -- docs/development-log.md` 查询对应提交，以 `git branch -r --contains <SHA>` 检查该提交是否已发布。

## 2026-12-01 · 环境审计

- 基线为 `dc3d96f050996f29b6182b36f79ecc69ddf314fe`。在独立子目录读取 GitHub 的 README 与 V2.0 任务书。
- 新增 [环境审计](../reports/project-upgrade/environment-audit.md)、[Skill 盘点](../reports/project-upgrade/skill-reuse-analysis.md) 和本日志。
- 验证了 Git 文件树、基线祖先关系及 Python SQLite 导入。基线没有应用测试。Git CLI HTTPS 写入缺少凭证，连接器元数据报告可写，但 Git Data 写入返回 403。随后通过 Git Credential Manager 浏览器认证恢复 CLI 权限。
- 待核实外部平台的数据使用权限及真实项目样本。

## 2026-12-01 · 架构及来源登记

- 增加 AGENTS、忽略规则、架构、Skill、数据字典、POC、来源、API 和合规文档，延续 V2.0 的角色与阶段定义。
- 验证全部文档相对链接。公开来源观察见来源登记；付费 API 调用为零，Token 用量未取得。基线审计已发布于 `042577728266dd9069f747de01d0752811600471`。
- 下一模块为猪八戒项目导入与本地搜索。

## 2026-12-01 · S01 猪八戒商机发现

- 增加 Python CLI、猪八戒需求导入、预算日期解析、SQLite 去重和来源留存。保留 V2.0 S01 职责，通过平台允许的人工方式整理项目。
- 更新 README 与 Skill 登记，增加 synthetic 示例。运行 `python -m unittest discover -s tests -v`，4 项通过。已人工浏览真实详情，实际导入抽样在 POC 联调记录。
- 批量搜索 API 未调用。上一架构里程碑已发布于 `dbb53d956f4131f0ff93d5eb6c11e387fc42c3f5`。下一模块为 S07 官方公告导入。

## 2026-12-01 · S07 招投标发现与解析

- 复用 S01 的 CLI、SQLite、金额与日期解析和输入验证。新增官方公告摘录解析、可配置关键词、公告去重、项目分组、多中标单位和独立公告角色。
- 更新 README、数据字典、Skill 登记并新增 synthetic 招标和中标样本。`python -m unittest discover -s tests -v` 共 7 项通过。真实公告正文抽样已可读，实际解析联调单独记录。
- 未调用采购 API。S01 上一提交已发布于 `33f35c1fa839c330bce6daeffb0828b3ae5418ae`。下一模块为企业统一 ID 与数据导出。

## 2026-12-01 · 企业身份和统一导出

- 新增企业、来源提及、身份核实证据和企业关系表。复用两渠道商机、公告角色和证据；同名跨源记录保留为待核实，支持有证据的统一 ID。
- 增加 `sync-entities`、`reconcile` 与 `export`，更新 README 和数据字典。`python -m unittest discover -s tests -v` 共 9 项通过。
- S07 已发布于 `69b20152a7c2d376bcbdb5dc838034112af470ad`。下一模块为企业研究。

## 2026-12-01 · S02/S08 企业研究

- 增加带事实和推断标签的研究导入、企业关系和角色档案。复用企业身份、公开公告、数据种类隔离和来源校验。
- 新增企查查授权文件适配器及两项 Skill 指引。签约和接口实调用待授权。`python -m unittest discover -s tests -v` 共 11 项通过。
- 企业身份模块已发布于 `ff9b87749ba12db971c9fdce8a89eae33518f7d9`。下一模块为六维筛选。

## 2026-12-01 · S03 客户筛选

- 复用商机、招标角色及证据链接。新增四类服务关键词、六维 100 分范围、缺失维度和有证据的人工评分。中标方从待确认开始。
- 更新 README 与 Skill 登记。`python -m unittest discover -s tests -v` 共 13 项通过。
- 企业研究已发布于 `2869fdbfa332a9ed97be58b0d3d34d588efc74bb`。下一模块为 S09。

## 2026-12-01 · S09 决策链最低可运行版本

- 复用统一实体与证据。新增公开职务与部门、官方入口、用途标签、决策角色推断与未知状态。
- 更新 README 和 Skill 登记。`python -m unittest discover -s tests -v` 共 15 项通过。最终审批权和个人信息留待有权人员确认。
- 筛选模块已发布于 `165320131eb85ba9beed815f5daf375924036bbb`。下一模块为商务草稿。

## 2026-12-01 · S04 商务方案

- 复用筛选和企业研究生成试点选项、公开证据和草稿，按采购历史和中标交付角色生成建议。
- 更新 README 与 Skill 登记。`python -m unittest discover -s tests -v` 共 16 项通过，真实草稿待联调。
- S09 已发布于 `f0db2cf07983a951bcc41ae8ee32e171ecb7897f`。下一模块为审批和真实事件记录。

## 2026-12-01 · S05 审批与人工触达记录

- 增加与正文、渠道及角色绑定的人工审批、已发送与回复时间线，外部通信继续由授权人员操作。复用商机和数据隔离。
- 更新 README、数据字典及 Skill 登记。`python -m unittest discover -s tests -v` 共 18 项通过，发送与回复均为 synthetic 人工事件测试。
- 方案模块已发布于 `b4b5ba47c9936f75e38bb0c42ccf81a434f7c19e`。下一模块为 S06 成本及运营统计。

## 2026-12-01 · S06 运营和成本

- 复用统一商机、档案、角色和实际沟通记录。新增 Token、人民币费用和人工时间录入，按渠道汇总并保留缺失值，零分母时不计算转化率。
- 更新 README、Skill 和数据字典。`python -m unittest discover -s tests -v` 共 19 项通过，含已知零费用、成本未知与重试。
- 审批模块已发布于 `d8cc25a21684dd204a30827b9e4846b0498fdfdb`。下一模块为真实样本联调和 POC 汇总。

## 2026-12-01 · 公告更正和活动角色

- 为 `lead_enterprises` 添加兼容迁移和当前状态，保留更正前的关系。当前筛选、审核和指标排除历史角色。
- 更新数据字典并回归公告更正。`python -m unittest discover -s tests -v` 共 20 项通过。
- S06 已发布于 `4eca442416d64272843b08edf574c3dd2bf93ab9`。下一模块为公开数据和全链路验收。

## 2026-12-01 · 跨渠道回归验收

- 新增从 CLI 复导、筛选、生成稿件、统计和 SQLite 完整性检查的 synthetic 回归。坏批次整体回滚。
- 根据实际验证覆盖的公开组织名称补充招投标管理中心的岗位映射。审批测试使用稳定的历史时间。
- `python -m unittest discover -s tests -v` 共 22 项通过。用于公告更正的提交 `7cd9e98fb995c8e4ba35ec12d515fca35cca728d` 已通过 GitHub API 发布并核对。
- 下一模块为真实验证报告与交付文件索引。

## 2026-12-01 · 首轮 POC 验收报告

- 新增 [POC 验收报告](../reports/poc/final-poc-report.md)，更新 README、来源登记和 POC 验收页。
- `python -m unittest discover -s tests -v` 共 22 项通过。真实样本 6 条，机构 8 个，研究档案 4 份，生成 6 份待审草稿。SQLite 完整性与外键检查通过。
- 外部数据 API 和平台费用为 0 元，Token、模型账单和人工耗时未知。真实审批、触达和回复为零。
- 跨渠道回归 `903cd94d0533fbda09b9419ca36a5704cb670f76` 已发布。下一项外部验证由有权人员完成渠道授权和草稿审核后开始。
