# Modules / Models / Fields Mapping (18.0 → 19.0)

> Zone: CE+EE

全部行来自本地 `18.0` 与 `19.0` 分支直接比对：模块以 `__manifest__.py` 计，模型以带前导边界的 `_name` 正则提取，字段以 `fields.` 声明 + 类型注解兼容正则提取。**没有任何一行来自社区文章。**

计数口径：CE 移除 **51** / 新增 **61**；EE 移除 **63** / 新增 **167**。

---

## 1. 模块改名（`depends` 必须重指向）

| 18.0 | 19.0 | 依据 |
|---|---|---|
| `web_editor` | 拆成 `html_editor`（已有）+ **`html_builder`**（新增） | 19.0 树内无 `addons/web_editor/`；`html_builder` 为新增目录 |
| `account_auto_transfer`（EE） | `account_transfer`（EE） | 两版本模块清单直接比对 |
| `account_disallowed_expenses` / `_fleet`（EE） | `account_fiscal_categories` / `_fleet`（EE） | 模型侧 `account.disallowed.expenses.*` 全族消失 |
| `l10n_be_disallowed_expenses` / `l10n_be_account_disallowed_expenses_fleet`（EE） | `l10n_be_fiscal_categories` / `_fleet` | 同上 |
| `hr_work_entry_contract*`（EE，4 个） | 去掉 `contract` 中缀：`hr_work_entry_attendance` / `_enterprise` / `_planning` / `_planning_attendance` | `hr.contract` 不再是模型锚点 |
| `hw_drivers` / `hw_escpos` / `hw_posbox_homepage`（CE） | `iot_base` / `iot_drivers` / `iot_box_image` | 硬件层改名进 IoT 族 |
| `test_new_api`（CE） | `test_orm` | 测试模块改名，**连带 200+ 个测试模型改名** |
| `l10n_in_reports_gstr*`（EE，4 个） | `l10n_in_edi_gstr` | 印度 GSTR 收拢 |
| `account_no_followup` / `pos_no_followup`（EE） | `whatsapp_account_followup`（EE） | 催款从独立模块并入 WhatsApp 通道 |

`hr_contract` 本身没有后继模块名——它**并入 `hr`**（见 §3）。

---

## 2. 整模块移除（CE 51 个 / EE 63 个）

### 2.1 CE 业务模块

| 模块 | 影响 | 替代 |
|---|---|---|
| `membership` | 会员应用整体消失 | 无。用 `sale` 订阅或自建 |
| `website_membership` | 随 `membership` 消失 | 无 |
| `hr_contract` | 并入 `hr` | `hr.version` |
| `hr_holidays_contract` | 合并 | `hr.version` 上的休假配置 |
| `hr_work_entry_contract` | 合并 | `hr.version` 上的工时配置 |
| `product_images` | 移除 | 无（图库功能收回核心） |
| `sale_async_emails` | 移除 | 无 |
| `website_jitsi` / `website_event_jitsi` / `website_event_meet` / `website_event_meet_quiz` | 会议族整体移除 | 无 |
| `payment_razorpay_oauth` | 移除 | `payment_razorpay` 保留 |
| `website_payment_authorize` | 移除 | `payment_authorize` 保留 |
| `account_peppol_selfbilling` | 移除 | `account_peppol_advanced_fields` 新增 |
| `account_edi_ubl_cii_tax_extension` | 移除 | 无 |

### 2.2 CE POS 硬件/支付插件

`pos_epson_printer`、`pos_self_order_epson_printer`、`pos_paytm`、`pos_six`、`pos_viva_wallet` 移除。19.0 以 `pos_cashdro`、`pos_cashmatic`、`pos_dpopay`、`pos_glory_cash`、`pos_imin`、`pos_mollie`、`pos_qfpay`、`pos_safaricom`、`pos_viva_com`、`pos_self_order_viva_com`、`pos_self_order_qfpay`、`pos_self_order_pine_labs`、`pos_repair` 替换/扩充。

### 2.3 CE 本地化移除（14 个）

