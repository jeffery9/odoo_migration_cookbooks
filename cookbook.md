# Odoo 迁移烹饪书导航 · Cookbook Index

本目录（仓库根）下 **15 本版本对烹饪书（Cookbook）** 是 Odoo 自定义模块迁移事实的**唯一权威基准**。
每本烹饪书由对应的可执行技能 `odoo-migration/odoo-{X}-to-{Y}-migration/`（压缩版，须同源）配套，
两者冲突时以本目录的烹饪书 + 上游源为准。

> 文件位置：所有烹饪书现统一收纳于 [`cookbooks/`](cookbooks/) 子目录；本文件是它们的中央导航。

---

## 快速上手

1. **确定你的版本跨度**（如 16.0 → 17.0）。
2. 在下方总表中找到对应行，点开烹饪书全文。
3. 跨多个大版本（如 14 → 20）请拆分为连续单版本跳，**逐本顺序执行**（见文末「多跳升级」）。
4. 需要自动派发到具体技能时，交给路由技能 [`odoo-migration/`](odoo-migration/)（`name: odoo-migration`）——
   它会解析源/目标版本、校验范围、拆多跳，并指向对应的 `odoo-{X}-to-{Y}-migration/`。

---

## 总索引（15 本，5.0 → 20.0）

| 源 → 目标 | 烹饪书 | 区域结构（Core / CE / EE） | 配套技能 |
|---|---|---|---|
| 5.0 → 6.0 | [cookbooks/Odoo_Migration_Cookbook_5_to_6.md](cookbooks/Odoo_Migration_Cookbook_5_to_6.md) | 单卷原创（14 章） | [odoo-5-to-6-migration](odoo-migration/odoo-5-to-6-migration/) |
| 6.0 → 7.0 | [cookbooks/Odoo_Migration_Cookbook_6_to_7.md](cookbooks/Odoo_Migration_Cookbook_6_to_7.md) | 单卷原创（14 章） | [odoo-6-to-7-migration](odoo-migration/odoo-6-to-7-migration/) |
| 7.0 → 8.0 | [cookbooks/Odoo_Migration_Cookbook_7_to_8.md](cookbooks/Odoo_Migration_Cookbook_7_to_8.md) | 单卷原创（15 章） | [odoo-7-to-8-migration](odoo-migration/odoo-7-to-8-migration/) |
| 8.0 → 9.0 | [cookbooks/Odoo_Migration_Cookbook_8_to_9.md](cookbooks/Odoo_Migration_Cookbook_8_to_9.md) | 单卷原创（16 章） | [odoo-8-to-9-migration](odoo-migration/odoo-8-to-9-migration/) |
| 9.0 → 10.0 | [cookbooks/Odoo_Migration_Cookbook_9_to_10.md](cookbooks/Odoo_Migration_Cookbook_9_to_10.md) | 单卷原创（17 章） | [odoo-9-to-10-migration](odoo-migration/odoo-9-to-10-migration/) |
| 10.0 → 11.0 | [cookbooks/Odoo_Migration_Cookbook_10_to_11.md](cookbooks/Odoo_Migration_Cookbook_10_to_11.md) | 单卷原创（17 章） | [odoo-10-to-11-migration](odoo-migration/odoo-10-to-11-migration/) |
| 11.0 → 12.0 | [cookbooks/Odoo_Migration_Cookbook_11_to_12.md](cookbooks/Odoo_Migration_Cookbook_11_to_12.md) | 单卷原创（13 章） | [odoo-11-to-12-migration](odoo-migration/odoo-11-to-12-migration/) |
| 12.0 → 13.0 | [cookbooks/Odoo_Migration_Cookbook_12_to_13.md](cookbooks/Odoo_Migration_Cookbook_12_to_13.md) | 单卷原创（13 章） | [odoo-12-to-13-migration](odoo-migration/odoo-12-to-13-migration/) |
| 13.0 → 14.0 | [cookbooks/Odoo_Migration_Cookbook_13_to_14.md](cookbooks/Odoo_Migration_Cookbook_13_to_14.md) | 单卷原创（12 章） | [odoo-13-to-14-migration](odoo-migration/odoo-13-to-14-migration/) |
| 14.0 → 15.0 | [cookbooks/Odoo_Migration_Cookbook_14_to_15.md](cookbooks/Odoo_Migration_Cookbook_14_to_15.md) | 三区域：Core 1–9 / CE 10 / EE 11 / 跨区 12（+ 附录 A） | [odoo-14-to-15-migration](odoo-migration/odoo-14-to-15-migration/) |
| 15.0 → 16.0 | [cookbooks/Odoo_Migration_Cookbook_15_to_16.md](cookbooks/Odoo_Migration_Cookbook_15_to_16.md) | 三区域：Core 1–6 / CE 7–11 / EE 12 / 跨区 13（+ 3 附录） | [odoo-15-to-16-migration](odoo-migration/odoo-15-to-16-migration/) |
| 16.0 → 17.0 | [cookbooks/Odoo_Migration_Cookbook_16_to_17.md](cookbooks/Odoo_Migration_Cookbook_16_to_17.md) | 三区域：Core 1–4 / CE 5–8 / EE 9 / 跨区 10（+ 第 0 章 + 附录 A/B/C） | [odoo-16-to-17-migration](odoo-migration/odoo-16-to-17-migration/) |
| 17.0 → 18.0 | [cookbooks/Odoo_Migration_Cookbook_17_to_18.md](cookbooks/Odoo_Migration_Cookbook_17_to_18.md) | 三区域：Core 1–6 / CE 7–10 / EE 11 / 跨区 12（+ 3 附录） | [odoo-17-to-18-migration](odoo-migration/odoo-17-to-18-migration/) |
| 18.0 → 19.0 | [cookbooks/Odoo_Migration_Cookbook_18_to_19.md](cookbooks/Odoo_Migration_Cookbook_18_to_19.md) | 三区域：Core 1–7 / CE 8–12 / EE 13 / 跨区 14（+ 3 附录） | [odoo-18-to-19-migration](odoo-migration/odoo-18-to-19-migration/) |
| 19.0 → 20.0 | [cookbooks/Odoo_Migration_Cookbook_19_to_20.md](cookbooks/Odoo_Migration_Cookbook_19_to_20.md) | 三区域：14 章 + 3 附录（全量源码重写）；早期第一卷/第二卷 PDF 留档见 [pdf/](pdf/) | [odoo-19-to-20-migration](odoo-migration/odoo-19-to-20-migration/) |

