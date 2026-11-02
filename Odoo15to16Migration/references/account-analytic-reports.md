# Reference: Accounting reports & analytic accounting (15 → 16)

> Zone: CE

Scope: **15.0 → 16.0 only.** This is the highest-blast-radius area of the jump: an
engine replacement (reports) and a data-shape change (analytic tags). Neither has an
automated path — OpenUpgrade can rename tables, but it cannot rewrite report
definitions or convert tag relations into a JSON distribution.

All line numbers below are from the local branches `15.0` / `16.0`.

## 1. Report engine: 15.0 EE HTML reports → 16.0 `account.report` — CONFIRMED

### 1.1 The new engine lives in CE

| Model | 16.0 location |
|---|---|
| `account.report` | `addons/account/models/account_report.py:24` |
| `account.report.line` | `addons/account/models/account_report.py:243` |
| `account.report.column` / `.expression` / `.external.value` | same module (all new in 16.0) |

EE adds extension points on top: `account.report.custom.handler`,
`account.report.horizontal.group`, `account.report.horizontal.group.rule`.

### 1.2 What disappeared (15.0 → 16.0, model-set diff)

| 15.0 model | 16.0 destination |
|---|---|
| `account.financial.html.report` / `.line` | **no equivalent** — engine removed |
| `account.tax.report` / `.line` | `account.report` / `account.report.line` |
| `account.aged.partner` / `.payable` / `.receivable` | `account.aged.*.report.handler` |
| `account.general.ledger` | `account.general.ledger.report.handler` |
| `account.partner.ledger` | `account.partner.ledger.report.handler` |
| `account.coa.report` | `account.trial.balance.report.handler` (coa folded into trial balance) |
| `account.cash.flow.report` | `account.cash.flow.report.handler` |
| `account.sales.report` / `account.ec.sales.report.handler` | `account.ec.sales.report.handler` |
| `account.generic.tax.report` | `account.generic.tax.report.handler` |
| `account.intrastat.report` | `account.intrastat.report.handler` |
| `account.multicurrency.revaluation` | `account.multicurrency.revaluation.report.handler` |
| `account.assets.report` | `account.asset.report.handler` |
| `account.analytic.report` | folded into the analytic report variants |
| `account.bank.reconciliation.report` | `account.bank.reconciliation.report.handler` |
| `account.disallowed.expenses.report` | `account.disallowed.expenses.report.handler` |
| `account.consolidation.trial_balance_report` | `consolidation.trial.balance.report.handler` |
| `account.accounting.report` | **removed** |
| `account.common.report` / `account.common.journal.report` / `account.print.journal` | `account.report` journal variants |
| `account.batch.download.wizard` | **removed** (export handled by report actions) |
| `l10n_es_reports.mod303.wizard` / `.mod111` / `.mod115`, `l10n_mx.trial.report`, `l10n_in.*.report`, `l10n_co_reports.certification_report.*`, `l10n_be_reports.281_50_wizard`, `l10n_nl_report_intrastat`, `l10n_us_reports.check.register`, `l10n.ar.tax.report`, `l10n.sg.reports.iaf`, `f29.report.wizard`, `l10n_lu_reports_annual_vat.report.appendix.expenditures` | `l10n_xx.*.report.handler` (per-country handlers) |

Typical handler names in 16.0: `l10n_es.mod303.tax.report.handler`,
`l10n_de.tax.report.handler`, `l10n_pe.tax.ple.report.handler`,
`l10n_th.pnd.report.handler`, `l10n_uk.tax.report.handler`.

### 1.3 Migration patterns

**A. Code that only references a renamed report model** (menu actions, domains,
mail templates, `ref=` in XML):

```text
account.tax.report        -> account.report
account.tax.report.line   -> account.report.line
```

**B. Code that extends a report** (`_inherit = 'account.financial.html.report'`):
there is no parent to inherit. Rebuild as an `account.report` record with lines whose
`expression_ids` use `engine` in `tax_tags` / `aggregation` / `external` / `domain`,
and move imperative Python into a handler method.

