# Accounting: chart templates and invoice sending (16.0 → 17.0)

> Zone: CE

## 1. The `*.template` model family is gone — CONFIRMED

Model-set diff (CE, 16.0 vs 17.0) — these 16.0 models have no 17.0 counterpart:

| Removed model | Replaced by |
|---|---|
| `account.account.template` | `data/template/account.account-<code>.csv` |
| `account.tax.template` | `data/template/account.tax-<code>.csv` |
| `account.tax.repartition.line.template` | folded into the tax CSV |
| `account.fiscal.position.template` | `data/template/account.fiscal.position-<code>.csv` |
| `account.fiscal.position.tax.template` | folded into the fiscal position CSV |
| `account.fiscal.position.account.template` | folded into the fiscal position CSV |
| `account.group.template` | `account.group` data records |
| `account.reconcile.model.template` | plain `account.reconcile.model` data |
| `account.reconcile.model.line.template` | plain `account.reconcile.model.line` data |
| `account.chart.template` | **kept**, rewritten (loads CSV instead of creating template records) |

Symptoms: `KeyError: 'account.tax.template'`, empty chart of accounts after upgrade, any
self-built `l10n_*` package failing to load.

## 2. The 17.0 entry points

`addons/account/models/chart_template.py` (17.0):

```python
def _get_chart_template_mapping(self, get_all=False):   # :89   code -> name / country / module / parent
def _load(self, template_code, company, install_demo):  # :157  install
def _get_chart_template_data(self, template_code):      # :695  read data/template/*.csv -> defaultdict
```

16.0 for comparison: `_load(self, company)` (only two parameters, `:518`), template
content taken from `account.chart.template` records.

## 3. Copy the official sample: `l10n_de`

17.0 merged `l10n_de_skr03` / `l10n_de_skr04` into `l10n_de`:

```
addons/l10n_de/data/template/account.account-de_skr03.csv
addons/l10n_de/data/template/account.tax-de_skr03.csv
addons/l10n_de/data/template/account.tax.group-de_skr03.csv
addons/l10n_de/data/template/account.fiscal.position-de_skr03.csv
addons/l10n_de/models/template_de_skr03.py
```

16.0 equivalent was `addons/l10n_de_skr03/data/account.account.template.csv` +
`account_chart_template_data.xml` + `account_tax_fiscal_position_data.xml`.

## 4. Migration recipe

1. Delete the `_name = 'account.*.template'` model files and their `*.template` records.
2. Rewrite the data as `data/template/<model>-<template_code>.csv`; column names are the
   target model's field names, `id` uses external-id syntax.
3. Implement `<code>_template_data()` in the module's `chart_template.py` and register it
   in `_get_chart_template_mapping()`.
4. If you only depend on the standard chart, drop `l10n_generic_coa` / `l10n_multilang`
   from `depends` — both modules no longer exist (see 5).

## 5. Accounting modules that disappeared — CONFIRMED

| Module | 16.0 | 17.0 | Note |
|---|---|---|---|
| `l10n_generic_coa` | yes | **no** | generic chart served from `account` (`chart_template.py:118` still accepts the `generic_coa` code) |
| `l10n_multilang` | yes | **no** | multilingual chart support merged into `account` |
| `account_sequence` | yes | **no** | merged into `account` |
| `l10n_de_skr03` / `l10n_de_skr04` | yes | **no** | merged into `l10n_de` |
| `l10n_latam_account_sequence` | yes | **no** | merged into `l10n_latam_invoice_document` lineage |
| `l10n_ae_pos` / `l10n_hr_euro` / `l10n_in_tcs_tds` / `l10n_in_upi` / `l10n_it_edi_pa` / `l10n_lu_peppol_id` / `l10n_pl_jpk` / `l10n_pl_sale_stock` | yes | **no** | localisation reshuffle; check the 17.0 tree per country |

A `depends` on any of these fails with "module not found" and no hint that it was merged.

## 6. `account.invoice.send` → `account.move.send` (architecture, not a rename)

| 16.0 `account.invoice.send` | 17.0 `account.move.send` (`addons/account/wizard/account_move_send.py:10`) |
|---|---|
| one invoice | `move_ids` (many) + `mode` = `invoice_single` / `invoice_multi` |
| "send by email" checkbox | `enable_download`, `checkbox_download`, print/attachment switches |
| mail template chosen on the wizard | template/attachment rules resolved by the model's method family |

Anything inheriting `account.invoice.send` (batch sending, e-invoice attachments, mail
template customisation) must be rewritten against `account.move.send`. In views, action
references to the old wizard must be replaced.

## 7. `ir.server.object.lines` removed → `update_path`

16.0 stored "update the record" server-action sub-lines in `ir.server.object.lines`
(referenced in `ir_actions.py`). 17.0 has no such model; the fields live on
`ir.actions.server`:

```
update_field_id        # :536
update_path            # :537   e.g. 'partner_id.name'
update_field_type      # :539
update_boolean_value   # :546
```

Custom code that creates or reads sub-lines (data import, action generators, audit tools)
must write `update_path` instead. Pure UI configuration is handled by the framework.

## 8. What did NOT change

`account.report` / `.line` / `.column` / `.expression` / `.external.value` are identical
in 16.0 and 17.0 — the report-engine rewrite happened in 15→16. Enterprise-side changes
are the "handler" refactor (see `modules-mapping.md`).
