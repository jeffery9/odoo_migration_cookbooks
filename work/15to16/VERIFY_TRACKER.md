# 15→16 待核实追踪表（work/15to16）

核查日期：2026-11-01（本轮为源码级复盘，15.0 ↔ 16.0 双分支逐条比对）。
本文记录 15→16 交付物中标记为 `[verify]` / `[EE-verify]` 的项，
及已通过源码核实、确认**排除**出 15→16 作用域的项（含本轮推翻的 9 条流传说法）。

## A. 已源码核实、确认"不在 15→16 作用域"的项（红线，勿改）

| 变更 | 源码证据（15.0 / 16.0） | 真实归属 |
|---|---|---|
| 视图 `attrs` / `states` 硬拒 | 16.0 `ir_ui_view.py:82` 仍 `attrs = node.attrib.pop('attrs', None)` 并转 modifiers | 16→17（17.0） |
| `<tree>`→`<list>` | 16.0 `ir_ui_view.py:237` 仍有 `('tree','Tree')` | 17→18（18.0） |
| `name_get` / `_name_search` / `check_access_rights` / `user_has_groups` / `check_recursion` 移除 | 16.0 `models.py` 仍定义 | 17→18（18.0） |
| `get_resource_path` 移除 → `file_path` | 16.0 `modules/module.py:280` 仍存在 | 16→17（17.0） |
| **`@api.multi` 移除** | `api.py`：11.0:332 / 12.0:336 有 `def multi`；**13.0 起全库无定义**；15.0、16.0 均无 | **12→13（13.0）** |
| **`track_visibility` 移除 → `tracking`** | `mail_thread.py` 用 `getattr(field,'track_visibility',None)` 回退：15.0:558 / 16.0:565 / 17.0:584 / 18.0 仍在；**19.0 归零** | **18→19（19.0）** |
| **`t-raw` / `t-esc` 移除** | 15.0 `qweb.py:1087`（`t-out` 首选）/`:1141`/`:1153`（弃用告警）；16.0 `ir_qweb.py:1938/2055/2060` 结构相同；19.0 仍在 | **从未移除**（15.0 起弃用，属 14→15） |
| **Selection `group_expand` 新增** | 15.0 `fields.py:2403` 已支持 `group_expand=True`，`:2526` `_default_group_expand`；16.0 同为 6 处 | **14→15（15.0）** |
| `type='color'` 字段类型 | 15.0/16.0 `fields.py` 均无 `color` 类型类 | 早于 15 |

## B. 本轮（源码复盘）新增/降级的核实结论

| # | 项 | 结论 | 证据 |
|---|---|---|---|
| R1 | `account.financial.html.report` 族是否 15→16 移除 | **CONFIRMED 移除**，且**无等价父类**（16.0 换成 `account.report` + `*.report.handler`） | 模型集 diff；16.0 `account_report.py:24/:243` |
| R2 | `account.analytic.tag` 去留 | **CONFIRMED 移除**，`analytic_tag_ids` 一并退场；替代为 `analytic_distribution`（`fields.Json`） | 16.0 `account_move_line.py:364`、`analytic_mixin.py:11` |
| R3 | `discount_percentage` / `discount_type` 是否在同模型改名 | **否**：从 program **搬到 `loyalty.reward`**（`discount` / `discount_mode`） | 16.0 `loyalty_reward.py:62/63` |
| R4 | `account_payment` 是否 16.0 新模块 | **否**：15.0 已有；变化是字段 `payment_acquirer_id`→`payment_provider_id` 且模型文件从 `payment/` 迁到 `account_payment/` | 两分支均有 `addons/account_payment/__manifest__.py` |
| R5 | `account_analytic` 模块改名 | **不成立**：CE/EE 15.0/16.0 均无该模块；改名的是模型 `account.analytic.group`→`.plan`（同在 `analytic` 模块） | `git ls-tree addons/ \| grep account_analytic` 为空 |
| R6 | `res.users.apikeys` 是否 16.0 新增 | **否**：15.0 已定义，写法为 `_name = _description = 'res.users.apikeys'` | 15.0 `res_users.py:1758` |
| R7 | `invalidate_recordset`/`flush_recordset` 归属 | **16.0 新增**（旧文档误称 17.0） | 16.0 `models.py:5684/6091` |
| R8 | `tax_totals_json` 形态 | 15.0 `Char` → 16.0 **`Binary`**；计算函数迁到 `account.tax._prepare_tax_totals` | 16.0 `account_move.py:445`、`sale_order.py:278`、`account_tax.py:1188` |
| R9 | `get_access_action` 去留 | 16.0 **私有化**为 `_get_access_action`（新增 `force_website` 参数）；旧名重写会静默失效 | 15.0 `portal_mixin.py:87` → 16.0 `:67` |
| R10 | `fields_view_get` 去留 | 16.0 改为 `get_view`/`_get_view`，机制从 `models.py` 迁到 `ir_ui_view.py`；`load_views`/`_fields_view_get` 保留为弃用别名 | 16.0 `ir_ui_view.py:2500/2754` |
| R11 | Python 地板是否有变 | **无**：15.0 与 16.0 的 `MIN_PY_VERSION` 均为 `(3, 7)`；17.0 才抬到 `(3, 10)` | `odoo/__init__.py:19` |
| R12 | `upgrade_code` 是否存在 | 15.0/16.0/17.0 均无，**18.0 首次出现** | `git ls-tree -d <ref> odoo/upgrade_code` |

