# Business models that were rewritten or removed (16.0 → 17.0)

> Zone: CE

All rows verified with a CE model-set diff (`16.0` vs `17.0`) plus field-level reads.

## 1. Products: `product.document` — CONFIRMED

17.0 adds `product.document` (`addons/product/models/product_document.py:8`) with
`_inherits = {'ir.attachment': 'ir_attachment_id'}`, exposed as `product_document_ids`
on `product.template` / `product.product`.

16.0 stored product attachments as plain `ir.attachment` rows with
`res_model='product.template'`. In 17.0 historical rows are still readable that way, but
new uploads go through `product.document`, so reads and writes fork.

Action: product datasheets / manuals / images modules must use `product.document`; write a
`migrations/17.0/` script converting custom attachments.

Also removed in 17.0: `report.product.report_producttemplatelabel`, split into
`...label2x7`, `...label4x12`, `...label4x12noprice`, `...label4x7`. Keep
`report.product.report_pricelist` and `...label_dymo` as-is.

## 2. Sales: `sale.order.discount` (new capability) — CONFIRMED

17.0 adds `sale.order.discount` (`addons/sale/wizard/sale_order_discount.py:11`): a
wizard applying an order-level percentage / fixed amount / free-gift discount as an
order line. 16.0 only had line-level `discount`.

Not a break, but: modules that implemented "whole order discount" with a manual negative
line now overlap with the native feature, and any model or field named
`sale.order.discount` collides. Prefer the native wizard.

## 3. Inventory / manufacturing: immediate-transfer wizards removed — CONFIRMED

| 16.0 | 17.0 |
|---|---|
| `stock.immediate.transfer` + `.line` | removed |
| `mrp.immediate.production` + `.line` | removed |
| `stock.picking.immediate_transfer` | removed |
| `stock.picking.show_validate`, `stock.picking.show_mark_as_todo` | removed |
| `stock.picking.signature` | **still present** — do not delete |

Action: replace `stock.immediate.transfer.process()` with `picking.button_validate()`;
drop `%(action_stock_immediate_transfer)d` references; replace `show_validate` /
`show_mark_as_todo` visibility conditions with `state` checks.

New/renamed in the same area: `stock.forecasted_product_product` /
`stock.forecasted_product_template` replace `report.stock.report_product_{product,template}_replenishment`;
`stock.quant.relocate` is new.

## 4. Repair: fees → sale order, operations → stock moves — CONFIRMED

16.0 `repair.order` had three child models (`repair.line`, `repair.fee`) and invoiced
directly through `account.move`. 17.0 keeps only `repair.order`:

| 16.0 | 17.0 |
|---|---|
| `repair.fee` / `fees_lines` | removed → `sale_order_id` / `sale_order_line_id` |
| `repair.line` / `operations` | removed → `move_ids` (`stock.move` / `stock.move.line`) |
| `invoice_method`, `invoice_id`, `invoice_state`, `invoiced` | removed → invoice the sale order |
| `pricelist_id`, `currency_id`, `amount_untaxed`, `amount_tax`, `amount_total` | removed → sale order amounts |
| `guarantee_limit`, `quotation_notes`, `address_id`, `default_address_id`, `allowed_picking_type_ids` | removed |
| — | new: `picking_type_id`, `parts_location_id`, `recycle_location_id`, `repair_request`, `picking_product_ids` |

This is the deepest business-model rewrite of 16→17 after the chart of accounts. Repair
fee tables, quotations, invoicing and operation logs all need rework.

## 5. HR: `hr.plan` family → `mail.activity.plan` — CONFIRMED

| 16.0 | 17.0 |
|---|---|
| `hr.plan`, `hr.plan.activity.type`, `hr.plan.wizard` | removed |
| — | `mail.activity.plan`, `mail.activity.plan.template`, `mail.activity.schedule` (**new in 17.0**) |

Action: onboarding/offboarding plan templates become `mail.activity.plan.template`;
`hr.plan.wizard` call sites become `mail.activity.schedule`; per-activity-type config moves
to `mail.activity.type` + plan templates. Historical data must be exported and rebuilt.

Also removed: `hr.attendance.report`, `hr.leave.stress.day` (EE uses the new
`hr.leave.mandatory.day`). New: `hr.employee.location`, `hr.employee.cv.wizard`,
`hr.employee.delete.wizard`.

## 6. Notes: the `note` app is gone → `project_todo` — CONFIRMED

16.0 ships `addons/note` (`note.note`, `note.stage`, `note.tag`, `application: True`).
17.0 has no `note` module; the replacement is the new `project_todo` module, which models
notes as `project.task` records without a project:

```python
# addons/project_todo/models/project_task.py (17.0)
class Task(models.Model):
    _inherit = 'project.task'
    # create(): derive a name from the first line of the description
    # action_convert_to_task(): turn a to-do into a real task
```

Any `env['note.note']`, `note.note` XML id, or `depends: ['note']` fails on 17.0. There
is no one-to-one model: note data (rich text + tags + stages) is converted to
`project.task` by OpenUpgrade; custom note extensions need their own mapping.

## 7. SMS: `sms.api` model → `SmsApi` class — CONFIRMED

16.0: `sms.api` model with `_send_sms`, `_send_sms_batch`, `_contact_iap`.
17.0: no such model. Sending is done by a class resolved per company:

```python
# addons/sms/models/res_company.py:9-11 (17.0)
def _get_sms_api_class(self):
    self.ensure_one()
    return SmsApi          # odoo.addons.sms.tools.sms_api

# addons/sms_twilio/models/res_company.py (17.0)
def _get_sms_api_class(self):
    return SmsApiTwilio    # odoo.addons.sms_twilio.tools.sms_api
```

Chain: `sms.sms._send()` → `_split_by_api()` → `sms_api._send_sms_batch(...)`.

Action for custom gateways (very common: Aliyun / Tencent Cloud):

1. new module `sms_<vendor>` with `tools/sms_api.py` subclassing `SmsApi`;
2. override `res.company._get_sms_api_class()`;
3. move credentials from `sms.api` settings fields to `res.company` / `res.config.settings`.

New in 17.0: `sms.tracker` (delivery tracking), `sms.twilio.number`.

## 8. Mailing / POS / small renames

| 16.0 | 17.0 |
|---|---|
| `mailing.contact.subscription` | `mailing.subscription` |
| `restaurant.printer` | `pos.printer` |
| `pos.session.check_product_wizard` | removed |
| `pos.cache` (module `pos_cache`) | both removed; use ORM cache |
| `snailmail.confirm` / `.invoice` | removed |
| `project.project_sharing_project_task_action` | removed |
| `account.invoice.send` | `account.move.send` (see `account-chart.md`) |

## 9. Silent failures in this area

| Code | 17.0 result |
|---|---|
| read `product.template.attachment_ids`-style custom logic on `ir.attachment` | new uploads invisible |
| read `stock.picking.show_validate` | `AttributeError` (loud) |
| read `repair.order.fees_lines` | `AttributeError` (loud) |
| `env['note.note']` | `KeyError` (loud) |
| `env['sms.api']` | `KeyError` (loud) |
| `mailing.contact.subscription` | `KeyError` (loud) |
