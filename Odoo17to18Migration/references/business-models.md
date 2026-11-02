# Business models: product, stock, mrp, cron, accounting, EE (17 → 18)

> Zone: CE+EE (CORE rows: ir.cron)

All entries verified against `17.0` vs `18.0` sources. Field lists were extracted
per file and then cross-checked at model level (file splits produce false
"removals").

## 1. Product: `detailed_type` gone, `is_storable` split out, `type='combo'`

```
17.0  addons/product/models/product_template.py:50-59
      detailed_type = fields.Selection([('consu','Consumable'), ('service','Service')], ...)
      type = fields.Selection([...], compute='_compute_type', store=True, readonly=False, precompute=True)

18.0  addons/product/models/product_template.py:59-71
      type = fields.Selection(string="Product Type",
          selection=[('consu', "Goods"), ('service', "Service"), ('combo', "Combo")],
          required=True, default='consu')
      combo_ids = fields.Many2many('product.combo', check_company=True)
```

- `detailed_type`: 178 references in 17.0 → **0** in 18.0.
- `'product'` (storable) is **no longer a `type` value**; storable is a boolean:

```
18.0  addons/stock/models/product.py:714   is_storable = fields.Boolean(...)
```

- Related mirrors exist on `sale.order.line` (`sale_stock:28`),
  `purchase.order.line` (`purchase_stock:32`), `stock.move` (`:176`).
- `is_storable` comes from `stock` — in a `product`-only database the attribute
  does not exist.

Migration:

| 17.0 | 18.0 |
|---|---|
| `detailed_type == 'product'` | `is_storable` |
| `detailed_type == 'consu'` | `type == 'consu' and not is_storable` |
| `type == 'product'` | `is_storable` |
| group by `detailed_type` in views | remove / switch to `type` + `is_storable` |
| `'combo'` products | new: `type='combo'` + `combo_ids` |

`consu` also changed label from "Consumable" to **"Goods"**.

`priority` → `is_favorite`:

```
17.0  product_template.py:148   priority = fields.Selection([('0','Normal'),('1','Favorite')])
18.0  product_template.py:174   is_favorite = fields.Boolean(string="Favorite")
```

Selection → Boolean. Data: `priority='1'` → `is_favorite=True`.

## 2. Combos: `pos.combo` → `product.combo`

```
17.0  addons/point_of_sale/models/pos_combo.py:19        _name = "pos.combo"
17.0  addons/point_of_sale/models/pos_combo_line.py:5    _name = "pos.combo.line"
18.0  addons/product/models/product_combo.py:8           _name = 'product.combo'
18.0  addons/product/models/product_combo_item.py:8      _name = 'product.combo.item'
18.0  addons/point_of_sale/models/product_combo.py:6     _name='product.combo', _inherit=['product.combo','pos.load.mixin']
```

Combo logic moved from POS into core `product`, so Sales/eCommerce can use it.
Sales lines gain `combo_item_id`, `selected_combo_items`, `linked_line_id`,
`linked_virtual_id`, `virtual_id`.

Data migration: `pos_combo` → `product_combo`, `pos_combo_line` → `product_combo_item`,
and set `product.template.type='combo'` where applicable.

## 3. `mrp.document` merged into `product.document` (not "dropped")

```
17.0  addons/mrp/models/mrp_document.py:11   _name = 'mrp.document'   (_inherits ir.attachment)
18.0  addons/product/models/product_document.py:8   _name = 'product.document'
18.0  addons/mrp/models/product_document.py:10,13
      def _default_attached_on_mrp(self): ...
      attached_on_mrp = fields.Selection(...)
```

18.0 expresses "where is this document attached" through
`product.document.attached_on_mrp ∈ {hidden, bom, …}`. Migrate rows through the
`_inherits` link (`ir_attachment_id`) and fill `attached_on_mrp`.

## 4. `stock.assign.serial` wizard removed

```
17.0  addons/stock/wizard/stock_assign_serial_numbers.py:9   _name = 'stock.assign.serial'
18.0  file and model gone (only stale i18n .po field names remain)
```

18.0 enters serials directly on `stock.move.line` (`lot_name` / `lot_id`); there
is no wizard. Custom "assign serials" buttons must be rewritten.

Note: `18.0 addons/mrp/tests/test_performance.py:96` still references
`self.env['stock.assign.serial']` — an upstream leftover, not evidence the model
survives.

## 5. `stock.move` field changes

| Removed | Added |
|---|---|
| `product_type` (related Selection) | `is_storable` |
| `show_reserved` (Boolean) | `location_final_id` |
| — | `never_product_template_attribute_value_ids` |

`product_uom` is **unchanged** in 18.0 (`stock_move.py:68`) — the
`product_uom` → `product_uom_id` rename belongs to 19.0, do not pre-apply it.

## 6. `ir.cron` scheduling fields rewritten

| 17.0 | 18.0 |
|---|---|
| `numbercall` (Integer) | removed → `remaining` (Integer) + `done` (Integer) |
| `doall` (Boolean) | removed → expressed by `remaining` |
| `past_nextcall` (Datetime) | removed |
| — | `deactivate`, `failure_count`, `first_failure_date`, `timed_out_counter` |

XML data files that set `numbercall` fail at install (unknown field). Data
migration: `numbercall = -1` → `remaining = -1`; `numbercall = N` → `remaining = N`.

## 7. `account.move` renames (one is a semantic inversion)

