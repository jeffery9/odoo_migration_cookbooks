# Module-level mapping, CE + EE (19.0 → 20.0)

> Zone: CE+EE


Computed from `__manifest__.py` presence per branch. `[EE-verify]` = Enterprise-only,
confirm against the Enterprise 20.0 tree before relying on it.

## 1. CE modules removed (63)

```
account_add_gln                          account_peppol_advanced_fields
account_peppol_response                  base_iban
base_vat                                 delivery_mondialrelay
delivery_stock_picking_batch             hr_holidays_homeworking
hr_homeworking                           hr_homeworking_calendar
hr_hourly_cost                           hr_org_chart
hr_work_entry_holidays                   iot_base
iot_box_image                            l10n_cn_city
l10n_dk_nemhandel                        l10n_dk_nemhandel_response
l10n_dk_oioubl                           l10n_ec_stock
l10n_fr_hr_work_entry_holidays           l10n_hu_edi_receive
l10n_latam_base                          l10n_lk_invoice
l10n_pl_bank_verification                l10n_ro_cpv_code
l10n_ro_edi_stock_batch                  l10n_sa_withholding_tax
l10n_tr_nilvera                          l10n_tr_nilvera_base_vat
l10n_tr_nilvera_edispatch                l10n_tr_nilvera_einvoice
l10n_tr_nilvera_einvoice_extended        l10n_uy_pos
mrp_subcontracting_repair                pos_restaurant_adyen
pos_restaurant_stripe                    pos_self_order_adyen
pos_self_order_stripe                    pos_self_order_viva_com
purchase_requisition_sale                stock_picking_batch
test_access_rights                       test_action_bindings
test_auth_custom                         test_convert
test_converter                           test_inherits
test_mimetypes                           test_orm
test_read_group                          test_rpc
test_search_panel                        test_testing_utilities
test_translation_import                  transifex
website_sale_autocomplete                website_sale_collect_wishlist
website_sale_comparison                  website_sale_comparison_wishlist
website_sale_mondialrelay                website_sale_stock_wishlist
website_sale_wishlist
```

Handling:

- `base_iban`, `base_vat` → merged into `base`; drop from `depends`.
- `stock_picking_batch` → merged into `stock`; model `stock.picking.batch` unchanged.
- `website_sale_wishlist` / `website_sale_comparison` (+ variants) → merged into `website_sale`.
- `test_*` consolidation → `test_base`, `test_l10n`, `test_populate`, `test_tests`,
  `test_translation`, `test_translation_mode`, `test_utm`, `test_web`.
- `l10n_tr_nilvera*` → moved to EE.

## 2. CE modules added (58)

```
account_payment_custom          base_report_paper_muncher
base_report_wkhtmltox           crm_sale_project
fleet_maintenance               hr_address_extended
hr_calendar_google              iot_webserial
l10n_be_pos                     l10n_eg_edi_pos
l10n_es_website_sale            l10n_eu_account_vies
l10n_fr_payment                 l10n_gr_edi_delivery_note
l10n_id_pos_self_order_qris     l10n_in_boe
l10n_kr_sale                    l10n_mk
l10n_mm                         l10n_ph_invoice
l10n_ph_sale                    l10n_pk_edi
l10n_pk_edi_pos                 l10n_tw_edi_ecpay_sale
l10n_vn_edi_viettel_stock       mail_tracking
mail_tracking_mass_mailing      mail_tracking_sms
marketing_card_event            mrp_delivery
mysubscription                  populate
portal_discuss                  pos_bancontact_pay
pos_partner_autocomplete        pos_sale_delivery
pos_sale_stock                  pos_self_order_bancontact_pay
pos_self_order_event            pos_self_order_sms
pos_stock                       printer
purchase_alternative            purchase_alternative_sale
purchase_alternative_stock      sale_project_margin
test_base                       test_l10n
test_populate                   test_tests
test_translation                test_translation_mode
test_utm                        test_web
website_address_autocomplete    website_mass_mailing_event
website_partnership             website_sale_project
```

## 3. EE modules removed (91)

