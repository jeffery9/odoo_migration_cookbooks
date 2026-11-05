# Payment: `payment.icon` → `payment.method` (16.0 → 17.0)

> Zone: CE

The 17.0 payment refactor replaces the flat "icon" concept with a real payment-method
model. Any provider addon (Alipay, WeChat Pay, local gateways) is affected.

## 1. New model — CONFIRMED

```python
# addons/payment/models/payment_method.py:10 (17.0)
_name = 'payment.method'
```

Fields: `name`, `code` (technical code, e.g. `card`, `visa`), `sequence`,
`primary_payment_method_id` (brand → primary method), `brand_ids`, `is_primary`,
`provider_ids` (m2m back to providers), `active`, `image`, `image_payment_form`,
`support_tokenization`, `support_express_checkout`, `support_refund` (selection),
`supported_country_ids`, `supported_currency_ids`.

16.0 counterpart: `payment.icon` (`addons/payment/models/payment_icon.py`), a plain
image record with a `provider_ids` m2m.

## 2. `payment.provider` field diff — CONFIRMED

| 16.0 | 17.0 | Type of change |
|---|---|---|
| `payment_icon_ids` → `payment.icon` | **`payment_method_ids`** → `payment.method` | renamed **and** new comodel |
| `show_payment_icon_ids` | removed | view-control field |
| `support_fees`, `fees_active`, `fees_dom_fixed`, `fees_dom_var`, `fees_int_fixed`, `fees_int_var` | **all removed** | fees leave the provider layer |
| — | `available_currency_ids`, `require_currency` | new: currency restriction |
| `color`, `state`, `is_published`, `capture_manually`, `allow_tokenization`, `allow_express_checkout`, `support_refund`, `support_tokenization`, `support_manual_capture`, `support_express_checkout` | kept | unchanged |

## 3. `payment.transaction` field diff — CONFIRMED

| 16.0 | 17.0 |
|---|---|
| `fees` | **removed** |
| — | **`payment_method_id`**, `payment_method_code` (new) |
| `provider_id`, `provider_code`, `provider_reference`, `token_id`, `state`, `operation`, `amount`, `currency_id` | unchanged |

## 4. Failure modes

| Code | 16.0 behaviour | 17.0 behaviour |
|---|---|---|
| `provider.payment_icon_ids` read | returns icons | `AttributeError` |
| filter providers by `payment_icon_ids` | works | empty set (silent) |
| `tx.fees` read | works | `AttributeError` (loud) |
| method list on checkout | from icons | from `payment_method_ids`; empty ⇒ no method shown |

## 5. Migration recipe

1. Convert `payment.icon` records to `payment.method` records: keep `code`, move the
   image to `image` / `image_payment_form`, set `provider_ids`.
2. Replace `payment_icon_ids` with `payment_method_ids` in models, views and data.
3. Declare supported methods the way 17.0 providers do (see `payment_stripe` /
   `payment_adyen`): implement the provider-side method selection instead of relying on
   an m2m of icons.
4. Fees: if the provider relied on `fees_*`, implement charging yourself (transaction or
   invoice level) — the framework no longer carries these fields.
5. `payment.capture.wizard` is new in 17.0 (partial capture); check whether custom capture
   flows should defer to it.

## 6. Not changed

`payment.token`, `payment.link.wizard`, `payment.provider.onboarding.wizard`, the
transaction state machine (`draft`/`pending`/`authorized`/`done`/`cancel`/`error`), and
`_handle_notification_data` / `_process_notification_data` naming from 15→16 stay valid.
