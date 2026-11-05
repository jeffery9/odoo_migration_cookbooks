---
name: odoo_18_to_19_migration
description: Migrates custom Odoo 18.0 addons to 19.0 (CE and EE). Use when the user asks to upgrade/migrate modules from 18 to 19, fix 19.0 breakages (stock.valuation.layer removed and valuation moved onto stock.move, _sql_constraints silently no longer creating constraints, res.groups category_id→privilege_id and users→user_ids, res.users.groups_id→group_ids, uom.category removed and uom.uom.factor changing meaning, hr.contract→hr.version, procurement.group and its group_id chain removed, product.packaging removed, membership app removed, stock.move.name removed, web_editor split into html_editor/html_builder, kanban-box compatibility branch dropped, odoo/models.py becoming a package, _cr/_uid/_context and @api.returns removed, read_group deprecated, Domain class added), run or extend odoo-bin upgrade_code codemods, write migrations/19.0 data migrations, or validate a migrated addon. Also use when reviewing migration diffs or grepping for leftover 18-only APIs.
version: 19.1.0
author: Independent (companion to the Odoo Migration Cookbook)
category: migration
odoo_versions: ["18.0", "19.0"]
tags: [odoo, migration, upgrade, orm, constraints, security, uom, inventory, valuation, views, owl, codemod, upgrade_code]
---

# Odoo 18 → 19 Migration

## Goal

Take an 18.0 custom addon (or a whole addons tree) to 19.0 with no leftover 18-only API, using automated codemods first and verified manual mappings second — plus the data migrations that no codemod can write.

> **Scope discipline.** This skill covers the **18.0 → 19.0** jump only. Two failure modes are common and both are caught here:
> 1. Writing an item that already happened (17→18) or has not happened yet (19→20) into the 18→19 plan.
> 2. Writing a *deprecation* as a *removal*, or a *merge* as a *removal*, and therefore deleting working code.
>
> Everything in `references/` was checked against local CE/EE `18.0` and `19.0` branches with concrete line numbers. If a claim is not source-located it is marked `[verify]`; Enterprise-only items are `[EE-verify]`. Never present either as confirmed.

## The ten things that actually break (ranked by blast radius)

| # | Break | Why it hurts |
|---|---|---|
| 1 | `stock.valuation.layer` gone; valuation fields move onto `stock.move` | Every cost report, `_create_valuation_layer` override and `stock_valuation_layer_ids` read dies. Needs a data migration. |
| 2 | `_sql_constraints` silently stops working | 19.0 **warns only** and creates no constraint. Install succeeds, tests pass, the unique index is simply absent until dirty data arrives. |
| 3 | `res.groups` reworked into privilege | `category_id` deleted, `users`→`user_ids`, `res.users.groups_id`→`group_ids`. Group XML fails loudly; member assignment fails quietly. |
| 4 | `uom` rewritten as a tree | `uom.category` gone; `uom.uom.factor` **keeps its name and type but changes meaning** (category ratio → recursive absolute quantity). Numbers go wrong with no error. |
| 5 | `web_editor` module gone | `depends: ['web_editor']` fails to install; asset references 404 into a blank UI. |
| 6 | `procurement.group` and the whole `group_id` chain | Model plus `stock.move.group_id` / `stock.picking.group_id` / `sale.order.procurement_group_id`. `stock.reference` is **not** a successor. |
| 7 | `hr.contract` → `hr.version` | Takes 6 CE and 9 EE modules with it; every `_inherit = 'hr.contract'` must be rewritten. |
| 8 | `membership` app removed | The only whole business app dropped in this jump (with `website_membership`). |
| 9 | `sale.order.option` / `sale.order.cancel` removed | Optional-line feature and the cancel wizard. |
| 10 | Framework internals: `odoo/models.py` becomes a package, `_cr`/`_uid`/`_context` and `@api.returns` removed | `AttributeError`/`ImportError` at load or first call, not at install. |

## Explicitly NOT 18→19 (do not "fix" these)

