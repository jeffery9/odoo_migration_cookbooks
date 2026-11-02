# Module / model / field mapping (17 → 18)

> Zone: CE+EE

> Scope: **framework-level, cross-module** renames plus the module removals that
> break `depends`. Per-module field deltas for business apps are summarised in
> `business-models.md`; the full delta lives in OCA OpenUpgrade's
> `upgrade_analysis.txt`.

## 1. Framework-level rename table — CONFIRMED

| 17.0 | 18.0 | version | status |
|---|---|---|---|
| `<tree>` view type | `<list>` | 18.0 | removed from the enum, hard error |
| `tree_view_ref` (context) | `list_view_ref` | 18.0 | rename |
| `view_mode = 'tree,…'` | `'list,…'` | 18.0 | **silent** if missed |
| `def name_get` | `_compute_display_name` | 18.0 | removed + deprecation test |
| `def _name_search` | `def _search_display_name` | 18.0 | removed, silent |
| `check_access_rights()` | `check_access(op)` | 18.0 | **deprecated, still works** |
| `check_access_rule()` | `check_access(op)` | 18.0 | still present |
| `_filter_access_rules*()` | `_filtered_access(op)` | 18.0 | rename |
| `user_has_groups()` | `env.user.has_group()` / `has_groups()` | 18.0 | removed |
| `_check_recursion(parent=…)` | `_has_cycle(field_name=…)` | 18.0 | rename **+ inverted return** |
| field `group_operator=` | field `aggregator=` | 18.0 | deprecated, auto-mapped |
| domain `inselect` / `not inselect` | `in` + `Query`/`SQL` | 18.0 | removed (17.0 had 30 uses) |
| `ir.property` model | company-dependent field → jsonb column | 18.0 | model removed |
| `product.template.detailed_type` | `type` + `is_storable` | 18.0 | removed |
| `product.template.priority` | `is_favorite` (Boolean) | 18.0 | removed |
| `pos.combo` / `pos.combo.line` | `product.combo` / `product.combo.item` | 18.0 | moved to `product` |
| `mrp.document` | `product.document` + `attached_on_mrp` | 18.0 | merged |
| `mail.partner.device` | `res.device` (in `base`) | 18.0 | moved module |
| `mail.notification.web.push` | `mail.push` | 18.0 | rename |
| `mail.shortcode` | — | 18.0 | removed, no replacement |
| `account.move.to_check` | `account.move.checked` | 18.0 | **inverted** |
| `ir.cron.numbercall` / `doall` | `remaining` / `done` | 18.0 | removed |
| `@http.route(type='json')` | `type='jsonrpc'` | **18.1+** | **not** a 17→18 change |
| `copy_data` single dict | list of dicts | 18.0 | `[verify]` |
| `from odoo import Domain` | — | **18.1+** | absent in 18.0 |
| `models.Constraint` / `models.Index` | — | **18.1+** | absent in 18.0 |

## 2. Module `depends` changes — no renames, many mergers and removals

Unlike 18→19 there is **no framework module rename** (`web_editor` still exists in
18.0; `html_editor` is a *new* module it now depends on, not a rename). But a
number of modules are merged into their host or dropped, which breaks `depends`:

| 17.0 module | 18.0 |
|---|---|
| `account_lock` | merged into `account` |
| `account_audit_trail` | merged into `account` |
| `account_payment_term` | merged into `account` |
| `account_debit_note_sequence` | merged into `account` |
| `sale_product_configurator` | merged into `sale` |
| `pos_sale_product_configurator` | merged into `pos_sale` |
| `website_sale_product_configurator` | merged into `website_sale` |
| `stock_landed_costs_company` | merged into `stock_landed_costs` |
| `mrp_subonctracting_landed_costs` | merged |
| `spreadsheet_dashboard_purchase*` | merged |
| `website_twitter` / `website_form_project` / `website_sale_picking` | merged |
| `im_livechat_mail_bot` | merged into `im_livechat` |
| `l10n_fr_fec` | merged (FEC export moved) |
| `pos_mercury` | removed |
| `payment_alipay` / `payment_ogone` / `payment_payulatam` / `payment_payumoney` / `payment_sips` | removed |
| `test_impex` / `test_xlsx_export` / `test_base_import` | merged into `test_import_export` |
| EE: `account_consolidation`, `sale_ebay`, `data_merge`, `account_taxcloud` family, `account_bacs`, `account_sepa` | removed |

Full lists: `payment-modules.md §6–7` (CE) and `business-models.md §13` (EE).

## 3. Data-model renames — see OpenUpgrade

`account.*` / `stock.*` / `hr.*` per-field renames are module-specific. The ones
that bite hardest (and their exact source anchors) are in `business-models.md`;
everything else comes from OCA OpenUpgrade's `upgrade_analysis.txt`.

## 4. Symptom → fix index

| 18.0 symptom | likely cause | anchor |
|---|---|---|
| `ValueError: Wrong value for ir.ui.view.type: 'tree'` | `<tree>` not renamed | `views-list.md` §1 |
| window action opens the default list view instead of yours | `view_mode` still `tree` | `views-list.md` §2 |
| inherited view changes silently stop applying | XPath `//tree` | `views-list.md` §2 |
| `TypeError` / missing method on `name_get` | `name_get` removed | `orm-api.md` §1 |
| `--test-tags /base:TestModelDeprecations` fails | leftover `name_get` / `view_init` / `_needaction` / `_sql` / `_execute_sql` | `orm-api.md` §1.1 |
| name search returns unfiltered results | `_name_search` no longer called | `orm-api.md` §2 |
| `AttributeError: user_has_groups` | removed in 18.0 | `orm-api.md` §3 |
| `DeprecationWarning: check_access_rights()` | deprecated, use `check_access` | `orm-api.md` §3 |
| `DeprecationWarning: group_operator` | deprecated, use `aggregator` | `orm-api.md` §5 |
| domain raises on `inselect` | operator removed | `orm-api.md` §6 |
| company-dependent values all empty after upgrade | `ir.property` data not migrated to jsonb | `ir-property-jsonb.md` §4 |
| `ValueError: No model model_ir_property` | ACL/rule still pointing at `ir.property` | `security.md` §4 |
| `AttributeError: detailed_type` | removed in 18.0 | `business-models.md` §1 |
| "storable" checks always false | `is_storable` replaces `detailed_type == 'product'` | `business-models.md` §1 |
| `AttributeError: priority` on product | renamed `is_favorite` | `business-models.md` §1 |
| `ValueError: No model pos.combo` | moved to `product.combo` | `business-models.md` §2 |
| `ValueError: No model mrp.document` | merged into `product.document` | `business-models.md` §3 |
| cron runs once then stops | `numbercall` removed → `remaining` | `business-models.md` §6 |
| "To check" filter returns inverted results | `to_check` → `checked` is inverted | `business-models.md` §7 |
| `ValueError: No model crossovered.budget` (EE) | budget family rewritten | `business-models.md` §11 |
| Documents tree is flat (EE) | `documents.folder` → `documents.document(type='folder')` | `business-models.md` §12 |
| `KeyError` on `payment.provider.show_credentials_page` | 9 `show_*` fields removed | `payment-modules.md` §2 |
| `AttributeError: callback_model_id` on transaction | `callback_*` removed | `payment-modules.md` §3 |
| module install fails: dependency `account_lock` not found | merged into `account` | §2 above |
| `kanban-box` deprecation warning | use `t-name="card"` | `views-list.md` §5 |
