# Odoo 版本知识库（5.0 → 20.0）

> 用途：记录 **Odoo 版本差异的权威事实**——某个断裂性变更究竟"归属哪个版本对"、各分支的结构形态是什么样、以及哪些流传说法其实站不住。
> 本文件是仓库内**唯一权威的版本作用域知识库**。它不属于任何技能（skill）的 `references/`：技能只放方法论，版本事实放这里。
>
> **来源与核实**：优先以本地源码为事实基准——CE（`/Volumes/ssd-1tb/_repos/odoo`，分支 5.0–20.0）与 EE（`/Volumes/ssd-1tb/_repos/odoo-enterprise`，9.0–20.0），用 `scripts/diff_core_models.py`（模型集/字段级 diff）与 `git grep` 逐条取证；模型集 diff 的提取正则必须允许 `_name = _description = '...'` 这种连写形式，否则会漏掉 `res.users.apikeys` 一类的假阳性。核实日期见各行"证据"列，最近一轮为 2026-11-01。

---

## 0. 分工：本文件与邻近文档的边界

| 文档 | 层面 | 粒度 |
|---|---|---|
| **本文件** | 框架 / API / 模型层 | 变更 → 归属哪个版本对（含反例） + 分支结构矩阵 |
| [`Core_Models_Changelog.md`](./Core_Models_Changelog.md) | 核心业务模型层 | 逐条（模型, 变更, 版本对）事件表 + 每对摘要 |
| `cookbooks/Odoo_Migration_Cookbook_X_to_Y.md` | 单个版本对 | 事实源（背景 + Before/After + 源码取证） |
| `OdooXXtoYYMigration/references/` | 单个版本对 | 烹饪书的可执行压缩（映射表 + 扫描规则） |

冲突时的优先级：**源码 > 烹饪书 > 版本技能 references > 本文件 > changelog 索引**。本文件与 changelog 都是索引层，被上游推翻时必须回补。

---

## 1. 版本作用域纪律（先读这一节）

一个变更只有在**首次出现版本 ≥ X.0 且 ≤ Y.0** 时，才能进入 X→Y 的产物。

- 官方 Changelog 里的 Online/minor 号（如 17.2、18.1、18.5、19.1、19.3、19.4）就是变更**落地**的版本；落在 17.5 的变更属 17→18 区间。
- 若引入版本 **< X.0**（X 里已经有了），**不要**列进 X→Y，只能在脚注里作为"清理遗留代码"提一句。
- codemod 脚本名前缀自带版本（`18.1-00-sql-constraint`）。某脚本只在 `--to Y.0` 的运行中生效，当且仅当其版本 ∈ [X.0, Y.0]。
- **弃用 ≠ 移除**：`DeprecationWarning` 仍能跑，属"警告行"；新版本里彻底消失才是"断裂行"。两者必须分开写。
- **文件改名 ≠ 内容消失**：`qweb.py` → `ir_qweb.py` 这类改名会让"按旧文件名 grep 得 0 命中"被误读成"指令被移除"，这是 `t-raw` 误判的根源。

---

## 2. 分支结构矩阵

`migration-knowledge-forge` 是 pair-parameterized 的，但"某个分支长什么样"属版本事实，记在这里；怎么用矩阵去实例化一对版本，见 `migration-knowledge-forge/references/pair-instantiation.md`。

| 分支 | `odoo/models` | `odoo/orm` 包 | `odoo/osv` | `odoo/http` | `odoo/upgrade_code` | 视图类型 | Python 下限 |
|---|---|---|---|---|---|---|---|
| 17.0 | 单文件 `models.py` | — | 存在 | `http.py` | — | `tree` | ≥3.10 |
| 18.0 | 单文件 `models.py` | — | 存在 | `http.py` | 存在（`17.5-*`） | `list` | ≥3.10 |
| 19.0 | shim 包 | 存在 | 存在 | `http.py` | 存在（`17.5–18.5-*`） | `list` | ≥3.10 |
| 20.0 | shim 包 | 存在（+`cache`、`models_cached`、`query`） | **移除** | 包 | 存在（`17.5–20.0-*`） | `list` | ≥3.12 |

由矩阵直接推出的结论（均已源码核实）：

- `tree`→`list` 视图改名落在 **18**（codemod `17.5-01-tree-to-list` 随 18 树发布），不是 19→20。
- ORM 包拆分 + shim 包落在 **19**；`odoo/osv` 撑到 **20** 才移除。
- Python 下限 3.10→3.12 只在 **20** 发生。
- **codemod 规则**：`upgrade_code` 必须用**目标分支**运行——某个 release 自带的是"以它收尾的那一段"脚本（18 树含 `17.5-*`；19 树再加 `18.x`；20 树再加 `19.x/20.0`）。目标 ≤17 没有 `upgrade_code` ⇒ 只能手工映射。

**规模基线（严格口径，可复现）**：`_name` 提取必须带非标识符前导边界 `(^|[^A-Za-z0-9_])`，否则 `comodel_name='account.account'`、`aa_name = 'aa.name'` 之类会被误计为模型声明（旧口径虚增约 30 个）。模块数以 `__manifest__.py` 计。

| 分支 | CE 模型 | CE 模块 | EE 模型 | EE 模块 | CE+EE 去重模型 |
|---|---|---|---|---|---|
| 15.0 | 1014 | 466 | 493 | 379 | 1464 |
| 16.0 | 1100 | 518 | 569 | 466 | 1621 |
| 17.0 | 1186 | 612 | 762 | 603 | 1897 |
| 18.0 | 1318 | 656 | 884 | 683 | 2141 |
| 19.0 | 1350 | 665 | 1059 | 787 | 2345 |
| 20.0 | 1491 | 660 | 1266 | 862 | 2687 |

17→18 delta：CE 模型 −36/+168、CE 模块 −36/+80、EE 模型 −50/+172、EE 模块 −39/+119、去重模型 −86/+330。**同时看到"移除 86 个模型"很容易误判为断裂清单**——里面绝大多数是文件拆分、改名与模块合并的记账差异；断裂要以 §3 逐条源码取证为准。

18→19 delta：CE 模型 −207/+239、CE 模块 −51/+61、EE 模型 −79/+254、EE 模块 −63/+167、去重模型 −272/+476。**CE 侧"移除 207 个模型"里有 200 多个是 `test_new_api.*` 改名为 `test_orm.*`**，同样是记账差异；`sale.order.template` 出现在 EE 移除名单里也只是 EE 不再重声明（CE 侧仍在）。

19→20 delta：CE 模型 −80/+221、CE 模块 −63/+58、EE 模型 −125/+332、EE 模块 −91/+166、去重模型 −191/+533。**CE 侧"移除 80 个模型"里约 30 个是测试模型改名**（`test_orm.*`、`test_convert.*`、`test_converter.*`、`test.translation.import.*`、`decimal.precision.test`、`my.model`），另有 9 个是各本地化 EDI 的向导/日志模型随模块合并消失；真正的业务模型断裂只有十几条，全部列在 §3。CE 模块数**净减 5**（−63/+58），是五对里第一次出现模块数下降。

### 2.1 `branch_diff.py` 取证预设（按版本对）

路径迁移是版本事实，因此预设记在这里；怎么跑见 `migration-knowledge-forge/references/source-diff-mining.md`。

- **17→18**：
  `--pairs "odoo/addons/base/models/ir_ui_view.py,odoo/tools/__init__.py,setup.py"`
- **18→19**（路径迁移对）：
  `--pairs "odoo/models.py:odoo/orm/models.py,odoo/fields.py:odoo/orm/fields.py,odoo/api.py:odoo/orm/decorators.py,odoo/tools/__init__.py,odoo/osv/expression.py:odoo/orm/domains.py"`
- **19→20**：
  `--pairs "odoo/orm/models.py,odoo/orm/fields.py,odoo/tools/__init__.py,odoo/osv/expression.py:odoo/orm/domains.py,odoo/tests/common.py,odoo/release.py"`

用 `--kind defs|exports|classes|grep`；某一侧 404 本身就是一条发现（模块被移动/移除）。
手写时代（≤17）改用本地树直读：

```bash
python3 migration-knowledge-forge/scripts/diff_core_models.py --repo <local-odoo> \
    --ref-a <x> --ref-b <y> --model <model>        # 或 --scan-modules <module>
```

或从 OCA / OpenUpgrade 的提交历史里挖差异。

### 2.2 手写时代（≤17）与 codemod 时代（18→20）

