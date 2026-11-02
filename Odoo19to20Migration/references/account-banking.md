# Accounting, payments, and banking (19.0 → 20.0)

> Zone: CE (CORE rows: res.bank, res.partner.bank — see cookbook §7.2)


Sources: `addons/account/models/{account_account,account_move}.py`,
`addons/payment/models/payment_provider.py`, `odoo/addons/base/models/res_partner_bank.py`.

## 1. `account.group` removed → `account.account` self-hierarchy

| | 19.0 | 20.0 |
|---|---|---|
| model `account.group` | present | **absent** |
| grouping | `account.account.group_id` → `account.group` (`account_account.py:113`) | `account.account.parent_id` → `account.account` (`:133`) + computed `parent_ids` (m2m, `:142`) |

`parent_ids` is derived from `parent_path` (`:406-408`):

```python
account.parent_ids = self.browse(int(parent_id) for parent_id in account.parent_path.split('/') if parent_id)
```

`code` and `name` computes now depend on `parent_ids` (`:52`, `:60`) — the
"code cascades from the parent group" logic moved onto the account itself.

Migration:

- `account.group` CSV/XML → `account.account` rows + `parent_id`. Codemod
  `19.3-00-account-groups`.
- `foldable` XML boolean normalisation. Codemod `19.3-00-account-report-foldable`.
- `env['account.group']` → `env['account.account']`; `group_id` → `parent_id`.

## 2. `account.move.checked` → `review_state` (semantic inversion)

| | 19.0 | 20.0 |
|---|---|---|
| field | `checked = fields.Boolean(...)` (`account_move.py:317`), `_compute_checked` (`:2432`) | **removed** |
| replacement | — | `review_state = fields.Selection(...)` (`:320`) — values include `todo`, `anomaly`, … |
| index | — | `_checked_idx = models.Index("(journal_id) WHERE (review_state IN ('todo','anomaly'))")` (`:823`) |
| access | — | `_get_review_state_access_groups()` (`:3896`), `_check_review_state_access()` (`:3902`) |

**Not a boolean rename.** `checked=False` maps to several `review_state` values, and
the reverse is not unique. `if move.checked:` must be rewritten against the business
meaning, never mechanically replaced.

## 3. JSON field type changes (silent)

| Field | 19.0 | 20.0 |
|---|---|---|
| `tax_totals` | Binary | **Json** |
| `needed_terms` | Binary | **Json** |
| `payment_term_details` | Binary | **Json** |
| `invoice_payments_widget` | Binary | **Json** |
| `invoice_outstanding_credits_debits_widget` | Binary | **Json** |

19.0 held a base64 JSON blob; 20.0 holds a dict/list. Readers that base64-decode get
garbage; writers that `json.dumps` double-encode.

## 4. `payment.provider` — kept; `state` split into two booleans

| | 19.0 | 20.0 |
|---|---|---|
| model | present | **still present** (`payment_provider.py:20`) |
| `state` | Selection `disabled` / `test` / `enabled` (`:41`) | **removed** |
| `is_live` | — | Boolean (`:41-46`) |
| `is_published` | — | Boolean (`:47-53`) |
| `_order` | `module_state, state desc, sequence, name` | `module_state desc, is_published desc, sequence, name` |

| 19.0 `state` | 20.0 |
|---|---|
| `disabled` | `active=False` |
| `test` | `active=True`, `is_live=False` |
| `enabled` | `active=True`, `is_live=True` (+ `is_published` for website visibility) |

`is_published` semantics come from 19.0's `_onchange_state_switch_is_published`
(`self.is_published = self.state == 'enabled'`).

The model was **not** removed — any text claiming otherwise is wrong.

## 5. `res.bank` removed → `res.partner.bank` flattened

| | 19.0 | 20.0 |
|---|---|---|
| `res.bank` | `odoo/addons/base/models/res_bank.py` | **absent**; replaced by `odoo/addons/base/models/res_partner_bank.py` |
| `res.partner.bank.acc_number` | present, `_rec_name='acc_number'` | **`account_number`**, `_rec_name='account_number'` |
| `acc_holder_name` | present | **`holder_name`** |
| `acc_type` | present | **`account_type`** |
| `sanitized_acc_number` | present | **`sanitized_account_number`** |
| `bank_id` (m2o → `res.bank`) | present | **removed** |
| `bank_name` | `related='bank_id.name'` | **stored** `fields.Char()` |

20.0 also flattens the bank address onto the account (`res_partner_bank.py:59-83`):
`bank_name`, `street`, `street2`, `zip`, `city`, `state_id`, `country_id`,
`bank_bic`, `clearing_label_id`, `clearing_number`.

New model: `clearing.label` (comodel of `clearing_label_id`).

Constraint renamed: `_unique_number = models.Constraint('unique(sanitized_account_number,
partner_id)', "The combination Account Number/Partner must be unique.")`.

Also new: `_allow_sudo_commands = False` on the model.

## 6. Other accounting model churn (CE)

| 19.0 | 20.0 |
|---|---|
| `account_peppol_advanced_fields`, `account_peppol_response` (modules) | removed |
| `account_peppol.service` (model) | removed |
| `account.edi.xml.oioubl_201`, `account.edi.xml.ubl.tr` | removed; `account.edi.xml.ubl_gr` added |
| `stock_account.stock.valuation.report` | → `account.stock.valuation.report` |
| `l10n_latam.identification.type` (model) + `l10n_latam_base` (module) | removed |
| `l10n_in.withhold.wizard`, `l10n_in.section.alert` | removed; `l10n_in.boe.wizard` added |
| `l10n_ar.payment.register.withholding` | removed |
| `l10n_ph_2307.wizard` | removed |
| `transifex.*` (models) + `transifex` (module) | removed |
| — | `account_payment_custom`, `l10n_eu_account_vies`, `l10n_fr_payment`, `l10n_gr_edi_delivery_note`, `l10n_pk_edi`, `l10n_ph_invoice`, `l10n_ph_sale` (modules) |

## 7. EE accounting (verify against the EE 20.0 tree)

| 19.0 | 20.0 |
|---|---|
| `account.asset` with `state='model'` | **`account.depreciation.model`** + `account.asset.variant` + `depreciation.ledger.wizard` + `certificate.wizard` |
| `account_winbooks_import` | removed |
| `account_accountant_batch_payment` | removed |
| `sale.temporal.recurrence`, `product.pricing` | removed |
| `l10n_es_reports_2024` / `_2025`, `l10n_mx_reports_closing`, `l10n_mx_xml_polizas`, `l10n_nl_returns`, `l10n_se_returns`, `l10n_pk_reports`, `l10n_pl_reports_*` | removed |
| — | `account_direct_debit`, `account_loans_extract`, `account_reports_spreadsheet`, `spreadsheet_edition_account`, `data_merge_product` |

`account.payment.state` values (`in_process` / `paid` → `paid` / `reconciled`) is a
**secondary-source claim, not verified** — check `addons/account/models/account_payment.py`
on both branches before relying on it.
