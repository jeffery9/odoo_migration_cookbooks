# Modules and models: what moved, merged or vanished (16.0 → 17.0)

> Zone: CE+EE

All tables come from a module-directory diff and a model-set diff between the `16.0` and
`17.0` branches (CE unless stated). The "framework only" reading of the OCA guide is
**wrong for 16→17**: 33 CE modules disappear and 55 CE models have no counterpart.

## 1. Module renames / merges (CE) — CONFIRMED

| 16.0 | 17.0 | Kind |
|---|---|---|
| `sale_quotation_builder` | `sale_pdf_quote_builder` | renamed |
| `l10n_de_skr03` / `l10n_de_skr04` | `l10n_de` | merged |
| `l10n_generic_coa` | (none) → `generic_coa` template in `account` | merged |
| `l10n_multilang` | (none) → `account` | merged |
| `account_sequence` | (none) → `account` | merged |
| `pos_cache` | (none) → `point_of_sale` | merged |
| `purchase_price_diff` | (none) → `purchase` | merged |
| `association` | (none) → `website` family | merged |
| `website_payment_paypal` | (none) → `payment_paypal` + `website_sale` | merged |
| `pos_epson_printer_restaurant` | (none) → `pos_epson_printer` + `pos_restaurant` | merged |

## 2. Modules removed (CE, 33) — CONFIRMED

```
account_payment_invoice_online_payment_patch  account_sequence  association
l10n_ae_pos  l10n_de_skr03  l10n_de_skr04  l10n_generic_coa  l10n_hr_euro
l10n_in_tcs_tds  l10n_in_upi  l10n_it_edi_pa  l10n_latam_account_sequence
l10n_lu_peppol_id  l10n_multilang  l10n_pl_jpk  l10n_pl_sale_stock
loyalty_delivery  note  pos_cache  pos_daily_sales_reports
pos_epson_printer_restaurant  purchase_price_diff  sale_quotation_builder
spreadsheet_dashboard_sale_expense  web_kanban_gauge  website_event_crm_questions
website_event_questions  website_payment_paypal  website_sale_delivery
website_sale_delivery_mondialrelay  website_sale_digital
website_sale_loyalty_delivery  website_sale_stock_product_configurator
```

New (127), notable ones: `project_todo`, `stock_delivery`, `sms_twilio`,
`sale_pdf_quote_builder`, `account_audit_trail`, `account_debit_note_sequence`,
`account_payment_term`, `hr_homeworking`, `pos_self_order` family, `sale_service`,
`project_account`, `purchase_requisition_sale`, `spreadsheet_dashboard_website_sale`,
`test_html_field_history`, plus a large wave of `l10n_*` (e.g. `l10n_fr_pdp`,
`l10n_es_edi_verifactu`, `l10n_my_edi`, `l10n_ro_efactura`).

A missing dependency in 17.0 gives the same "module not found" message for all three
cases (renamed / merged / removed) — check this file before guessing.

## 3. Model families removed (CE) — CONFIRMED

| Family | 16.0 models | 17.0 |
|---|---|---|
| Chart templates | `account.account.template`, `account.tax.template`, `account.tax.repartition.line.template`, `account.fiscal.position{,.account,.tax}.template`, `account.group.template`, `account.reconcile.model{,.line}.template` | all removed |
| Discussion | `mail.channel`, `.member`, `.rtc.session` | `discuss.channel*` |
| Payment | `payment.icon` | `payment.method` |
| Notes | `note.note`, `note.stage`, `note.tag` | none (`project_todo`) |
| HR plans | `hr.plan`, `hr.plan.activity.type`, `hr.plan.wizard` | `mail.activity.plan*` |
| Repair | `repair.fee`, `repair.line` | none (sale order / stock move) |
| Stock wizard | `stock.immediate.transfer`, `.line` | none |
| MRP wizard | `mrp.immediate.production`, `.line` | none |
| Invoice sending | `account.invoice.send` | `account.move.send` |
| Server action lines | `ir.server.object.lines` | `update_path` |
| SMS | `sms.api` | `SmsApi` class |
| Mailing | `mailing.contact.subscription` | `mailing.subscription` |

Details and recipes live in `account-chart.md`, `payment-methods.md`,
`business-models.md`, `http-rpc-mail.md`.

## 4. New models worth knowing (CE)

| Model | Why it matters |
|---|---|
| `discuss.channel`, `.member`, `.rtc.session` | rename target of `mail.channel*` |
| `payment.method` | rename target of `payment.icon` |
| `mail.activity.plan`, `.template`, `mail.activity.schedule` | rename target of `hr.plan*` |
| `mail.alias.domain` | alias domains become records |
| `mail.message.translation` | chatter translations |
| `mail.thread.main.attachment`, `mail.partner.device`, `mail.notification.web.push` | mail infrastructure |
| `product.document` | product attachments (`_inherits` `ir.attachment`) |
| `sale.order.discount` | order-level discount wizard |
| `spreadsheet.mixin` | spreadsheet base moved into CE |
| `ir.model.inherit` | `_inherits` as metadata |
| `sms.tracker` | SMS delivery tracking |
| `account.move.send` | invoice sending wizard |
| `stock.forecasted_product_product` / `..._template` | replaces replenishment report models |
| `stock.quant.relocate`, `pos.printer`, `pos.combo` | stock / POS refactors |

## 5. Enterprise-side removals (filtered) — `[EE-verify]`

EE diff has many false positives (extension modules re-declaring `_name`). After filtering:

| 16.0 | 17.0 |
|---|---|
| `voip.phonecall`, `.log.wizard`, `.report` | `voip.call` (`voip/models/voip_call.py`) |
| `account.reconciliation.widget` | removed (reconciliation is client-side + `account.reconcile.model`) |
| `account.report.manager` | removed |
| `hr.contract.salary.advantage{,.type,.value}` | `hr.contract.salary.benefit{,.type,.value}` |
| `spreadsheet.collaborative.mixin` | `spreadsheet.mixin` (CE) |
| `pos.order_pro_forma`, `pos.order_line_pro_forma` (+`_be`) | removed |
| `project.task.confirm.schedule{,.line}.wizard` | removed |
| `sale.order.stage` | removed |
| `rental.wizard` | removed |
| `account.avatax`, `l10n_br.account.avatax` | `account.external.tax.mixin` + country modules |
| `hr.expense.extract.words` | removed |
| `documents.folder.deletion.wizard` | removed |
| `slot.planning.select.send` | removed |
| `l10n_be.281_10.line`, `281_45.line`, `individual.account.line` (+ report models) | report-handler models |

EE 17.0 adds 247 models, dominated by `*.report.handler` (tax/statutory reports) and new
`l10n_*` modules. **Custom Enterprise financial report lines must be reimplemented on the
handler architecture** — the largest EE workload in 16→17.

## 6. Symptom → anchor

| Symptom | Cause | Anchor |
|---|---|---|
| `module not found: l10n_generic_coa` | merged into `account` | §1 |
| `KeyError: 'account.tax.template'` | chart template family | `account-chart.md` |
| empty chart of accounts | CSV templates not registered | `account-chart.md` |
| `KeyError: 'mail.channel'` | channel rename | `http-rpc-mail.md` |
| `KeyError: 'payment.icon'` | payment refactor | `payment-methods.md` |
| `KeyError: 'repair.fee'` | repair rewrite | `business-models.md` |
| `KeyError: 'note.note'` | notes app removed | `business-models.md` |
| `KeyError: 'sms.api'` | SMS plugin architecture | `business-models.md` |
| menu "Notes"/"Onboarding" gone | module removed | `business-models.md` |
