# 18→19 核实追踪表（中间产物 · 修订时复用）

> 本表记录 `../../cookbooks/Odoo_Migration_Cookbook_18_to_19.md` 与 `odoo-migration/odoo-18-to-19-migration/references/*.md` 的**取证轨迹**：哪些结论已被源码钉死、哪些还开着、哪些是旧版写错后被本轮推翻的。
>
> **本轮核实（2026-11-01）方法**：全部结论回到本地 **CE `/Volumes/ssd-1tb/_repos/odoo`** 与 **EE `/Volumes/ssd-1tb/_repos/odoo-enterprise`** 的 `18.0` / `19.0` 分支直读（`git show` / `git grep`），**不采信社区文章作为结论**。社区说法只出现在 D 表的"推翻"栏里。
>
> 修订 SOP：① 取一项 → ② 到两个本地树比对 → ③ 确认后改写 Cookbook **与** references 两边 → ④ 跑 `python3 work/18to19/check_cookbook_consistency.py`（须 EXIT=0）→ ⑤ 扫描器双向冒烟。

## A. 红线（任何时候都不能违反）

| # | 红线 | 违反后果 |
|---|---|---|
| A1 | `stock.valuation.layer` 是**模型删除 + 语义搬迁**，不是改名 | 写一条 RENAME 迁移会让所有成本报表永久空表 |
| A2 | `_sql_constraints` 在 19.0 **只告警、不建约束** | 升级"成功"但唯一索引不存在，脏数据静默入库 |
| A3 | `res.groups` 从来没有 `groups_id` 字段 | 写出 `res.groups.groups_id → group_ids` 是凭空造字段 |
| A4 | `uom.uom.factor` **同名不同义**，不能按改名处理 | `qty * factor` 全部算错且不报错 |
| A5 | `procurement.group` **没有**后继；`stock.reference` 不是替代 | 把分组语义映射到 `stock.reference` 会丢业务含义 |
| A6 | 18→19 的 ACL 文件格式**不变** | 套用 19→20 的 `ir.access.csv` 会让模块装不上 |
| A7 | OWL 在 18.0/19.0 **逐字节相同** | 为 18→19 排 JS 重写 = 白干一遍，20.0 还要再干 |
| A8 | `check_access_rights` / `check_field_access_rights` / `toggle_active` / `read_group` 是**弃用**不是移除 | 当成硬断裂排期会误伤可用代码 |
| A9 | 19.0 树里**没有** `19.x-*` codemod | 引用不存在的 codemod 名称会让执行步骤落空 |
| A10 | 模型集 diff 不能当断裂清单 | CE "移除 207 个模型"里 200+ 是 `test_new_api.*`→`test_orm.*` 改名 |

## B. 本轮源码核实（CONFIRMED）

