---
name: odoo-19-to-20-migration
description: Migrates custom Odoo 19.0 addons to 20.0 (CE and EE). Use when the user asks to upgrade/migrate modules from 19 to 20, fix 20.0 breakages (ir.access.csv replacing ir.model.access.csv plus ir.rule, hr.leave.type merged into hr.work.entry.type, stock.scrap merged into stock.move is_scrap, account.group folded into account.account parent_id, res.bank merged into res.partner.bank, uom.uom.rounding removed, read_group signature shift, Owl 3 / t-call t-set hoisting, card view type, Material Symbols data-icon), run or extend odoo-bin upgrade_code codemods, or validate a migrated addon. Also use when reviewing migration diffs or grepping for leftover 19-only APIs (check_access_rights, toggle_active, _table_query, odoo.osv, pytz, ormcache_context, odoo.tools.Query, odoo.api.deprecated, group_operator).
version: 20.3.0
author: Independent (companion to the Odoo Migration Cookbook)
category: migration
odoo_versions: ["19.0", "20.0"]
tags: [odoo, migration, upgrade, orm, ir.access, security, views, owl3, icons, inventory, accounting, hr, codemod, upgrade_code]
---

# Odoo 19 → 20 Migration

## Goal

Take a 19.0 custom addon (or a whole addons tree) to 20.0 with no leftover
19-only API, using automated codemods first and verified manual mappings second.

## Sources (authoritative)

- `references/*.md` (11 files) — condensed, source-verified tables. Each cites
  `path:line` on the 19.0 / 20.0 branches and opens with a `> Zone:` line
  (`CORE` / `CE` / `EE` / `CE+EE`) that mirrors the cookbook's three parts.
- Upstream trees: `odoo/odoo` and `odoo/odoo-enterprise` branches `19.0`, `20.0`.
  Read them with `git show "20.0:path"` / `git grep -n <pat> 20.0 -- <glob>`.
  In zsh always quote `"${ref}:addons/..."` — `$ref:addons` is parsed as the `${ref:a}`
  modifier plus `ddons`.
- Bundled codemods: `odoo/upgrade_code/` + `odoo-bin upgrade_code`
  (`references/upgrade-code.md`).
- Items tagged `[EE-verify]` are Enterprise-only: re-check against the matching
  Enterprise 20.0 tree before deployment; never present them as verified.

## The ten things that actually break

Ranked by "module installs but the feature is dead / crashes". Everything else is
homework, not a blocker.

| # | Break | Symptom | Reference |
|---|---|---|---|
| 1 | `ir.model.access` + `ir.rule` deleted, merged into `ir.access`; file is `security/ir.access.csv` | install-time `KeyError`/`Invalid model name 'ir.rule'`; empty `group_id` silently flips a grant into a restriction | `security-groups.md` |
| 2 | `hr.leave.type` deleted → `hr.work.entry.type` | `KeyError: 'hr.leave.type'`; `holiday_status_id` chain dead | `hr-and-payroll.md` |
| 3 | `hr.work.entry` deleted → `hr.time.rule` (intervals computed, not materialised) | work-entry writers have no hook | `hr-and-payroll.md` |
| 4 | `stock.scrap` deleted → `stock.move.is_scrap` | scrap menus/reports dead; `scrap_id` FK gone | `inventory-uom.md` |
| 5 | `stock.move.product_uom` → `uom_id` | silent `None` from `vals.get(...)`; wrong quantities | `inventory-uom.md` |
| 6 | `uom.uom.rounding` deleted | `AttributeError`; rounding falls back to Product Unit precision | `inventory-uom.md` |
| 7 | `account.group` deleted → `account.account.parent_id` | account group tree gone | `account-banking.md` |
| 8 | `account.move.checked` → `review_state` (boolean → Selection) | review queues permanently empty | `account-banking.md` |
| 9 | `read_group` positional shift (`fields` → `groupby`) | **no error**, wrong grouping/aggregation | `runtime-and-orm.md` |
| 10 | Owl 2.8.4 → 3.0.0 (`t-set` must be hoisted above `t-call`) | blank sub-templates; no error | `views-frontend.md` |

Two platform-level gates that must be satisfied before any of the above matters:
**Python 3.12–3.14** and **PostgreSQL ≥ 16** (`odoo/release.py`).

## Explicitly NOT 19→20

