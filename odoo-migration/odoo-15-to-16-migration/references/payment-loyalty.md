# Reference: Payment restructure & coupon→loyalty (15 → 16)

> Zone: CE

Scope: **15.0 → 16.0 only.** Do NOT flag 16→17 concerns here (attrs/states, tree→list,
name_get, get_resource_path) — those belong to the 16→17 skill.

All mappings below were verified against the local `15.0` / `16.0` branches; the line
numbers are the evidence.

## 1. Payment: `payment.acquirer` → `payment.provider` — CONFIRMED

| 15.0 | 16.0 | Evidence (16.0) |
|---|---|---|
| `payment.acquirer` | `payment.provider` | `payment_provider.py:15` |
| `payment.transaction.acquirer_id` | `provider_id` | `payment_transaction.py:32` (same line in 15.0) |
| `payment.transaction.acquirer_reference` | `provider_reference` | `payment_transaction.py:40` |
| `payment.token.acquirer_ref` | `provider_ref` | 15.0 `payment_token.py:24` → 16.0 `:22` |
| `payment.acquirer.provider` (field value, e.g. `'stripe'`) | `payment.provider.code` (**Selection**) | `payment_provider.py:25` |
| `account.payment.method.line.payment_acquirer_id` | `payment_provider_id` | 15.0 `payment/models/account_payment_method.py:12` → 16.0 `account_payment/models/account_payment_method_line.py:12` |
| `_handle_feedback_data` | `_handle_notification_data` | connector method |
| `_process_feedback_data` | `_process_notification_data` | connector method |
| xmlid `payment.payment_acquirer_*` | `payment.payment_provider_*` | external id |

```python
# 15
provider = self.env['payment.acquirer'].browse(acquirer_id)
tx = self.env['payment.transaction'].search([('acquirer_id', '=', acq_id)])
if provider.provider == 'stripe': ...

# 16
provider = self.env['payment.provider'].browse(provider_id)
tx = self.env['payment.transaction'].search([('provider_id', '=', prov_id)])
if provider.code == 'stripe': ...
```

> **`provider` is overloaded.** In 15.0 `payment.acquirer.provider` is a *field* holding
> `'stripe'`; in 16.0 that field is `code`, while "provider" became the *model name*.
> Decide per occurrence whether you are renaming a field or a model before search-replace.

### 1.1 Payment modules renamed — CONFIRMED (module-set diff)

| 15.0 module | 16.0 module | Consequence |
|---|---|---|
| `payment_test` | **`payment_demo`** | `depends: ['payment_test']` → module not found |
| `payment_transfer` | **`payment_custom`** | same |
| `website_payment_authorize` / `website_payment_paypal` | merged into provider modules | `depends` update |
| — | `payment_aps`, `payment_asiapay`, `payment_flutterwave`, `payment_mercado_pago`, `payment_razorpay`, `payment_worldline`, `pos_stripe` | new/moved providers |

### 1.2 `account_payment` is not new — but its content moved

`addons/account_payment` exists in **both** 15.0 and 16.0. In 16.0 its manifest is
`'auto_install': ['account']` and it owns `account.payment.method.line` with
`payment_provider_id`. So: the field rename is `payment_acquirer_id` →
`payment_provider_id`, and the model file moved from `payment/models/` to
`account_payment/models/`. Do not add `depends: ['account_payment']` and assume the old
field name survives.

## 2. Coupon → Loyalty — CONFIRMED

### 2.1 Models

| 15.0 | 16.0 | Evidence |
|---|---|---|
| `coupon.coupon` | `loyalty.card` | `loyalty_card.py:12` |
| `coupon.program` | `loyalty.program` | `loyalty_program.py` |
| `coupon.reward` | `loyalty.reward` | `loyalty_reward.py` |
| `coupon.rule` | `loyalty.rule` | `loyalty_rule.py` |
| `coupon.generate.wizard` | `loyalty.generate.wizard` | — |
| `gift.card` (15.0 `gift_card/models/gift_card.py:9`) | `loyalty.card` | gift cards absorbed |

### 2.2 Fields — some are renamed, some **moved to another model**

| 15.0 host + field | 16.0 host + field |
|---|---|
| `coupon.program.maximum_use_number` (`coupon_program.py:26`) | `loyalty.program.max_usage` (`loyalty_program.py:55`) |
| `coupon.program.promo_applicability` (`:44`) | `loyalty.program.applies_on` (`:60`) |
| `coupon.program.discount_type` | **`loyalty.reward.discount_mode`** (`loyalty_reward.py:63`) |
| `coupon.program.discount_percentage` | **`loyalty.reward.discount`** (`:62`, Float, default 10) |
| `coupon.program.reward_type` | **`loyalty.reward.reward_type`** (`:54`) |
| `coupon.program.discount_line_product_id` | **`loyalty.reward.discount_line_product_id`** |

> This is the single most common 15→16 loyalty bug: a prefix-only rewrite produces
> `program.discount_percentage`, which no longer exists. Always check the host model.

### 2.3 Modules

| 15.0 | 16.0 |
|---|---|
| `coupon` / `sale_coupon` / `sale_coupon_delivery` | `loyalty` / `sale_loyalty` / `sale_loyalty_delivery` |
| `website_sale_coupon` / `website_sale_coupon_delivery` | `website_sale_loyalty` / `website_sale_loyalty_delivery` |
| `pos_coupon` / `pos_sale_gift_card` | `pos_loyalty` / `pos_sale_loyalty` |
| `gift_card` / `sale_gift_card` / `website_sale_gift_card` / `website_sale_delivery_giftcard` / `pos_gift_card` | removed (absorbed) |
| `sale_coupon_taxcloud*` (EE) | `sale_loyalty_taxcloud*` |
| `helpdesk_sale_coupon` (EE) | `helpdesk_sale_loyalty` |

### 2.4 Product tags

16.0 adds `product.tag` (`addons/product/models/product_tag.py:9`); `loyalty.reward`
uses `reward_product_tag_id` to limit redeemable products. Optional upgrade path for
custom promo whitelists — not a required migration.

## 3. Related additions

| 16.0 model | Note |
|---|---|
| `payment.provider.onboarding.wizard` | renamed from `payment.acquirer.onboarding.wizard`; same for `sale.payment.provider.onboarding.wizard` and `website.sale.payment.provider.onboarding.wizard` |
| `sale.loyalty.coupon.wizard` / `sale.loyalty.reward.wizard` / `sale.order.coupon.points` | loyalty-side sale wizards (replaced `sale.coupon.apply.code`) |
| `loyalty.mail` | loyalty mail helper |

## 4. Red line

Do not re-apply these renames in a 16→17 pass (they are already done in 16). Do not
import `api.multi` — it was removed in **13.0**, not 16.0 (see orm-api.md).
