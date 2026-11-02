# Reference: ORM & Python API (15 → 16)

> Zone: CORE

Scope: **15.0 → 16.0 only.** Everything here was verified by diffing `15.0` against
`16.0` in the local CE repo; line numbers are the evidence.

## 1. Silent breakers (no exception — the dangerous ones)

### 1.1 `tax_totals_json` → `tax_totals` (Char → **Binary**) — CONFIRMED

| Model | 15.0 | 16.0 |
|---|---|---|
| `account.move` | `tax_totals_json = fields.Char(compute='_compute_tax_totals_json')` (`account_move.py:252`) | `tax_totals = fields.Binary(compute='_compute_tax_totals', inverse='_inverse_tax_totals')` (`:445`) |
| `sale.order` | `tax_totals_json = fields.Char(...)` (`sale_order.py:243`) | `tax_totals = fields.Binary(compute='_compute_tax_totals', exportable=False)` (`:278`) |

The computation helper moved and changed signature:

| 15.0 | 16.0 |
|---|---|
| `account.move._get_tax_totals(partner, tax_lines_data, amount_total, amount_untaxed, currency)` (`account_move.py:1874`) | `account.tax._prepare_tax_totals(base_lines, currency, tax_lines=None)` (`account_tax.py:1188`) |

**Symptom**: QWeb invoice/quotation templates that print `o.tax_totals_json` render an
empty tax block — QWeb resolves unknown attributes to nothing, so nothing raises.

**Fix**: `o.tax_totals_json` → `o.tax_totals`; if a template does
`json.loads(o.tax_totals_json)` in Python, read `o.tax_totals` directly (it is already a
dict once decoded by the ORM binary conversion) and note the **structure changed** —
verify keys against `account.tax._prepare_tax_totals` output (`subtotals`,
`groups_by_subtotal`, `base_amount_total`, …).

### 1.2 `get_access_action` → `_get_access_action` — CONFIRMED

| 15.0 | 16.0 |
|---|---|
| `get_access_action(self, access_uid=None)` (`addons/portal/models/portal_mixin.py:87`) | `_get_access_action(self, access_uid=None, force_website=False)` (`portal_mixin.py:67`) |

15.0 had 7 definitions (`portal_mixin`, `sale_order`, `website_blog`, `website_forum`,
`website_crm_partner_assign`, …); 16.0 renamed all of them to the private name.

**Symptom**: overriding `get_access_action` no longer takes effect → portal "View"
buttons go to the wrong action / home page.

**Fix**: rename the override to `_get_access_action` and accept `force_website=False`.
Call sites should call the private name.

### 1.3 `fields_view_get` → `get_view` / `_get_view` — CONFIRMED

In 16.0 the view machinery moved out of `odoo/models.py` into
`odoo/addons/base/models/ir_ui_view.py`:

| 15.0 | 16.0 | Status |
|---|---|---|
| `Model.fields_view_get(view_id, view_type, toolbar, submenu)` | `Model.get_view(view_id, view_type, **options)` / `Model._get_view(...)` | new API (`ir_ui_view.py:2500` area) |
| `Model.load_views(views, options)` (`models.py:1626`) | `get_views(views, options)` (`ir_ui_view.py:2500`) | `load_views` kept as a **deprecated alias** (`:2754`, emits `DeprecationWarning`) |
| `Model._fields_view_get(...)` | `_get_view(...)` | kept as deprecated alias (warns) |

**Fix**: overrides of `fields_view_get` → override `_get_view` and return
`(arch, view_record)` (not the old dict). External callers → `get_view`. Leaving
`load_views` in place works but litters logs with deprecation warnings.

### 1.4 `analytic_tag_ids` → `analytic_distribution` — see account-analytic-reports.md

Listed here only because it shares the "silent" failure mode: writing a removed m2m just
does nothing.

## 2. Field types, decorators and other additions — CONFIRMED

| 16.0 addition | Location | Meaning |
|---|---|---|
| `fields.Json` | `odoo/fields.py:3205` | 15.0 has **no** `Json` class; used by `analytic_distribution` |
| `fields.Properties` | `fields.py:3237` | "pseudo-field" container for per-record custom properties |
| `fields.PropertiesDefinition` | `fields.py:3792` | property definitions |
| `@api.private` | `odoo/api.py:384` | marks a method **not callable via RPC** |
| `precompute=True` | `fields.py` (0 hits in 15.0, 20 in 16.0) | precompute before `create`, before `default` |
| `get_xml_id()` | `models.py` | read a record's external id without hand-written `ir.model.data` queries |
| `get_field_translations()` / `update_field_translations()` | `models.py` | official translation read/write (see models-mapping.md) |

