# 19→20 核实追踪表（中间产物 · 修订时复用）

> 本表记录 `../../cookbooks/Odoo_Migration_Cookbook_19_to_20.md` 与 `odoo-migration/odoo-19-to-20-migration/references/*.md` 的**取证轨迹**：哪些结论已被源码钉死、哪些还开着、哪些是旧版写错后被本轮推翻的。
>
> **核实方法**：全部结论回到本地 **CE `/Volumes/ssd-1tb/_repos/odoo`** 与 **EE `/Volumes/ssd-1tb/_repos/odoo-enterprise`** 的 `19.0` / `20.0` 分支直读（`git show` / `git grep` / `git archive` 落地实测），**不采信社区文章作为结论**。社区说法只出现在 D 表的「推翻」栏里。
>
> 修订 SOP：① 取一项 → ② 到两个本地树比对 → ③ 确认后改写 Cookbook **与** references 两边 → ④ 跑 `python3 work/19to20/check_cookbook_consistency.py`（须 EXIT=0）→ ⑤ 跑 `python3 odoo-migration/odoo-19-to-20-migration/scripts/scan_addon.py --self-test`（须 `SELF-TEST OK`）→ ⑥ 用 20.0 树做误报冒烟。

## A. 红线（任何时候都不能违反）

| # | 红线 | 违反后果 |
|---|---|---|
| A1 | `ir.model.access` + `ir.rule` 是**两表合一**，不是其中一张改名 | 只改文件名不搬 `ir.rule` 行 → 记录规则整体消失，越权可见 |
| A2 | `ir.access` 里 `group_id` **空 = restriction**，不再是「所有人」 | 19.0 的空组 ACL 直译过去，授权静默变成限制 |
| A3 | `_sql_constraints` 在 20.0 **仍只 warn-only** | 升级"成功"但唯一索引不存在，脏数据静默入库 |
| A4 | `group_operator` 是**硬失败**（不是弃用告警），`aggregator` 才是 20.0 写法 | 模块直接装不上 |
| A5 | `uom.uom.rounding` **已删除**；但 `res.currency.rounding` / `account.cash.rounding` 还在 | 一刀切替换会改坏金额取整 |
| A6 | `stock.scrap` 是**合并进 `stock.move.is_scrap`**，不是改名 | 按改名写迁移 → 报废单数据无处落地 |
| A7 | `hr.leave.type` 的改名目标**就是** `hr.work.entry.type` | 认定"不是改名目标"会把整条 HR 链排错工作量 |
| A8 | `<card>` 是 20.0 **新增**视图类型，`<kanban>` 与 `view_*_kanban` 全部保留 | 按"kanban 改名 card"批量改视图 id = 大面积改坏 |
| A9 | Owl 3 是 **20.0** 才换的（17/18/19 三版 sha256 相同） | 把 JS 重写排进 18→19/19→20 之外的版本 = 重复劳动 |
| A10 | `type='json'`、`_sql_constraints`、`from odoo.tools import ormcache` 在 20.0 **仍可用** | 当成硬断裂排期会误伤可用代码 |
| A11 | `PyPDF2` 在 20.0 `requirements.txt` **仍然钉着**；只有 `xlwt` 被移出 | 写"PyPDF2 必须换成 odoo.tools.pdf"是 15→16 旧账 |
| A12 | 模型集 diff 不能直接当断裂清单 | CE「移除 80 个模型」里约 30 个是测试模型改名 |

## B. 本轮源码核实（CONFIRMED）

