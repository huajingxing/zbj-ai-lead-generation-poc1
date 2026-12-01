# GTM-Agent 首轮 POC 验收

日期 2026-12-01。以 GitHub 的 V2.0 任务书为基线，通过 Python CLI 和 SQLite 验证双渠道发现、机构研究、筛选、商务草稿、人工审核记录和成本统计。

## 基线与实际交付

基线 `dc3d96f050996f29b6182b36f79ecc69ddf314fe` 仅有需求和 README。沿用 S01—S06 的职责、数据库实体和六维评分口径，分批实现 S01—S09 的 POC 入口。操作入口、输入和限制见 [README](../../README.md)、[Skill 登记](../../docs/skill-registry.md) 和 [开发日志](../../docs/development-log.md)。

## 真实来源联调

| 项目 | 结果 |
| --- | ---: |
| 猪八戒需求 | 2 |
| 公开招标公告 | 1 |
| 中标或成交公告 | 3 |
| 独立机构档案 | 8 |
| 采购方 / 中标方 / 代理 | 3 / 3 / 2 |
| 有事实记录的研究档案 | 4 |
| 有来源的职务或部门 / 官方入口 | 2 / 1 |
| 已输出筛选和待审核草稿 | 6 |
| 真实审批 / 触达 / 回复 | 0 / 0 / 0 |

两渠道各复导两次，SQLite 保持 6 条商机及 6 份公告或项目来源证据。两个猪八戒样本详情未公开雇主与发布时间，字段留空。采购方中有一条公告缺明示单位，保留未知。采购方档案验证机构介绍与 AI 方向，三家中标方的证据限于公开成交角色，进一步需求及合作价值待核实。已识别一个公开采购部门，其决策功能标记为推断，最终审批权仍未知。

本地保留 `data/observed/sample-validation.md`、SQLite、统一导出、独立档案、分项评分、草稿、真实成本和复跑脚本。发布内容使用聚合结果与公共来源链接。

- 猪八戒样本 [建筑节能智能体](https://m.zbj.com/xq/hQPBoGulyGktoMba.html) · [数字人教学](https://m.zbj.com/xq/xmXP8SIRNqNogl56.html)
- 公共采购样本 [常州招标公告](https://zfcg.changzhou.gov.cn/html/ns/class_fscg_gkzbgg/99049900283072.html) · [盐田成交公示](https://www.yantian.gov.cn/ytjyj/gkmlpt/content/12/12863/post_12863177.html) · [松江成交公告](https://www.songjiang.gov.cn/xwzx/001004/001004002/20260311/4e3dba42-dc45-4c2a-b0e8-a7abc49c0890.html) · [苏州成交公告](https://www.sipac.gov.cn/yqjyj/zbxxjzbgg/202611/b05df630c3f14f90bd65e252516be8b2.shtml)
- 机构核查 [学校简介](https://www.czie.edu.cn/html/909/) · [人工智能学院简介](https://znxy.czie.edu.cn/sites/html/rgzn/29361/) · [招投标管理中心](https://zb.czie.edu.cn/)

## 测试与成本

- `python -m unittest discover -s tests -v` 共 22 项通过，0 失败。使用 synthetic 用例覆盖解析、身份合并、数据隔离、事务回滚、分数未知项和人工审批记录。
- 真实样本以 CLI 运行导入、关键词筛选、证据导出、机构研究、决策部门、待审稿和统计。SQLite `integrity_check` 为 `ok`，`foreign_key_check` 返回空。
- 本轮外部付费数据 API 和平台费用为 0 元。Codex Token、模型费用和人工耗时未取得。成本按字段保留未知。
- 商机批量 API 权限、企查查线上授权、客户真实沟通、回复率、有效商机率与获客成本均待实际验证。样本量和实触达量不足以比较渠道效果。[API 权限核查](../../docs/api-access.md)

## 已发布的开发里程碑

| Git 提交 | SHA | GitHub main |
| --- | --- | --- |
| docs(project): audit existing GTM-Agent and define upgrade baseline | [`0425777`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/042577728266dd9069f747de01d0752811600471) | 已核对 |
| docs(project): document source access and POC architecture | [`dbb53d9`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/dbb53d956f4131f0ff93d5eb6c11e387fc42c3f5) | 已核对 |
| feat(zbj): import and search reviewed marketplace leads | [`33f35c1`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/33f35c1fa839c330bce6daeffb0828b3ae5418ae) | 已核对 |
| feat(tender): parse procurement notices and awardee roles | [`69b2015`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/69b20152a7c2d376bcbdb5dc838034112af470ad) | 已核对 |
| feat(entity): resolve reviewed enterprise identities across channels | [`ff9b877`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/ff9b87749ba12db971c9fdce8a89eae33518f7d9) | 已核对 |
| feat(research): build source-backed enterprise dossiers | [`2869fdb`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/2869fdbfa332a9ed97be58b0d3d34d588efc74bb) | 已核对 |
| feat(qualification): score evidence and keep unknown dimensions | [`1653201`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/165320131eb85ba9beed815f5daf375924036bbb) | 已核对 |
| feat(decision): map public positions and official entry points | [`f0db2cf`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/f0db2cf07983a951bcc41ae8ee32e171ecb7897f) | 已核对 |
| feat(solution): generate evidence-backed proposal drafts | [`b4b5ba4`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/b4b5ba47c9936f75e38bb0c42ccf81a434f7c19e) | 已核对 |
| feat(outreach): record approvals and confirmed external events | [`d8cc25a`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/d8cc25a21684dd204a30827b9e4846b0498fdfdb) | 已核对 |
| feat(operations): track observed costs and channel metrics | [`4eca442`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/4eca442416d64272843b08edf574c3dd2bf93ab9) | 已核对 |
| fix(storage): retire corrected source roles from current counts | [`7cd9e98`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/7cd9e98fb995c8e4ba35ec12d515fca35cca728d) | 已核对 |
| test(poc): verify CLI workflow and rollback | [`903cd94`](https://github.com/huajingxing/zbj-ai-lead-generation-poc1/commit/903cd94d0533fbda09b9419ca36a5704cb670f76) | 已核对 |

HTTPS Git 传输中断后的里程碑使用 Git Credential Manager 的认证经 GitHub Git Data API 发布，并核对本地和远端对象 SHA 一致。
