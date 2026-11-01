# 15→16 研究来源查证地图（work/15to16）

核查日期：2026-11-01（本轮源码级复盘：15.0 ↔ 16.0 双分支比对，CE + EE）。
目标：锁定 Odoo **15.0 → 16.0** 真实破坏性变更，严格划清版本作用域，并**推翻**流传的误判。

## 一、一手来源：本地源码仓库（事实基准）

- CE：`/Volumes/ssd-1tb/_repos/odoo`（分支 `15.0`、`16.0`；另取 11.0/12.0/13.0/14.0/17.0/18.0/19.0 做跨版本定位）
- EE：`/Volumes/ssd-1tb/_repos/odoo-enterprise`（同名分支）
- 手法：
  - 模型集：`git grep -h -oE "_name *= *([a-zA-Z_]+ *= *)*['\"][a-z][a-z0-9_]*(\.[a-z0-9_]+)+['\"]"` → `comm` 求差。
    **正则必须允许 `_name = _description = '...'`**，否则漏掉 `res.users.apikeys` 之类（本轮修掉的一个假阳性）。
  - 模块集：`git ls-tree -r --name-only <ref> | grep __manifest__.py` → 取目录名后求差。
  - 行号取证：`git grep -n` / `git show <ref>:<path> | sed -n`。

### 1.1 实测规模

| 维度 | 15.0 | 16.0 | 差异 |
|---|---|---|---|
| 模型（CE+EE 合并去重） | 1479 | 1647 | −134 / +305 |
| CE 模块 | 465 | 517 | −57 / +109 |
| EE 模块 | 379 | 466 | −24 / +111 |

### 1.2 关键取证位置

| 主题 | 15.0 | 16.0 |
|---|---|---|
| 支付模型/字段 | `payment_transaction.py:32/40`、`payment_token.py:24`、`payment/models/account_payment_method.py:12` | `payment_provider.py:15/25`、`payment_transaction.py:32/40`、`payment_token.py:22`、`account_payment/models/account_payment_method_line.py:12` |
| 忠诚度 | `coupon/models/coupon_program.py:26/44`、`gift_card/models/gift_card.py:9` | `loyalty_program.py:55/60`、`loyalty_reward.py:54/62/63`、`loyalty_card.py:12` |
| 会计报告 | `account_financial_html_report` 族（EE） | `addons/account/models/account_report.py:24/243` |
| 分析会计 | `analytic_account.py:31/36`（tag + group） | `analytic_plan.py:9`、`analytic_mixin.py:11`、`account_move_line.py:364` |
| 税务汇总 | `account_move.py:252`、`sale_order.py:243`（`tax_totals_json` Char） | `account_move.py:445`、`sale_order.py:278`（`tax_totals` Binary）、`account_tax.py:1188` |
| 翻译 | `ir_translation.py:151` | `tools/translate.py:1618-1722`（迁移查询）、`models.py`（`get_field_translations`/`update_field_translations`） |
| 视图机制 | `models.py:1626`（`load_views`）、`models.py:544`（`view_init`） | `ir_ui_view.py:2500`（`get_views`）、`:2754`（弃用别名）、无 `view_init` |
| 缓存 API | 无 `flush_recordset` | `models.py:5684/6072/6091` |
| 字段类型 | 无 `class Json` | `fields.py:3205/3237/3792`、`api.py:384`（`@api.private`） |
| QWeb | `qweb.py:1087/1141/1153` | `ir_qweb.py:1938/2055/2060/2065` |
| Python 地板 | `__init__.py:19` `MIN_PY_VERSION=(3,7)` | 同（**未变**）；17.0 为 `(3,10)` |
| codemod | 无 `odoo/upgrade_code` | 同（18.0 首次出现） |
| EE 订阅/预约 | `sale_subscription/models/*`（`sale.subscription`）、`calendar_appointment_*.py` | `sale_subscription/models/sale_order*.py`、`appointment/models/appointment_*.py` |

## 二、二手来源（仅作旁证；与源码冲突一律以源码为准）

| 来源 | 关键结论 | 本轮裁定 |
|---|---|---|
| OCU《Migrate Odoo 15 to 16》 | "14 模型改名 / 23 模块合并 / 42 字段改名 / 138 约束变更"；`payment.acquirer`→`provider`、`coupon`→`loyalty`、`ir_translation`→JSONB、`stock.production.lot`→`stock.lot`、`account_analytic.group`→`account_analytic.plan`、`mail.channel.partner`→`member`、`account.tax.report`→`account.report`、`user_type_id`→`account_type`、`account_payment` 自动安装 | **方向对、规模严重低估**（实际 −134/+305 模型）；`account_analytic` 模块不存在，改名的是模型 `account.analytic.group` |
| oejia《Odoo 16 关键变化》（GitHub docs PR #1981） | 支付字段/方法改名明细 | **经源码全部坐实**（含 `provider`→`code`） |
| DeployMonkey《Migrate Odoo 15 to 16》 | `track_visibility`→`tracking`（"removed in v16"）、`website=True` 路由、`group_expand`、记录规则 `global`、遗留 widget | **前两条被推翻**：`track_visibility` 到 19.0 才移除；`group_expand` 15.0 已有。其余降为 `[verify]` |
| Braincuber 等博客 | "`@api.multi` removed in v13+" | **与源码一致**（11/12 有定义，13.0 起消失）；本技能据此把它移出 15→16 断点清单 |

## 三、作用域对账（避免重复/越界）

- **15→16 独有（本轮新增认定）**：会计报告引擎重写（`account.report` + handler）、`account.account.type` 去模型化、
  分析会计去标签化（`analytic_distribution` Json）、`ir.translation` 移除、`tax_totals_json`→`tax_totals`、
  `get_access_action`→`_get_access_action`、`fields_view_get`→`get_view`、`stock.location.route`→`stock.route`、
  `template.reset.mixin`、EE 订阅/预约/租赁定价重写、`payment_test`→`payment_demo`、`payment_transfer`→`payment_custom`。
- **不属于 15→16**：`@api.multi`（12→13）、`track_visibility`（18→19）、`t-raw`/`t-esc`（15.0 起弃用，从未移除）、
  `group_expand`（14→15）、`attrs`/`states`（16→17）、`<tree>`→`<list>`（17→18）、`name_get` 等（17→18）、
  `get_resource_path`（16→17）、Owl 3 / `web_editor` 拆分（19）、`res.groups` privilege / `ir.access.csv`（19/20）、
  `type='json'`→`jsonrpc`（18.1）、`group_operator`→`aggregator`（17.2）、Python 3.10 地板（16→17）。

## 四、诚实标注汇总（详见 VERIFY_TRACKER.md）

`[verify]`：`website=True` 路由、记录规则 `global`、`fields.Html` 细化 sanitize 参数、PG 下限、
`mail.channel.member` 关联字段名、`stock.lot` 的 xmlid 前缀。
`[EE-verify]`：支付 EE 连接器、EE 忠诚度派生、会计报表 handler 扩展点、EE 订阅字段映射。