| # | 结论 | 取证位置 |
|---|---|---|
| R1 | `ir.access` 单表承载两种语义：`kind = 'permission' if group_id else 'restriction'` | 20.0 `odoo/addons/base/models/ir_access.py:130-131`；列结构 `:17-34`；校验 `:190-218` |
| R2 | 19.0 的 ACL 文件列是 `perm_read/perm_write/perm_create/perm_unlink`，20.0 只有一个 `operation` 串 | 19.0 `ir.model.access.csv` 全树样本；20.0 `ir_access.py:71` |
| R3 | `read_group` 签名左移：位置参数从 `(domain, fields, groupby)` 变 `(domain, groupby=, aggregates=)` | 19.0 `odoo/orm/models.py:2755` → 20.0 `:1932` |
| R4 | `check_access_rights` / `check_access_rule` / `_filter_access_rules` / `copy_translations` 在 20.0 全树 0 处 | 20.0 `odoo/orm/models.py`（`check_access_rights:4168` 在 19.0 存在，20.0 无） |
| R5 | `_table_query` → `_table_sql`（`@property`） | 19.0 `:427` → 20.0 `:531` |
| R6 | `odoo/osv/` 整目录删除；`odoo/http.py` → `odoo/http/` 包 | 20.0 `git ls-tree` 无 `odoo/osv`；19.0 有 |
| R7 | `odoo/tools/query.py` 删除，`Query` 迁到 `odoo/orm/query.py` | 19.0 `odoo/tools/__init__.py:15 from .query import Query`；20.0 该行消失、`odoo/tools/query.py` 不存在 |
| R8 | `odoo.api.deprecated` / `odoo.api.Self` 删除；`CommandValue` 新增 | 20.0 `odoo/orm/types.py:17`（19.0 同位置是 `ModelType`，且 19.0 顶部有 `Self` 的三段式 import） |
| R9 | `uom.uom.rounding` 删除，`_compute_rounding` 一并删除 | 19.0 `addons/uom/models/uom_uom.py:39` + `:62-67`（docstring 自陈"compatibility with previous calls to `uom.rounding`"）；20.0 该文件只剩 `rounding_method` |
| R10 | 20.0 核心自己留了死代码：`_get_rounding` 仍读已删字段，且**全树无调用点** | 20.0 `addons/sale/models/sale_order_line.py:2293-2295`、`addons/purchase/models/purchase_order_line.py:929-931` |
| R11 | `hr.leave.type` → `hr.work.entry.type`：字段用量 `holiday_status_id 723→0`、`leave_type_id 2→0`、`work_entry_type_id 0→1368` | 口径 `addons/hr_holidays/*` + `addons/hr/*` |
| R12 | `hr.work.entry` 删除，改由 `hr.time.rule` 计算区间（不再实体化） | 20.0 `addons/hr_work_entry/models/`；19.0 有 `hr_work_entry.py` |
| R13 | `stock.scrap` 删除，`stock.move.is_scrap` 承接 | 20.0 `addons/stock/models/stock_move.py:139`；`stock.scrap.reason.tag` 是**保留**的（`stock_scrap_reason_tag.py:5`） |
| R14 | `account.group` 删除，`account.account.parent_id` + 计算 `parent_ids` 承接 | 20.0 `addons/account/models/account_account.py:133` / `:142` |
| R15 | `res.bank` 删除，`res.partner.bank` 承接（`bank_name` / `holder_name` 落库） | 20.0 `addons/account/models/res_partner_bank.py:36` / `:59` |
| R16 | `account.move.checked` → `review_state`（Selection，不是布尔） | 20.0 `addons/account/models/account_move.py:320` |
| R17 | `payment.provider` **模型仍在**，只删除 `state` 字段（旧文本说模型被移除） | 20.0 `addons/payment/models/payment_provider.py:20` |
| R18 | `ir.ui.view.type` 新增 `('card', "Card")`；`<kanban card_id="…"/>` 内联 card 视图 | 20.0 `ir_ui_view.py:164`、`_postprocess_tag_kanban:1766-1770`、`:2184` |
| R19 | 视图标签计数（`addons/*/views/*.xml`）：`<kanban` 167→175、`<card` 0→6、`<tree` 0→0、`kanban-box` 0→0 | 见 `RESEARCH_SOURCES.md` §3 复现脚本 |
| R20 | `request.website` 删除（219→0），改 `self.env.website` | 19.0 `website_sale/controllers/cart.py:32` → 20.0 同文件 `:29` |
| R21 | `mrp.production.show_produce_all` 删除（135→0），按钮可见性改逐按钮写 `invisible` | 19.0 `addons/mrp/models/mrp_production.py:291`；20.0 `mrp_production_views.xml:277-284` |
| R22 | `xlwt` 移出 20.0 `requirements.txt`；`PyPDF2` / `XlsxWriter` / `openpyxl` 保留 | 两版 `requirements.txt` 直 diff |
| R23 | Owl 在 17/18/19 三版 sha256 相同（2.8.4），20.0 换成 3.0.0 | 四版 `owl.js` blob sha256，见 `references/views-frontend.md` §1 复现命令 |
| R24 | `release.py` 版本三元组在两版末三行 | 20.0 `odoo/release.py` 末三行 |