```
account_accountant_batch_payment   account_winbooks_import
ai_app                             documents_fsm
esg_csrd                           esg_csrd_ai
esg_csrd_hr                        esg_csrd_hr_fleet
esg_project                        helpdesk_fsm
helpdesk_fsm_report                helpdesk_fsm_sale
hr_contract_salary_holidays        hr_contract_salary_payroll
hr_payroll_holidays                hr_payroll_planning
hr_payroll_sale_commission         hr_work_entry_attendance
hr_work_entry_enterprise           hr_work_entry_holidays_enterprise
hr_work_entry_planning             hr_work_entry_planning_attendance
industry_fsm                       industry_fsm_repair
industry_fsm_report                industry_fsm_sale
industry_fsm_sale_report           industry_fsm_sale_subscription
industry_fsm_sms                   industry_fsm_stock
l10n_ar_reports_simple             l10n_be_coda_extension_number
l10n_be_hr_payroll_acerta          l10n_be_hr_payroll_dimona
l10n_be_hr_payroll_dimona_auto     l10n_be_hr_payroll_fix
l10n_be_hr_payroll_fleet           l10n_be_hr_payroll_group_s
l10n_be_hr_payroll_partena         l10n_be_hr_payroll_prisma
l10n_be_hr_payroll_sd_worx         l10n_be_hr_payroll_ucm
l10n_be_intervat                   l10n_be_pos_blackbox  (+6 companions)
l10n_be_reports_client_nihil       l10n_br_edi_*
l10n_co_dian                        l10n_co_edi_mandate
l10n_de_reports_elster             l10n_din5008_industry_fsm
l10n_es_reports_2024               l10n_es_reports_2025
l10n_fr_hr_payroll                 l10n_fr_hr_payroll_account
l10n_hk_hr_payroll_empf            l10n_it_hr_payroll_sd_worx
l10n_mx_hr_payroll_account_edi     l10n_mx_reports_closing
l10n_mx_xml_polizas                l10n_nl_returns
l10n_pk_reports                    l10n_pl_reports_account_saft
l10n_pl_reports_jpk_fa             l10n_pl_reports_vat_eu
l10n_se_returns                    l10n_us_hr_payroll_adp
mrp_workorder_expiry               mrp_workorder_iot
pos_blackbox_be                    pos_iot_ingenico
pos_restaurant_urban_piper         pos_sale_purchase_stock_inter_company_rules
pos_urban_piper_enhancements       pos_urban_piper_ubereats
quality_control_picking_batch      quality_mrp_workorder_iot
stock_barcode_picking_batch        stock_barcode_quality_control_picking_batch
test_website_sale_full             voip_onsip
whatsapp_oauth
```

## 4. EE modules added (166) — grouped

**AI / agentic (largest group, ~38)**
`ai_agentic`, `ai_agentic_documents`, `ai_agentic_knowledge`, `ai_mcp`, `ai_product`,
`ai_project`, `ai_purchase`, `ai_sale`, `ai_sale_margin`, `ai_sale_stock`, `ai_stock`,
`ai_social`, `ai_timesheet_grid`, `ai_calendar`, `ai_cloud_storage`, `ai_documents_fleet`,
`ai_esg`, `ai_helpdesk`, `ai_html_builder`, `ai_mass_mailing`,
`ai_marketing_automation` (+ `_crm`, `_loyalty`, `_sms`, `_website_sale`, `_whatsapp`),
`ai_hr_recruitment_integration_website_livechat`, `ai_website_appointment_livechat`,
`ai_website_appointment_sale`, `ai_website_blog_livechat`, `ai_website_event_livechat`,
`ai_website_helpdesk`, `ai_website_sale`, `ai_website_sale_livechat`,
`ai_website_sale_slides`, `ai_website_slides_livechat`, `test_ai`.

**Field service (Planning-based, replaces `industry_fsm*`)**
`planning_field_service` (+ `_hr_attendance`, `_repair`, `_sale_stock`,
`_sale_subscription`, `_sale_timesheet`, `_sale_timesheet_barcodes`, `_sale_worksheet`,
`_sms`, `_stock`, `_stock_subscription`, `_worksheet`),
`helpdesk_planning_field_service`, `helpdesk_planning_field_service_sale_timesheet`,
`l10n_din5008_planning_field_service`, `website_planning_field_service`,
`project_timesheet_forecast_field_service_sale`.

**IoT / printer / POS**
`obox`, `obox_mrp`, `obox_point_of_sale`, `obox_pos_self_order`, `obox_quality`,
`obox_quality_control`, `mrp_iot`, `quality_control_iot_webserial`,
`pos_self_order_urban_piper`, `pos_planning`, `pos_sale_commission`,
`pos_sale_planning`, `pos_sale_renting_planning`, `pos_stock_enterprise`.

