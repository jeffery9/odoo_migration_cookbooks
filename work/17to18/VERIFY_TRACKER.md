# 17→18 核实追踪表（中间产物 · 修订时复用）

> 汇总 `../../cookbooks/Odoo_Migration_Cookbook_17_to_18.md` 与 `odoo-migration/odoo-17-to-18-migration/references/*.md` 的核实状态。
> 修订 SOP：① 取一项 → ② 本地 `git` 比对 CE `17.0`/`18.0`（EE 项对照 EE 同分支）→ ③ 确认后同步改 Cookbook 与 references 两边 → ④ 跑 `python3 work/17to18/check_cookbook_consistency.py`。
>
> **本轮（2026-11-01）方法升级**：不再依赖 GitHub raw / changelog 二手，改为**本地仓库 `git show` 逐行取证**（CE `/Volumes/ssd-1tb/_repos/odoo`、EE `/Volumes/ssd-1tb/_repos/odoo-enterprise`）。所有 CONFIRMED 项均带 `文件:行号`。

## A. 红线（不得在本版本对里误报）

| # | 项 | 判定 | 依据 |
|---|---|---|---|
| A1 | `colors=` → `decoration-*` | **不是 17→18** | 两版 `colors=` 仅出现在 `<progressbar colors='{json}'>`（`crm_lead_views.xml:391` 两版同形）；`decoration-` 17.0 已有 520 处 |
| A2 | `fields_view_get()` → `get_views()` | **不是 17→18** | 18.0 `odoo/models.py` 无 `def fields_view_get`；两版残留仅在测试函数名 |
| A3 | `column_invisible` 是 18.0 新要求 | **16.0 起就有** | `VIEW_MODIFIERS` 17.0 `ir_ui_view.py:37` / 18.0 `:34` |
| A4 | `attrs` / `states` 在 18.0 才被拒 | **16→17 已拒** | 18.0 `ir_ui_view.py:385-387` 沿用 17.0 同一段 |
| A5 | `type='json'` → `jsonrpc` | **18.1+** | 18.0 `odoo/http.py:702` 仍写 `'json'` |
| A6 | `models.Constraint` / `models.Index` | **18.1+** | 17.0 与 18.0 全树 0 命中 |
| A7 | `from odoo import Domain` | **18.1+** | 18.0 `odoo/__init__.py` 无该导出 |
| A8 | ORM 包拆分（`odoo/orm/`） | **18→19** | 18.0 顶层目录与 17.0 几乎一致，仅多 `_monkeypatches` |
| A9 | OWL 3 / 组件重写 | **18→19** | `owl.js` 两版同 sha256 |
| A10 | `stock.move.product_uom` → `product_uom_id` | **19.0** | 18.0 `stock_move.py:68` 仍是 `product_uom` |

## B. 本轮核实结论（CONFIRMED）