## C. 待核清单（V1–V9，未逐行确认，写作时必须带标记）

| # | 待核项 | 现状 | 复核方式 |
|---|---|---|---|
| V1 | `content_disposition` → `odoo.http.stream` 的具体替换 | 20.0 新增 `odoo/http/stream.py`，映射关系未逐行比 | `git show 20.0:odoo/http/stream.py` 对照 19.0 `odoo/http.py` |
| V2 | 表单视图 xpath 大表（`oe_title`→`//h1` 等 20 行） | 未逐条验，禁止当结论引用 | 逐条 xpath 打到 20.0 view 上 |
| V3 | `hr.leave` 的 XML-ID 改名清单 | 只核了模型/字段，未核 XML-ID | 20.0 `hr_holidays/data/*.xml` |
| V4 | EE `hr.payslip.input.type` → `hr.salary.rule` 的字段级映射 | 模型层确认，字段未逐条 | EE 20.0 payroll 模型 |
| V5 | `_render_qweb_pdf` 之外的其他报表 API 参数改名 | 只确认了 `report_ref` 两版同名 | `ir_actions_report.py` 全量 diff |
| V6 | `ir.access` 域必须落在 STORED 字段上的硬校验错误文案 | 行为已确认，文案未取 | 20.0 `ir_access.py:190-218` |
| V7 | `19.4-00-ir-access` codemod 的 10 步内部机制 | 已按源码顺序记录，未做端到端跑通 | 在沙盒对样本模块实跑 |
| V8 | EE 91 删 / 166 增模块清单的逐条替代关系 | 只做了分组与代表项 | EE 20.0 manifest 全量 |
| V9 | `product.template` 新增字段的用途（`store_by` / `suggest_*`） | 字段名确认，语义未逐条 | 20.0 `product_template.py` |

## D. 本轮推翻的旧结论

| # | 旧说法（二手资料 / 上轮草稿） | 源码事实 | 取证 |
|---|---|---|---|
| D1 | Owl 3 是 19.0 引入 | **20.0** 才换；17/18/19 全是 2.8.4 | 四版 `owl.js` sha256 完全相同的三版 + 20.0 不同 |
| D2 | `hr.work.entry.type` 不是 `hr.leave.type` 的改名目标 | **就是**；字段用量 723→0 / 0→1368 | R11 |
| D3 | `payment.provider` 模型在 20.0 被移除 | 模型在，只删 `state` | R17 |
| D4 | `industry_fsm` 迁到 `project` | 迁到 `planning_field_service` / `planning.slot` | 20.0 EE manifest + 模型集 |
| D5 | `read_group` 签名属 18→19 | 属 **19→20**，且是静默失效 | R3 |
| D6 | `_render_qweb_pdf` 参数在 19→20 改名 | 两版都是 `report_ref`，未变 | R 表外单点核实 |
| D7 | `_read_group_stage_ids` 去 `order` 属 19→20 | 属 18→19 | 两版 `crm` 模型 diff |
| D8 | `_name_search` 在 19→20 有变化 | 两版都是 0 处 | `git grep -c` 两版 |
| D9 | `sale.order.state = 'done'` 是 20.0 删除项 | 19.0 就**不存在**该状态 | 19.0 `sale_order.py` 状态 Selection |
| D10 | `type='json'` 在 20.0 被移除 | 20.0 仍是可用别名 | `odoo/http/routing_map.py:191` 注释 |
| D11 | codemod `20.0-00-search-date-filters` 存在 | **纯臆造**，20.0 无 `20.0-*` 脚本 | `upgrade_code` 脚本清单 |
| D12 | `<kanban>` → `<card>`，`view_*_kanban` 改名 | card 是**新增**类型，kanban 计数反升（167→175） | R18 / R19 |
| D13 | 扫描器规则「`view_*_kanban` 已被改名」 | 实测是误报源，规则已删除 | `scan_addon.py` NOT_RULES |
| D14 | 扫描器规则「`import PyPDF2` 属 19→20 断裂」 | 20.0 requirements 仍钉 `PyPDF2`，规则已删除 | R22 |
| D15 | 扫描器规则「`\.rounding` 即断裂」 | `currency.rounding` 等误报 57 处，已收窄到 uom 接收者 | 20.0 冒烟 57→1 |

