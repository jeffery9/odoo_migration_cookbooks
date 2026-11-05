# 16→17 待核实追踪表（work/16to17）

修订 SOP：确认来源 → 回写烹饪书与 `odoo-migration/odoo-16-to-17-migration/references/*.md` →
跑 `work/16to17/check_cookbook_consistency.py` 复核一致性 → 在下方标记 `[CLOSED]`。

核查日期：2026-11-01（第二轮回溯：源码级全量重写）。

## A. 作用域红线（本对不得越界，已源码坐实）

| # | 项 | 真实归属 | 判据 |
|---|---|---|---|
| A1 | `<tree>` → `<list>` | 18.0 | 17.0 `ir_ui_view.py:163` 选单含 `('tree','Tree')`；18.0 全树无 |
| A2 | `kanban-box` → `card` | 18.0 | 17.0 全树 0 处 `t-name="card"` |
| A3 | `name_get` **移除** | 18.0 | 17.0 `models.py:1694-1712` 仅 `DeprecationWarning` |
| A4 | `check_access_rights`/`user_has_groups`/`check_recursion`/`inselect` 移除 | 18.0 | 17.0 `models.py`、`osv/expression.py` 仍有 |
| A5 | `group_operator` → `aggregator` | 晚于 17.0 | 17.0 `fields.py` 11 处仍是 `group_operator` |
| A6 | `type='json'` → `jsonrpc` | 晚于 17.0 | 17.0 `http.py` 仍是 `type='json'` |
| A7 | `res.groups.category_id` → `privilege_id` | 晚于 17.0（`[verify]` 19.x） | 17.0 `res.groups` 不变 |
| A8 | `ir.model.access.csv` → `ir.access.csv` | 19→20 | 17.0 格式不变 |
| A9 | SCSS 编译移除 | 晚于 17.0 | 17.0 `requirements.txt` 含 `libsass` |
| A10 | Owl 3 / `setup()` 强制化 | 19.0 | 16/17 均 Owl 2 |

## B. 本轮核实结论（CONFIRMED）

| # | 结论 | 取证 |
|---|---|---|
| R1 | `attrs`/`states` 17.0 硬拒 | `ir_ui_view.py:394`；16.0 `:82-95` 接受 |
| R2 | `active_*` 弃用发生在**表达式**层 | `ir_ui_view.py:2940-2941` |
| R3 | Python 字段 `states` 只告警、语义失效 | `fields.py:539-540` vs 16.0 `:640/:894` |
| R4 | `name_get` 弃用是 **17.0** 引入（非 16.4） | `models.py:1694-1712`；16.0 `:1574` 无告警 |
| R5 | 钩子 `(cr, registry)` → `env` | 16.0 `loading.py:251` vs 17.0 `:247` |
| R6 | `get_resource_path` 移除、`file_path` 接管 | 16.0 `tools/misc.py` 有；17.0 零命中 |
| R7 | `SQL()` 是 17.0 新增 | `17.0 odoo/tools/sql.py` 独有 |
| R8 | `column_invisible` **不是** 17.0 变更 | 16.0 核心视图已在用 |
| R9 | `mail.channel` → `discuss.channel` **属 16→17** | `discuss_channel.py:32`；16.0 无该模型 |
| R10 | `note.note` 在 16.0 存在、17.0 随 `note` 模块移除 | 16.0 `addons/note/__manifest__.py`；17.0 无目录，新增 `project_todo` |
| R11 | 科目表模板族 10 个模型移除、CSV 驱动 | 模型集 diff + `chart_template.py:89/157/695` |
| R12 | `payment.icon` → `payment.method`，provider/tx 字段重排 | `payment_method.py:10` + 字段集对照 |
| R13 | `sms.api` → `SmsApi` 类 + `_get_sms_api_class()` | `sms/models/res_company.py:9` |
| R14 | `ir.server.object.lines` → `update_path` | `ir_actions.py:536-546` |
| R15 | `repair.fee`/`repair.line` 并入销售单/库存移动 | 字段对照 16/17 `repair.py` |
| R16 | `stock.picking.signature` **仍在** 17.0（勿误删） | `stock_picking.py:510` |
| R17 | `sale_quotation_builder` → `sale_pdf_quote_builder` | 模块目录 diff |
| R18 | `l10n_generic_coa`/`l10n_multilang`/`account_sequence` 17.0 已无 | 模块目录 diff |
| R19 | `res.partner.complete_name` 是 17.0 新增存储字段 | `res_partner.py:210/366`；16.0 无 |

## C. 仍 OPEN

| # | 项 | 标注 | 动作 |
|---|---|---|---|
| V1 | PostgreSQL 17.0 精确下限（12 / 13 / 14） | `[verify]` | 查部署环境 `sql_db.py` 版本校验 |
| V2 | Bootstrap 5 / jQuery 在 17.0 的实际状态 | `[verify]` | 检查 `web.assets_frontend` 真实依赖 |
| V3 | 旧 `o_setting_*_pane` 的错位程度 | `[verify]` | 17.0 仍残留 5 处，实机确认渲染 |
| V4 | `mail.channel_*` XML ID 是否同步改名 | `[verify]` | 在 17.0 实例逐个 `env.ref` 验证 |
| V5 | EE 财务报表 handler 迁移细节 | `[EE-verify]` | 按自定义报表行逐个对照 |
| V6 | `payment.method` 的 code 约定 | `[verify]` | 以 `payment_stripe`/`payment_adyen` 为样板 |
| V7 | `repair` 重写后的开票链路 | `[verify]` | 实机验证 `sale_order_id` → 发票 |
| V8 | `note` → `project_todo` 的官方迁移路径 | `[verify]` | 查 OpenUpgrade 17.0 是否有 `note` 脚本 |
| V9 | `owl="1"` 在 17.0 是否仍被接受 | `[verify]` | 17.0 仍有 7 个文件使用，语义待确认 |

## D. 本轮推翻的旧结论（本工作台此前写错，已改）

- `mail.channel`→`discuss.channel` 被判为"18.0" → **错**，属 16→17（R9）。
- `note.note` 被判为"17+ 都不存在，纯属虚构" → **错**，16.0 存在、17.0 移除（R10）。
- `column_invisible` 被判为"17.0 新要求" → **错**，16.0 已有（R8）。
- Python 字段 `states` 被判为"被拒" → **错**，只告警（R3）。
- `name_get` 被判为"自 16.4 弃用" → 无法在 16.0 分支验证，按源码记 **17.0**（R4）。
- `SQL()` 被判为"16→17 不变" → **错**，17.0 新增（R7）。
- "16→17 没有模型硬断裂" → **错**，CE 移除 55 个模型（第 8 章）。
- `sale_quotation_builder` 被判为"仍存在" → **错**，已改名（R17）。