| # | 项 | 结论 | 取证 |
|---|---|---|---|
| R1 | `ir.property` | 模型整个删除 | 17.0 `ir_property.py:38` → 18.0 全树 0 命中 |
| R2 | company_dependent 存储 | 本表 jsonb 列，公司 id 为键 | 18.0 `fields.py:178-183`、`column_type :774` |
| R3 | jsonb 字段约束 | 不能 required/translate、强制 copy=False、index=`btree_not_null`、prefetch=`company_dependent` | 18.0 `fields.py:461-471` |
| R4 | 默认值回退 | 走 `ir.default`（模型仍在） | 18.0 `fields.py:785-792` |
| R5 | `<tree>` 类型 | 从枚举移除，且 type 由 arch 根标签推导 | 17.0 `:163` → 18.0 `:153-161`、`:506` |
| R6 | `view_mode` 默认值 | `tree,form` → `list,form` | 17.0 `ir_actions.py:280` → 18.0 `:312` |
| R7 | `view_mode` 校验 | 只查重复/空格，**不查取值** → `tree` 静默失效 | 18.0 `ir_actions.py:294-300` |
| R8 | `name_get` | 移除，且有构建级弃用测试 | 17.0 `models.py:1694` → 18.0 无；`test_deprecation.py:31-37` |
| R9 | 四个已删属性 | `view_init` / `_needaction` / `_sql` / `_execute_sql` 被测试拦截 | 18.0 `test_deprecation.py:7-12` |
| R10 | `_name_search` | 移除；18.0 `name_search` 直接搜 display_name | 17.0 `:1773` → 18.0 `:1885`、`:1911-1913` |
| R11 | `_search_display_name` | 18.0 新钩子 | 18.0 `models.py:1823` |
| R12 | 权限 API | `check_access`/`has_access` 新增；`check_access_rights`/`check_access_rule` **仍存在但弃用** | 18.0 `models.py:4442/4459/4503/4520` |
| R13 | `user_has_groups` | **移除** | 17.0 `:1559` → 18.0 无；`res_users.py:1159,1191` |
| R14 | `_check_recursion` → `_has_cycle` | 改名 + **返回值语义反转** | 17.0 `:5657` → 18.0 `:6012` |
| R15 | `group_operator` → `aggregator` | **弃用但自动映射 + 告警** | 18.0 `fields.py:326`、`:480-482` |
| R16 | `inselect` | 30 → 0，移除 | 两版计数 |
| R17 | `product.detailed_type` | 移除（178 → 0） | 17.0 `product_template.py:50-59` |
| R18 | `product.type` 新枚举 | consu/service/**combo**，无 `product` 值 | 18.0 `:59-71` |
| R19 | `is_storable` | 18.0 定义在 `stock` | 18.0 `stock/models/product.py:714` |
| R20 | `product.priority` → `is_favorite` | Selection → Boolean | 17.0 `:148` → 18.0 `:174` |
| R21 | `pos.combo` → `product.combo` | 上移到 product 核心 | 17.0 `pos_combo.py:19` → 18.0 `product/product_combo.py:8` |
| R22 | `mrp.document` | **并入** `product.document` + `attached_on_mrp` | 17.0 `mrp_document.py:11` → 18.0 `mrp/models/product_document.py:10,13` |
| R23 | `stock.assign.serial` | 移除（仅 i18n 残留；18.0 mrp 测试仍在用=官方漏改） | 17.0 `stock_assign_serial_numbers.py:9` |
| R24 | `ir.cron` | `numbercall`/`doall`/`past_nextcall` 移除 → `remaining`/`done`/`deactivate`/`failure_count` 等 | `ir_cron.py` 字段 diff |
| R25 | `account.move` | `to_check`→`checked`（**语义反转**）、`payment_id`→`origin_payment_id` 等 | `account_move.py` 字段 diff |
| R26 | 伙伴对账字段 | `has_unreconciled_entries`/`last_time_entries_checked` 6→0 | 计数 |
| R27 | `account_lock` / `account_audit_trail` | 模块并入 `account` | 18.0 `account/models/account_lock_exception.py` |
| R28 | `mail.partner.device` → `res.device` | 模型迁到 base（+`res.device.log`） | 18.0 `base/models/res_device.py:16,176` |
| R29 | `mail.notification.web.push` → `mail.push` | 改名 | 18.0 `mail/models/mail_push.py:15` |
| R30 | `mail.shortcode` | 彻底移除（全树 0） | 两版计数 |
| R31 | 支付提供方模块 | alipay/ogone/payulatam/payumoney/sips 移除；nuvei 新增 | 模块集 diff |
| R32 | `payment.provider.show_*` | 9 个移除 | 字段 diff 42→33 |
| R33 | `payment.transaction.callback_*` | 5 个移除 | 字段 diff 35→30 |
| R34 | `sale_product_configurator` 三兄弟 | 并入 sale/pos_sale/website_sale | 18.0 `sale/controllers/product_configurator.py` |
| R35 | EE 预算族 | `crossovered.budget` 三模型 → `budget.analytic`/`budget.line`/`budget.report`/`budget.split.wizard` | EE 两版 `account_budget/models/` |
| R36 | `documents.folder` | 并入 `documents.document(type='folder')` | 18.0 `documents_document.py:87,131` |
| R37 | EE `account_consolidation` / `sale_ebay` | 整模块移除 | EE 模型分族清零 |
| R38 | `certificate.certificate` | 新模块统一各国证书 | 18.0 `certificate/models/certificate.py:21` |
| R39 | `html_editor` | 18.0 新模块，`web_editor` 依赖它 | 两版 manifest |
| R40 | OWL 运行时 | **逐字节相同**（同 sha256）；jQuery 仍在但拆包 | `owl.js` sha256 对比 |
| R41 | codemod 清单 | 18.0 只有 `17.5-00-example.py` + `17.5-01-tree-to-list.py` | `git ls-tree` |
| R42 | Python 地板 | 3.10 ≤ v < 3.14 | 18.0 `odoo/__init__.py:19-20` |

## C. 仍待核（[verify]）

| # | 项 | 状态 | 核实方法 |
|---|---|---|---|
| V1 | 非存储 related 字段搜索是否改为抛错 | open | 18.0 上用 domain 搜 related 非存储字段实测 |
| V2 | `copy()`/`copy_data()` 多记录边界 | open | 读 18.0 `odoo/models.py` 的 `copy`/`copy_data` 实现 |
| V3 | PostgreSQL 最低版本 | open | 18.0 未在 `release.py` 硬编码 PG 版本；查官方 setup/部署文档 |
| V4 | POS 前端 OWL 化程度（自定义 widget 失效面） | open | 对比 `point_of_sale/static/src/` 目录结构 |
| V5 | `payment.provider.show_*` 的视图层替代字段 | open | 读 `payment/views/payment_provider_views.xml` |
| V6 | EE `hr_payroll` 工资条附件重构字段级差异 | open | 对比 EE 两版 `hr_payroll/models/hr_payslip.py` |
| V7 | `l10n_*` 证书迁移脚本是否存在 | open | 查各 `l10n_*` 的 `migrations/18.0/` |
| V8 | `account.move.send` 向导 18.0 是否再改 | open | 对比两版 `account/wizard/account_move_send.py` |
| V9 | `ir.attachment` → `product.document` 的 `_inherits` 迁移路径 | open | 读 OpenUpgrade 18.0 脚本 |

## D. 本轮推翻的旧结论

| # | 旧结论 | 实际 | 影响面 |
|---|---|---|---|
| D1 | "`colors` 属性在 18.0 移除，改 `decoration-*`" | 不是 17→18 变更（见 A1） | Cookbook 旧 1.1/4.2、`views-qweb.md` §2、scanner `view-list-colors` |
| D2 | "`fields_view_get` → `get_views` 属 17→18（`[verify]`）" | 不是 17→18 变更（见 A2） | Cookbook 旧 4.7、scanner 规则 |
| D3 | "`states` 字段属性移除属 17→18（`[verify]`）" | 16→17 已移除，17.0 即不合法（见 A4） | Cookbook 旧 4.6 |
| D4 | "`kanban-box` 版本归属存疑（`[verify]`）" | 18.0 明确弃用 + 告警（`ir_ui_view.py:1516`），非移除 | Cookbook 旧 4.5 |
| D5 | "`check_access_rights` / `check_access_rule` 在 18.0 移除，会 `AttributeError`" | 仍在，仅弃用 + 告警 | Cookbook 旧症状表、SKILL hard rules、`orm-api.md` §3 |
| D6 | "`check_recursion` → `has_cycle`（纯改名）" | `_check_recursion` → `_has_cycle`，返回值语义**反转** | `orm-api.md` §4 |
| D7 | "`mrp.document` 移除后改挂 `ir.attachment`，无搬迁" | **并入** `product.document` + `attached_on_mrp` | Cookbook 旧 6.3.4、SKILL 模型表 |
| D8 | "`type='json'`→`jsonrpc` 属 17→18 清理范围" | 18.1+，18.0 仍是 `json` | 旧 scanner 规则、旧 §5.1 |
| D9 | "ORM 包布局在 17→18 重组" | 18→19 | SKILL 旧模型表末行 |
| D10 | "17→18 没有 `ir.property` 相关断裂（旧书完全未提）" | **头号断裂**：模型删除 + 存储改 jsonb + 必须写数据迁移 | 全书新增第 2 章 + `ir-property-jsonb.md` |
| D11 | 模型规模 1216/815/1951（旧口径） | 1186/762/1897（严格口径，剔除 `comodel_name=` 假阳性） | Cookbook 0.2 |

## 备注

- 与 18→19 相比，17→18 的 `[verify]` 少得多：破坏面以"源码里查得到的删除/改名"为主，残余集中在基础设施层（PG 版本、POS 前端、迁移脚本细节）。
- EE 侧的断裂已基本补齐（R35–R38），但 `hr_payroll` 与各国本地化的迁移脚本仍未逐一取证（V6/V7）。
- 关闭的项请在状态列标 ✅ 并注明核实 commit / 来源，便于追溯。

---

## E. 三区域重排（本轮结构变更）

本卷由「按主题排序」改成 **Core / CE / EE 三段编排**（规则见
`migration-knowledge-forge/references/cookbook-zoning.md`），机械重编号由
`migration-knowledge-forge/scripts/retrofit_zones.py` 完成，配置在 `work/17to18/zone-layout.json`。
事实未变，只动顺序、编号与指针。

| 区域 | 章 | 来源（旧章） |
|---|---|---|
| Core | 1 存储层 `ir.property` / 2 ORM / 3 视图 `tree`→`list` / 4 前端 / 5 调度 `ir.cron` / 6 框架数据模型 `mail`+`base` | 2 / 3 / 1 / 10 / 6.4 / 7 |
| CE | 7 产品与组合 / 8 制造与库存 / 9 会计 / 10 支付与模块合并 | 4 / 6.1–6.3 / 5 / 8 |
| EE | 11 EE 专属断裂 | 9 |
| 跨区域 | 12 迁移实战清单 | 11 |

一条变更因归属 `base` 从 CE 章节迁入 Core：

| 条目 | 原位置 | 新位置 | 归属依据 |
|---|---|---|---|
| `ir.cron` 调度字段重排（`numbercall`/`doall` → `remaining`/`done`） | 旧 §6.4（「制造、库存与调度」） | §5.1 | `ir.cron` 定义在 `odoo/addons/base/models/ir_cron.py`，属 `ir.*` 框架模型 |

`mail.partner.device` → `res.device` 虽标 `[zone-moved]`（`mail` → `base`），两端都是基础设施模块，
因此不跨区，仍记在 Core §6.1。

门禁：

| 项 | 命令 | 结果 |
|---|---|---|
| 三区域结构 | `check_zones.py ../../cookbooks/Odoo_Migration_Cookbook_17_to_18.md` | 0 违例 |
| 区域对齐 | `work/17to18/check_cookbook_consistency.py` | 49 token 一致；9 份参考表；CE×1 / CE+EE×2 / CORE×6 |
| Markdown | `check_markdown.py <cookbook>` | 0 issue |
| 正文零丢失 | 旧/新正文行多重集比对 | 4 处"消失"全部是含引用的行，无内容丢失 |