矩阵偏重 codemod 时代，因为只有那里有 `upgrade_code`。**5 → 17 的 13 个版本对全部无 codemod**：每个断裂都是手工映射行，背后是 OpenUpgrade 脚本或手写 `references/` 条目。

- 这个时代所有扫描规则都是 `manual`——没有 `auto`（没有可镜像的厂商 codemod）。扫描器只做 triage：把旧写法标出来，由人套用映射。
- CE 升级实际由 OpenUpgrade 承担，凡适用处把 `openupgrade-scripts` 记作 `src` 来源。
- 归属判断一律回到本文件 §3；changelog 与各对 references 都以它为准。

---

## 3. 权威归属表（谁拥有哪个断裂）

| 断裂性变更 | 归属 | 证据 / 取证位置 |
|---|---|---|
| `__terp__.py` → `__openerp__.py`；`init_xml`/`update_xml`/`demo_xml` → `data`/`demo`/`test` | **5 → 6** | `odoo-migration/odoo-5-to-6-migration/` 扫描器 `terp-manifest` + `manifest-keys` |
| `osv.osv` → `osv.Model` 基类改名（起始） | **6 → 7** | `odoo-migration/odoo-6-to-7-migration/references/` |
| `res.partner.address` 模型**移除** | **6 → 7** | `odoo-migration/odoo-6-to-7-migration/` 扫描器 `partner-address` |
| manifest `update_xml` → `data` 收尾；视图 bootstrap class 变化 | **6 → 7** | `odoo-migration/odoo-6-to-7-migration/` 扫描器 `manifest-keys`/`view-bootstrap` |
| `osv` → `models` 导入；完整 New API（`self.env`、`@api.*`、recordset） | **7 → 8** | `odoo-migration/odoo-7-to-8-migration/references/models-mapping.md` |
| `osv.except_osv` → `UserError`；字段改为类属性 | **7 → 8** | `odoo-migration/odoo-7-to-8-migration/` 扫描器 `except-osv`/`fields-attr` |
| Community / Enterprise **拆分**开始；`osv_memory` → `transient` | **8 → 9** | `odoo-migration/odoo-8-to-9-migration/` 扫描器 `enterprise-split`/`osv-memory-field` |
| `base.group_*` 模块化（group 迁移） | **8 → 9** | `odoo-migration/odoo-8-to-9-migration/` 扫描器 `group-move` |
| `openerp` → `odoo` **包改名** | **9 → 10** | `odoo-migration/odoo-9-to-10-migration/` 扫描器 `openerp-import` + `manifest-rename` |
| `__openerp__.py` → `__manifest__.py` | **9 → 10** | `odoo-migration/odoo-9-to-10-migration/`（文件名规则） |
| `select`/`copy` 装饰器与 `xml` 选择器 manifest 变化 | **9 → 10** | `odoo-migration/odoo-9-to-10-migration/` 扫描器 `select-index`/`copy-decorator`/`xml-selector` |
| **Python 3 强制**；**Workflow 完全移除** | **10 → 11** | `odoo-migration/odoo-10-to-11-migration/` 扫描器 `py2-syntax`/`workflow` |
| QWeb 报表 API 重写（`render_html` → `get_report_values`） | **10 → 11** | `odoo-migration/odoo-10-to-11-migration/` 扫描器 `report-api` |
| `ir.cron` `model` → `model_id`；模块改名/合并（`sale`→`sale_management`、`account_tax_cash_basis`→`account`） | **10 → 11** | `odoo-migration/odoo-10-to-11-migration/` 扫描器 `ir-cron-model`/`module-rename`/`module-merge` |
| `base.group_configuration` → `base.group_system` | **10 → 11** | `odoo-migration/odoo-10-to-11-migration/` 扫描器 `group-config` |
| `@api.one` **移除**（头号断裂）；`fields.Date` 运行时对象化 | **11 → 12** | `odoo-migration/odoo-11-to-12-migration/` |
| `@api.model_create_multi`、`_parent_store`；`ir.actions.act_window.view` 移除 | **11 → 12** | `odoo-migration/odoo-11-to-12-migration/` |
| `t-field-options` → `t-options` | **11 → 12** | `odoo-migration/odoo-11-to-12-migration/`（视图参考） |
| `account.invoice` / `account.invoice.line` → `account.move` / `account.move.line` | **12 → 13** | `odoo-migration/odoo-12-to-13-migration/references/accounting-models.md` |
| `account.voucher` → 并入 `account.move` | **12 → 13** | `odoo-migration/odoo-12-to-13-migration/` |
| `stock.picking` 模型增删（补货报表、`stock.orderpoint.snooze`；`stock.picking.responsible` 移除）——**不是** `move_lines`→`move_ids_without_package` 改名（两者自 ≤12.0 共存，源码核实） | **13 → 14** | `odoo-migration/odoo-13-to-14-migration/`；用 `diff_core_models.py --repo <local> --model stock.picking` 复核 |
| `stock.inventory` / `stock.inventory.line` 模型**移除**（盘点迁到 `stock.quant` + `stock.inventory.adjustment.name`） | **14 → 15** | 源码：14.0 存在，15.0 不存在 |
| `product.template.detailed_type` **新增**（18.0 再次移除，见 17→18 行） | **14 → 15** | 源码：14.0 无，15.0 有 |
| `project.milestone` / `project.update`、`hr.work.location`、`stock.storage.category` 模型新增 | **14 → 15** | 源码：模型集 diff |
| `account.journal` 支付方式：`inbound/outbound_payment_method_ids`(m2m) → `*_payment_method_line_ids`(o2m)；新增 `account.payment.method.line` | **14 → 15** | 源码：14.0 `account_journal.py` 为 m2m；15.0 `account_payment_method.py` 有 line 模型 |
| `account.move.amount_by_group` / `sale.order.amount_by_group` **移除** → `tax_totals_json` | **14 → 15** | 源码：字段级 diff 14.0 vs 15.0 |
| `account.move.line.tax_exigible` **移除** → `account.move.always_tax_exigible`；`tax_fiscal_country_id` → move 级 `tax_country_id` | **14 → 15** | 源码：字段级 diff |
| `product.template.lst_price` **移除**（字段只留在 `product.product`） | **14 → 15** | 源码：14.0 `product_template.py` 有，15.0 该文件 0 命中 |
| `ir.model.data` 查询 API：`xmlid_lookup`→`_xmlid_lookup`、`xmlid_to_res_id`→`_xmlid_to_res_id`；`_get_id(module, xml_id)`、`get_object_reference`、`get_object`、`xmlid_to_object` **移除** | **14 → 15** | 源码：`ir_model.py` 方法集 14.0 vs 15.0 |
| QWeb `t-raw` / `t-esc` **弃用**（改用 `t-out`，**任何版本都未移除**） | **14 → 15** | 源码：15.0 `qweb.py:1087`（`t-out` 首选）/`:1141`（`t-esc` 告警）/`:1153`（`t-raw` 告警）；16.0 `ir_qweb.py:1938/2055/2060` 分支相同 |
| `mail.moderation` 模型**移除**（含 `mail.message` 审核字段）；`phone.validation.mixin`、`project.task.create.sale.order`、`calendar.contacts` 移除 | **14 → 15** | 源码：模型集 diff（移除 21 个） |
| `ir.asset`、`res.users.settings`、`crm.team.member`、`stock.package.type`、`hr.leave.accrual.plan` **新增** | **14 → 15** | 源码：模型集 diff（新增 111 个） |
| `note`/`narration`/`description`/`comment` 字段 `Text` → `Html`（横切） | **14 → 15** | 源码：字段类型 diff |
| `stock.production.lot` → `stock.lot`；`payment.acquirer` → `payment.provider`；`coupon` → `loyalty`；`gift.card` → `loyalty.card`；`stock.location.route` → `stock.route`；`mail.channel.partner` → `mail.channel.member` | **15 → 16** | 源码：模型集 diff（CE+EE），15.0 存在 / 16.0 不存在 |
| `account.analytic.group` → `account.analytic.plan` **且** `account.analytic.account.group_id` → `plan_id`（模型改名**加**字段改名；两者都在 `analytic` 模块内——不存在 `account_analytic` 模块） | **15 → 16** | 源码：15.0 `analytic/models/analytic_account.py:36`，16.0 `analytic/models/analytic_plan.py:9` |
| `account.financial.html.report` / `.line` **移除** → `account.report` 引擎（CE `addons/account/models/account_report.py`）；20+ 独立报表模型（`account.aged.*`、`general.ledger`、`partner.ledger`、`coa.report`、`cash.flow.report`、`generic.tax.report`、`intrastat.report`、`multicurrency.revaluation`、`assets.report`、`analytic.report`、`common.report`、`print.journal`、`bank.reconciliation.report`、`disallowed.expenses.report`、`consolidation.*`、全部 `l10n_*` 报表向导）**移除** → `*.report.handler` | **15 → 16** | 源码：模型集 diff；16.0 新增 `account.report`(+`.line`/`.column`/`.expression`/`.external.value`) 与约 60 个 `*.report.handler` |
| `account.account.type` 模型**移除** → `account.account.account_type` Selection；`user_type_id` → `account_type` | **15 → 16** | 源码：15.0 `account_account.py:8`（`_name = "account.account.type"`，双引号），16.0 `:44`（`account_type = fields.Selection`） |
| `account.analytic.tag` + `analytic_tag_ids` **移除** → `account.move.line.analytic_distribution`（`fields.Json`，`{account_id: percent}`）+ `analytic.mixin`；`account.analytic.default`/`.distribution` → `account.analytic.distribution.model`。**数据形态变更，OpenUpgrade 无法迁移** | **15 → 16** | 源码：`account_move_line.py:364`、`analytic_mixin.py:11`、`fields.py:3205`；15.0 只有 `active_analytic_distribution` Boolean |
| `ir.translation` 表**移除** → 各模型 jsonb 列；`base.update.translations` 移除；`get_field_translations` / `update_field_translations` **新增** | **15 → 16** | 源码：15.0 `ir_translation.py:151`；16.0 `tools/translate.py:1618-1722`（迁移查询）、`models.py`（两个新方法） |
| `account.move.tax_totals_json` / `sale.order.tax_totals_json`(Char) → `tax_totals`(**Binary**)；`account.move._get_tax_totals` → `account.tax._prepare_tax_totals` | **15 → 16** | 源码：15.0 `account_move.py:252`、`sale_order.py:243` → 16.0 `:445`、`:278`；`account_tax.py:1188` |
| `get_access_action` → `_get_access_action(access_uid=None, force_website=False)` | **15 → 16** | 源码：15.0 `portal_mixin.py:87`，16.0 `:67`（静默：旧名的覆写不再被调用） |
| `fields_view_get` → `get_view`/`_get_view`；`load_views` → `get_views`（旧名保留为弃用别名）；视图机制移出 `odoo/models.py` 进 `ir_ui_view.py` | **15 → 16** | 源码：16.0 `ir_ui_view.py:2500` / `:2754`；`models.py` 不再定义它们 |
| `flush_model` / `flush_recordset` / `invalidate_model` / `invalidate_recordset` **新增**（`invalidate_cache` 保留） | **15 → 16** | 源码：16.0 `models.py:5684` / `:6091` / `:6072` |
| `fields.Json`、`fields.Properties`、`fields.PropertiesDefinition`、`@api.private`、`precompute=True`、`get_xml_id` **新增** | **15 → 16** | 源码：`fields.py:3205/3237/3792`、`api.py:384`、`precompute` 0→20 命中 |
| `company_dependent` 字段改为 compute/inverse/search 驱动（不再由 `ir.property` 承载） | **15 → 16** | 源码：`fields.py:464-474` vs 15.0 `:412-418` |
| **EE** `sale.subscription` 族（11 个模型）**移除** → `sale.order` + `sale.order.template`/`.line`/`.option` + `sale.order.stage`/`.log`/`.alert`/`.close.reason` + `sale.temporal.recurrence` | **15 → 16** | 源码：EE 模型集 diff；`sale_subscription/models/sale_order.py:22`、`sale_order_template.py:9/66/82` |
| **EE** `calendar.appointment.*` → `appointment.*`；`rental.pricing` → `product.pricing`（`sale_temporal`） | **15 → 16** | 源码：EE 模型集 diff |
| `mail.resend.cancel` / `sms.cancel` / `snailmail.letter.cancel` **移除** → `template.reset.mixin`；`product.tag`、`onboarding.*`、`data_recycle.*`、`privacy.*`、`ir.binary`、`mail.message.schedule` **新增** | **15 → 16** | 源码：模型集 diff |
| `account.*.template` 模型族**移除**（10 个模板模型：`account.account/tax/tax.repartition.line/fiscal.position{,.account,.tax}/group/reconcile.model{,.line}.template`），科目表改由 `data/template/*.csv` + `_get_chart_template_data()` 装载；模块 `l10n_generic_coa`、`l10n_multilang`、`account_sequence` 消失（并入 `account`），`l10n_de_skr03/04` 并入 `l10n_de` | **16 → 17** | 源码：模型集 diff + `17.0 addons/account/models/chart_template.py:89/157/695`；16.0 `:518` |
| `account.invoice.send` → `account.move.send`（**架构替换**：多发票 `move_ids`+`mode`、下载/打印/附件开关，字段不兼容） | **16 → 17** | 源码：`17.0 addons/account/wizard/account_move_send.py:10`；16.0 `account.invoice.send` 存在 |
| `mail.channel` / `mail.channel.member` / `mail.channel.rtc.session` → `discuss.channel*` | **16 → 17** | 源码：`17.0 addons/mail/models/discuss/discuss_channel.py:32`；16.0 全树无 `discuss.channel` |
| `payment.icon` **移除** → `payment.method`；`provider.payment_icon_ids` → `payment_method_ids`；provider `support_fees`/`fees_*` 移除；`transaction.fees` 移除、新增 `payment_method_id`/`payment_method_code` | **16 → 17** | 源码：`17.0 addons/payment/models/payment_method.py:10` + provider/transaction 字段集对照 |
| `note.note` / `note.stage` / `note.tag` **移除**（`note` 模块整块消失），替代为新模块 `project_todo`（笔记 = 无项目的 `project.task`） | **16 → 17** | 源码：16.0 `addons/note/__manifest__.py`（`application: True`）；17.0 无该目录，新增 `addons/project_todo/` |
| `repair.fee` / `repair.line` **移除** → 费用走 `sale.order.line`（`sale_order_id`/`sale_order_line_id`）、工序走 `stock.move`（`move_ids`）；`invoice_*`/`pricelist_id`/`amount_*` 一并移除 | **16 → 17** | 源码：模型集 diff + 16/17 `addons/repair/models/repair.py` 字段对照 |
| `hr.plan` / `hr.plan.activity.type` / `hr.plan.wizard` **移除** → **17.0 新增**的 `mail.activity.plan` / `.template` / `mail.activity.schedule` | **16 → 17** | 源码：16.0 有、17.0 无；`mail.activity.plan*` 16.0 无、17.0 有 |
| `sms.api` 模型**移除** → `SmsApi` 类 + `res.company._get_sms_api_class()`（`sms_twilio` 为样板）；新增 `sms.tracker` | **16 → 17** | 源码：`17.0 addons/sms/models/res_company.py:9`、`sms/models/sms_sms.py`（`_split_by_api`/`_send_with_api`） |
| `ir.server.object.lines` **移除** → `ir.actions.server.update_field_id`/`update_path`/`update_boolean_value` | **16 → 17** | 源码：`17.0 odoo/addons/base/models/ir_actions.py:536-546` |
| `stock.immediate.transfer`、`mrp.immediate.production` 向导**移除**；`stock.picking.immediate_transfer`/`show_validate`/`show_mark_as_todo` 字段移除（`signature` 仍在） | **16 → 17** | 源码：模型集 diff + `17.0 addons/stock/models/stock_picking.py:510`（signature 保留） |
| `product.document` **新增**（`_inherits` `ir.attachment`）；`sale.order.discount` **新增**；`mail.alias.domain`、`mail.message.translation`、`spreadsheet.mixin`、`ir.model.inherit` **新增** | **16 → 17** | 源码：`product/models/product_document.py:8`、`sale/wizard/sale_order_discount.py:11`、`mail/models/mail_alias_domain.py:15`、`mail/models/mail_message_translation.py:9`、`spreadsheet/models/spreadsheet_mixin.py:12`、`base/models/ir_model.py:1369` |
| `res.partner` 新增**存储** `complete_name`（`store=True, index=True`，`_order = "complete_name ASC, id DESC"`）；`translated_display_name` 移除 | **16 → 17** | 源码：`17.0 odoo/addons/base/models/res_partner.py:210/366`；16.0 同文件无 `complete_name`、有 `translated_display_name:205` |
| 模块改名 `sale_quotation_builder` → `sale_pdf_quote_builder`；`mailing.contact.subscription` → `mailing.subscription`；`restaurant.printer` → `pos.printer`；`report.stock.report_product_{product,template}_replenishment` → `stock.forecasted_product_*`；`report.product.report_producttemplatelabel` 拆成 2x7/4x12/4x12noprice/4x7 | **16 → 17** | 源码：模块/模型集 diff |
| **`ir.property` 模型整体删除**；`company_dependent` 字段改存本表 jsonb 列（公司 id 为键，`_depends_context=('company',)`），默认值回退走 `ir.default`。**存量数据必须自搬**，无自动迁移 | **17 → 18**（头号断裂） | 源码：17.0 `odoo/addons/base/models/ir_property.py`（`_name = 'ir.property'`）→ 18.0 全树 0 命中；18.0 `odoo/fields.py:178-183`（jsonb 列声明）、`:774`（取值）、`:461-471`（约束：不能 required/translate、强制 `copy=False`、`index='btree_not_null'`、`prefetch='company_dependent'`）、`:785-792`（`get_company_dependent_fallback`） |
| 视图类型去 `tree`（`<tree>` 写进 arch 即 `ValueError`）；`view_mode` / `view_type` 默认值 `tree,form` → `list,form` | **17 → 18**（落地 17.5） | 源码：18.0 `ir_ui_view.py:153-161` 枚举已无 `tree`（17.0 `:163` 有）；type 改由 arch 根标签推导 `:506`；`ir_actions.py:280`（17.0 `tree,form`）→ `:312`（`list,form`）；`_check_view_mode`（`:294-300`）只查重复/空格，**不查取值**——写错静默回退默认 |
| `name_get` **移除**（17.0 仅告警）；构建级弃用测试拦截 `name_get`/`view_init`/`_needaction`/`_sql`/`_execute_sql` | **17 → 18** | 源码：17.0 `models.py:1694` 有定义 → 18.0 无；18.0 `odoo/tests/test_deprecation.py:31-37`（测试名单 `:7-12`） |
| `_name_search` → `_search_display_name`；`name_search` 直接搜 `display_name`，不再回落到 `_name_search` | **17 → 18** | 源码：17.0 `models.py:1773` → 18.0 `:1823`；`name_search` `:1885`，搜索目标 `:1911-1913` |
| `user_has_groups` **移除** | **17 → 18** | 源码：17.0 `models.py:1559` → 18.0 无；`res_users.py:1159,1191` 为内部改用它处 |
| `_check_recursion` → `_has_cycle`，**返回值语义反转**（旧：True=有环；新：True=成功/无环） | **17 → 18** | 源码：17.0 `models.py:5657` → 18.0 `:6012` |
| 字段属性 `group_operator` → `aggregator`（旧名保留为兼容 shim 并告警） | **17 → 18** | 源码：18.0 `fields.py:326`（`aggregator`）、`:480-482`（`group_operator` shim） |
| 字段参数 `inselect` **移除**（`inselect=True` 全部失效） | **17 → 18** | 源码：17.0 30 处 → 18.0 全树 0 命中 |
| `env._()` 新增（模型内翻译首选）；Python 下限抬到 **3.10** | **17 → 18** | 源码：18.0 `odoo/api.py:788`；`odoo/__init__.py:19-20`（`MIN_PY_VERSION = (3, 10)`） |
| `product.template.detailed_type` **移除**；`type` 收窄为 `consu`/`service`/`combo`（`product` 不再是取值）；可库存由布尔 `is_storable` 承担 | **17 → 18** | 源码：`detailed_type` 17.0 178 处 → 18.0 0 命中；18.0 `product_template.py:59-71`（`type` Selection）；`stock/models/product.py:714`（`is_storable`） |
| `product.template.priority` → `is_favorite` | **17 → 18** | 源码：17.0 `product_template.py:148` → 18.0 `:174` |
| `pos.combo` / `pos.combo.line` → `product.combo` / `product.combo.item`（**从 POS 上移到 `product`**，POS 侧只剩引用） | **17 → 18** | 源码：17.0 `point_of_sale/models/pos_combo.py:19` → 18.0 `product/models/product_combo.py:8`；`pos_combo.py` 18.0 消失 |
| `mrp.document` **并入** `product.document`（加 `attached_on_mrp` 布尔）——**是合并，不是删除** | **17 → 18** | 源码：17.0 `mrp/models/mrp_document.py:11` → 18.0 `mrp/models/product_document.py:10,13`（`_inherit = 'product.document'` + `attached_on_mrp`） |
| `stock.assign.serial` 向导**移除** | **17 → 18** | 源码：17.0 `stock/wizard/stock_assign_serial.py` → 18.0 无 |
| `ir.cron`：`numbercall`/`doall`/`past_nextcall` 移除 → `remaining`/`done`/`deactivate`/`failure_count`/`first_failure_date`/`timed_out_counter` | **17 → 18** | 源码：`ir_cron.py` 字段集对照 17.0 vs 18.0 |
| `account.move.to_check` → `checked`，**语义反转**（旧 True=待核对；新 True=已核对） | **17 → 18** | 源码：17.0 `account_move.py`（`to_check`）→ 18.0（`checked`）。直接改名会**静默取反**全表状态 |
| `account.move`：`made_sequence_hole` → `made_sequence_gap`；`payment_id` → `origin_payment_id`/`matched_payment_ids`/`reconciled_payment_ids`；`reversal_move_id` → `reversal_move_ids`（**一对多**）；`send_and_print_values` → `sending_data` | **17 → 18** | 源码：字段级 diff 17.0 vs 18.0 |
| `account.move.line`：`blocked`、`compute_all_tax`、`compute_all_tax_dirty`、`tax_key` **移除** | **17 → 18** | 源码：17.0 存在，18.0 不存在 |
| `account.unreconcile` 向导**移除** | **17 → 18** | 源码：17.0 `account/wizard/account_unreconcile.py` → 18.0 无 |
| 模块 `account_lock`、`account_audit_trail` **并入 `account`**（模块目录消失，模型留驻） | **17 → 18** | 源码：18.0 `account/models/account_lock_exception.py`；17.0 为独立模块 |
| `mail.partner.device` → `res.device`（**搬到 `base`**）+ 新增 `res.device.log` | **17 → 18** | 源码：18.0 `odoo/addons/base/models/res_device.py`（`_name` `:16`，`log_ids` `:176`）；17.0 `mail/models/partner_devices.py` |
| `mail.notification.web.push` → `mail.push` | **17 → 18** | 源码：18.0 `mail/models/mail_push.py:15`；17.0 `mail/models/web_push.py` |
| `mail.shortcode` 模型**移除**（`mail_shortcode.py` 整文件消失） | **17 → 18** | 源码：17.0 `mail/models/mail_shortcode.py` → 18.0 无 |
| 支付模块**整模块移除 5 个**：`payment_alipay`、`payment_ogone`、`payment_payulatam`、`payment_payumoney`、`payment_sips`；新增 `payment_nuvei` | **17 → 18** | 源码：CE `addons/` 目录对照；`payment_nuvei` 18.0 新增 |
| `payment.provider` 的 9 个 `show_*` 布尔**移除**（42 → 33）；`payment.transaction` 的 5 个 `callback_*` 字段**移除**（35 → 30） | **17 → 18** | 源码：字段级 diff 17.0 vs 18.0（`payment/models/payment_provider.py`、`payment_transaction.py`） |
| `product.combo` / `product.combo.item` 模型**新增**（17.0 只有 POS 的 `pos.combo`，见上） | **17 → 18** | 源码：17.0 无，18.0 `product` 有 |
| **EE** `account_budget` 模型族**重写**：`crossovered.budget`、`crossovered.budget.lines`、`account.budget.post` 移除 → `budget.analytic`、`budget.line`、`budget.report`、`budget.split.wizard` 新增（kept=0） | **17 → 18** | 源码：EE 17.0 `account_budget/models/account_budget.py`；EE 18.0 `budget_analytic.py`/`budget_line.py`；`diff_core_models.py --repo <EE> --scan-modules account_budget`。注意：18.0 `i18n/*.po` 仍写着 `crossovered_budget`——那是过期翻译，不是模型证据 |
| **EE** `documents.folder` 模型**移除** → `documents.document(type='folder')`（层级改用自关联 `parent_id`） | **17 → 18** | 源码：EE 18.0 `documents/models/documents_document.py:87`（`type` Selection）、`:131`（`parent_id`）；17.0 有 `documents_folder.py` |
| **EE** 模块 `account_consolidation`、`sale_ebay` **整模块移除** | **17 → 18** | 源码：EE 18.0 `addons/` 目录对照 |
| **EE** `certificate.certificate` 迁移位置（`certificate` 模块） | **17 → 18** | 源码：EE `certificate/models/certificate.py:21` |
| 前端：新增 `html_editor` 模块，`web_editor` 改为依赖它（原 `web_editor` 的编辑器内核移出） | **17 → 18** | 源码：17.0 无 `addons/html_editor/`；18.0 `web_editor/__manifest__.py:12` 依赖 `html_editor` |
| **`stock.valuation.layer` 模型整体删除**，估值字段全部上移到 `stock.move`（`value`/`remaining_qty`/`remaining_value`/`standard_price`/`is_in`/`is_out`/`is_dropship`/`is_valued`）；新增 `product.value` 手工调值历史表 | **18 → 19**（头号断裂） | 源码：18.0 `stock_account/models/stock_valuation_layer.py:16` → 19.0 该文件不存在；19.0 `stock_account/models/stock_move.py:24-53`、`product_value.py:17`。存量数据无厂商脚本 |
| `procurement.group` 模型**移除**，带走 `stock.move.group_id`、`stock.picking.group_id`、`sale.order.procurement_group_id`；新增 `stock.reference`（单据引用链） | **18 → 19** | 源码：18.0 有、19.0 无；19.0 `stock/models/stock_reference.py`。`stock.reference` **不是**后继，语义不同 |
| `stock.quant.package` → `stock.package`；`stock.package_level` 移除；`stock.package.history` 新增 | **18 → 19** | 源码：19.0 `stock/models/stock_package.py:18`；`package_level` 全树 0 |
| `stock.move.name` 字段**移除** → `description_picking`（compute + inverse）+ `description_picking_manual` | **18 → 19** | 源码：19.0 `stock_move.py` 里 `name` 的字段声明数为 0；`description_picking:52` |
| `stock.picking.date` **移除**（`scheduled_date`/`date_deadline` 仍在）；`move_ids_without_package`/`move_line_ids_without_package`/`has_packages`/`move_line_exist` 移除 | **18 → 19** | 源码：18.0 `stock_picking.py:599`（`date`）→ 19.0 无；19.0 `:595`/`:599` |
| **`uom.category` 模型移除**，`uom.uom` 改树（`_parent_name='relative_uom_id'`、`_parent_store`）；`factor_inv`/`uom_type`/`ratio` 移除，新增 `relative_factor`/`parent_path` | **18 → 19** | 源码：18.0 `uom/models/uom_uom.py:12`（category）/`:45`（uom）→ 19.0 同文件只剩 `:18` |
| `uom.uom.factor` **同名但语义反转**（18.0 = 分类内比值；19.0 = 沿树递归的绝对量） | **18 → 19** | 源码：19.0 `uom_uom.py:41-44` 声明、`:147` `_compute_quantity`、`:196` `_compute_price`。`qty * factor` 全部要重读 |
| `product.packaging` 模型**移除**（+ `product.template.packaging_ids`）；`stock.move.product_packaging_*` 移除 → `packaging_uom_id`/`packaging_uom_qty` | **18 → 19** | 源码：18.0 有、19.0 全树 0 |
| `product.template`：`uom_po_id`/`uom_category_id` 移除，`pricelist_item_count` → `pricelist_rule_ids`，新增 `uom_ids` | **18 → 19** | 源码：字段级 diff 18.0 vs 19.0 |
| `res.groups` privilege 重构：`category_id` 移除 → `privilege_id` → **新模型** `res.groups.privilege`；`users` → `user_ids`；`trans_implied_ids` → `all_implied_ids`（`recursive=True`）；唯一约束改 `UNIQUE (privilege_id, name)` | **18 → 19** | 源码：18.0 `res_users.py:176/184/191/1464/199` → 19.0 `res_groups.py:17/36/39/71`、`res_groups_privilege.py:5-14`。**`res.groups` 两版都没有 `groups_id` 字段** |
| `res.users.groups_id` → `group_ids`（+ `all_group_ids`） | **18 → 19** | 源码：18.0 `res_users.py:386` → 19.0 `:257` |
| `res.partner`：`mobile`/`shortcut`/`title` 移除（19.0 里三者 `fields.` 声明数归零）；`res.partner.title` 模型移除；继承字段 `picking_warn`/`sale_line_warn` 移除 | **18 → 19** | 源码：`odoo/addons/base/models/res_partner.py` 三字段 18.0=3 → 19.0=0 |
| `hr.contract` / `hr.contract.history` → `hr.version`；`hr.employee.base` 移除；模块 `hr_contract` 并入 `hr` | **18 → 19** | 源码：19.0 `hr/` 内有 `hr.version`，`hr_contract` 模块目录不存在 |
| `hr.candidate` / `hr.candidate.skill` 移除 → 回到 `hr.applicant`（两版皆有）；`hr.expense.sheet` 移除（审批状态落到 `hr.expense` 行） | **18 → 19** | 源码：`hr_candidate` 18.0 有、19.0 无；`hr_expense_sheet` 同 |
| `sale.order.option`（报价可选行）与 `sale.order.cancel`（取消向导）**移除** | **18 → 19** | 源码：18.0 `sale_management/models/sale_order_option.py:8`、`sale/wizard/sale_order_cancel.py:9` → 19.0 无 |
| **`membership` 整个应用移除**（含 `website_membership`；`membership.invoice`/`.membership_line`/`report.membership` 全消失） | **18 → 19** | 源码：CE 模块与模型集 diff |
| `mail.resend.message`/`.partner`/`sms.resend`/`sms.resend.recipient` **移除** | **18 → 19** | 源码：19.0 全树 0 |
| `account.fiscal.position.tax` 模型**移除** → 税标签 / 替代税（`account.tax.original_tax_ids`/`replacing_tax_ids`/`fiscal_position_ids` 新增） | **18 → 19** | 源码：18.0 有、19.0 全树 0 |
| `account.journal`：`alias_id` → `alias_name`（**降维**：从 `mail.alias` 记录降为字符串）；`account_control_ids`/`autocheck_on_post` 移除 | **18 → 19** | 源码：字段级 diff 18.0 vs 19.0 |
| `account.tax.name_searchable` 移除；`account.move.partner_credit` 移除 | **18 → 19** | 源码：字段级 diff；`to_check`→`checked` 属 **17→18**，本步不要再动 |
| **`_sql_constraints` 静默失效**：19.0 只发一条 `_logger.warning` 就**不建约束**，改为 per-attribute `models.Constraint` / `models.Index` / `models.UniqueIndex` | **18 → 19** | 源码：19.0 `odoo/orm/model_classes.py:159-165`（warn）；`odoo/orm/models.py:428`（`_table_objects`）、`:3268-3273`（只遍历 `_table_objects`）；`odoo/orm/table_objects.py:26/79/125/185` |
| `odoo/models.py`、`odoo/api.py`、`odoo/fields.py` 变成**包**，实现搬进 `odoo/orm/`（22 个文件）；`odoo/__init__.py` → `odoo/init.py`（命名空间包） | **18 → 19** | 源码：19.0 三个 shim `__init__.py` 的注释原文是"avoid merge conflicts"；`from odoo import api, fields, models` 照旧可用 |
| `self._cr` / `self._uid` / `self._context` 兼容 property **移除**；`@api.returns` **移除** | **18 → 19** | 源码：18.0 `models.py:6270-6272` 有 → 19.0 `orm/models.py` 一个都没有；`@api.returns` 19.0 `orm/decorators.py` 无 |
| `from odoo.api import Meta/Params/propagate`、`odoo/conf/` 包、`get_module_resource`、`from odoo import registry` **全部失效** | **18 → 19** | 源码：19.0 `odoo/api/__init__.py` 无这三名；无 `odoo/conf/`；`get_module_resource` 全树 0；`odoo/init.py` 只暴露 `SUPERUSER_ID`/`_`/`_lt`/`Command` |
| **`Domain` 类新增**（`Domain`/`DomainBool`/`DomainNot`/`DomainAnd`/`DomainOr`/`DomainCondition`…），经 `odoo/fields/__init__.py` 导出 | **18 → 19** | 源码：18.0 全树无 `Domain` 类（只有 `odoo/osv/expression.py:766 class expression`）；19.0 `odoo/orm/domains.py:196`、导出 `odoo/fields/__init__.py:20`。**`from odoo import Domain` 不成立** |
| `read_group` **弃用**（19.0 加 `@api.deprecated`）；`formatted_read_group` **新增**（18.0 全树 0 处） | **18 → 19** | 源码：18.0 `models.py:2819` → 19.0 `orm/models.py:2754-2755`；`formatted_read_group` 见 `addons/web/models/models.py:802` |
| `check_field_access_rights`、`toggle_active` **弃用**（不是移除）；`_apply_ir_rules` **移除**（0 处）；`_check_field_access`/`_has_field_access` 新增 | **18 → 19** | 源码：19.0 `orm/models.py:3442`（弃用）、`:3375`/`:3390`（新增）、`:5802-5803`（`toggle_active` 弃用）；`_apply_ir_rules` 19.0 无 |
| `_read_group_groupby` 钩子签名新增 `alias` 形参 | **18 → 19** | 源码：`(self, groupby_spec, query)` → `(self, alias, groupby_spec, query)`，覆写过就 `TypeError` |
| `web_editor` 模块**移除**，编辑内核回 `html_editor`，网站构建器拆到**新增** `html_builder` | **18 → 19** | 源码：19.0 无 `addons/web_editor/`；`addons/html_builder/` 新增 |
| 看板 `kanban-box` **兼容分支移除**（18.0 只告警能渲染） | **18 → 19** | 源码：18.0 `kanban_arch_parser.js:25` `LEGACY_KANBAN_BOX_ATTRIBUTE`、`:153` `console.warn` → 19.0 同文件只剩 `:8 KANBAN_CARD_ATTRIBUTE = "card"` |
| `ir.actions.act_window.target` 的 `'inline'` **取值移除** | **18 → 19** | 源码：18.0 `ir_actions.py:311` 枚举含 `('inline', 'Inline Edit')` → 19.0 枚举无（全树 `target="inline"` 两版都是 0 处用法） |
| HTTP 路由 `type='json'` → **弃用别名** `jsonrpc`（线协议不变） | **18 → 19** | 源码：19.0 `odoo/http.py:815` 逐字"Since 19.0, @route(type='json') is a deprecated alias to @route(type='jsonrpc')" |
| `res.users.authenticate` 从 **classmethod** 变**实例方法**，`db` 形参消失 | **18 → 19** | 源码：18.0 `res_users.py:951` `def authenticate(cls, db, credential, user_agent_env)` → 19.0 `:784` `def authenticate(self, credential, user_agent_env)` |
| `mail.thread` 的 `track_visibility` 兼容 `getattr` 回退**移除** | **18 → 19** | 源码：17.0/18.0 `mail_thread.py` 仍有 `getattr(field, 'track_visibility', None)`（18.0 `:591`）→ 19.0 全树 0 |
| `project.role`、`project.template.create.wizard` 模型**新增** | **18 → 19** | 源码：18.0 全树 0 → 19.0 `project/models/project_role.py`、`project/wizard/project_template_create_wizard.py` |
| **EE** `account_disallowed_expenses`(+`_fleet`) → `account_fiscal_categories`(+`_fleet`)；模型 `account.disallowed.expenses.*` 全族移除 | **18 → 19** | 源码：EE 模块与模型集 diff |
| **EE** `account_auto_transfer` → `account_transfer`；`hr_*_contract` 族 9 个模块塌缩为 `hr_work_entry_*` / `hr_sign` / `planning_attendance` | **18 → 19** | 源码：EE 模块清单 diff |