**Accounting / reporting**
`account_direct_debit`, `account_loans_extract`, `account_reports_spreadsheet`,
`spreadsheet_edition_account`, `l10n_fr_account_loans`,
`l10n_fr_reports_accountant_knowledge`, `l10n_gt_reports`, `l10n_hu_reports_a60`,
`l10n_mk_reports`, `l10n_ph_reports_asset`, `l10n_ph_reports_stock`,
`l10n_ro_reports_d390`, `l10n_us_reports_avatax`, `stock_pricer`,
`spreadsheet_dashboard_hr_appraisal`, `spreadsheet_dashboard_sale_timesheet_enterprise`,
`spreadsheet_dashboard_voip`, `purchase_quality_control`, `data_merge_product`,
`delivery_shipstation`.

**Documents / sign / recruitment**
`documents_hr_recruitment`, `documents_hr_recruitment_sign`, `documents_hr_sign`,
`documents_hr_skills`, `documents_l10n_ph_hr_payroll`, `documents_spreadsheet_sign`,
`l10n_be_hr_payroll_expense`, `l10n_be_hr_payroll_sign`.

**Attendance hardware**
`hr_attendance_biometric_integration`, `hr_attendance_essl`, `hr_attendance_mantra`,
`hr_attendance_zkteco`.

**Payroll / localization**
`l10n_iq_hr_payroll` (+ `_account`), `l10n_kw_hr_payroll` (+ `_account`),
`l10n_om_hr_payroll` (+ `_account`), `l10n_ph_hr_payroll` (+ `_account`),
`l10n_sa_hr_payroll_attendance`, `l10n_sa_hr_payroll_gosi`, `l10n_hk_autopay`,
`l10n_hk_payment_autopay`, `l10n_ae_hr_contract_salary`, `l10n_eg_hr_contract_salary`,
`l10n_in_hr_contract_salary`, `l10n_sa_hr_contract_salary`,
`l10n_ci_edi`, `l10n_do_edi`, `l10n_pe_edi_withholding`, `l10n_br_edi_extract`,
`l10n_tr_currency_live_rate`, `l10n_no_saft_import`,
intrastat family: `l10n_{bg,gr,hu,mt,rs,se}_intrastat`, `stock_intrastat_{pos,purchase_stock,sale_stock}`.

**Other**
`frontdesk_partnership`, `frontdesk_sms`, `frontdesk_whatsapp`, `maintenance_enterprise`,
`marketing_automation_loyalty`, `marketing_automation_website`,
`website_sale_collect_renting`, `website_sale_enterprise`, `website_generator_blog`,
`timesheet_grid_calendar`, `timesheet_grid_hr_attendance`, `sale_project_enterprise`,
`sale_renting_loyalty`, `sale_renting_pdf_quote_builder`, `sale_subscription_loyalty`,
`stock_barcode_barcodelookup_product_expiry`, `stock_barcode_fleet`,
`whatsapp_{crm,planning,pos_self_order}`, `voip_{cloud_storage_google,project,sale}`,
`pricer`, `test_l10n_ph_hr_payroll_account`, `test_lint_enterprise`.

## 5. The FSM migration in one table

| | 19.0 | 20.0 |
|---|---|---|
| App module | `industry_fsm` | `planning_field_service` |
| Manifest name | "Field Service" | "Field Service" |
| Summary | "Schedule and track onsite operations, time and material" | "Plan intervention in planning" |
| `depends` | `project_enterprise`, `timesheet_grid`, `base_geolocalize` | **`planning`, `web_map`, `base_geolocalize`, `portal_rating`** |
| Carrying model | `project.task` (FSM extended Project) | **`planning.slot`** |
| Tracking models | `fsm.stock.tracking` / `.line` | `field.service.stock.tracking` / `.line` |

Direction matters: FSM did **not** fold into `project`; it moved from the Project app to
the Planning app.

## 6. Symptom → module

| Symptom | Look at |
|---|---|
| `Module not found: base_vat` / `base_iban` | merged into `base` |
| `Module not found: stock_picking_batch` | merged into `stock` |
| wishlist/comparison templates missing | merged into `website_sale` |
| `industry_fsm` cannot install | renamed `planning_field_service` |
| payroll export modules missing | EE payroll localization consolidation |
| `hr_work_entry_*` EE modules missing | folded into CE `hr_work_entry` + `planning` |
| `pos_blackbox_be` missing | removed in 20.0 |