```python
payload = fields.Json(default=dict)     # 16: replaces Text + json.loads

@api.private                            # 16: keep the method off the RPC surface
def _recompute_secret(self):
    ...
```

## 3. Cache API: the fine-grained methods already exist in 16.0 — CONFIRMED

**Correction to earlier 15→16 material** which claimed `flush_recordset` /
`invalidate_recordset` were "17.0 recommendations, no change in 15→16". They were added
in **16.0**:

| 16.0 method | Line |
|---|---|
| `flush_model(fnames=None)` | `models.py:5684` |
| `flush_recordset(fnames=None)` | same area |
| `invalidate_model(fnames=None, flush=True)` | `models.py:6091` |
| `invalidate_recordset(fnames=None, flush=True)` | same area |
| `invalidate_cache(fnames=None, ids=None)` | `models.py:6072` (still present) |

Not a breaking change — but `invalidate_cache` is no longer the recommended form.

## 4. `company_dependent` became compute-driven — CONFIRMED

15.0 `odoo/fields.py:412`–`:418` only sets the default; 16.0 `:464`–`:474` adds:

```python
if attrs.get('company_dependent'):
    ...
    attrs['compute'] = self._compute_company_dependent
    attrs['inverse'] = self._inverse_company_dependent
    attrs['search'] = self._search_company_dependent
```

Company-dependent values are now computed + stored per company (jsonb) instead of going
through `ir.property`. **`ir.property` still exists** (`ir_property.py:36`) for other
purposes.

**Impact**: if your module declares `company_dependent=True` *and* supplies its own
`_inverse`/`search` for the same field, you will fight the built-in implementation —
drop your own or call `super()`.

## 5. Removed method: `view_init` — CONFIRMED (low impact)

`odoo/models.py:544` defines `view_init(self, fields_list)` in 15.0; 16.0 has no such
method. Transient wizards overriding it should move that logic into `default_get` or an
`onchange`.

## 6. Disproved folklore (do NOT implement these as 15→16 items)

| Popular claim | Source-verified truth | Evidence |
|---|---|---|
| `@api.multi` removed in 16.0 — delete the decorator | Removed in **13.0**. 15.0 code cannot contain it; flagging it is a false positive | `odoo/api.py`: 11.0:332 / 12.0:336 define `def multi`; 13.0 onward: none |
| `track_visibility` removed in 16.0 → use `tracking` | Removed in **19.0**. 16.0 still reads it as a fallback | `mail_thread.py`: 15.0:558, 16.0:565, 17.0:584, 18.0 present, 19.0 zero |
| Selection `group_expand` is new in 16.0 | Already in **15.0**, including `group_expand=True` auto-expand | `fields.py:2403` (`group_expand is True`), `:2526` (`_default_group_expand`) |
| `t-raw` removed in 16.0 → use `t-esc` | Never removed; deprecated since 15.0 alongside `t-esc`, both replaced by `t-out` | 15.0 `qweb.py:1141/1153`; 16.0 `ir_qweb.py:2055/2060` |
| `invalidate_recordset` / `flush_recordset` are 17.0 | Added in **16.0** | `models.py:5684` / `:6091` |
| `res.users.apikeys` is new in 16.0 | Exists in 15.0 as `_name = _description = 'res.users.apikeys'` | 15.0 `res_users.py:1758` |

## 7. Python / runtime scope

| Item | 15.0 | 16.0 | Note |
|---|---|---|---|
| `MIN_PY_VERSION` | `(3, 7)` (`odoo/__init__.py:19`) | `(3, 7)` | unchanged; jumps to `(3, 10)` in 17.0 |
| `odoo/upgrade_code/` | absent | absent | first appears in **18.0** |

## 8. Red line — APIs still present in 16 (do NOT change here)

`name_get` / `_name_search` / `check_access_rights` / `check_access_rule` /
`user_has_groups` / `check_recursion` (removed only in 18), `get_resource_path`
(`modules/module.py:280`, removed in 17), `attrs` / `states` (`ir_ui_view.py:82`,
rejected in 17), `<tree>` (`ir_ui_view.py:237`, renamed in 18), `track_visibility`
(`mail_thread.py:565`, removed in 19), `t-esc` / `t-raw` (never removed),
`invalidate_cache` (still works).

`[verify]` `@http.route(website=True, ...)`: DeployMonkey reported a `website` module
restructure in 16.0. No source-level evidence of a routing break was found — review the
controller against your 16.0 `website` bundle instead of pre-emptively rewriting it.