`l10n_ec_website_sale`、`l10n_pe_website_sale`、`l10n_uy_website_sale`、`l10n_it_edi_website_sale`、`l10n_es_modelo130`、`l10n_id_efaktur`、`l10n_in_edi_ewaybill`、`l10n_in_ewaybill_port`、`l10n_in_gstin_status`、`l10n_in_purchase`、`l10n_in_withholding`、`l10n_in_withholding_payment`、`l10n_it_edi_ndd`、`l10n_it_edi_ndd_account_dn`、`l10n_it_edi_withholding`、`l10n_jo_edi_extended`、`l10n_mx_hr`、`l10n_my_edi_extended`、`l10n_pl_taxable_supply_date`、`l10n_ro_efactura_synchronize`。

配套新增：`l10n_in_ewaybill`（新实现）、`l10n_in_ewaybill_irn`、`l10n_sa_withholding_tax`、`l10n_tr_nilvera_base_vat`、`l10n_ar_stock`、`l10n_ec_sale`、`l10n_ae_pos`、`l10n_tw_edi_ecpay_pos`，以及新国家包 `l10n_ge`、`l10n_gf`、`l10n_gp`、`l10n_lk`、`l10n_lk_invoice`、`l10n_mq`、`l10n_re`、`l10n_uz`、`l10n_yt`。

### 2.4 CE 测试模块（装不上就报这个）

`test_new_api`、`test_apikeys`、`test_exceptions`、`test_limits`、`test_performance`、`test_hr_contract_calendar` 移除；新增 `test_orm`、`test_install_auto`、`test_install_base`、`test_install_fail`。

**自定义模块的 `depends` 里出现 `test_new_api` 会直接装不上**，改成 `test_orm`。

### 2.5 EE 移除（按族归并）

| 族 | 模块 |
|---|---|
| 合同族 | `hr_contract_reports`、`hr_contract_sign`、`hr_appraisal_contract`、`hr_holidays_contract_gantt`、`hr_work_entry_contract_attendance`、`hr_work_entry_contract_enterprise`、`hr_work_entry_contract_planning`、`hr_work_entry_contract_planning_attendance`、`planning_contract`、`project_enterprise_hr_contract`、`base_automation_hr_contract`、`documents_hr_contract`、`spreadsheet_dashboard_hr_contract`、`l10n_be_hr_contract_salary_mobility_budget`、`l10n_be_hr_payroll_dmfa_sftp` |
| 预算/费用 | `account_disallowed_expenses`(+`_fleet`)、`l10n_be_disallowed_expenses`、`l10n_be_account_disallowed_expenses_fleet`、`account_auto_transfer` |
| 准备屏 | `pos_preparation_display`、`pos_hr_preparation_display` |
| 报表本地化 | `l10n_nl_reports_sbr` + `_icp` + `_ob_nummer` + `_status_info` + `l10n_nl_reports_vat_pay_wizard`、`l10n_in_reports_gstr` + `_document_summary` + `_spreadsheet` + `l10n_in_reports_tds_tcs`、`l10n_it_xml_export`、`l10n_cz_reports_2025`、`l10n_dk_rsu`、`l10n_be_reports_prorata`、`l10n_be_reports_post_wizard`、`l10n_es_reports_modelo130`、`l10n_ae_corporate_tax_report`、`l10n_ee_rounding`、`l10n_mx_hr_payroll_localisation`、`l10n_ke_hr_payroll_shif`、`l10n_ch_hr_payroll_elm_transmission`(+`_account`)、`l10n_us_hr_payroll_state_calculation` |
| intrastat | `account_intrastat_services`、`l10n_be_intrastat_services`、`l10n_fr_intrastat_services` |
| 文档/招聘 | `documents_hr_recruitment`、`l10n_in_documents`、`l10n_in_qr_code_bill_scan`、`l10n_in_enet_batch_payment` |
| 渠道/电商 | `sale_amazon_channel_management`、`pos_urban_piper_swiggy`、`pos_urban_piper_zomato`、`website_sale_shiprocket`、`l10n_co_edi_website_sale` |
| 其它 | `sale_renting_sign`、`pos_l10n_se`、`test_rental_product_configurators`、`test_l10n_ch_hr_payroll_account`、`l10n_br_test_avatax_sale` |

**EE 新增里最值得注意的三族**：`ai` / `ai_*`（20 个，含 `ai_fields`、`ai_server_actions`、`ai_documents`）、`esg` / `esg_csrd*`（7 个）、`databases` / `databases_auth`。这些是新能力，不是迁移阻塞项，但如果客户用了 18.0 的等价定制，这里通常是官方收编点。

---

## 3. 模型级对照（全部源码核实）

