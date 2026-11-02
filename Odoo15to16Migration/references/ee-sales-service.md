# Reference: EE subscription, appointment & rental pricing (15 → 16)

> Zone: EE

Scope: **15.0 → 16.0, Enterprise only.** CE users can skip this file. These are the
EE-side rewrites where a prefix swap is not enough — the model is gone and a different
model takes over its job.

Evidence: EE branches `15.0` / `16.0` of `/Volumes/ssd-1tb/_repos/odoo-enterprise`.

## 1. `sale.subscription` family removed — CONFIRMED

15.0 EE shipped 11 subscription models; **none** exist in 16.0:

```
sale.subscription                 sale.subscription.line
sale.subscription.alert           sale.subscription.log
sale.subscription.stage           sale.subscription.template
sale.subscription.close.reason
sale.subscription.renew.wizard (+ .keep_option / .replace_option)
sale.subscription.wizard (+ .option)
```

16.0 re-expresses "subscription" as **a sale order with a recurrence**, reusing CE models:

| 16.0 model | Role | File |
|---|---|---|
| `sale.order` (extended by `sale_subscription`) | the subscription order itself | `sale_subscription/models/sale_order.py:22` |
| `sale.order.template` / `.line` / `.option` | subscription template — **reuses the CE quotation-template model** | `sale_order_template.py:9 / :66 / :82` |
| `sale.order.stage` | subscription pipeline stages (replaces `sale.subscription.stage`) | `sale_order_stage.py:8` |
| `sale.order.log` | subscription log | `sale_order_log.py:8` |
| `sale.order.alert` | upselling/expiry alerts (replaces `sale.subscription.alert`) | `sale_order_alert.py:13` |
| `sale.order.close.reason` | churn/close reasons | `sale_order_close_reason.py:8` |
| `sale.temporal.recurrence` | recurrence rules (new, shared with rentals) | `sale_temporal` |

> **`sale.order.template` already existed in CE 15.0**
> (`addons/sale_management/models/sale_order_template.py:9`, quotation templates).
> 16.0 makes EE subscriptions reuse it. So "subscription template" is no longer a
> separate model — and your custom fields on `sale.subscription.template` must move onto
> the shared CE model, which also carries quotation-template semantics.

### Migration mapping (field level, must be curated per project)

| 15.0 | 16.0 | Note |
|---|---|---|
| `sale.subscription.partner_id` / `.pricelist_id` / `.payment_term_id` | `sale.order.*` | same names, different host |
| `sale.subscription.plan_id` | `sale.order.template_id` (+ `plan_id` on template) | template now holds the plan |
| `sale.subscription.recurring_total` / `.recurring_monthly` | `sale.order` recurring fields (EE extension) | **[EE-verify]** exact names per 16.0 `sale_subscription/models/sale_order.py` |
| `sale.subscription.stage_id` | `sale.order.stage_id` | — |
| `sale.subscription.close_reason_id` | `sale.order.close_reason_id` | — |
| `sale.subscription.template_id` | `sale.order.template_id` | — |
| `sale.subscription.log` rows | `sale.order.log` | data migration |

**What cannot be automated**: the upsell/downsell (`renew.wizard.*`) flows and the
`state` machine differ; a subscription record becomes a **sale order** and the
"renew" action becomes an order revision. Budget a rewrite, not a rename.

## 2. `calendar.appointment.*` → `appointment.*` — CONFIRMED

| 15.0 | 16.0 |
|---|---|
| `calendar.appointment.type` | `appointment.type` |
| `calendar.appointment.slot` | `appointment.slot` |
| `calendar.appointment.question` | `appointment.question` |
| `calendar.appointment.answer` | `appointment.answer` |
| `calendar.appointment.share` (wizard) | `appointment.invite` |
| — | `appointment.answer.input` (new) |

Modules added in 16.0 EE: `appointment_hr`, `appointment_sms`, `website_appointment_crm`.
`website_appointment` still exists.

Fix: rename `_inherit`/`_name`, `env[...]`, XML `ref`, and menu actions. Field names on
the type/slot models were also reshuffled — verify against
`appointment/models/appointment_type.py` before assuming a field survived.

## 3. Rental pricing moved to `sale_temporal` — CONFIRMED

| 15.0 | 16.0 |
|---|---|
| `rental.pricing` (`sale_renting/models/rental_pricing.py:19`) | `product.pricing` (`sale_temporal/models/product_pricing.py:27`) |

Rationale: recurrence pricing is shared between subscriptions and rentals, so it moved to
the new `sale_temporal` module and was renamed to `product.pricing`.

## 4. Other EE renames worth knowing

| 15.0 | 16.0 | Note |
|---|---|---|
| `web_dashboard` (module) | `spreadsheet_dashboard` | entire dashboard stack became spreadsheets |
| `account.asset.pause` / `account.asset.sell` | merged into `account.asset` | wizards dropped |
| `stock_barcode.lot` / `.line` | merged into `stock.lot` + barcode views | — |
| `pos_loyalty` (EE module) | moved to **CE** | 15.0 EE had its own `loyalty.program/reward/rule`; 16.0 unifies on the CE `loyalty` module |
| `mass_mailing_themes` (EE) | moved to **CE** | — |
| `sale_coupon_taxcloud` / `sale_coupon_taxcloud_delivery` | `sale_loyalty_taxcloud*` | module rename |
| `helpdesk_sale_coupon` | `helpdesk_sale_loyalty` | module rename |
| `sign.template.share` / `sign.request.send.copy` | removed | — |
| `voip.configurator` | removed | — |

> **EE loyalty double-hit.** In 15.0 EE the models `loyalty.program` / `loyalty.reward` /
> `loyalty.rule` existed **in the EE tree** and are removed in EE 16.0 — not because the
> feature died, but because the CE `loyalty` module (ex-`coupon`) now owns it. EE customers
> therefore get both the coupon→loyalty rename **and** an EE→CE ownership move; always
> take field structure from CE 16.0 `loyalty`, not from EE 15.0.

## 5. Red lines

- Do not try to keep `sale.subscription` alive by `_inherit`-ing it in 16.0: the model
  does not exist, the module will fail to load.
- Do not map `sale.subscription` → `sale.subscription` in `ir.model.data` without checking
  whether the record should become a `sale.order` (16.0) at all.
- `crossovered.budget` → `budget.analytic` is **17→18**, not here.