| # | 结论 | 取证位置 |
|---|---|---|
| R1 | `ir.property` 之后的存储层在 18.0 已定型，本步不再动 | 18.0 `odoo/fields.py`（jsonb + `get_company_dependent_fallback`） |
| R2 | `odoo/models.py`/`api.py`/`fields.py` 在 19.0 变包，实现进 `odoo/orm/`（22 文件） | 19.0 `odoo/models/__init__.py`、`odoo/orm/*`；`odoo/init.py` 替代 `odoo/__init__.py` |
| R3 | `@api.returns` 在 19.0 不存在 | 19.0 `odoo/orm/decorators.py` 无 `returns`；`odoo/api/__init__.py` 不导出 |
| R4 | `from odoo import registry` 失效 | 19.0 `odoo/init.py` 只暴露 `SUPERUSER_ID`/`_`/`_lt`/`Command` |
| R5 | `get_module_resource` 19.0 全树 0 处；`get_resource_from_path` **两版都有**（不是 19.0 新增） | 18.0/19.0 `odoo/modules/module.py` |
| R6 | `_cr`/`_uid`/`_context` 兼容 property 在 19.0 全无 | 18.0 `odoo/models.py:6270-6272` → 19.0 `odoo/orm/models.py` 无 |
| R7 | `read_group` 19.0 加 `@api.deprecated`；`formatted_read_group` 18.0 不存在 | 18.0 `models.py:2819` → 19.0 `orm/models.py:2754-2755`；`addons/web/models/models.py:802` |
| R8 | `check_field_access_rights` **弃用但仍存在**；`_check_field_access:3390` + `_has_field_access:3375` 新增 | 19.0 `odoo/orm/models.py` |
| R9 | `toggle_active` 弃用（`:5802-5803`）；`_apply_ir_rules` 19.0 0 处 | 19.0 `odoo/orm/models.py` |
| R10 | `_sql_constraints` 走 warn-only 分支；`_table_objects` 是唯一收集源 | 19.0 `odoo/orm/model_classes.py:159-165`、`odoo/orm/models.py:428/3268-3273` |
| R11 | 表对象类位置 | 19.0 `odoo/orm/table_objects.py:26/79/125/185` |
| R12 | 纯 CE 18.0 **没有** `Constraint`/`TableObject` 类，`_sql_constraints` 仍完整生效 | 18.0 `odoo/models.py:609/730/824-864`；`git grep "class Constraint" 18.0` 为 0 |
| R13 | `Domain` 类 19.0 新增（`domains.py:196`），经 `odoo/fields/__init__.py:20` 导出 | 18.0 全树无 `Domain` class（只有 `osv/expression.py:766 class expression`） |
| R14 | `res.groups` 拆文件 + privilege 模型 | 18.0 `res_users.py:176/184/191/1464/199` → 19.0 `res_groups.py:17/36/39/71`、`res_groups_privilege.py:5-14` |
| R15 | `res.users.groups_id` → `group_ids`（`:386` → `:257`），新增 `all_group_ids` | 19.0 `res_users.py` |
| R16 | 19.0 py 里 `groups_id` **全树 0 处**（说明改名彻底） | `git grep -c "\bgroups_id\b" 19.0 -- "*.py"` = 0 |
| R17 | ACL 文件与 `perm_*` 列在 19.0 未变（224 个 `ir.model.access.csv`，0 个 `ir.access.csv`） | 19.0 树内统计 |
| R18 | `uom.category` 移除，`uom.uom` 树化 | 18.0 `uom_uom.py:12/45` → 19.0 `:18`（`relative_factor:41`、`relative_uom_id:42`） |
| R19 | 换算唯一正确入口 | 19.0 `uom_uom.py:147` `_compute_quantity`、`:196` `_compute_price` |
| R20 | `stock.valuation.layer` 文件在 19.0 不存在；估值字段在 `stock_account/models/stock_move.py:24-53` | 19.0 树 |
| R21 | `product.value` 新增 | 19.0 `stock_account/models/product_value.py:17` |
| R22 | `stock.package` 新增于 `stock_package.py:18`；`package_level` 全树 0 | 19.0 树 |
| R23 | `stock.move.name` 字段声明数 0；`description_picking:52` | 19.0 `addons/stock/models/stock_move.py` |
| R24 | `stock.picking.date` 移除；`scheduled_date:595`、`date_deadline:599` | 19.0 `stock_picking.py` |
| R25 | `stock.move` 仍叫 `product_uom`（`uom_id` 是 19→20） | 19.0 `stock_move.py:67` |
| R26 | `procurement.group` / `account.fiscal.position.tax` / `product.packaging` / `stock.package_level` / `res.partner.title` / `hr.candidate` / `hr.expense.sheet` / `sale.order.option` / `sale.order.cancel` / `mail.resend.*` 在 19.0 全树 0 | 模型集 diff + 逐名 `git grep` |
| R27 | `hr.version` 是 19.0 新增，`hr_contract` 模块目录消失 | 19.0 树 |
| R28 | `res.partner` 的 `mobile`/`shortcut`/`title` 三处字段声明 18.0=3 → 19.0=0 | `odoo/addons/base/models/res_partner.py` |
| R29 | `test_new_api` → `test_orm`；`test_orm` 是 19.0 新模块名 | 模块清单 diff |
| R30 | `web_editor` 19.0 无目录；`html_builder` 为新增模块 | 模块清单 diff |
| R31 | `kanban-box` 兼容分支：18.0 `kanban_arch_parser.js:25`（`LEGACY_KANBAN_BOX_ATTRIBUTE`）+ `:153` `console.warn` → 19.0 只剩 `:8 KANBAN_CARD_ATTRIBUTE = "card"` | 两版 JS |
| R32 | `target` 选单 18.0 含 `('inline', 'Inline Edit')`（`ir_actions.py:311`），19.0 不含；两版**都没有** `target="inline"` 的实际用法 | 两版 `ir_actions.py` |
| R33 | `type='json'` → `jsonrpc` 的弃用文案在 19.0 `odoo/http.py:815`，18.0 无此路径 | 两版 `http.py` |
| R34 | `authenticate` 18.0 `classmethod (cls, db, credential, user_agent_env)` `res_users.py:951` → 19.0 实例方法 `(self, credential, user_agent_env)` `:784` | 两版 `res_users.py` |
| R35 | `track_visibility` 兼容 `getattr`：17.0/18.0 有（18.0 `mail_thread.py:591`），19.0 全树 0 | 三版 grep |
| R36 | 升级代码脚本共 9 个，无 `19.x-*` | 19.0 `odoo/upgrade_code/` |
| R37 | `upgrade_code` CLI 只有 `--script/--from/--to/--glob/--dry-run/--addons-path`，**没有 `-m`**；退出码 `int(is_dirty)` | 19.0 `odoo/cli/upgrade_code.py:183-215/132-136` |
| R38 | `18.1-02-route-jsonrpc` 只扫路径含 `controllers` 的 py，且只替换带尾逗号的 `type="json",` / `type='json',` | 19.0 `odoo/upgrade_code/18.1-02-route-jsonrpc.py` |
| R39 | `18.5-00-deprecated-properties` 的正则是 `\._(cr\|uid\|context)\b` → `.env.\1`，只覆盖三个属性 | 19.0 同名脚本 |
| R40 | `18.1-00-sql-constraint` 的正则是 `\b_sql_constraints\s*=\s*\[([^\]]+)]` | 19.0 同名脚本 |
| R41 | `owl.js` 17.0/18.0/19.0 三版 sha256 相同（`284adc93…4b4e`）；20.0 头部改为打包形态 | 三版 `shasum -a 256` |
| R42 | `MIN_PY_VERSION = (3, 10)` 在 18.0 与 19.0 相同 | `git grep "MIN_PY_VERSION = "` |
| R43 | EE 侧模块改名与整族移除（`account_disallowed_expenses`→`account_fiscal_categories`、`account_auto_transfer`→`account_transfer`、`*_contract` 族塌缩） | EE `18.0` / `19.0` 模块清单 diff |
| R44 | 18→19 规模：CE 模型 1318→1350、模块 656→665；EE 模型 884→1059、模块 683→787；去重 2141→2345 | 严格口径测量（见 `RESEARCH_SOURCES.md` A.2） |