| `is_storable` **上移** `stock` → `product` 核心 | **19 → 20** | 源码：19.0 `addons/stock/models/product.py` 对 `product.template` 声明；20.0 `addons/product/models/product_template.py:127`。字段名不变，无迁移动作 |
| `account.group`；`stock.scrap`；`hr.leave.type`；`hr.work.entry`；`hr.version.wizard`；`hr.contract.type`；`mail.thread.cc`；`res.bank`；`product.template.attribute.exclusion` 模型**移除** | **19 → 20** | 源码：19.0 存在，20.0 不存在 |
| `payment.provider` **模型保留**，只删 `state`（改 `is_live` / `is_published` 两个布尔） | **19 → 20** | 源码：20.0 `addons/payment/models/payment_provider.py:20` 仍在。**旧表把该模型写成"移除"，已推翻** |
| **EE** `hr.payslip.input.type` 模型**移除**，输入类型**并入 `hr.salary.rule`**（`hr.payslip.input` 改挂 `salary_rule_id`；`name`/`code`/`input_suffix`/`user_instructions` 转为 related） | **19 → 20** | 源码：EE 19.0 `hr_payroll/models/hr_payslip_input_type.py` vs EE 20.0（文件消失，`hr_payslip_input.py` 用 `salary_rule_id`）。注意：`input_usage_payslip` 是 `hr.salary.rule` 上早已存在的布尔字段（19.0 就有），不是"替代模型" |
| `read_group` **签名左移**（`(domain, groupby=, aggregates=, having=, …)`，旧位置参数静默出错）；`Query` 迁到 `odoo/orm/query.py`（`odoo/tools/query.py` 删除） | **19 → 20** | 源码：19.0 `odoo/orm/models.py:2755` → 20.0 `:1932`；`odoo/tools/__init__.py:15 from .query import Query` 在 20.0 消失。注意 `Domain` 类是 **19.0 新增**、`read_group` 的**弃用**也在 19.0，两者都不是 19→20 的项 |
| Python 下限 3.10 → **3.12**（+ PostgreSQL 16） | **20.0** | 本文 §2 |
| `odoo/osv` **移除**；`odoo/http.py` → `odoo/http/` 包 | **20.0** | `git ls-tree 20.0` 无 `odoo/osv`；19.0 有 |
| `ir.model.access` + `ir.rule` **两表合一**为 `ir.access`，文件 `security/ir.access.csv`，`operation` 单串 + `domain` 列（19→20 头号断裂） | **19 → 20**（落地 19.4） | 20.0 `odoo/addons/base/models/ir_access.py:17-34`（列）、`:71`（CSV 列头）、`:130-131`（`kind = 'permission' if group_id else 'restriction'`） |
| `uom.uom.rounding` 字段 + `_compute_rounding` **删除**（19.0 只是兼容 compute） | **19 → 20** | 源码：19.0 `addons/uom/models/uom_uom.py:39` + `:62-67`；20.0 该文件无 `rounding` 字段 |
| `group_operator` **硬失败**（不是弃用）→ `aggregator`；`_table_query` → `_table_sql`；`odoo.api.deprecated` / `odoo.api.Self` 删除 | **19 → 20** | 20.0 `odoo/orm/types.py:17`（`CommandValue` 新增、`Self` 三段式 import 消失）；`_table_sql` `@property` `odoo/orm/models.py:531` |
| `<card>` **新增视图类型**（`ir_ui_view.py:164`，可由 `<kanban card_id="…"/>` 内联）；`<kanban>` 与 `view_*_kanban` **不变**（167→175 / 103→111 文件） | **19 → 20** | 源码：20.0 `ir_ui_view.py:164`、`:1766-1770`、`:2184`。**不要写成 kanban 改名 card** |
| `request.website` **删除**（219→0）→ `self.env.website` | **19 → 20** | 源码：19.0 `website_sale/controllers/cart.py:32` → 20.0 同文件 `:29` |
| `mrp.production.show_produce_all` **删除**（135→0），按钮可见性改逐按钮 `invisible` | **19 → 20** | 源码：19.0 `mrp/models/mrp_production.py:291`；20.0 `mrp_production_views.xml:277-284` |
| `xlwt` 移出 `requirements.txt`；`PyPDF2` / `XlsxWriter` / `openpyxl` 保留 | **19 → 20** | 源码：两版 `requirements.txt` 直 diff。**"PyPDF2 必须换 odoo.tools.pdf"属 15→16 旧账** |
| `res.partner.company_type` **移除**（`res_partner.py` 11 处 → 0，由布尔 `is_company` 承担）；`company_registry` → `additional_identifiers` | **19 → 20** | 源码：`odoo/addons/base/models/res_partner.py` 两版计数 |