## C. 仍待核（`[verify]` / `[EE-verify]`）

| # | 项 | 标记 | 建议核实方式 |
|---|---|---|---|
| V1 | `@http.route(website=True, ...)` 网站路由 | `[verify]` | 16.0 起服务 + `--dev=all`，访问自定义网站控制器；源码未发现断点，仅复核 |
| V2 | 记录规则 `global` 属性语义 | `[verify]` | 源码未找到语义变更证据；用受限用户实机复核一次即可 |
| V4 | `fields.Html` 细化 sanitize 参数（`sanitize_tags` 等）首次出现版本 | `[verify]` | 逐版本比对 `fields.py` 的 `Html` 参数列表 |
| V6 | PostgreSQL 下限（12 vs 13） | `[verify]` | 16.0 `sql_db.py` 无断言，按官方文档/打包脚本确认 |
| V8 | `mail.channel.member` 关联字段名（`channel_member_ids`） | `[verify]` | 对照 16.0 `mail_channel.py` 逐字段核 |
| V9 | `stock.production.lot` → `stock.lot` 的 xmlid 前缀 | `[verify]` | 对照 16.0 `stock/data/*.xml` 逐条核 |
| E1 | 支付 EE 连接器（`payment_*` EE 模块）扩展点 | `[EE-verify]` | 对照 EE 16.0 `payment_*` 树 |
| E2 | 忠诚度 EE 扩展（15.0 EE 的 `loyalty.*` 被 CE 版取代） | `[EE-verify]` | 对照 EE 16.0 是否仍有 `loyalty` 相关派生 |
| E4 | 会计报表 handler 扩展点 | `[EE-verify]` | 对照 EE 16.0 `account_reports` 树 |
| E5 | EE 订阅字段映射（`sale.subscription` → `sale.order`） | `[EE-verify]` | 逐字段核对 16.0 `sale_subscription/models/sale_order.py` |

## D. 修订 SOP

- 任何 `[verify]` 项被实机/源码确认后：① 在 `../../cookbooks/Odoo_Migration_Cookbook_15_to_16.md` 把标记降级为
  `CONFIRMED` 并补源码锚点；② 同步更新 `odoo-migration/odoo-15-to-16-migration/references/*.md` 对应段落；
  ③ 重跑 `work/15to16/check_cookbook_consistency.py` 确认无漂移；④ 在本文 C 表勾掉该项。
- 任何新发现需新增 `[verify]`：先入本文 C 表，再进交付物，禁止以确证语气陈述单一来源结论。
- 作用域红线（A 表）改动需先在 `Odoo_Version_Knowledge.md` §3/§4 修正（唯一权威表），
  再回灌本技能与 `Core_Models_Changelog.md` 第 4 节。
