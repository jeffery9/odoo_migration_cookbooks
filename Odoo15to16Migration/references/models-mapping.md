# Reference: Model / module renames & translation refactor (15 → 16)

> Zone: CORE+CE+EE

Scope: **15.0 → 16.0 only.** DB-side renames are performed by OpenUpgrade's 16.0
scripts (including domains, filters, server actions). This file lists the **code-side**
`_inherit`/`_name`/`env[...]`/xmlid/`depends` changes a custom module must make.

Measured scale (model-set diff, CE+EE merged): **1479 → 1647** models,
i.e. **−134 removed / +305 added**. Do not trust the "14 model renames" folklore — it only
counts the famous ones.

## 1. Model renames — CONFIRMED (source)

| 15.0 | 16.0 | Evidence |
|---|---|---|
| `payment.acquirer` | `payment.provider` | `payment_provider.py:15` |
| `coupon.coupon` | `loyalty.card` | `loyalty_card.py:12` |
| `coupon.program` / `.reward` / `.rule` | `loyalty.program` / `.reward` / `.rule` | `loyalty_program.py` / `loyalty_reward.py` |
| `gift.card` | `loyalty.card` | 15.0 `gift_card/models/gift_card.py:9` |
| `stock.production.lot` | `stock.lot` | model-set diff |
| `stock.location.route` | `stock.route` | `stock_location.py` 15.0:421 → 16.0:459 |
| `mail.channel.partner` | `mail.channel.member` | model-set diff |
| `account.analytic.group` | `account.analytic.plan` | model-set diff |
| `account.analytic.default` + `account.analytic.distribution` | `account.analytic.distribution.model` | two merged into one |
| `account.tax.report` / `.line` | `account.report` / `.line` | `account_report.py:24 / :243` |
| `calendar.appointment.*` (EE) | `appointment.*` | see ee-sales-service.md |
| `rental.pricing` (EE) | `product.pricing` | `sale_temporal/models/product_pricing.py:27` |

Fix: rename every `env['<model>']`, `_inherit` / `_name`, `env.ref('...')`, domain and
`ir.actions.*` reference.

## 2. Model removals without a 1:1 successor — CONFIRMED

| 15.0 | 16.0 | Migration path |
|---|---|---|
| `account.financial.html.report` / `.line` | — | rewrite on `account.report` (see account-analytic-reports.md) |
| `account.account.type` | — | `account.account.account_type` Selection (`account_account.py:44`) |
| `account.analytic.tag` | — | `analytic_distribution` (`fields.Json`) |
| `account.bank.statement.cashbox` / `.closebalance` / `account.cashbox.line` / `cash.box.out` | — | drop cashbox logic |
| `account.tax.carryover.line`, `tax.adjustments.wizard` | — | — |
| `ir.translation` | — | jsonb columns + `get_field_translations` |
| `base.update.translations` | — | translation update flow removed |
| `mail.resend.cancel`, `sms.cancel`, `snailmail.letter.cancel` | — | `template.reset.mixin` |
| `pad.common` | — | pad folded into `web_editor` |
| `google.drive.config` | — | `google_drive` module gone |
| `sale.product.configurator` | — | configurator carried by template attribute lines |
| `pos.open.statement`, `project.delete.wizard`, `project.profitability.report`, `slide.slide.link` | — | drop |
| `report.all.channels.sales`, `report.sale.report_saleproforma`, `report.coupon.report_coupon` | — | drop / rebuild on `account.report` |
| `sale.subscription*` (11 models, EE) | — | `sale.order` family (see ee-sales-service.md) |

## 3. Model additions worth knowing — CONFIRMED

| 16.0 model | Why it matters to custom code |
|---|---|
| `account.report` (+`.line`/`.column`/`.expression`/`.external.value`) | new report engine |
| `analytic.mixin`, `account.analytic.applicability`, `account.analytic.distribution.model` | analytic rework |
| `product.tag` | product tags (used by `loyalty.reward.reward_product_tag_id`) |
| `onboarding.onboarding` (+`.step`), `onboarding.progress` (+`.step`) | onboarding framework; the payment onboarding wizard became `payment.provider.onboarding.wizard` |
| `data_recycle.model` / `.record` | "recycle" (archive/delete) framework |
| `privacy.log`, `privacy.lookup.wizard` (+`.line`), `res.users.deletion` | GDPR tooling |
| `ir.binary`, `ir.websocket` | binary retrieval helpers / websocket bus |
| `mail.message.schedule`, `mail.gateway.allowed`, `mail.link.preview` | scheduled messages, gateway allow-list, link previews |
| `mailing.filter`, `mailing.contact.import` | mass-mailing filters and import |
| `template.reset.mixin` | replaces the three `*.cancel` models |
| `hr.expense.split` (+`.wizard`), `hr.leave.stress.day`, `hr.applicant.skill`, `hr.employee.skill.log` | expense splitting, HR skills |
| `mrp.production.split` (+`.line`/`.multi`), `mrp.workcenter.capacity` | manufacturing split / capacity |
| `purchase.order.group`, `purchase.requisition.create.alternative` | purchase grouping |
| `picking.label.type`, `lot.label.layout`, `stock.replenishment.option` | label/replenishment refactor |
| `chatbot.script` / `.step` / `.answer` / `.message` | chatbot |
| `spreadsheet.dashboard` (+`.group`), `timesheets.analysis.report` | dashboards / analysis |
| `transifex.translation`, `transifex.code.translation` | built-in Transifex sync |

