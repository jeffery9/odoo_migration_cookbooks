# 16→17 研究来源查证地图（work/16to17）

记录 16→17 每条破坏性变更的**来源、取证位置与核实状态**，供后续修订复用。
核查日期：2026-11-01（第二轮回溯：本地源码级全量重写）。
符号：`C`=CONFIRMED（本地源码直接核实）、`V`=[verify]（单一/分歧源）、`E`=[EE-verify]。

## A. 一手来源：本地源码仓（CE `/Volumes/ssd-1tb/_repos/odoo`、EE `/Volumes/ssd-1tb/_repos/odoo-enterprise`，分支 16.0 / 17.0）

### A.1 实测规模（模型集 / 模块集 diff）

| 指标 | 16.0 | 17.0 | 变动 |
|---|---|---|---|
| CE 模型 | 1135 | 1216 | −55 / +136 |
| EE 模型 | 612 | 815 | −44 / +247 |
| CE + EE 去重 | 1677 | 1951 | +274 |
| CE 模块 | 517 | 611 | −33 / +127 |
| EE 模块 | 466 | 603 | −41 / +178 |

口径：模型 `git grep -oE "_name *= *([a-zA-Z_]+ *= *)*['\"][a-z][a-z0-9_]*(\.[a-z0-9_]+)+['\"]"` → 取引号内标识符去重（正则必须允许 `_name = _description = '...'`）；
模块 `git ls-tree -r --name-only <ref> | grep __manifest__.py` → 目录名去重。
EE 的 ± 含"扩展模块重声明同名模型"的水分，判定真实移除须回到 CE 侧。

### A.2 关键取证位置对照

| 变更 | 16.0 | 17.0 |
|---|---|---|
| `attrs`/`states` 接受 vs 硬拒 | `ir_ui_view.py:82-95`（pop + 转 modifiers） | `ir_ui_view.py:394`（`ValidationError`） |
| `active_*` 表达式弃用 | 无 | `ir_ui_view.py:2940-2941`（warning） |
| 字段 `states` | `fields.py:640/894`（生效） | `fields.py:539-540`（仅 warning） |
| `name_get` | `models.py:1574`（无告警） | `models.py:1694-1712`（`DeprecationWarning`） |
| 钩子实参 | `loading.py:251` `(cr, registry)` | `loading.py:247` `(env)` |
| `get_resource_path` / `file_path` | `tools/misc.py` 有前者 | 前者零命中，后者 `misc.py` 定义 |
| `SQL()` | 无 `tools/sql.py` | `tools/sql.py` 新增 |
| `ir.model.inherit` | 无 | `base/models/ir_model.py:1369` |
| `<setting>` 组件 | 无 `web/static/src/views/form/setting/` | 该目录存在；`base_setup` 23 处 |
| `column_invisible` | 核心视图已在用 | `ir_ui_view.py:37` 列入 `VIEW_MODIFIERS` |
| 视图 `tree` | 有 | 有（`:163`）；18.0 无 |
| `kanban-box` vs `card` | `kanban-box` | `kanban-box`（0 处 `card`） |
| 科目表入口 | `chart_template.py:518` `_load(self, company)` | `:89` mapping / `:157` `_load(code, company, demo)` / `:695` `_get_chart_template_data` |
| 科目表 CSV 样板 | `l10n_de_skr03/data/account.account.template.csv` | `l10n_de/data/template/account.account-de_skr03.csv` |
| `account.invoice.send` → `account.move.send` | 有前者 | `account/wizard/account_move_send.py:10` |
| `ir.server.object.lines` → `update_path` | `ir_actions.py` 引用 2 处 | `ir_actions.py:536-546` |
| `payment.icon` → `payment.method` | `payment/models/payment_icon.py:7` | `payment/models/payment_method.py:10` |
| provider 字段 | `payment_icon_ids` + `fees_*` + `support_fees` | `payment_method_ids` + `available_currency_ids` + `require_currency` |
| transaction 字段 | `fees` | 无 `fees`，有 `payment_method_id`/`payment_method_code` |
| `mail.channel` → `discuss.channel` | `mail/models/mail_channel.py` | `mail/models/discuss/discuss_channel.py:32`；`im_livechat/models/discuss_channel.py:17` |
| `message_post` body | 无 `body_is_html` | `mail_thread.py:2104`；告警 `:2211-2212` |
| `mail.alias.domain` | 无 | `mail/models/mail_alias_domain.py:15` |
| `mail.message.translation` | 无 | `mail/models/mail_message_translation.py:9` |
| `product.document` | 无 | `product/models/product_document.py:8` |
| `sale.order.discount` | 无 | `sale/wizard/sale_order_discount.py:11` |
| `spreadsheet.mixin` | 无（仅 EE 协作版） | `spreadsheet/models/spreadsheet_mixin.py:12` |
| `note` 应用 | `addons/note/`（`application: True`） | 目录消失；`addons/project_todo/` 新增 |
| `hr.plan` → `mail.activity.plan` | `hr.plan` 族存在 | 消失；`mail.activity.plan*` 新增 |
| `repair` 模型 | `repair.order` + `repair.fee` + `repair.line` | 仅 `repair.order`（+ `sale_order_id`/`move_ids`） |
| `sms.api` → `SmsApi` | `sms/models/sms_api.py:11` | `sms/models/res_company.py:9`；`sms_twilio/tools/sms_api.py` |
| `stock.picking` 字段 | `immediate_transfer`/`show_validate`/`show_mark_as_todo`/`signature` | 前三个移除，**`signature` 保留**（`:510`） |
| `res.partner.complete_name` | 无（有 `translated_display_name:205`） | `res_partner.py:210`（store+index）/`:366` |
| `upgrade_code` | 无 | 无（18.0 才有） |
| EE `voip.phonecall` → `voip.call` | `voip/models/*` | `voip/models/voip_call.py` |
| EE `hr.contract.salary.advantage` → `benefit` | advantage 族 | benefit 族 |

