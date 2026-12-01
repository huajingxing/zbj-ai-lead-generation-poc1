---
name: gtm-lead-operations
description: 汇总多渠道商机、档案、触达与可取得的真实成本。
---

使用 `metrics` 核对每个渠道的去重商机、角色实体数、研究覆盖与人工触达。用 `import-costs` 记录已取得的 Token、费用及工时，将未知项留空，并用同一运行标识幂等更新。无触达时回复率为空。先在 synthetic 中验证重复记录和未知成本。