| Item | Real version | Evidence |
|---|---|---|
| Owl 2 → Owl 3 | **20.0** | `addons/web/static/lib/owl/owl.js` has the **same sha256** in 18.0 and 19.0 (`284adc93…4b4e`); 20.0 ships a bundled build |
| Python 3.11+/3.12 | **20.0** | both 18.0 and 19.0 have `MIN_PY_VERSION = (3, 10)` |
| `security/ir.model.access.csv` → `ir.access.csv` | **19.4 / 19→20** | 19.0 has 224 `ir.model.access.csv`, 0 `ir.access.csv` |
| `odoo/osv` removal | **20.0** | 19.0 still has `odoo/osv/expression.py` |
| `mail.thread.cc` removal, `res.partner.company_type` removal | **20.0** | both still present in 19.0 |
| `stock.move.product_uom` → `uom_id` | **19→20** | 19.0 still declares `product_uom` |
| `t-esc` → `t-out` | **deprecated since 15.0, never removed** | 19.0 `ir_qweb.py:2491` still only warns |
| `group_operator` → `aggregator` | **17.2** | 18.0 already uses `aggregator` |
| `account.move.line.tax_id`→`tax_ids`, `product_uom`→`product_uom_id`, `res.city.zip`→`zipcode` | **earlier pairs** | all already changed in 18.0 |
| `check_access_rights` / `check_access_rule` removal | **not in 19** | 19.0 `orm/models.py:4167` still ships them, deprecated |
| `tree` → `list` views | **17→18** | 18.0 already uses `<list>` |
| `to_check` → `checked` | **17→18** | 19.0 field is `checked` |

When you are tempted to add a row here, grep the 19.0 tree first. Half of the 18→19 write-ups circulating online are 19→20 content.

## Workflow

1. **Triage** — `python3 scripts/scan_addon.py /path/to/addons` (`--json` for machines, `--addon NAME` to narrow, `--quiet` for the summary only; exit code 1 = findings).
2. **Codemod** — from a **19.0** installation, on a clean git branch:
   `odoo-bin upgrade_code --from 18.0 --addons-path /path/to/addons --dry-run`, then the real run, then review `git diff` file by file.
   There is **no `-m`**; scope with `--glob "my_module/**/*"`. Exit code is 1 whenever a file was rewritten — that is not a failure.
3. **Manual mappings** — one reference per domain:
   | Domain | Reference |
   |---|---|
   | Package layout, imports, `Domain`, `_cr` family, `read_group`, field access | `references/runtime-and-orm.md` |
   | `_sql_constraints` → table objects, field attributes | `references/constraints-and-fields.md` |
   | `res.groups` privilege, ACL red line | `references/security-groups.md` |
   | `uom` tree, packaging, product fields | `references/uom-and-product.md` |
   | Valuation, `procurement.group`, picking/move fields | `references/inventory-valuation.md` |
   | Account, HR, sales, membership, mail, `res.partner` | `references/business-models.md` |
   | Owl red line, `web_editor` split, `kanban-box`, `target='inline'` | `references/views-frontend.md` |
   | Routes `jsonrpc`, `authenticate`, binary/report | `references/http-auth-binary.md` |
   | Module/model/field maps + symptom index | `references/modules-mapping.md` |
   | Codemod usage, real script inventory, `migrations/19.0/` | `references/upgrade-code.md` |

4. **Data migrations** — `migrations/19.0/` with at least three: valuation, permission groups, units. **No vendor script exists for any of them.**
5. **Validate** — re-scan for 0; `odoo-bin -u <module> --test-tags /<module>`; `--dev=all` and clear every `DeprecationWarning`; fix the loudest last (view validation errors, then domain `TypeError`s).
6. **Report** — per addon: codemod changes, manual edits with the reference anchor, remaining `[verify]`/`[EE-verify]`, test status.

## Model changes (source-verified)

| 18.0 | 19.0 | Nature |
|---|---|---|
| `stock.valuation.layer` | gone; fields on `stock.move` (`value`, `remaining_qty`, `remaining_value`, `standard_price`, `is_in/out/dropship/valued`) | model removed, semantics moved |
| `product.value` | **new** | manual revaluation history (`stock_account/models/product_value.py:17`) |
| `procurement.group` | removed | `stock.move.group_id`, `stock.picking.group_id`, `sale.order.procurement_group_id` go too |
| `stock.reference` | **new** | document reference chain — **not** a `procurement.group` replacement |
| `stock.quant.package` | `stock.package` | rename (`stock/models/stock_package.py:18`) |
| `stock.package_level` | removed | `stock.move.package_ids` takes over |
| `stock.package.history` | **new** | — |
| `stock.move.name` | removed | `description_picking` (compute + inverse, `stock_move.py:52`) |
| `stock.picking.date` | removed | `scheduled_date:595` / `date_deadline:599` |
| `uom.category` | removed | `uom.uom` became a tree (`_parent_name = 'relative_uom_id'`, `_parent_store`) |
| `uom.uom.factor` | `factor` | **same name, different meaning** — now recursive absolute quantity |
| `uom.uom.factor_inv` / `uom_type` / `ratio` | removed | `relative_factor` / `relative_uom_id` / `parent_path` |
| `product.packaging` | removed | `product.template.packaging_ids` goes too; `packaging_uom_id` on moves |
| `res.groups.category_id` | `privilege_id` → **new** `res.groups.privilege` | two-level privilege hierarchy |
| `res.groups.users` | `user_ids` | rename |
| `res.groups.trans_implied_ids` | `all_implied_ids` (`recursive=True`) | rename |
| `res.users.groups_id` | `group_ids` (+ `all_group_ids`) | **18→19, not 19→20** |
| `res.partner.mobile` / `shortcut` / `title` | removed | `res.partner.title` model also gone |
| `hr.contract` / `hr.contract.history` | `hr.version` | `hr_contract` module merged into `hr` |
| `hr.candidate` / `.skill` | `hr.applicant` | old name restored |
| `hr.expense.sheet` | removed | approval state on `hr.expense` rows |
| `sale.order.option` / `sale.order.cancel` | removed | optional lines and the cancel wizard |
| `account.fiscal.position.tax` | removed | `account.tax.original_tax_ids` / `replacing_tax_ids` / `fiscal_position_ids` |
| `membership.*` | removed | whole app, with `website_membership` |
| `mail.resend.*` / `sms.resend.*` | removed | `[verify]` official retry entry point |
| `project.role`, `project.template.create.wizard` | **new** | — |

