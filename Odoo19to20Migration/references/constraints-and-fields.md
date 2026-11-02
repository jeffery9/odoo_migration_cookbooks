# Constraints, fields, and banned model attributes (19.0 → 20.0)

> Zone: CORE


## 1. `_sql_constraints` — unchanged, still silently ignored

| | 19.0 | 20.0 |
|---|---|---|
| Handler | `odoo/orm/model_classes.py:162-163` | `odoo/orm/model_classes.py:175-176` |
| Behaviour | warning only, **no constraint created** | identical |

```python
# 20.0 odoo/orm/model_classes.py:175-176
if hasattr(model_def, '_sql_constraints'):
    _logger.warning("Model attribute '_sql_constraints' is no longer supported, " ...)
```

This is a 18.x→19.0 deprecation that **did not progress in 20.0**. Do not list it as a
19→20 break; do list it as a live silent failure in any addon that still carries it.

Correct form (both versions):

```python
_unique_code = models.Constraint('unique(code, company_id)', 'Code must be unique per company.')
```

Constraint name = attribute name; the `('name', 'sql', 'msg')` triple is gone.
Codemod: `18.1-00-sql-constraint` (legacy scope, still shipped in the 20.0 tree).

## 2. `group_operator` → hard failure

| | 19.0 | 20.0 |
|---|---|---|
| Alias | `odoo/orm/fields.py:485-487` | **none** (`git grep group_operator 20.0 -- odoo/orm` = 0) |
| Behaviour | `DeprecationWarning` + `attrs['aggregator'] = attrs.pop('group_operator')` | `TypeError: unexpected keyword argument` |

```python
# 20.0
amount = fields.Monetary(aggregator='sum')
```

## 3. Deprecated model attributes (new 20.0 lint)

`odoo/addons/test_lint/tests/test_model_attributes.py` — **this file does not exist in 19.0.**
`DEPRECATED_MODEL_ATTRIBUTES` (`:5-12`):

| Attribute | Prescribed replacement |
|---|---|
| `view_init` | (none) |
| `_needaction` | (none) |
| `_sql` | "check `_table` or `_table_sql`" |
| `_table_query` | **"overwrite `_table_sql`"** |
| `_execute_sql` | "use `self.env.execute_query`" |
| `name_get` | "overwrite `_compute_display_name`" |

The same file (`:46-62`) also fails any **public** method whose signature contains
`ids` or `context` (`INVALID_NAMES = {'ids', 'context'}`), because those collide with
RPC parameters.

### 3.1 `_table_query` → `_table_sql`

`_table_query` was a **class attribute** (`SQL | str | None`, 19.0 `odoo/orm/models.py:427`).
`_table_sql` is a **property** (`20.0 odoo/orm/models.py:531`). They are not
interchangeable:

```python
# 19.0
class FooReport(models.Model):
    _table_query = SQL("SELECT ...")

# 20.0
class FooReport(models.Model):
    _depends = {'sale.order': ('amount_total',)}   # what to flush before querying

    @property
    def _table_sql(self):
        return SQL("(SELECT ...)")
```

`_table_sql` default implementation returns `SQL.identifier(self._table)` and attaches
`to_flush` metadata derived from `_depends` (`:531-551`).

`_depends` is the new declaration mechanism for "which models/fields must be flushed
before this SQL view is queried". Real examples in 20.0:
`addons/stock/report/report_stock_quantity.py:12`,
`addons/product_expiry/report/report_stock_quantity.py:10`,
`addons/website_crm_partner_assign/report/crm_partner_report.py:25`.

### 3.2 `name_get` → `_compute_display_name`

`name_get` returning `[(id, name), …]` is banned in 20.0. Override
`_compute_display_name` and assign `record.display_name`.

## 4. Field parameters that matter in 19→20

| Parameter | Note |
|---|---|
| `precompute=True` | present in both; used to make computed fields available before insert. 20.0 uses it widely in `res.partner.bank` (`country_id`, `clearing_label_id`) |
| `compute_sql=` | a SQL expression equivalent to the compute; used for stored computed fields that must be searchable/groupable. 20.0 `res.partner.has_vat` (`res_partner.py:325`) |
| `index='btree_not_null'` | new-ish index spec used in 20.0 (`res.partner.vat` `:321`, `res.partner.bank.country_id`) |
| `aggregator=` | replaces `group_operator` |

## 5. JSON-vs-Binary field type change (silent)

`account.move` (source: `addons/account/models/account_move.py`, 19.0 → 20.0):

| Field | 19.0 | 20.0 |
|---|---|---|
| `tax_totals` | Binary | **Json** |
| `needed_terms` | Binary | **Json** |
| `payment_term_details` | Binary | **Json** |
| `invoice_payments_widget` | Binary | **Json** |
| `invoice_outstanding_credits_debits_widget` | Binary | **Json** |

19.0 stored a base64-encoded JSON blob; 20.0 stores a dict/list. Reading code that does
`json.loads(base64.b64decode(move.tax_totals))` breaks; writing code that
`json.dumps(...)` into a Json field double-encodes.

## 6. `res.partner` field facts

| 19.0 | 20.0 |
|---|---|
| `is_vat` (Boolean) | **`has_vat`** (computed + `compute_sql`, `res_partner.py:322-325`) |
| `company_registry` (Char) | **removed** → `additional_identifiers` (Json) |
| `company_type` (Selection) | **removed** — use `is_company` |
| `peppol_eas`, `peppol_endpoint` | **removed** → `routing_scheme`, `routing_identifier`, `routing_endpoint`, `available_routing_schemes` |
| `l10n_latam_identification_type_id` | **removed** (the `l10n_latam_base` module is gone) → per-country `*_id_code` / `*_id_value` pairs + `additional_identifiers` |
| — | `address`, `address_inline` (Char), `incoterm_id`, `purchase_incoterm_id` |

`vat` itself is unchanged (`res_partner.py:321`), only `index=True` became
`index='btree_not_null'` and the inverse `_inverse_vat` appeared.

## 7. `ir.attachment.datas` removed

| | 19.0 | 20.0 |
|---|---|---|
| `datas` | computed field, base64 **str** (`ir_attachment.py:254-263`, `_compute_datas`) | **removed** |
| `raw` | `BinaryValue` | `BinaryValue` (`:384` `raw = BinaryBytes(attach.db_datas, filename=attach.name)`) |
| Writing | `{'datas': base64}` accepted | rejected: `ir_attachment.py:496` asserts `'datas' not in values` |
| Import path | `from odoo.tools.binary import BinaryValue` | `from odoo.tools import BinaryValue, BinaryBytes` (public) |

`raw` has coexisted since 17.0 — this is a removal, not a rename.

## 8. `uom.uom.rounding` removed

| | 19.0 | 20.0 |
|---|---|---|
| field | `rounding` + `_compute_rounding` (`addons/uom/models/uom_uom.py:62`) | **removed** |
| rounding source | per-unit field | "Product Unit" decimal precision |

```python
# 20.0 uom_uom.py:108-112
def round(self, value, rounding_method='HALF-UP'):
    ...
    return tools.float_round(value, precision_digits=digits, rounding_method=rounding_method)
```

`self.env.ref('uom.product_uom_unit').rounding` → `AttributeError`.
Use `uom.round(value)` or `float_round(..., precision_digits=...)`.

New optional fields: `unece_code` (Char), `is_unece_code_supported` (Boolean).