## B. 二手来源与裁定

| 来源 | 内容 | 本轮裁定 |
|---|---|---|
| OCA `maintainer-tools`《Migration to version 17.0》（PR #104741/#106425/#122085/#135607、b4a7996、daf05d48） | `attrs`/`states`、`<setting>`、钩子 `env`、`file_path`、`name_get`、Python 3.10、`column_invisible` | 框架项方向正确；**未覆盖业务模型断裂**（第 4–7 章） |
| odoohub《第二章 odoo 版本差异》 | `message_post` body、`states` 取消、Python 3.10、`mail.channel` 归属"澄清" | 前三项可用；**`mail.channel` 归属判错**（称 18.0，实为 17.0） |
| Medium《Odoo Migration Decoded》 | `message_post`/Markup、`t-raw`/`t-esc`、SCSS→dart-sass | SCSS 说法与 `requirements.txt` 冲突，以源码为准 |
| LobeHub frontend skill | Bootstrap 4→5 类名映射 | 版本归属不明，保持 `[verify]` |
| oec.sh 需求页 | Python 3.10+、PostgreSQL 12+ | Python 与源码一致；PG 下限 `[verify]` |

## C. 已纠偏的误传（本轮）

| 误传 | 事实 |
|---|---|
| "Odoo 17 移除 SCSS 编译" | 17.0 `requirements.txt` 仍含 `libsass`，SCSS 仍编译 |
| "`mail.channel`→`discuss.channel` 属 18.0" | 属 **16→17**（`discuss_channel.py:32`） |
| "`note.note` 从不存在" | 16.0 存在，17.0 随 `note` 模块移除，替代为 `project_todo` |
| "列表字段必须改 `column_invisible`（17.0 变更）" | 16.0 已有，非本对变更 |
| "Python 字段 `states` 被拒" | 仅 `UserWarning`，但修饰语义失效（静默） |
| "`name_get` 自 16.4 弃用" | 16.0 无告警；17.0 才加 `DeprecationWarning` |
| "`SQL()` 16→17 不变" | 17.0 新增 |
| "16→17 没有模型断裂" | CE 移除 55 个模型（含科目表族 10 个） |
| "`sale_quotation_builder` 17.0 仍存在" | 改名为 `sale_pdf_quote_builder` |

## D. 版本作用域红线（16→17 不处理）

`tree`→`list`、`kanban-box`→`card`、`name_get`/`check_access_rights`/`user_has_groups`/`check_recursion`/`inselect` 移除、`group_operator`→`aggregator`、`type='json'`→`jsonrpc`、`res.groups`/`ir.access.csv`、`web_editor` 拆分、Owl 3 —— 均归 17→18 及更后版本，详见 `Odoo_Version_Knowledge.md` §3/§4。
