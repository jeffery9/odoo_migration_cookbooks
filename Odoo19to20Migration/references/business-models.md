# Business model changes, CE + EE (19.0 → 20.0)

> Zone: CE+EE


Model-set diff computed with the strict regex (see cookbook §0.2). Raw counts:

| | removed | added |
|---|---|---|
| CE | 80 | 221 |
| EE | 125 | 332 |
| CE+EE deduped | 191 | 533 |

Read with care: ~30 of the CE removals are test-model renames (`test_orm.*` →
`test_*`, `test_convert.*` → `test_tools.convert.*`, `test_converter.*` →
`test_tools.convert.*`, `test.translation.import.*` → `test_translation.*`,
`decimal.precision.test`, `my.model`).

## 1. Genuine CE business-model removals

| Model | Replacement |
|---|---|
| `ir.model.access`, `ir.rule` | **`ir.access`** (see `security-groups.md`) |
| `stock.scrap` | `stock.move` + `is_scrap` (see `inventory-uom.md`) |
| `stock.return.picking`, `stock.return.picking.line` | `stock.picking._create_return()` |
| `uom.uom.rounding` (field) | Product Unit precision |
| `account.group` | `account.account.parent_id` / `parent_ids` |
| `account.move.checked` (field) | `account.move.review_state` |
| `payment.provider.state` (field) | `payment.provider.is_live` / `is_published` |
| `res.bank` | `res.partner.bank` (flattened) |
| `hr.leave.type` | **`hr.work.entry.type`** (see `hr-and-payroll.md`) |
| `hr.work.entry` | `hr.time.rule` |
| `hr.version.wizard`, `hr.contract.type`, `hr.departure.wizard`, `hr.employee.certification.report`, `hr.expense.post.wizard`, `hr.work.entry.regeneration.wizard` | `hr.employee.departure` for the departure case; others gone |
| `hr.attendance.overtime.line` / `.rule` / `.ruleset` | `hr.time.rule` premium-pay accumulator |
| `mail.thread.cc`, `mail.test.cc` | `mail.thread` |
| `product.template.attribute.exclusion` | m2m `excluded_value_ids` on `product.template.attribute.value` |
| `utm.source.mixin`, `utm.test.source.mixin*` | `utm.mixin` |
| `barcodes.barcode_events_mixin` | `[verify]` |
| `website.base.unit` | `product.base.unit` |
| `ir.attachment.datas` (field) | `ir.attachment.raw` |
| `res.partner.company_registry` (field) | `additional_identifiers` (Json) |
| `res.partner.company_type` (field) | `is_company` (Boolean) |
| `res.partner.is_vat` (field) | `has_vat` |
| `res.partner.peppol_eas` / `peppol_endpoint` | `routing_scheme` / `routing_identifier` / `routing_endpoint` |
| `res.partner.l10n_latam_identification_type_id` | per-country `*_id_code` / `*_id_value` |
| `account_payment`-side: `stock_account.stock.valuation.report` | `account.stock.valuation.report` |
| `l10n_latam.identification.type` | removed with `l10n_latam_base` |
| `account_peppol.service`, `account.edi.xml.oioubl_201`, `account.edi.xml.ubl.tr` | `account.edi.xml.ubl_gr` added |
| `mrp.production.show_produce_all` (field) | `button_mark_done` |
| `product.template.expense_policy` (field) | `reinvoice_policy` |
| `product.template.service_to_purchase`, `property_price_difference_account_id` | removed |
| `transifex.translation`, `transifex.code.translation` | removed (module gone) |

## 2. Genuine CE business-model additions (selected)

`ir.access`, `portal.entry`, `payment.data`, `discuss.category`, `mail.poll*`,
`hr.employee.type`, `hr.time.rule*`, `stock.scrap.reason.tag`, `stock.allocation.report`,
`stock.orderpoint.suggest`, `product.base.unit`, `return.reason`, `printer.printer`,
`pos.course`, `pos.prep.order`, `pos.prep.line`, `pos.snooze`, `pos.order.receipt`,
`withdrawal.request`, `clearing.label`, `res.session`, `bus.sync.mixin`,
`website.llms`, `website.located.mixin`, `website.structured_data.mixin`,
`website.trackable.mixin`, `website.checkout.alert.mixin`,
`report.product.label.base`, `report.product.report_product_label_{dymo,pdf,zpl}`,
`stock.location.label.layout`, `stock.package.label.layout`,
`stock.picking.type.label.layout`, `mrp.finished.product.label.layout`,
`load.public.holiday.wizard`, `hr.export.work.entries*`, `iap.service.pack`.