Do not report these as 19→20 findings; each has been disproved against the source.
Full table with evidence: cookbook §0.4.

`<tree>`→`<list>` (17.5) · `_sql_constraints`→`models.Constraint` (18.1, and **still
warn-only in 20.0**) · `type='json'`→`jsonrpc` (deprecated in **19.0**, **still
working in 20.0**) · `Domain` / `from odoo import Domain` (19.0) ·
`check_access`/`has_access` (19.0) · `_name_search`→`_rec_names_search` (19.0) ·
`_read_group_stage_ids` dropping `order` (18→19) · `_render_qweb_pdf` param rename
(earlier than 19.0) · `res.users.groups_id`→`group_ids` (18→19) · `hr.contract`→
`hr.version`, `hr.expense.sheet`→`hr.expense`, `stock.quant.package`→`stock.package`
(18→19) · `account.analytic.account.group_id`→`plan_id` (15→16) · `crossovered.budget`
→`budget.analytic` (17→18) · `note.note`→`project.task` (never existed) ·
`project.task.user_id`→`user_ids` (false, `user_ids` since 16.0) ·
`sale.order.state='done'` (already absent in 19.0) · `stock.move.name` (18→19) ·
`res.groups` privilege refactor (19.0) · ORM package split (19.0).

Conversely, **Owl 2→3 IS 19→20** — `owl.js` sha256 is identical across 17/18/19
(`284adc93…`, v2.8.4) and changes in 20.0 (`7bda4f7b…`, v3.0.0).

## Deprecation ≠ removal

Three items look alike and behave differently in 20.0. Always check the 20.0 tree.

| Pattern | 19.0 | 20.0 |
|---|---|---|
| `group_operator=` | warning + rename to `aggregator` | **hard fail** |
| `_sql_constraints` | warning, no constraint built | warning, **still no constraint** |
| `type='json'` | warning, treated as `jsonrpc` | **still accepted** |
| `from odoo.tools import ormcache` | works | works, with `DeprecationWarning` |
| `from odoo.tools import ormcache_context` | works | **ImportError** |

## Workflow

1. **Triage** — `python3 scripts/scan_addon.py /path/to/addons` (`--json` for machines,
   `--addon NAME` to narrow). Exit 1 = findings. Start with the `depends` hits on removed
   modules: those are install blockers, not lint. 66 rules, every one exercised by
   `--self-test`; calibrated on core (8 addons: 3152 findings on 19.0, 3 on 20.0 — and
   those 3 are genuine leftovers), so treat a hit as a lead, not as proof.
2. **Codemod first** — on a clean branch:
   `odoo-bin upgrade_code --from 19.0 --addons-path /path/to/addons --dry-run`, then the
   real run. Review `git diff` file by file. There is **no `-m`** flag; exit code 1 means
   files were rewritten.
3. **Manual mappings** — everything the scanner marks `manual`, plus every
   `WARNING`/`ERROR` line in the `19.4-00-ir-access` log:
   - security / `ir.access` → `security-groups.md`
   - runtime, imports, cache, `read_group`, removed methods → `runtime-and-orm.md`
   - constraints, banned model attributes, JSON field types → `constraints-and-fields.md`
   - stock / uom / product → `inventory-uom.md`
   - accounting / payments / banking → `account-banking.md`
   - HR / time off / payroll → `hr-and-payroll.md`
   - views / Owl 3 / icons → `views-frontend.md`
   - HTTP / binary / reports / mail → `http-auth-binary.md`
   - model & module inventories → `business-models.md`, `modules-mapping.md`
   - codemod usage → `upgrade-code.md`
4. **Validate** — re-run the scanner (expect 0), then
   `odoo-bin -u <module> --test-tags /<module>` in a 20.0 sandbox. Fix in this order:
   `ImportError` → `KeyError`/`Invalid model name` → `ValidationError` (`ir.access`
   domains) → view RNG validation → silent failures (last, they are the ones that ship).
5. **Report** — per addon: codemod changes, manual edits (with the reference anchor),
   remaining `[EE-verify]` items, test status.

## Model changes (core)

All source-verified against the 19.0/20.0 trees.