**C. Code that adds its own financial report**: define
`account.report` (+ `account.report.line` + `account.report.expression`) data, or a
`*.report.handler` AbstractModel for dynamic values. Report XML that mapped
`account.financial.html.report.line` trees is dead — do not attempt a mechanical port.

**D. Tax report lines**: `account.tax.report.line` records become
`account.report.line` with `expression_ids`; tax tags stay on `account.account.tag`
(that model still exists in 16.0).

### 1.4 Removed accounting side-models — CONFIRMED

| 15.0 | 16.0 |
|---|---|
| `account.bank.statement.cashbox`, `account.bank.statement.closebalance`, `account.cashbox.line`, `cash.box.out` | removed (cashbox concept gone) |
| `account.tax.carryover.line` | removed |
| `tax.adjustments.wizard` | removed |
| `account.bank.statement.import` / `.journal.creation` | removed (EE import flow reworked) |
| `account.batch.download.wizard` | removed |
| `account.reconcile.wizard` / `bank.rec.widget` | **added** in 16.0 |
| `account.batch.payment.rejection` | **added** in 16.0 |

## 2. Analytic accounting: de-tagging → `analytic_distribution` — CONFIRMED

### 2.1 Model / field changes

| 15.0 | 16.0 | Evidence |
|---|---|---|
| `account.analytic.tag` (model) | **removed** | 15.0 `addons/analytic/models/analytic_account.py`; no `_name` in 16.0 |
| `analytic_tag_ids` (m2m on `account.move.line` etc.) | **removed** | 15.0 `account_move.py` has it; 16.0 count 0 |
| `account.analytic.account.active_analytic_distribution` (Boolean) | superseded | 15.0 `analytic_account.py:31` |
| — | `analytic.mixin` (AbstractModel) | 16.0 `addons/analytic/models/analytic_mixin.py:11` |
| — | `account.move.line.analytic_distribution = fields.Json(...)` | 16.0 `account_move_line.py:364` |
| `account.analytic.group` (model) | `account.analytic.plan` | model rename |
| `account.analytic.account.group_id` | `plan_id` | field rename |
| `account.analytic.default` + `account.analytic.distribution` | `account.analytic.distribution.model` | two models merged |
| — | `account.analytic.applicability` | **added** (plan applicability rules) |

> `fields.Json` itself is new in 16.0 (`odoo/fields.py:3205`; 15.0 `fields.py` has no
> `Json` class). 15 code that emulated JSON with `fields.Text` + `json.loads` can switch.

### 2.2 Data shape

```python
# 15 — tags (m2m) + per-account distribution rows
line.analytic_tag_ids = [(6, 0, tag_ids)]

# 16 — single JSON: {"<account.analytic.account id>": percent}
line.analytic_distribution = {str(account_a.id): 60.0, str(account_b.id): 40.0}
```

- Keys are **stringified ids**; values are **percentages summing to 100**.
- Precision is controlled by `analytic.mixin.analytic_precision`.
- The record-level default template is `account.analytic.distribution.model`
  (`_get_distribution`), not `account.analytic.default`.

### 2.3 Migration recipe (tags → JSON)

1. For each `account.move.line`, read the old m2m rows
   (`account_move_line_analytic_tag_rel`-style relation table; verify the exact table
   name in the 15.0 DB before writing SQL).
2. If a line had **one** tag → 100 % to that tag's default analytic account.
3. If several tags → split evenly unless your business logic says otherwise; keep the
   original `percentage`/`amount` columns if present.
4. Write `analytic_distribution` as `{str(account_id): percent}` and set
   `analytic_precision` if you need more than 2 decimals.
5. Idempotency: skip lines that already have a non-empty `analytic_distribution`.

Put this in `migrations/16.0/post-*.py` **after** OpenUpgrade created the jsonb column.

## 3. Red lines

- The `group_id`→`plan_id` rename is **15→16**, not 19→20. Both the model rename
  (`account.analytic.group`→`.plan`) and the field rename must be applied.
- Do not look for `analytic_tag_ids` in 16.0 "as an alternative" — it does not exist;
  any code path still writing it silently loses the analytic split.
- Do not port `account.financial.html.report` XML to 16.0 view syntax; that model has
  no successor.
