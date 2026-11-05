---
name: odoo-17-to-18-migration
description: Migrates custom Odoo 17.0 addons to 18.0 (CE and EE). Use when the user asks to upgrade/migrate modules from 17 to 18, or to fix 18.0 breaking changes: ir.property removed and company-dependent fields stored as jsonb, <tree> view type removed (tree→list), name_get removed (enforced by a deprecation test), _name_search→_search_display_name, user_has_groups removed, _check_recursion→_has_cycle, group_operator→aggregator, inselect removed, ir.cron numbercall/doall removed, product.template.detailed_type removed (+is_storable, type combo), pos.combo→product.combo, mrp.document→product.document, mail.partner.device→res.device, mail.push, account.move to_check→checked (inverted), payment provider modules removed (alipay/ogone/payulatam/payumoney/sips), account_lock+account_audit_trail merged into account, EE budget family rewritten to budget.analytic, documents.folder→documents.document. Also runs/extends odoo-bin upgrade_code codemods (17.5-01-tree-to-list), validates a migrated addon, or reviews a migration diff.
version: 18.1.0
author: Independent (companion to the Odoo Migration Cookbook I & II)
category: migration
odoo_versions: ["17.0", "18.0"]
tags: [odoo, migration, upgrade, orm, views, list, ir.property, jsonb, security, api, codemod, upgrade_code, enterprise]
---

# Odoo 17 → 18 Migration

## Goal

Take a 17.0 custom addon (or a whole addons tree) to 18.0 with no leftover
17-only API and no silently degraded behaviour, using the single bundled codemod
(`tree`→`list`) first and source-verified manual mappings second.

> **Scope note.** This skill covers **17.0 → 18.0** only. The 18→19 skill handles
> the next step (OWL 3, ORM package split, `res.groups` privilege model,
> `ir.access.csv`, `web_editor` split into `html_builder`). Items that changed
> *inside* the 17.x line but are new relative to 17.0 (`aggregator`) are marked as
> such — never presented as brand-new in 18.

## The ten things that actually break (ranked by blast radius)

1. **`ir.property` deleted** — company-dependent fields now live in a `jsonb`
   column on the model's own table, keyed by company id. Storage-level change:
   code mostly survives, **data does not** (`references/ir-property-jsonb.md`).
2. **`<tree>` → `<list>`** — the view type is gone from the enum and is derived
   from the arch root tag, so `<tree>` raises at install. Miss `view_mode` and it
   fails *silently* (`references/views-list.md`).
3. **`name_get` removed** and a deprecation test fails the build if any model
   still defines it. Same test also bans `view_init`, `_needaction`, `_sql`,
   `_execute_sql` (`references/orm-api.md` §1).
4. **EE budget family rewritten** — `crossovered.budget` → `budget.analytic`,
   semantics move from account-based to analytic-plan-based
   (`references/business-models.md` §11).
5. **Product type refactor** — `detailed_type` gone, `is_storable` split into
   `stock`, new `type='combo'`, `priority` → `is_favorite`
   (`references/business-models.md` §1).
6. **`ir.cron.numbercall` / `doall` removed** → `remaining` / `done`
   (`references/business-models.md` §6).
7. **`_name_search` / `user_has_groups` / `_check_recursion` removed** — the first
   two degrade silently (`references/orm-api.md` §2–4).
8. **`account_lock` + `account_audit_trail` merged into `account`** — manifest
   break (`references/business-models.md` §10).
9. **Five payment provider modules dropped** (alipay, ogone, payulatam,
   payumoney, sips) (`references/payment-modules.md` §1).
10. **EE `documents.folder` → `documents.document(type='folder')`**
    (`references/business-models.md` §12).

## Sources (authoritative)

Everything here was re-verified on 2026-11-01 against local git checkouts:
CE `/Volumes/ssd-1tb/_repos/odoo` (branches `17.0`, `18.0`) and
EE `/Volumes/ssd-1tb/_repos/odoo-enterprise` (same). Each table cites
`file:line`. Community guides (OCA `maintainer-tools`, ODIWARE, Cybrosys,
DeployMonkey) were used only as a checklist of *claims to test*, never as support.

Two measurement rules that matter:

- Model-set diffs must anchor `_name` so it is not preceded by an identifier
  character — otherwise `comodel_name='account.account'` and
  `aa_name = 'aa.name'` are counted as model declarations (they inflate counts by
  ~30).
- Field diffs must be model-level. 18.0 splits files and adds PEP 484
  annotations (`child_ids: Partner = fields.One2many(...)`), so naive `^    name =
  fields.` line diffs produce dozens of phantom removals.

Tags: `[verify]` = not line-verified, confirm in your own tree. `[EE-verify]` =
Enterprise-only, re-check against your EE 18.0 checkout.

## Workflow

1. **Snapshot the data that cannot be regenerated** — `ir_property`
   (`CREATE TABLE ir_property_backup AS SELECT * FROM ir_property`), plus budget
   and documents tables if EE.
2. **Triage** — `python3 scripts/scan_addon.py /path/to/addons` (`--json`,
   `--addon NAME`). The report groups by file with line numbers, the 18.0
   replacement, and whether the bundled codemod covers it (only `tree`→`list`
   is auto).
3. **Codemod** — from an **18.0** install, on a clean branch:
   `odoo-bin upgrade_code --from 17.0 --addons-path … --dry-run` then the real
   run. 17→18 ships exactly **one** real codemod (`17.5-01-tree-to-list`).
4. **Close the codemod gaps** — Python `{'type': 'tree'}` dicts, `view_mode`
   strings inside data files, and existing `ir.ui.view` rows are not covered.