---

## 4. 反例表（看着像断裂，但不属于你可能以为的那个版本对）

这些**不得**被拖进被点名的版本对；括号里是真正的归属。

### 4.1 版本归属类

- `ir.model.access.csv` 转换 → **19.4 / 19→20**（不是 18→19）。
- `models.Constraint` / `TableObject` 的**可用性** → 纯 CE **18.0 全树没有这两个 class**（`_sql_constraints` 在 `models.py:609/824-864` 仍完整生效），机制与表对象是 **19.0** 才有的。codemod 名叫 `18.1-00-sql-constraint` 是因为 Online 走 18.1 小版本；对 CE 而言 `_sql_constraints` 的静默失效就是 **18→19**。
- `check_access` / `has_access` → **18.0**（18 里已有，不是 18→19 新增）。
- `Domain` API → **19.0**（18.0 全树没有 `Domain` class，只有 `odoo/osv/expression.py:766 class expression`）。既不是 18.1，也不是 19→20。
- `group_operator` → `aggregator` 改名 → **17.2**（不是 19→20）。
- `tree` → `list` → **17.5**（codemod 随 18 树发布；不是 19→20）。
- 视图 `colors` / `decoration-*` → **不是 17→18**：17.0 已在用，18.0 仍在。整理时把它列进 17→18 只会制造噪音。
- `fields_view_get` → `get_view` → **15→16**（16.0 `ir_ui_view.py` 定义，`models.py` 不再有）。不是 17→18，也不是 18→19。
- XML 视图 `states` 属性被硬拒 → **16→17**（17.0 `ir_ui_view.py` 已把它列入禁用修饰符）。17.0 的模块能跑，说明它早就清干净了。
- 视图 XML 属性 `column_invisible` → **16→17**（16.0 核心视图已在用）。不是 17→18 的新要求。
- HTTP 路由 `type='json'` → `type='jsonrpc'` → **19.0**（19.0 `odoo/http.py:815` 明确 `type='json'` 是弃用别名）。17.0/18.0 全期都是 `type='json'`，改动 `jsonrpc` 在 18.0 直接不生效。
- ORM 代码拆进 `odoo/orm/` 包（配 shim）→ **19**。18.0 的 `odoo/models.py` 仍是单文件。
- `check_access_rights` / `check_access_rule` **移除** → **18→19 时是弃用、19→20 才是移除**：18.0 `models.py:4503-4521` 仍在，19.0 也仍在（`odoo/orm/models.py:4168 def check_access_rights`），**20.0 全树 0 处**（`git grep -c "def check_access_rights"` = 0）。新增的 `check_access`（18.0 `:4442`）/ `has_access`（`:4459`）从 18.0 就有。
- `group_operator` **移除** → **三阶段**：18.0 `fields.py:480-482` 起就是兼容 shim；19.0 仍在（`odoo/orm/fields.py:485-487`，`warnings.warn("Since Odoo 18, 'group_operator' is deprecated, use 'aggregator' instead")` 后 `attrs['aggregator'] = attrs.pop('group_operator')`）；**20.0 全树 0 处**——名字消失，于是 `group_operator='sum'` 变成 `TypeError: unexpected keyword argument`，模块**装不上**。所以"20.0 里它只是弃用"是错的。
- 看板 `kanban-box` **移除** → **错，属弃用**：18.0 仍解析，只告警。硬改写为 `kanban-card` 不是必需项。
- `mrp.document` **直接移除** → **错，属合并**：18.0 `mrp/models/product_document.py:10,13` 用 `_inherit = 'product.document'` + `attached_on_mrp`。按"删模型"改会丢掉附件关联。
- `_check_recursion` → `_has_cycle` **纯改名** → **错，返回值语义反转**：旧返回 True 表示"检测到环"，新返回 True 表示"成功（无环）"。照抄改名会把校验条件写反。
- OWL 框架版本"随 18.0 升级" → **不存在**：17.0、18.0、19.0 三版的 `web/static/lib/owl/owl.js` 逐字节相同（sha256 `284adc93a9d044e338897b73e1e57250829f1dce4fb97842bb59b28b5c4d4b4e`）。**OWL 3 在 20.0**（文件头从 UMD 变成 `var owl = (() => {`）。jQuery 虽从主包拆到 `web.assets_jquery`，但文件本体 10992 行完全一致。
- ORM 包拆分 + shim → **18→19**（18.0 `odoo/models.py` 是单文件，19.0 才是 `odoo/orm/` 22 个文件 + 三个 shim 包）。写成"不是 18→19"是错的，反过来把它算成 19→20 也是错的。
- `res.groups` privilege 重构 → **18→19**（`res_groups.py` / `res_groups_privilege.py` 在 19.0 才出现）；**OWL 3 → 20.0**。两者不属于同一版本对，不能写在同一行。
- `openerp` → `odoo` 改名 → **9→10**（11.0 只是清理遗留别名——不要列成 11→12 断裂）。
- `@api.one` 移除 / `fields.Date` 运行时化 / `parent_path` / `ir.actions.act_window.view` 移除 → **11→12**（不是 12→13）。
- `account.invoice` → `account.move` → **12→13**（不是 11→12，也不是 13→14）。
- `res.partner.address` 移除 → **6→7**（不是 7→8）；`osv.osv`→`models.Model` 基类改写 → **7→8**（6→7 只是 `osv.osv`→`osv.Model` 别名过渡）。
- `stock.quant.package` → `stock.package` 与 `hr.contract` → `hr.version` → **18→19**（不是 19→20；两对都是 18.0 有、19.0 无）。
- `hr.expense.sheet` → `hr.expense` → **18→19**（不是 19→20）。
- `res.partner.mobile` 字段移除 → **18→19**（不是 19→20；19.0 已经没有 `mobile`）。
- `res.users.groups_id` → `group_ids` → **18→19**（18.0 仍是 `groups_id`，19.0 才 `group_ids`；不是 19→20）。
- `crossovered.budget` → `budget.analytic` → **17→18**（不是 19→20）。整族 EE `account_budget` 在 18.0 重建（kept=0），19.0/20.0 只剩 `budget.analytic`。
- `hr.payslip.input.type` 移除 → **19→20**（正确，EE 专属）。它是**并入 `hr.salary.rule`**，不是改名成新的输入类型模型；`input_usage_payslip` 是 `hr.salary.rule` 上的老布尔字段，拿它当"替代品"是错的。也不属 18→19。
- `account.account.type` 移除 → **15→16**（不是 12→13，也不是 16→17）：该模型 15.0 存在（`account_account.py:8`），16.0 消失，换成 `account_type` Selection。
- `account.analytic.account.group_id` → `plan_id` → **15→16**（16.0 是 `plan_id`；不是 19→20，也不是 17→18）。
- `stock.production.lot` → `stock.lot`、`payment.acquirer` → `payment.provider` → **15→16**（不是 14→15，也不是 16→17）。
- `sale.subscription` → `sale.order` → **15→16，EE 专属**，且是重写而非改名（CE 15.0 早已有 `sale.order.template` 作为报价模板）。
- `tax_totals_json` → `tax_totals` → **15→16**（Char → Binary）。不是 16→17 / 17→18 的项；漏改会让 QWeb 发票税额块**静默空白**。
- `account.financial.html.report` → `account.report` → **15→16**，且**不是改名**：15.0 的父类没有后继，报表变成"引擎数据 + handler 方法"。
- `account.analytic.tag` → `analytic_distribution` → **15→16**，且**不是改名**：m2m → `fields.Json`。任何"OpenUpgrade 会处理"的假设都是错的。
- `subtype` → `subtype_xmlid` → **13→14**（不是 14→15；14.0 与 15.0 的 `message_post` 签名完全一致）。
- `stock.quant.qty` → `quantity` → **10→11**（11.0 起就叫 `quantity`；不是 12→13）。
- `product.template.detailed_type` → **15.0 新增**，**18.0 移除**（不是 19→20 的 `type` 改名）。
- `product.template.is_storable` → 自 **18.0** 定义在 **`stock`** 模块，**20.0** 才上移到 `product` 核心；不是 19→20 新字段，`type`(Selection) 在 20.0 也还在。
- Selection `group_expand` "16.0 新增" → **15.0 已有**（`fields.py:2403` 支持 `group_expand=True` → `:2526` 的 `_default_group_expand`）。最早属 14→15。
- `invalidate_recordset` / `flush_recordset` "17.0 推荐项" → **16.0 就新增了**（`models.py:5684` / `:6091`）。
- `account_analytic.group` → `account_analytic.plan` 作为**模块**改名 → **不存在**：CE 与 EE 在 15.0/16.0 都没有名为 `account_analytic` 的模块。改名的是*模型* `account.analytic.group` → `account.analytic.plan`，两者都在 `analytic` 模块内。
- `res.users.apikeys` "16.0 新增" → **15.0 已有**，写作 `_name = _description = 'res.users.apikeys'`（`res_users.py:1758`）。朴素的 `_name = '...'` 提取会漏掉这种连写。
- `@api.multi` 移除 → **12→13**（12.0 `api.py:336` 仍定义 `def multi`；13.0 起没有，14/15/16 同样没有）。把它列成 15→16 断裂在构造上就不成立，并会产生扫描器误报。
- `track_visibility` → `tracking` → **18→19**（16.0 `mail_thread.py:565`、17.0 `:584` 仍 `getattr(field, 'track_visibility', None)`；19.0 归零）。不是 15→16、16→17、17→18。
- `t-raw` **15.0 移除** → 两半都错：15.0 只是*弃用*，且**从未移除**（16.0/17.0/18.0/19.0 都保留弃用分支并告警）。"16.0 `qweb.py` 里没有 `t-raw`"是因为文件已改名为 `ir_qweb.py`，那里有 7 处。
- `mail.channel` → `discuss.channel` "属 18.0" → **属 16→17**：17.0 `mail/models/discuss/discuss_channel.py:32` 已是 `_name = 'discuss.channel'`，16.0 全树没有 `discuss.channel`。把它推迟到 17→18 会让讨论/直播客服定制在 17.0 直接 `KeyError`。
- `note.note` → `project.task` "纯属虚构/17+ 都没有该模型" → **属 16→17**：16.0 有 `addons/note`（`note.note`/`.stage`/`.tag`，`application: True`），17.0 整模块消失，替代模块 `project_todo`。正确表述是"16→17 移除并改为 `project_todo`"，不是"从不存在"。同理 `hr.plan` 的替代 `mail.activity.plan` 是 **17.0 新增**，不是"一直存在"。
- `t-esc` → `t-out` → **弃用自 15.0，从未移除**：19.0 `ir_qweb.py:2491` 仍在发"Found deprecated directive @t-esc … Replace by @t-out"。它不是 18→19 的断裂，也不是 19→20 的。
- Python 下限 3.11 / 3.12 → **20.0**：18.0 与 19.0 都是 `MIN_PY_VERSION = (3, 10)`。不要为 18→19 排运行时升级。
- `stock.move.product_uom` → `uom_id` → **19→20**（19.0 `stock_move.py` 仍声明 `product_uom`）。
- `mail.thread.cc` 移除、`res.partner.company_type` 移除 → **19→20**（19.0 仍有 `mail_thread_cc.py` 与 `company_type`）。
- `res.groups.groups_id` → `group_ids` → **不存在这个改名**：`res.groups` 在 18.0 与 19.0 都没有 `groups_id` 字段。真正改名的是 `res.users.groups_id` → `group_ids`（18→19）。
- `read_group` **弃用** → **19.0**；`read_group` **签名重写**（`_read_grouping_sets`）→ **19→20**。两件事不能写成一条。
- `check_field_access_rights` / `toggle_active` **移除** → **错，属弃用**：19.0 `orm/models.py:3442` / `:5802-5803` 仍在，只发 `DeprecationWarning`。
- `column_invisible` "17.0 新要求" → **不是变更**：16.0 核心视图已在用 `column_invisible`（如 `account/views/account_move_views.xml`），17.0 只是把它列入 `VIEW_MODIFIERS`。批量把 `invisible="1"` 改成 `column_invisible="1"` 不是 16→17 的修复项。
- Python 字段 `states` "17 被拒" → **仅告警**：`17.0 odoo/fields.py:539-540` 发 `UserWarning`，不抛异常；但修饰语义消失（该只读的字段变可写），属**静默失效**。
- `name_get` "自 16.4 弃用" → 以源码为准：16.0 `models.py` 无告警，**17.0 `models.py:1694-1712` 才 `warnings.warn(..., DeprecationWarning)`**，18.0 移除。替代配方是覆写 `_compute_display_name`，不是重声明 `display_name` 字段。
- `active_id` / `active_model` "是视图 context 问题" → 实为**视图表达式**内置变量弃用（`17.0 ir_ui_view.py:2940-2941`）；按钮 `context="{'default_x': active_id}"` 在 17.0 语义不变，不要改。
- `SQL()` "16→17 不变" → **17.0 新增**：`odoo/tools/sql.py` 仅存在于 17.0（16.0 无该文件）。旧字符串拼接仍能跑，但新代码应改用 `SQL`。
- `sale_quotation_builder` "17.0 仍存在" → **改名为 `sale_pdf_quote_builder`**（16.0 有前者无后者，17.0 反之）。
- `l10n_generic_coa` / `l10n_multilang` "必备依赖" → **17.0 均不存在**（并入 `account`）；`account_sequence`、`pos_cache` 同理。