| 17.0 | 18.0 | nature |
|---|---|---|
| `to_check` | `checked` | **inverted**: `to_check=True` ≈ `checked=False` |
| `made_sequence_hole` | `made_sequence_gap` | rename |
| `payment_id` | `origin_payment_id` / `matched_payment_ids` / `reconciled_payment_ids` | one → three |
| `reversal_move_id` | `reversal_move_ids` | singular → plural |
| `send_and_print_values` | `sending_data` | rename |
| `string_to_hash` | — | removed (use `secured` + audit trail) |
| — | `secured`, `audit_trail_message_ids`, `move_sent_values`, `status_in_payment`, `invoice_currency_rate`, `expected_currency_rate`, `company_price_include` | added |

```python
# 17
invoices.filtered(lambda m: m.to_check)
# 18
invoices.filtered(lambda m: not m.checked)
```

## 8. `account.move.line` tax internals removed

Removed: `blocked`, `compute_all_tax` (Binary), `compute_all_tax_dirty`, `tax_key` (Binary).
Added: `is_imported`, `account_code`, `account_name`, `product_category_id`,
`journal_group_id`, `today`.

`compute_all_tax` was a cached Binary blob of tax details in 17.0; 18.0 computes
on the fly. Anything reading it for reporting breaks.

## 9. Partner reconciliation flags removed

```
17.0 → 18.0 : has_unreconciled_entries 6 → 0 ; last_time_entries_checked 6 → 0
```

Replace with an aggregate over `account.move.line` where `reconciled = False`.
The old fields were cached (lagging), the new approach is live — re-check
report performance.

## 10. `account_lock` and `account_audit_trail` merged into `account`

```
18.0  addons/account/models/account_lock_exception.py     (was account_lock)
18.0  addons/account/models/company.py                    SOFT_LOCK_DATE_FIELDS
18.0  addons/account/models/ir_ui_menu.py
```

Both modules no longer exist. `depends: ['account_lock']` /
`['account_audit_trail']` must be deleted; `account.lock.exception` still exists,
just inside `account`.

`account.unreconcile` wizard removed (17.0: 1 definition → 18.0: 0); reversal goes
through reset methods on `account.move` / `account.move.line`.

## 11. EE: budget family rewritten from scratch

```
17.0  account_budget/models/account_budget.py:16   _name = "account.budget.post"
17.0  account_budget/models/account_budget.py:35   _name = "crossovered.budget"
17.0  account_budget/models/account_budget.py:71   _name = "crossovered.budget.lines"

18.0  account_budget/models/budget_analytic.py:10       _name = "budget.analytic"
18.0  account_budget/models/budget_line.py:10           _name = 'budget.line'
18.0  account_budget/reports/budget_report.py:7         _name = 'budget.report'
18.0  account_budget/wizards/budget_split_wizard.py:11  _name = 'budget.split.wizard'
18.0  account_budget/models/analytic_plan_fields_mixin.py
```

Semantics change: old = per-account, cross-period theoretical vs practical;
new = budget on **analytic plans** (`budget.analytic`, with `parent_id` revision
chain). Not a field mapping — redesign required.

Judge model existence from `*.py` only: 18.0 `.po` files still mention
`crossovered_budget`.

## 12. EE: `documents.folder` merged into `documents.document`

```
17.0  documents/models/documents_folder.py:9   _name = 'documents.folder'
18.0  documents/models/documents_document.py:87
      type = fields.Selection([('url','URL'), ('binary','File'), ('folder','Folder')], ...)
18.0  documents/models/documents_document.py:131-134
      folder_id = fields.Many2one('documents.document', ondelete='set null', ...)
      children_ids = fields.One2many('documents.document', 'folder_id')
```

Folders became `documents.document` rows with `type='folder'` and a self-parent
`folder_id` (`_parent_name = 'folder_id'`). ACL rows, menus and reports built on
`documents.folder` all need rework.

Removed with it: `documents.workflow.rule`, `documents.workflow.action`,
`documents.share`, `documents.facet`, `documents.shared.spreadsheet`.
Added: `documents.access` (`documents_access.py:7`) — per document+partner
viewer/editor role with `expiration_date`.

## 13. EE: other whole-module removals

| Removed | Notes |
|---|---|
| `account_consolidation` (`consolidation.*`, 10 models) | whole consolidation app gone |
| `sale_ebay` (`ebay.*`, 5 models) | eBay connector gone |
| `account_bacs`, `account_sepa`, `hr_payroll_account_sepa` | SEPA moved |
| `hr_payroll.advice*`, `hr.salary.attachment.*` | payslip attachment rework |
| `data_merge`, `account_taxcloud` + `*_taxcloud` family | gone |

## 14. Certificates unified into the new `certificate` module

```
18.0  addons/certificate/__manifest__.py            depends ['base_setup'], category Hidden/Tools
18.0  addons/certificate/models/certificate.py:21   _name = 'certificate.certificate'
18.0  addons/certificate/models/key.py              STR_TO_HASH / key handling
```

The per-localisation certificate models (`l10n_es_edi.certificate`, EE
`l10n_cl.certificate`, `l10n_ec_edi.certificate`, `l10n_mx_edi.certificate`,
`l10n_pe_edi.certificate`, `l10n_it_edi.certificate`, …) collapse into
`certificate.certificate`. Custom upload/read logic must be repointed.

## 15. Test-only model removals (do not put these in a migration list)

`export.group_operator`, `export.group_operator.one2many`, `test.populate*` and
friends belonged to `test_xlsx_export` / `test_impex` / `test_base_import`, which
merged into the new `test_import_export` module. They are fixtures, not business
models.