5. **Manual mappings**, in this order:
   - storage → `references/ir-property-jsonb.md`
   - views → `references/views-list.md`
   - ORM/API → `references/orm-api.md`
   - business models (product/stock/mrp/cron/accounting/EE) →
     `references/business-models.md`
   - payments + module merges → `references/payment-modules.md`
   - HTTP/mail/devices → `references/http-rpc-mail.md`
   - module & field maps + symptom index → `references/modules-mapping.md`
   - ACL rows for renamed models → `references/security.md`
   - codemod usage + the five data migrations → `references/upgrade-code.md`
6. **Validate** — re-run the scanner (expect 0), then
   `odoo-bin -u MODULE --test-tags /MODULE`, **plus** the deprecation tag:
   `--test-tags /base:TestModelDeprecations,deprecation`. Start with `--dev=all`
   and clear `group_operator`, `kanban-box` and `check_access_rights` warnings.
7. **Report** — per addon: codemod changes, manual edits with the reference
   anchor used, data migrations written, remaining `[verify]` / `[EE-verify]`,
   test status.

## Hard rules

- **Do not "upgrade" things that this step did not change.** All of these are
  *not* 17→18: `colors=` → `decoration-*` (list colouring has been
  `decoration-*` for years; `colors=` survives only on `<progressbar>`),
  `fields_view_get` → `get_views` (gone before 17.0), `column_invisible`
  (present in 17.0), `attrs`/`states` rejection (that is 16→17),
  `type='json'` → `jsonrpc` (18.1+), `models.Constraint` / `models.Index` /
  `from odoo import Domain` (18.1+), ORM package split (18→19), OWL 3 (18→19).
- **OWL did not change.** `addons/web/static/lib/owl/owl.js` is byte-identical in
  17.0 and 18.0 (same sha256), and jQuery is still bundled — it merely moved into
  its own `web.assets_jquery` bundle. Do not rewrite components for an "OWL
  upgrade".
- **`check_access_rights` / `check_access_rule` still exist in 18.0** — they warn
  and delegate. Do not tell users these raise `AttributeError`. `user_has_groups`
  *is* gone.
- **`group_operator` still works** — it warns and is mapped onto `aggregator`.
  Rename for cleanliness, not because it breaks.
- **`mrp.document` was merged, not dropped** — into `product.document` with an
  `attached_on_mrp` selection. Do not tell users to re-attach to
  `ir.attachment`.
- **Security file and `res.groups` are unchanged in 17→18.** Keep
  `security/ir.model.access.csv` with `perm_*` columns; do not apply the 20.0
  `ir.access.csv` conversion. `res.groups.category_id` still exists.
- **`html_editor` is new, `web_editor` still exists** and now depends on it. Do
  not repoint `web_editor` in `depends` (that is 18→19).
- **Python floor is unchanged** at 3.10 (`18.0 odoo/__init__.py:19-20`,
  `MIN_PY_VERSION = (3, 10)`, `MAX_PY_VERSION = (3, 14)`).
- **Never infer model existence from `.po` files.** 18.0
  `account_budget/i18n/*.po` still mentions `crossovered_budget`; the model is
  gone. `git grep` the `*.py` sources.
- Do not invent XML-IDs or method names. Unverifiable items stay flagged as
  `[verify]`, never silently "completed".

## Model changes (verified, one line each)

| Change | 17.0 | 18.0 | Action |
|---|---|---|---|
| `ir.property` | model | **removed** | company-dependent fields → jsonb column; migrate data |
| `<tree>` view type | enum value | **removed** | `<list>`, plus `view_mode` / XPath / `*_view_ref` |
| `name_get` | method | **removed** | `_compute_display_name` |
| `_name_search` | method | **removed** | `_search_display_name` |
| `user_has_groups` | method | **removed** | `env.user.has_group()` / `has_groups()` |
| `_check_recursion` | method | renamed `_has_cycle` | **return value inverted** |
| `group_operator` | field attr | deprecated → `aggregator` | rename, still works |
| `inselect` domain op | present (30 uses) | **removed** | `in` + `Query`/`SQL` |
| `product.template.detailed_type` | field | **removed** | `type` + `is_storable` |
| `product.template.priority` | Selection | → `is_favorite` Boolean | data `'1'`→`True` |
| `pos.combo` / `pos.combo.line` | POS models | → `product.combo` / `.item` | tables + model move |
| `mrp.document` | model | → `product.document` + `attached_on_mrp` | merge via `ir_attachment_id` |
| `stock.assign.serial` | wizard | **removed** | enter serials on `stock.move.line` |
| `ir.cron.numbercall` / `doall` | fields | **removed** | `remaining` / `done` |
| `account.move.to_check` | Boolean | → `checked` | **invert the logic** |
| `mail.partner.device` | `mail` model | → `res.device` in `base` | + `res.device.log` |
| `mail.notification.web.push` | model | → `mail.push` | rename |
| `mail.shortcode` | model | **removed** | no replacement |
| `account_lock` / `account_audit_trail` | modules | merged into `account` | drop the `depends` |
| `crossovered.budget` family (EE) | 3 models | → `budget.analytic` / `budget.line` / `budget.report` / `budget.split.wizard` | redesign, not rename |
| `documents.folder` (EE) | model | → `documents.document(type='folder')` | self-parent `folder_id` |
| `account_consolidation`, `sale_ebay`, `data_merge`, taxcloud family (EE) | modules | **removed** | evaluate alternatives |

Cross-version model index: `Core_Models_Changelog.md`.
Version-scope red lines: `Odoo_Version_Knowledge.md`.