## C. 仍然待核（V1–V9）

| 编号 | 待核内容 | 为什么没定论 |
|---|---|---|
| V1 | `mail.resend.*` 移除后官方推荐的"重发失败通知"入口 | 需要按真实重发流程在 19.0 里定位调用点 |
| V2 | `account.journal.account_control_ids` 移除后的替代（是否由 `account_fiscal_categories` 承担） | CE 与 EE 同时在动，需要业务场景才能定 |
| V3 | `stock.valuation.layer` 存量 → `stock.move.value` 的官方迁移脚本 | 19.0 树内无 `migrations/`；可能只在 upgrade 服务侧 |
| V4 | `pos_preparation_display` 移除后是否有后继模块 | 移除确认，替代未确认 |
| V5 | `uom.category` 存量 → `relative_uom_id` 树的映射规则 | 强依赖客户实际单位体系 |
| V6 | `l10n_nl_reports_sbr*` 5 个模块的后继 | 本地化合并方向未逐一比对 |
| V7 | EE `hr_work_entry_*` 新族与旧 `*_contract` 族的字段级对应 | 需 EE 侧逐模块字段 diff |
| V8 | `sale.order.option` 移除后"可选产品"的官方替代 | 可能迁到 `sale.order.template`，未证实 |
| V9 | `res.groups.privilege` 与 `ir.module.category` 的语义边界（是否仍需 category 记录） | privilege 自己仍带 `category_id`，层级语义需确认 |

## D. 本轮推翻的旧结论（11 条）

### D1. 把"非本版本对"当成 18→19（6 条）

| 旧结论 | 真实归属 | 证据 |
|---|---|---|
| Owl 2 → Owl 3 是 18→19 最高工作量区 | **20.0** | `owl.js` 17/18/19 三版 sha256 相同 |
| Python 下限 3.11+（3.12 推荐） | **20.0** | 两版 `MIN_PY_VERSION = (3, 10)` |
| `security/ir.model.access.csv` → `ir.access.csv` | **19.4 / 19→20** | 19.0 有 224 个旧名、0 个新名 |
| `Domain` API 自 18.1 可用 | **19.0** | 18.0 全树无 `Domain` class |
| `type='json'` → `jsonrpc` 是 18.1 的事 | **19.0** | 弃用文案在 19.0 `http.py:815`，逐字写 "Since 19.0" |
| `<tree>` → `<list>` 属 18→19 | **17→18（17.5）** | 18.0 已是 `<list>` |