| 18.0 | 19.0 | 性质 |
|---|---|---|
| `hr.contract`、`hr.contract.history` | `hr.version` | 改名 + 重构（合同→员工版本） |
| `hr.employee.base` | 移除 | 无替代 |
| `hr.candidate`、`hr.candidate.skill` | `hr.applicant`（两版都在） | 回退到旧名 |
| `hr.expense.sheet` | 移除 | 审批状态落到 `hr.expense` 单行 |
| `stock.valuation.layer` | `stock.move.value`（字段） | **模型消失，不是改名** |
| `product.value` | 新增 | 手工调值历史表 |
| `stock.quant.package` | `stock.package` | 改名 |
| `stock.package_level` | 移除 | 无替代；`stock.move.package_ids` 承接 |
| `stock.package.history` | 新增 | — |
| `procurement.group` | 移除 | **无替代**；`stock.reference` 不是后继 |
| `stock.reference` | 新增 | 单据引用链，语义不同 |
| `uom.category` | 移除 | 层级 `relative_uom_id` 取代 |
| `product.packaging` | 移除 | `packaging_uom_id` 承接 |
| `res.partner.title` | 移除 | 无替代 |
| `membership.invoice`、`membership.membership_line`、`report.membership` | 移除 | 应用级移除 |
| `sale.order.option` | 移除 | 无替代 |
| `sale.order.cancel` | 移除 | 用 `action_cancel` |
| `account.fiscal.position.tax` | 移除 | 税标签 / 替代税 |
| `mail.resend.message`、`mail.resend.partner`、`sms.resend`、`sms.resend.recipient` | 移除 | `[verify]` 官方重发入口见附录 B V1 |
| `account.disallowed.expenses.*`（4 个） | 移除 | `account_fiscal_categories` |
| `res.groups.privilege` | 新增 | 权限分组层级 |

---

## 4. 字段级对照

### 4.1 `res.groups` / `res.users`

| 模型 | 18.0 | 19.0 | 备注 |
|---|---|---|---|
| `res.groups` | `users`（`res_users.py:184`） | `user_ids`（`res_groups.py:17`） | — |
| `res.groups` | `category_id` → `ir.module.category`（`:191`） | `privilege_id` → `res.groups.privilege`（`res_groups.py:36`） | 层级变两层 |
| `res.groups` | `trans_implied_ids`（`:1464`） | `all_implied_ids`（`res_groups.py:71`，`recursive=True`） | 读旧名 `AttributeError` |
| `res.groups` | `UNIQUE (category_id, name)`（`:199`） | `UNIQUE (privilege_id, name)`（`res_groups.py:39`） | — |
| `res.users` | `groups_id`（`res_users.py:386`） | `group_ids`（`:257`） | 加上 `all_group_ids` |
| `res.groups` | — | **不存在 `groups_id`** | 两版都没有；写成 `groups_id → group_ids` 是谣言 |

### 4.2 `uom` / `product`

| 模型 | 18.0 | 19.0 |
|---|---|---|
| `uom.uom` | `category_id` | `relative_uom_id` |
| `uom.uom` | `factor_inv` | 移除 |
| `uom.uom` | `uom_type`（bigger/reference/smaller） | 移除 |
| `uom.uom` | `ratio` | 移除 |
| `uom.uom` | `factor`（分类内比值） | `factor`（**同名，递归绝对量**） |
| `uom.uom` | — | `relative_factor`、`parent_path` |
| `product.template` | `uom_po_id` | 移除 |
| `product.template` | `uom_category_id` | 移除 |
| `product.template` | `packaging_ids` | 移除 |
| `product.template` | `pricelist_item_count` | `pricelist_rule_ids` |
| `product.template` | — | `uom_ids` |

### 4.3 `stock.picking` / `stock.move`

移除（picking）：`date`、`group_id`、`has_packages`、`package_level_ids`、`package_level_ids_details`、`move_ids_without_package`、`move_line_ids_without_package`、`move_line_exist`。
新增（picking）：`is_date_editable`、`package_history_ids`、`packages_count`、`partner_country_id`、`picking_warning_text`、`reference_ids`、`set_package_type`。

