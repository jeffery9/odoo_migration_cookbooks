# Payments and module consolidation (17 → 18)

> Zone: CE

## 1. Five payment provider modules removed — CONFIRMED

Provider modules present per branch:

```
17.0: adyen alipay aps asiapay authorize buckaroo custom demo flutterwave mollie ogone
      paypal payulatam payumoney razorpay sips stripe worldline xendit
18.0: adyen aps asiapay authorize buckaroo custom demo flutterwave mollie nuvei
      paypal razorpay stripe worldline xendit
```

| Removed in 18.0 | Replacement |
|---|---|
| `payment_alipay` | none in CE |
| `payment_ogone` | none in CE (use `payment_worldline` where applicable) |
| `payment_payulatam` | none in CE |
| `payment_payumoney` | none in CE |
| `payment_sips` | none in CE |
| — | `payment_nuvei` **added** |

For Chinese merchants this is usually the blocking item: Alipay is no longer
shipped with CE. Options are to stay on 17.0, or implement a
`payment.provider` subclass on top of `payment_custom`.

## 2. `payment.provider`: nine `show_*` fields removed — CONFIRMED

Field count 42 → 33. Removed:

```
show_credentials_page      show_allow_tokenization     show_allow_express_checkout
show_auth_msg              show_cancel_msg             show_done_msg
show_pending_msg           show_pre_msg                require_currency
```

Visibility is now expressed in the views via `state` / `payment_method_ids`
conditions. Custom provider modules that override or set these fields must drop
them; leaving them raises on install (unknown field).

## 3. `payment.transaction`: `callback_*` removed — CONFIRMED

Field count 35 → 30. Removed:

```
callback_hash  callback_is_done  callback_method  callback_model_id  callback_res_id
```

The 17.0 "after payment, call back into this record" mechanism is gone. Providers
now hook business logic after `_process_notification_data` themselves.

## 4. Three product-configurator modules folded into their hosts — CONFIRMED

| 17.0 module | 18.0 home | Evidence |
|---|---|---|
| `sale_product_configurator` | `sale` | `18.0 addons/sale/controllers/product_configurator.py`, `sale/static/src/js/product_configurator_dialog/` |
| `pos_sale_product_configurator` | `pos_sale` | module no longer exists; no separate dir under `pos_sale` |
| `website_sale_product_configurator` | `website_sale` | module no longer exists |

Action: delete them from `depends`. Models and JS live on inside the host modules.

## 5. Test-module consolidation (not a business change)

`test_impex`, `test_xlsx_export`, `test_base_import` merged into the new
`test_import_export`. The "removed models" `export.group_operator`,
`export.group_operator.one2many` are fixtures from `test_xlsx_export` — never
list them as business model removals.

## 6. Other CE module removals worth checking in `depends`

| Removed module | Note |
|---|---|
| `account_payment_term` | payment terms stay in `account` |
| `account_lock` | merged into `account` (`account/models/account_lock_exception.py`) |
| `account_audit_trail` | merged into `account` |
| `account_debit_note_sequence` | folded into `account` |
| `l10n_fr_fec` | FEC export moved (`account.fr.fec` model removed) |
| `im_livechat_mail_bot` | folded into `im_livechat` |
| `mrp_subonctracting_landed_costs` | typo'd module, folded |
| `stock_landed_costs_company` | folded into `stock_landed_costs` |
| `spreadsheet_dashboard_purchase`, `spreadsheet_dashboard_purchase_stock` | folded |
| `website_twitter`, `website_form_project`, `website_sale_picking` | folded |
| `pos_mercury` | removed (models `pos_mercury.configuration`, `pos_mercury.mercury_transaction`) |
| `l10n_br_pix`, `l10n_ro_efactura`, `l10n_dk_bookkeeping`, `l10n_es_pos_tbai`, `l10n_es_edi_tbai_multi_refund`, `l10n_es_edi_facturae_adm_centers`, `l10n_es_edi_facturae_invoice_period`, `l10n_dk_audit_trail`, `l10n_de_audit_trail` | localisation reshuffles |

## 7. New CE modules (80 total) — the ones you may want to depend on

```
certificate            cloud_storage (+ azure/google/migration)   html_editor
auth_passkey           marketing_card                            event_product
project_stock (+ account/sale/mrp/landed_costs/purchase variants) stock_fleet
purchase_repair        website_project                           website_sale_collect
hr_homeworking_calendar  hr_calendar   project_hr_skills          test_import_export
```

`certificate` replaces the per-country certificate models; `html_editor` replaces
the old editor plumbing (see `views-list.md §7`); `cloud_storage*` is a new
attachment-storage family.