| 19.0 | 20.0 | Kind |
|---|---|---|
| `ir.model.access` + `ir.rule` | `ir.access` (one table, `operation` string, `domain` column) | MERGE |
| `hr.leave.type` | **`hr.work.entry.type`** | RENAME |
| `hr.work.entry` | `hr.time.rule` (rules slice intervals; nothing materialised) | REPLACE |
| `hr.attendance.overtime.{line,rule,ruleset}` | removed (premium pay on `_Iv.pp`) | REMOVE |
| `stock.scrap` | `stock.move` + `is_scrap=True` (+ `scrap_reason_tag_ids`) | MERGE |
| `stock.return.picking` | `stock.picking._create_return()` | BEHAVIOUR |
| `account.group` | `account.account.parent_id` + computed `parent_ids` | MERGE |
| `account.move.checked` | `account.move.review_state` (Selection, not a boolean) | REPLACE |
| `res.bank` | `res.partner.bank` (address flattened onto the account) | MERGE |
| `payment.provider` | **kept**; `state` → `is_live` + `is_published` | FIELD |
| `res.partner.company_registry` | `additional_identifiers` (Json) | FIELD |
| `res.partner.company_type` | removed → `is_company` | FIELD |
| `res.partner.is_vat` | `has_vat` | RENAME |
| `res.partner.peppol_eas`/`peppol_endpoint` | `routing_scheme`/`routing_identifier`/`routing_endpoint` | RENAME |
| `res.partner.bank.acc_number`/`acc_holder_name`/`acc_type`/`sanitized_acc_number` | `account_number`/`holder_name`/`account_type`/`sanitized_account_number` | RENAME |
| `res.partner.bank.bank_id` | removed (`bank_name` becomes stored) | REMOVE |
| `stock.move.product_uom` | `uom_id` | RENAME |
| `stock.move.location_final_id` | `forecasted_location_id` | RENAME |
| `uom.uom.rounding` | removed (Product Unit precision) | REMOVE |
| `product.template.expense_policy` | `reinvoice_policy` | RENAME |
| `ir.attachment.datas` | removed (`raw` since 17.0) | REMOVE |
| `website.base.unit` | `product.base.unit` | MOVE |
| `mail.thread.cc` | removed (folded into `mail.thread`) | REMOVE |
| `product.template.attribute.exclusion` | m2m `excluded_value_ids` | REMOVE |
| `utm.source.mixin` | removed | REMOVE |
| `ir.ui.view.type` | **`card` added** (`kanban` still exists) | NEW |
| `mrp.production.show_produce_all` | removed (`button_mark_done`) | REMOVE |
| EE `industry_fsm*` | **`planning_field_service*`** (Project app → Planning app; `project.task` → `planning.slot`) | MOVE |
| EE `hr.payslip.input.type` | folded into `hr.salary.rule` | MERGE |
| EE `account.asset` (`state='model'`) | `account.depreciation.model` | SPLIT |
| EE `esg_csrd*` / `ai_app` | `ai_esg` / `ai_*` family | MERGE |

Cross-version model index: `Core_Models_Changelog.md`.

## Hard rules

- Do not invent XML-IDs or method names. Look them up in the 20.0 tree, or use a
  mapping table that cites its source file. Unverifiable EE ids stay flagged, never
  silently "completed".
- `ir.model.access.csv` and `perm_*` columns are illegal in 20.0. The file is
  `security/ir.access.csv` with `id,name,model_id,group_id/id,operation,domain`;
  `operation` is one of `crud cru crd cud rud cr cu cd ru rd ud c r u d`; an empty
  `group_id` means **restriction**, not "everyone" — use `base.group_everyone`.
- Never grant to `base.group_public` in `ir.access.csv` (20.0 lint fails it).
- Never keep `type='json'` routes for web-client calls (deprecated, still works);
  external clients keep using JSON-2 `/json/2/<model>/<method>` — still present in 20.0.
- `read_group` argument order changed: always pass `groupby=` / `aggregates=` by keyword.
  Positional calls run silently and return wrong data.
- Icons must move off `fa-*` / `oi-<name>` classes to `data-icon`; there is no mechanical
  name mapping (`oi-arrow-right` → `east`).
- Owl 3: hoist every `t-set` consumed by a `t-call` above the call.
- Long xpaths/code in tables wrap instead of truncating: when you copy a value from a
  clipped source, verify it against the tree before committing.
- Measurement discipline: model sets need the non-identifier leading boundary
  `(^|[^A-Za-z0-9_])_name *= *…`, otherwise `comodel_name='x.y'` is counted as a model
  (inflates by ~30). Modules are counted by `__manifest__.py`.