## 3. EE removals worth naming

| Model | Note |
|---|---|
| `hr.payslip.input.type` | merged into `hr.salary.rule` |
| `fsm.stock.tracking`, `fsm.stock.tracking.line` | → `field.service.stock.tracking` / `.line` |
| `report.industry_fsm.worksheet_custom`, `report.project.task.user.fsm`, `worksheet.template.load.wizard` | FSM moved to Planning |
| `pos.prep.line` / `pos.prep.order` / `pos.prep.state` | moved to CE |
| `select.printers.wizard` | moved to CE (`printer` module) |
| `pos.blackbox.be` + `pos.blackbox.log.*` + `pos_blackbox_be` modules | removed |
| `ai.topic` | removed; ~40 `ai.*` modules added |
| `sale.temporal.recurrence`, `product.pricing`, `sdd.mandate`, `sdd.mandate.send` | removed; `account.direct.debit.mandate` added |
| `planning.preview`, `appointment.manage.leaves` | removed; `appointment.leave` added |
| `hr.appraisal.skill.report` | → `hr.appraisal.skill.evolution.report` |
| `documents.unlink.mixin` | removed |
| `l10n_latam.identification.type` | removed |
| `hr.work.entry.export.mixin`, `hr.work.entry.export.employee.mixin`, `hr.work.entry.report` | replaced by CE `hr.export.work.entries` |

## 4. EE additions worth naming

`account.depreciation.model`, `account.asset.variant`, `account.report.snapshot`,
`account.ec.sales.*.report.handler`, `avatax.parameter*`, `ai.session`, `ai.session.event`,
`ai.skill`, `ai.tool`, `ai.mcp.request.dispatcher`, `ai.embedding.mixin`, `ai.web.page`,
`ai.website.service`, `ai.automation.trigger`, `ai.preview.card.mixin`,
`ai.add.knowledge.articles`, `ai.attachment.vacuum`, `ai.web.scraper.batch`,
`esg.action`, `esg.action.value.history`, `field.service.stock.tracking`,
`hr.attendance.biometric.event`, `hr.expense.stripe.dispute`, `hr.leave.advance.pay`,
`appointment.leave`, `call.transcription.mixin`, `discuss.call.history`,
`depreciation.ledger.wizard`, `certificate.wizard`,
`documents.import.to.spreadsheet`, `equity.mail.compose.message`.

## 5. Symptom → fix quick reference

| Symptom | Cause |
|---|---|
| `KeyError: 'ir.rule'` / `'ir.model.access'` | security file not converted (`security-groups.md`) |
| `Invalid domain …: Field has no SQL representation` | `ir.access` domain hits a non-stored field |
| `KeyError: 'hr.leave.type'` | time-off types merged into `hr.work.entry.type` |
| `KeyError: 'stock.scrap'` | scrap folded into `stock.move.is_scrap` |
| `KeyError: 'account.group'` | account hierarchy moved onto `account.account` |
| `KeyError: 'res.bank'` | merged into `res.partner.bank` |
| `AttributeError: 'uom.uom' object has no attribute 'rounding'` | removed; use `uom.round()` |
| `AttributeError: … 'product_uom'` (or silent `None`) | renamed to `uom_id` |
| Payment config page blank / payments disabled | `state` split into `is_live` / `is_published` |
| `import odoo.osv` fails | `odoo/osv/` removed |
| `cannot import name 'Query' from 'odoo.tools'` | moved to `odoo.orm.query` |
| `cannot import name 'deprecated' from 'odoo.api'` | removed; use `warnings.deprecated` |
| `TypeError: unexpected keyword argument 'group_operator'` | use `aggregator` |
| `TypeError` on a domain built from a raw SQL object | use `Domain.custom(to_sql=…)` |
| Wrong grouped totals with no error | `read_group` positional shift |
| Blank rendered sub-template | `t-set` not hoisted above `t-call` |
| Icons invisible / lint `Obsolete FontAwesome icon class` | move to `data-icon` |
| Times off by one hour | `pytz.localize` translated to `zoneinfo` incorrectly |
