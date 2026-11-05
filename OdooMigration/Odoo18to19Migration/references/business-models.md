# 18→19 业务模型：会计 / 人力 / 销售 / 会员 / 邮件

> Zone: CE (CORE rows: res.partner, mail.resend, sms.resend)

覆盖：`account.*`、`hr.*`、`sale.*`、`membership`、`mail.resend.*` / `sms.resend.*`、`res.partner` 侧字段。

## 1. 会计

### 1.1 `account.fiscal.position.tax` 移除

| 版本 | 状态 |
|---|---|
| 18.0 | 存在（税位→税的多对多映射表） |
| 19.0 | 全树 0 处 |

替代：税位改挂税标签 / 替代税。`account.tax` 新增 `original_tax_ids`、`replacing_tax_ids`、`fiscal_position_ids`（见 §1.3）。

### 1.2 `account.journal`

| 字段 | 18.0 | 19.0 | 说明 |
|---|---|---|---|
| `account_control_ids` | 有 | **移除** | 替代方案待定（附录 B V2） |
| `alias_id` | 有 | **移除** | 降维为字符串 |
| `alias_name` | 无 | **新增** | 邮筒别名不再是 `mail.alias` 记录 |
| `autocheck_on_post` | 有 | **移除** | 随 `account_auto_transfer` → `account_transfer` |
| `has_invalid_statements` | 无 | 新增 | 银行对账状态 |
| `is_self_billing` / `non_deductible_account_id` / `incoming_einvoice_notification_email` | 无 | 新增 | 电子发票/自开票 |
| `invoice_template_pdf_report_id`（+ `display_*` / `available_*`） | 无 | 新增 | 发票模板 |

`alias_id → alias_name` 是**降维**：原来可配的 `mail.alias` 记录没了，定制过「日记账专用收件地址」的模块要重做。

### 1.3 `account.tax`

移除：`name_searchable`。

新增：`tax_label`、`is_domestic`、`company_country_code`、`original_tax_ids`、`replacing_tax_ids`、`fiscal_position_ids`、`display_alternative_taxes_field`。

### 1.4 `account.move`

移除：`partner_credit`。

新增（节选）：`taxable_supply_date`（+ `show_taxable_supply_date`、`taxable_supply_date_placeholder`）、`adjusting_entries_move_ids`（+ `adjusting_entries_count`、`adjusting_entry_origin_move_ids`、`adjusting_entry_origin_label`）、`journal_line_ids`、`alerts`、`exchange_diff_partial_ids`、`sanitize_payment_reference`、`is_exact_move_duplicate`、`no_followup`、`show_journal`、`display_send_button`、`highlight_send_button`。

不要在本步改 `to_check` → `checked`（17→18 已完成，19.0 里就叫 `checked`）。

## 2. 人力资源

### 2.1 `hr.contract` → `hr.version`

| 18.0 | 19.0 |
|---|---|
| 模块 `hr_contract` | **消失**，并入 `hr` |
| 模型 `hr.contract` | `hr.version`（新增） |
| `hr.contract.history` | 移除 |
| `hr.employee.base` | 移除 |
| 模块 `hr_holidays_contract` / `hr_work_entry_contract` | 移除 |

合同数据变成「员工版本」：薪酬、工时、排班挂在 `hr.version`。`_inherit = 'hr.contract'` 的定制要迁到 `hr.version`。

### 2.2 `hr.candidate` → `hr.applicant`

| 模型 | 18.0 | 19.0 |
|---|---|---|
| `hr.candidate` | 有 | **无** |
| `hr.candidate.skill` | 有 | **无** |
| `hr.applicant` | 有 | 有 |

### 2.3 `hr.expense.sheet` → `hr.expense`

| 模型 | 18.0 | 19.0 |
|---|---|---|
| `hr.expense.sheet` | 有 | **无** |
| `hr.expense` | 有 | 有 |

报销单不再有「单据头」层，审批状态落在费用行上。

### 2.4 `res.partner`

移除：`mobile`（用 `phone`）、`shortcut`、`title`（`res.partner.title` 模型一并移除）。

新增：`main_user_id`、`type_address_label`、`company_registry_placeholder`、`application_statistics`。

继承字段移除：`picking_warn`（`18.0 addons/stock/models/res_partner.py:20`）、`sale_line_warn`（`18.0 addons/sale/models/product_template.py:23`）。

## 3. 销售

| 模型 | 18.0 | 19.0 | 影响 |
|---|---|---|---|
| `sale.order.option` | `sale_management/models/sale_order_option.py:8` | **移除** | 报价单「可选产品」功能消失 |
| `sale.order.cancel` | `sale/wizard/sale_order_cancel.py:9` | **移除** | 取消向导消失，改调 `action_cancel` |
| `sale.order.template` / `.line` | 有 | 有（CE） | 不受影响 |
| `sale.order.template.option` | 有 | CE 无 / EE 无 | 属模板功能重排，按业务确认 |

`sale.order.template` 出现在 **EE** 移除名单里，是「EE 侧不再重声明」，不是真移除——判断这类项要回 CE 列表再确认一次。

## 4. 会员

| 项 | 18.0 | 19.0 |
|---|---|---|
| 模块 `membership` | 有 | **移除** |
| 模块 `website_membership` | 有 | **移除** |
| `membership.invoice` | 有 | 移除 |
| `membership.membership_line` | 有 | 移除 |
| `report.membership` | 有 | 移除 |

这是本步唯一被整个砍掉的业务应用。依赖它的定制要么迁到 `sale` 的订阅/会员方案，要么自建。

## 5. 邮件与短信

| 模型 | 18.0 | 19.0 |
|---|---|---|
| `mail.resend.message` | 有 | **移除** |
| `mail.resend.partner` | 有 | **移除** |
| `sms.resend` | 有 | **移除** |
| `sms.resend.recipient` | 有 | **移除** |

重发失败通知的入口改由 `mail.notification` / `sms.sms` 侧的重试承担（具体调用点见附录 B V1）。

`mail.thread.cc` **仍在** 19.0（`addons/mail/models/mail_thread_cc.py`），20.0 才移除——属 19→20。

## 6. 症状索引

| 症状 | 原因 |
|---|---|
| `Model 'account.fiscal.position.tax' is not available` | 模型移除 |
| 税位算不出税 | 税位-税映射迁移未做 |
| `Invalid field 'alias_id' on 'account.journal'` | 改 `alias_name` |
| `Invalid field 'autocheck_on_post'` | 随自动转账重构移除 |
| `Model 'hr.contract' is not available` | 改 `hr.version` |
| `module hr_contract not found` | 模块并入 `hr` |
| `Model 'hr.candidate' is not available` | 改 `hr.applicant` |
| `Model 'hr.expense.sheet' is not available` | 改 `hr.expense` |
| `Model 'membership.membership_line' is not available` | 模块整体移除 |
| `Invalid field 'mobile' on 'res.partner'` | 用 `phone` |
| `Model 'res.partner.title' is not available` | 模型移除 |
| 报价单「可选产品」按钮报错 | `sale.order.option` 移除 |
| `Invalid field 'picking_warn'` / `'sale_line_warn'` | 继承字段移除 |