移除（move）：`name`、`group_id`、`package_level_id`、`picking_type_entire_packs`、`product_packaging_id`、`product_packaging_qty`、`product_packaging_quantity`、`product_uom_category_id`、`scrapped`。
新增（move）：`description_picking`、`description_picking_manual`、`package_ids`、`packaging_uom_id`、`packaging_uom_qty`、`reference_ids`、`allowed_uom_ids`、`product_category_id`、`inventory_name`、`procurement_values`。

> `stock.move.name` 在 19.0 的字段声明数是 **0**——这条最容易被漏。

### 4.4 会计

| 模型 | 移除 | 新增（节选） |
|---|---|---|
| `account.journal` | `account_control_ids`、`alias_id`、`autocheck_on_post` | `alias_name`、`has_invalid_statements`、`is_self_billing`、`non_deductible_account_id`、`incoming_einvoice_notification_email`、`invoice_template_pdf_report_id` |
| `account.tax` | `name_searchable` | `tax_label`、`is_domestic`、`company_country_code`、`original_tax_ids`、`replacing_tax_ids`、`fiscal_position_ids` |
| `account.move` | `partner_credit` | `taxable_supply_date`、`adjusting_entries_move_ids`、`journal_line_ids`、`alerts`、`exchange_diff_partial_ids`、`no_followup`、`show_journal` |

> `account.move.to_check` → `checked` 是 **17→18**，19.0 里就叫 `checked`，本步不要再改。

### 4.5 其它

| 模型 | 移除 |
|---|---|
| `res.partner` | `mobile`、`shortcut`、`title`（README 里三处 `fields.` 声明在 19.0 全部归零） |
| `res.partner`（继承） | `picking_warn`、`sale_line_warn` |
| `fleet.vehicle.log.services` | **未变**（`date` 两版都有）；旧版写的 `date → date_from/date_to` 不成立 |

---

## 5. 症状 → 修复索引

| 安装/运行期症状 | 最可能原因 | 去哪一节 |
|---|---|---|
| 装不上：`depends` 无法解析 | `web_editor` 被移除 | §1、views-frontend §2 |
| 装不上：`test_new_api` 不存在 | 测试模块改名 | §2.4 |
| `ImportError: from odoo.api import Meta` | 内部导入移除 | runtime-and-orm §2 |
| `ImportError: cannot import name 'registry' from 'odoo'` | `odoo/init.py` 导出面收窄 | runtime-and-orm §2 |
| `AttributeError: _cr` / `_uid` / `_context` | 兼容 property 移除 | runtime-and-orm §3 |
| 唯一索引/检查约束不见了，脏数据能进 | `_sql_constraints` 静默失效 | constraints-and-fields §1 |
| `DeprecationWarning: read_group` | 19.0 起弃用 | runtime-and-orm §4 |
| `DeprecationWarning: check_field_access_rights` / `toggle_active` | 弃用非移除 | runtime-and-orm §5 |
| 组 XML 报字段不存在 | `res.groups.category_id` 已删 | security-groups §2 |
| 组成员不生效 / `groups_id` 报错 | `users`→`user_ids`、`res.users.groups_id`→`group_ids` | security-groups §1 |
| 单位换算数值全错但不报错 | `uom.uom.factor` 语义反转 | uom-and-product §1 |
| `KeyError: uom.category` | 模型移除 | uom-and-product §1 |
| 成本报表无数据 / `stock_valuation_layer_ids` 为空 | 估值上移 | inventory-valuation §1 |
| `AttributeError: move.name` | 字段移除 | inventory-valuation §4 |
| `AttributeError: picking.date` | 字段移除 | inventory-valuation §3 |
| `AttributeError: sale.order.procurement_group_id` | 分组链移除 | inventory-valuation §2 |
| 看板卡片空白、无报错 | `kanban-box` 兼容分支消失 | views-frontend §3 |
| 界面空白 + 资源 404 | `web_editor` 资源不存在 | views-frontend §2 |
| 路由日志出现 `type='json'` 弃用 | 别名仍可用 | http-auth-binary §1 |
| 登录控制器 `authenticate(db, ...)` 报参数错误 | 签名改了 | http-auth-binary §2 |
| `hr.contract` 继承失效 | 合同→版本 | business-models §2 |
| 会员/会员报表 404 | `membership` 整应用移除 | business-models §5 |
| 税位映射表读不到 | `account.fiscal.position.tax` 移除 | business-models §1 |
| 重发失败通知入口没了 | `mail.resend.*` 移除 | business-models §6 |