---

## 三区域契约（14→15 起落地，旧卷逐步纳入）

每本烹饪书的破坏性变更落在**三个区域** + 一个**跨区域章**，外加 `第 0 章` 导言账本：

- **Core（技术框架）**：包/导入/导出、`base`/`web*`/`mail` 基础设施、ORM·安全·视图·HTTP 引擎 API、**字段参数**、视图类型、`ir.*` 模型、CLI/codemod。
- **CE（社区版应用）**：仅社区仓库发布的业务模块变更。
- **EE（企业版应用）**：仅企业仓库发布的业务模块变更。
- **跨区域章**：手动迁移步骤、扫描清单、症状索引等不归属单一区域的内容。

判据四步、命中即止：① 符号种类 → Core；② 基础设施模块 → Core；③ 仓库 EE-only → EE，否则 CE；④ 兜底 CE。
每份配套参考表在标题后第二行声明 `> Zone:`，供路由技能按区域精确加载。

---

## 多跳升级（如 14 → 20）

拆成连续单版本跳：**14→15 → 15→16 → 16→17 → 17→18 → 18→19 → 19→20**，
每跳单独应用其烹饪书与技能，并在每跳后跑通测试再进入下一跳。
路由技能 [`odoo-migration/`](odoo-migration/) 可自动完成解析、校验与拆分。

---

## 相关入口

- 人读总览：[README.md](README.md)
- AI 代理操作手册：[AGENTS.md](AGENTS.md)
- 元技能（构建方法论与脚本）：[migration-knowledge-forge/](migration-knowledge-forge/)
- 版本知识库与跨版本模型总表：[Odoo_Version_Knowledge.md](Odoo_Version_Knowledge.md) · [Core_Models_Changelog.md](Core_Models_Changelog.md)
- 成品 PDF（排版留档）：[pdf/](pdf/)
