# Inventory, manufacturing, and units (19.0 → 20.0)

> Zone: CE


Sources: `addons/stock/models/*.py`, `addons/uom/models/uom_uom.py`,
`addons/product/models/*.py` on branches `19.0` / `20.0`.

## 1. `stock.scrap` model removed (merged into `stock.move`)

| | 19.0 | 20.0 |
|---|---|---|
| `stock.scrap` | model in `addons/stock/models/stock_scrap.py` | **absent**; file deleted |
| `addons/stock/views/stock_scrap_views.xml` | present | **deleted** |
| Carrier | own model | `stock.move` (`is_scrap = fields.Boolean(readonly=True)`, `stock_move.py:139`) |
| new file | — | `stock_scrap_reason_tag.py` + `stock_scrap_reason_tag_views.xml` |

New / changed fields:

| Model | Field | Note |
|---|---|---|
| `stock.move` | `is_scrap` (Boolean, readonly) | the scrap flag |
| `stock.move.line` | `is_scrap` (Boolean) | line-level flag |
| `stock.lot` | `is_scrap` (Boolean, compute) | `stock_lot.py:64`, `_compute_is_scrap` `:174-178` uses `_read_group` |
| `stock.move` | `scrap_reason_tag_ids` (m2m → `stock.scrap.reason.tag`) | reasons became tags |
| `stock.move` | `should_replenish_scrapped` (Boolean) | replenishment hook |
| `stock.move` | `product_value_ids` (o2m) | valuation link |
| `stock.move` | `scrap_id` | **removed** |

New model: `stock.scrap.reason.tag`.

Migration: replace `stock.scrap` record access with `stock.move` filtered on
`is_scrap=True`; replace `scrap_id` lookups; re-map scrap reasons to tags.

## 2. `stock.return.picking` wizard removed

| | 19.0 | 20.0 |
|---|---|---|
| `stock.return.picking` / `.line` | models in `addons/stock/wizard/stock_picking_return.py` | **absent** |
| entry point | wizard `_create_return()` (`stock_picking_return.py:161`) | model method `stock.picking._create_return()` (`stock_picking.py:976`) |
| new fields | — | `return_reason_id` (m2o), `allow_spontaneous_returns` (Boolean), `show_return` (Boolean) |

## 3. `stock.move` renames and removals

| 19.0 | 20.0 | Kind |
|---|---|---|
| `product_uom` | **`uom_id`** | rename (`stock.move` and `stock.move.line`) |
| `location_final_id` | **`forecasted_location_id`** | rename |
| `scrap_id` | — | removed |
| `manual_consumption` | — | removed |
| `order_finished_lot_ids` | — | removed |
| `show_operations` | — | removed (also on `stock.picking`) |
| — | `uom_id`, `quantity_product_uom`, `origin_company_id`, `order_partner_id`, `cogs_aml_ids`, `invoice_line_ids`, `product_value_ids` | added |

`product_uom` → `uom_id` is a **silent** break: `record.product_uom` raises
`AttributeError`, but `vals.get('product_uom')`, `read(['product_uom'])` or a
`'product_uom' in values` guard silently yields `None`/`False`. Quantities,
prices and reports go wrong with no exception.

## 4. `uom.uom.rounding` removed

| | 19.0 | 20.0 |
|---|---|---|
| `rounding` field | `addons/uom/models/uom_uom.py:39` — `fields.Float(compute="_compute_rounding")` | **gone** |
| `_compute_rounding` | `:62-67`, docstring: "Set in a compute to ensure compatibility with previous calls to `uom.rounding`" | **gone** |
| rounding source | a per-unit value readable from the record | "Product Unit" `decimal.precision` |

19.0 already treated it as a compatibility shim — 20.0 finished the job. `grep -n rounding
addons/uom/` on 20.0 returns nothing but `rounding_method` / `float_round` call sites.

Replacements (`addons/uom/models/uom_uom.py:108-112` in 20.0):

```python
# a rounded value
qty = move.uom_id.round(move.quantity)
# the numeric precision itself — the deleted compute was exactly this expression
digits = self.env['decimal.precision'].precision_get('Product Unit')
rounding = 10 ** -digits
```

Proof that the removal is real and that even core forgets it — both helpers are
**dead code in 20.0** (no call site anywhere in the tree) yet still dereference the
deleted field, so any caller crashes with `AttributeError`:

| file:line | body |
|---|---|
| `addons/sale/models/sale_order_line.py:2293-2295` | `def _get_rounding(self): … return self.product_uom_id.rounding` |
| `addons/purchase/models/purchase_order_line.py:929-931` | `def _get_rounding(self): … return self.uom_id.rounding` |

Heads-up on the obvious false positive: `res.currency.rounding` and
`account.cash.rounding` are **different fields and still exist**. Only a `uom`
receiver is a 19→20 item.

Also new: `unece_code` (Char), `is_unece_code_supported` (Boolean),
`l10n_pk_edi_uom_code` (Selection).

Note: the `uom.uom` **tree** (`_parent_name='relative_uom_id'`, `relative_factor`)
is 18→19, not 19→20.

## 5. Label / barcode reports rebuilt

| 19.0 | 20.0 |
|---|---|
| `report.product.report_producttemplatelabel2x7` | `report.product.report_product_label_pdf` |
| `report.product.report_producttemplatelabel4x7` | `report.product.label.base` |
| `report.product.report_producttemplatelabel4x12` / `...4x12noprice` | `report.product.label.base` (+ `report.product.report_product_label_zpl`) |
| `report.product.report_producttemplatelabel_dymo` | `report.product.report_product_label_dymo` |
| `report.stock.label_lot_template_view` | `stock.location.label.layout` / `stock.package.label.layout` |
| `report.stock.label_product_product_view` | `stock.picking.type.label.layout` / `mrp.finished.product.label.layout` |
| `report.stock.report_reception` | `stock.picking.type.label.layout` |
| `stock.quantity.history` | removed |

## 6. Module merges (CE)

| 19.0 module | 20.0 |
|---|---|
| `stock_picking_batch` | merged into **`stock`** (model `stock.picking.batch` unchanged — only `depends` moves) |
| `delivery_stock_picking_batch` | removed |
| `mrp_subcontracting_repair` | removed |
| `l10n_ec_stock` | removed |
| — | `pos_stock`, `pos_sale_stock`, `mrp_delivery`, `purchase_alternative_stock`, `stock_intrastat_*` (EE) |

## 7. `product.template` / `website.base.unit`

| 19.0 | 20.0 |
|---|---|
| `expense_policy` (Selection) | **`reinvoice_policy`** (+ `visible_reinvoice_policy`) |
| `service_to_purchase` (Boolean) | removed |
| `property_price_difference_account_id` | removed |
| `website.base.unit` (`website_sale/models/website_base_unit.py`) | **`product.base.unit`** (`product/models/product_base_unit.py`) |
| — | `is_published`, `free_qty`, `minimum_quantity`, `store_by`, `suggest_accessory_products` / `suggest_alternative_products` / `suggest_optional_products`, `fixed_pricelist_rule_ids` |

`is_storable` stays defined in `stock` in 20.0 — it did **not** move to `product` core.

## 8. `mrp`

| 19.0 | 20.0 |
|---|---|
| `mrp.production.show_produce_all` | **removed** (0 occurrences in 20.0 `mrp_production.py`) — use `button_mark_done` |
| `mrp_workorder_iot`, `mrp_workorder_expiry`, `quality_mrp_workorder_iot` (EE) | removed → `mrp_iot`, `quality_control_iot_webserial`, `obox*` family |