> `res.users.apikeys` is **NOT** new — 15.0 defines it as
> `_name = _description = 'res.users.apikeys'` (`res_users.py:1758`), which naive
> `_name = '...'` extraction misses. Do not list it as a 16.0 addition.

## 4. Module merges / renames — CONFIRMED (module-set diff)

CE: 465 → 517 modules (**−57 / +109**). EE: 379 → 466 (**−24 / +111**).

| 15 `depends` | 16 `depends` |
|---|---|
| `coupon` / `sale_coupon` / `sale_coupon_delivery` | `loyalty` / `sale_loyalty` / `sale_loyalty_delivery` |
| `website_sale_coupon` / `website_sale_coupon_delivery` | `website_sale_loyalty` / `website_sale_loyalty_delivery` |
| `pos_coupon` / `pos_sale_gift_card` | `pos_loyalty` / `pos_sale_loyalty` |
| `gift_card` / `sale_gift_card` / `website_sale_gift_card` / `website_sale_delivery_giftcard` / `pos_gift_card` | gone — absorbed by `loyalty` |
| `payment_test` | **`payment_demo`** |
| `payment_transfer` | **`payment_custom`** |
| `website_payment_authorize` / `website_payment_paypal` | merged into the provider modules |
| `fetchmail` / `fetchmail_gmail` / `fetchmail_outlook` | `mail` / `google_gmail` / `microsoft_outlook` |
| `pad` / `pad_project` / `note_pad` | `web_editor` / `project` / `note` |
| `google_drive` / `google_spreadsheet` | dropped / `spreadsheet` family |
| `account_edi_facturx` / `account_edi_ubl` / `account_edi_ubl_bis3` | `account_edi_ubl_cii` (+ `account_edi_ubl_cii_tax_extension`, `account_peppol`) |
| `l10n_be_edi` / `l10n_nl_edi` / `l10n_no_edi` / `l10n_it_edi_sdicoop` / `l10n_sa_invoice` | per-country EDI successors (`l10n_es_edi_tbai`, `l10n_it_edi_doi`, `account_peppol`, …) |
| `l10n_de_purchase` / `l10n_de_repair` / `l10n_de_sale` / `l10n_de_stock` | `l10n_din5008*` |
| `project_account` / `sale_project_account` | `project` / `sale_project` |
| `account_sale_timesheet` | `sale_project` / `sale_timesheet` |
| `web_dashboard` (EE) | `spreadsheet_dashboard` |
| `pos_loyalty`, `mass_mailing_themes` (EE) | moved to CE |

> **`Module not found` is the most common 15→16 installer error** after payment renames —
> and it is invisible to code scanners because it lives in `__manifest__.py`. Check
> `depends` deliberately.

## 5. Translation storage: `ir_translation` removed — CONFIRMED

| 15.0 | 16.0 |
|---|---|
| `ir.translation` model (`odoo/addons/base/models/ir_translation.py:151`) | removed |
| translations stored in the `ir_translation` table | translations stored in **jsonb columns of each model** |
| `base.update.translations` wizard | removed |

16.0 ships the data migration itself: `odoo/tools/translate.py` `migrate_queries`
(`:1618`–`:1722`) moves `_ir_translation` rows into the jsonb columns:

```sql
SELECT ... FROM _ir_translation it WHERE ...          -- translate.py:1632 / :1679
DELETE FROM _ir_translation WHERE type = 'model' AND state = 'translated' AND name = %s
```

New official read/write API on `BaseModel` (both added in 16.0):

```python
current = self.get_field_translations('name')          # [(lang, value, source), ...]
self.update_field_translations('name', {'zh_CN': '新名称', 'en_US': 'New name'})
```

Rewrite any code that directly reads/writes `ir_translation` (custom TM integration,
translation import/export scripts) to use these two methods.

## 6. Red line

`attrs` / `states` / `<tree>` / `name_get` / `get_resource_path` / `track_visibility`
are **still valid in 16** — do NOT rename them here; they belong to 16→17 / 17→18 / 18→19
(see orm-api.md, views-qweb.md).