`res.groups` never had a `groups_id` field in either version — a `groups_id → group_ids` row for `res.groups` is fiction; the rename is on `res.users`.

Cross-version model index: `Core_Models_Changelog.md`. Per-row provenance: cookbook appendix A.

## Hard rules

- **`_sql_constraints` gets no error and no constraint.** Only a `_logger.warning` (`odoo/orm/model_classes.py:159-165`). Rewrite to per-attribute `models.Constraint('SQL', 'message')`; the attribute name is the constraint name. Same for the older `_constraints` list.
- **Never touch the ACL file format here.** 18→19 keeps `security/ir.model.access.csv` and `perm_read/perm_write/perm_create/perm_unlink`. Do not apply the 19→20 `ir.access.csv` + `operation` conversion.
- **`res.groups.category_id` is deleted, not renamed.** Create a `res.groups.privilege` record carrying `category_id`, then point the group at it via `privilege_id`. `ir.model.access.csv` group xmlids are unaffected.
- **`uom.uom.factor` must not be multiplied by hand.** Use `uom._compute_quantity(qty, target)` / `_compute_price`. Any surviving `qty * factor` is a latent numeric bug, not a style issue.
- **`procurement.group` has no successor.** Do not map it to `stock.reference`. Preserve history by exporting `group_id` mappings before the upgrade; rebuild aggregates on `origin` / `sale_line_id.order_id`.
- **`mrp`-style merges are merges.** When a model disappears into another one with a discriminator field, port the data; do not drop the relation.
- **Owl is byte-identical between 18.0 and 19.0.** Do not schedule JS rewrites for this step; they belong to 19→20. Only `kanban-box` → `card` (compatibility branch dropped) and `target='inline'` are real frontend items here.
- **`@api.returns` and `_cr`/`_uid`/`_context` are removals, not deprecations.** `AttributeError` at first call. `18.5-00-deprecated-properties` rewrites the three properties; `@api.returns` is manual.
- **`check_access_rights`, `check_access_rule`, `check_field_access_rights`, `toggle_active`, `read_group` are deprecated, not removed.** Migrating them is cleanup, not a break — do not schedule them as blockers.
- **Python stays 3.10+.** Do not plan a runtime upgrade for this step.
- **Only 9 codemod scripts exist in the 19.0 tree**, none named `19.x-*`. Anything you read about `19.1-00-t-call` / `19.4-00-ir-access` belongs to the Online branch or 19→20.
- Do not invent XML-IDs, method names or field names. Look them up in the 19.0 tree; keep unresolved EE items flagged.
- When a value comes from a clipped or secondary source, re-derive it from the source tree before committing.

## Two measurement disciplines (they changed past results)

1. **Model-set diffs need a leading boundary.** The `_name` regex must be `(^|[^A-Za-z0-9_])_name *= *(...)*['"]…['"]`, otherwise `comodel_name='account.account'` and `aa_name = 'aa.name'` count as model declarations and inflate the set by ~30.
2. **Field-level diffs need annotation tolerance and a model-level check.** 18.0+ uses `child_ids: Partner = fields.One2many(...)`, and models get split across files (`res_partner.py`, `hr_leave.py`), producing large batches of false "removed" fields. Always confirm at model level before writing a row.

Also: `.po` files name models that no longer exist. `i18n/*.po` is never evidence — grep `*.py`.