### D2. 把"弃用"写成"移除"（3 条）

| 旧结论 | 实际 |
|---|---|
| `check_access_rights` / `check_access_rule` 已移除 | 19.0 `orm/models.py:4167` 仍在，弃用文案自称 "deprecated since 18.0" |
| `group_operator` 在 19 移除 | 17.2 就改成 `aggregator`，18.0 已按新名走 |
| `kanban-box` 在 18→19 移除（此前） | 18.0 只是 `console.warn`；**19.0 才拆掉兼容分支**——方向对，但"18.0 已移除"的描述是错的 |

### D3. 把"合并"写成"删除"（1 条）

| 旧结论 | 实际 |
|---|---|
| `mrp.document` 直接移除 | 17→18 已并入 `product.document` + `attached_on_mrp`；按"删模型"处理会丢附件关联 |

### D4. 纯改名实为语义反转（1 条）

| 旧结论 | 实际 |
|---|---|
| `_check_recursion` → `_has_cycle` 是改名 | 返回值语义反转（旧 True=有环，新 True=成功），属 17→18 |

### D5. 凭空字段（本轮额外发现）

| 旧结论 | 实际 |
|---|---|
| `res.groups.groups_id` → `group_ids` | `res.groups` 两版都没有 `groups_id`；真正改名的是 `res.users.groups_id` |
| `_check_field_access` 在 19.0 不存在 | 存在于 `orm/models.py:3390`；`_has_field_access` 在 `:3375`，两者并存 |

> 关闭一项请在状态列标 ✅ 并写明取证行号，便于追溯。

---

## E. 三区域重排（本轮结构变更）

本卷由「按主题排序」改成 **Core / CE / EE 三段编排**（规则见
`migration-knowledge-forge/references/cookbook-zoning.md`），机械重编号由
`migration-knowledge-forge/scripts/retrofit_zones.py` 完成，配置在 `work/18to19/zone-layout.json`。
事实未变，只动顺序、编号与指针。

| 区域 | 章 | 来源（旧章） |
|---|---|---|
| Core | 1 框架与运行时 / 2 约束 / 3 ORM / 4 安全 / 5 视图与前端 / 6 HTTP / 7 框架数据模型 | 1 / 2 / 3 / 4 / 10 / 11 / 8.4+9.3 |
| CE | 8 单位与产品 / 9 库存与估值 / 10 会计 / 11 人力资源 / 12 销售与会员 | 5 / 6 / 7 / 8.1–8.3 / 9.1–9.2 |
| EE | 13 EE 专属 | 12 |
| 跨区域 | 14 codemod 与迁移实战清单 | 13 |

三条变更因归属 `base`/`mail` 或视图引擎，从 CE 章节迁入 Core：

| 条目 | 原位置 | 新位置 | 归属依据 |
|---|---|---|---|
| `res.partner` 侧字段（`mobile`/`shortcut`/`title` 移除，`main_user_id` 等新增） | 旧 §8.4 | §7.1 | 定义在 `odoo/addons/base/models/res_partner.py` |
| `mail.resend.*` / `sms.resend.*` 移除 | 旧 §9.3 | §7.2 | `mail` 为基础设施模块 |
| `kanban-box` 兼容分支移除 | 旧 §9.4 | §5.4 | 改的是视图解析器（`kanban_arch_parser.js`），不是销售业务 |

门禁：

| 项 | 命令 | 结果 |
|---|---|---|
| 三区域结构 | `check_zones.py ../../cookbooks/Odoo_Migration_Cookbook_18_to_19.md` | 0 违例 |
| 区域对齐 | `work/18to19/check_cookbook_consistency.py` | 63 token 一致；10 份参考表；CE×3 / CE+EE×1 / CORE×6 |
| Markdown | `check_markdown.py <cookbook>` | 0 issue |
| 正文零丢失 | 旧/新正文行多重集比对 | 35 处"消失"全部是含引用的行（重映射所致），无内容丢失 |