## E. 门禁状态（本轮收尾）

| 门禁 | 命令 | 结果 |
|---|---|---|
| 扫描器自检 | `python3 odoo-migration/odoo-19-to-20-migration/scripts/scan_addon.py --self-test` | `SELF-TEST OK`（66/66 规则触发，正向样本 0 误报） |
| 文档一致性 | `python3 work/19to20/check_cookbook_consistency.py` | 78 token 双向一致；11 份参考表无孤儿 |
| Markdown lint | `python3 odoo-migration/odoo-19-to-20-migration/scripts/check_markdown.py <cookbook> <SKILL> references/*.md` | 全部 0 issue |
| 三区域结构 | `python3 migration-knowledge-forge/scripts/check_zones.py ../../cookbooks/Odoo_Migration_Cookbook_19_to_20.md` | 0 违例（3 部分 / 区域账本 / 章 0–14 连续 / 小节无空洞） |
| 区域门禁自检 | `python3 migration-knowledge-forge/scripts/check_zones.py --self-test` | `SELF-TEST OK`（正向样本 0 违例，6 类反例全部命中） |
| 区域对齐 | `check_cookbook_consistency.py` 第 4 项 | 附录 C 的 `区域` 列 vs 11 份参考表 `> Zone:` 逐份一致 |
| 误报冒烟（20.0 树） | `scan_addon.py /tmp/smoke20` | 3 findings（全为真实遗留，见 R10） |
| 召回冒烟（19.0 树） | `scan_addon.py /tmp/smoke19` | 3152 findings / 36 条规则命中 |

## F. 三区域归属裁定（本轮结构变更）

Cookbook 改为 **Core / CE / EE** 三段编排（规则见 `migration-knowledge-forge/references/cookbook-zoning.md`）。
判据按顺序命中即止：**符号种类** → **基础设施模块（`base`/`web`/`mail` 属 Core）** → **仓库**（EE-only → EE，否则 CE）→ 兜底 CE。

`base`/`web`/`mail` 归 Core 是本轮的明确裁定：它们住在 addons 目录里，却是所有业务模型的底座
（`res.partner`、`res.bank`、`res.partner.bank`、`mail.thread`），改这里等于改全树的公共面。
按此裁定，三条原本挂在 CE 章节下的变更被迁到 Core 第 7 章：

| 条目 | 原位置 | 新位置 | 归属依据 |
|---|---|---|---|
| `res.partner` 字段（`company_registry`→`additional_identifiers`、`company_type` 删除、`is_vat`→`has_vat`、`peppol_*`） | 旧 §8.4 | §7.1 | 定义在 `odoo/addons/base/models/res_partner.py` |
| `res.bank` 删除 + `res.partner.bank` 扁平化 | 旧 §6.5 | §7.2 | 定义在 `odoo/addons/base/models/res_bank.py`（19.0）/ `res_partner_bank.py`（20.0） |
| `mail.thread.cc` 删除 | 旧 §8.2 | §7.3 | `mail` 为基础设施模块 |

核实：19.0 的 `res.bank` 与 `res.partner.bank` **同处** `odoo/addons/base/models/res_bank.py`
（`:17` `_name='res.bank'`、`:74` `_name='res.partner.bank'`），20.0 该文件改名为 `res_partner_bank.py`
且 `res.bank` 消失——所以"从 CE 搬进 base"的说法**不成立**，它一直在 base；`addons/account` 只是
`_inherit` 扩展（`res_partner_bank.py:14` 19.0 / `:31-32` 20.0 加 tracking）。