### 4.2 语义误读类

- `stock.picking.move_lines` / `move_lines` 与 `move_ids_without_package` → **从来不是改名**：两者 12.0–18.0 共存，**19.0** 一起移除（不是 13→14）。
- `note.note` → `project.task` → **完全不存在**：17.0/18.0/19.0/20.0 都没有 `note.note` 模型。哪儿都别列。
- `project.task.user_id` → `user_ids` → **根本不是变更**（`user_ids` 自 16.0 就有）。
- `ir.attachment.datas` → `raw` → **不是改名**：`raw` 自 17.0 就有；`datas` 只是在 **20.0 被移除**（应按 FIELD-REMOVE 记）。
- `stock.move.product_uom` → `uom_id` → **19→20**（版本对正确；旧名是 `product_uom`，不是 `product_uom_id`）。
- `procurement.group` → `stock.reference` → **不是改名**：`procurement.group` 是采购分组（把同一 SO 的移动归到一个 picking），18→19 **移除**；`stock.reference` 是新增的单据引用链（`_description = 'Reference between stock documents'`，`move_ids` m2m + 计算 `picking_ids`）。用途不同，同一版本对，不要互相映射。
- `ir.model*` 访问"15.0 移除" → **源码不支持**：`ir.model` / `ir.model.fields` 的 search 与 `_fields` 在 15.0 工作正常。14→15 的真实断裂是 `ir.model.data` 的**查询 API**（`_get_id` / `get_object_reference` 移除，`xmlid_*` 私有化）。
- 用 `_get_id()` 修 `ir.model.data` → **最坏的建议**：`_get_id(module, xml_id)` 本身就在 15.0 被移除。应用 `env.ref()` 或 `_xmlid_to_res_id()`。
- `t-out` "等同旧 `t-raw`，不转义" → **错**：`t-out` 编译成 `escape(content)`；只有 `markupsafe.Markup` 值才不转义。`fields.Html` 的值是 Markup，`Char`/`Text` 不是。
- `SavepointCase` "15.0 移除" → **保留为弃用别名**，但基类从 `SingleTransactionCase` 变成 `TransactionCase`，事务语义静默改变。
- `Environment.manage()` "15.0 移除" → **保留为 no-op**，只发告警。
- 邮件模板正文需要 `type="qweb"` → **不存在这种属性值**（15.0 XML 全库 0 命中）。引擎由字段声明：`fields.Html(..., render_engine='qweb')`。
- manifest `qweb` 键"15.0 报错" → **静默忽略**（Odoo 自己的 `l10n_ae_pos` 至今带着它）。资产配错的表现为 UI 缺失，不是崩溃。
- `account.tax.type` → `type_tax_use` → **源码不支持**（`type_tax_use` 自 v9 就有）；不写进表格，或标 `[verify]`。
- 过期的 `i18n/*.po` **不是**模型证据：18.0 `account_budget/i18n/*.po` 在 `.py` 模型移除很久之后仍写着 `crossovered_budget`。永远 grep `*.py` 源码。

---

## 5. 维护 SOP

1. **新增条目**：确认归属（S1–S3，见 `migration-knowledge-forge/references/source-diff-mining.md`）后写进 §3，附归属版本对与取证位置。
2. **改归属**：若发现某变更其实属别的版本对，先改 §3，再把出错的烹饪书/技能回补（遵守"Forge 产物契约"的先书后技能顺序），并把原说法搬进 §4 反例表。
3. **同步下游**：`Core_Models_Changelog.md` 与各版本对 references 只摘录、不另立标准；两者与本文件冲突时以本文件 + 源码为准。
4. **不改方法论**：本文件只写"事实是什么"，不写"怎么造产物"。造产物的流程在 `migration-knowledge-forge/`，两者的边界见 §0。
