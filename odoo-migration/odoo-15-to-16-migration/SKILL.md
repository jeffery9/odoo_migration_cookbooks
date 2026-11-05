---
name: odoo-15-to-16-migration
description: Migrates custom Odoo 15.0 addons to 16.0 (CE and EE). Use when the user asks to upgrade/migrate modules from 15 to 16, or fix 16.0 hard breaks — payment.acquirer->payment.provider (+ acquirer_id/provider_reference/_handle_feedback_data, payment_test->payment_demo, payment_transfer->payment_custom), coupon->loyalty (+ gift.card->loyalty.card, discount fields moving program->reward), accounting report engine rewrite (account.financial.html.report/account.tax.report removed -> account.report + *.report.handler), analytic tags removal (analytic_tag_ids -> analytic_distribution Json, account.analytic.group->plan), stock.production.lot->stock.lot, stock.location.route->stock.route, mail.channel.partner->mail.channel.member, ir_translation table removed (get_field_translations/update_field_translations), tax_totals_json->tax_totals (Binary), get_access_action->_get_access_action, fields_view_get->get_view, EE sale.subscription->sale.order family, calendar.appointment->appointment. Also use when reviewing 15-to-16 migration diffs or grepping for leftover 15-only APIs. Note 16.0 has NO upgrade_code codemod (it ships in 18.0) — all fixes are manual; DB renames are handled by OpenUpgrade. Do NOT flag api.multi (removed in 13.0), track_visibility (removed in 19.0), t-raw (never removed) or group_expand (already in 15.0) as 15->16 items.
version: 16.1.0
author: Independent (companion to the Odoo Migration Cookbook series)
category: migration
odoo_versions: ["15.0", "16.0"]
tags: [odoo, migration, upgrade, payment, loyalty, account-report, analytic, models, orm, ir_translation, subscription, appointment]
---

# Odoo 15 → 16 Migration

## Goal

Take a 15.0 custom addon (or a whole addons tree) to 16.0 with no leftover
15-only API, using **source-verified manual mappings** (there is **no**
`upgrade_code` codemod for 15→16 — the tool ships in 18.0). Database-level
renames (models/fields/modules, `ir_translation`→jsonb, module merges) are
applied by **OpenUpgrade** / the official upgrade service; this skill covers the
**code-level** work a custom module must do — including two blocks that have
**no automated path at all**: the accounting report engine rewrite and the EE
subscription rewrite.

> **Scope note.** This skill covers the **15.0 → 16.0** jump only. The 16→17
> skill (`odoo-16-to-17-migration/`) handles the next step (attrs/states hard-rejected,
> get_resource_path→file_path, Python ≥3.10). Many items that changed *after*
> 16.0 are listed here ONLY to mark them out of scope — see the red lines below.

## What actually breaks in 16.0 (ranked by blast radius)

1. **Accounting report engine rewrite** — 15.0 EE's `account.financial.html.report`
   family plus ~30 standalone report models are gone; 16.0 has `account.report` +
   `account.report.line` + `*.report.handler`. XML financial reports cannot be
   "renamed", only rewritten. → `references/account-analytic-reports.md`
2. **Analytic de-tagging** — `account.analytic.tag` removed, `analytic_tag_ids`
   gone, replaced by `analytic_distribution` (**`fields.Json`**). Data-shape
   change; silent if missed. → `references/account-analytic-reports.md`
3. **Payment + loyalty renames** — mechanical, but fields moved between models. →
   `references/payment-loyalty.md`
4. **EE subscription rewrite** — `sale.subscription` family (11 models) removed;
   16.0 uses CE `sale.order` + `sale.order.template`. → `references/ee-sales-service.md`
5. **Translation storage** — `ir.translation` table removed → jsonb columns;
   use `get_field_translations` / `update_field_translations`. → `references/models-mapping.md`

## Sources (authoritative)

- **Local source repos are the fact base**: CE `/Volumes/ssd-1tb/_repos/odoo`
  (branches `15.0`/`16.0`) and EE `/Volumes/ssd-1tb/_repos/odoo-enterprise`.
  Measured: 1479 → 1647 models (CE+EE merged), CE modules 465→517, EE 379→466.
- `references/*.md` — condensed, source-verified tables. Each table cites the
  file+line it was taken from.
- Community sources (OCA maintainer-tools 16.0 list, OCU diff stats, oejia
  《Odoo 16 关键变化》, DeployMonkey) are **secondary**; where they disagree with
  source, source wins — the disproved claims are listed in
  `references/orm-api.md` §"Disproved folklore".
- Items tagged **[EE-verify]** are Enterprise-only: re-check against EE 16.0.
  Items tagged **[verify]** come from a single community source.

## Workflow

1. **DB migration** — run OpenUpgrade (community) or the official upgrade service
   (Enterprise) on a copy of the v15 database. This auto-renames models/fields/
   modules and migrates `ir_translation`→jsonb.
2. **Triage** — `python3 scripts/scan_addon.py /path/to/addons` (`--json` for
   machines, `--addon NAME` to narrow). Every finding is `manual`.
3. **Fix the silent-failure four first** (they raise no exception):
   `tax_totals_json`, `get_access_action`, `fields_view_get`, `analytic_tag_ids`.
   Then the loud breaks (payment / loyalty / model renames / translation).
4. **Rewrite what has no automated path** — accounting reports (ch. 2) and EE
   subscriptions (ch. 6). Budget real time for these two.
5. **Manual mappings by reference file**:
   - payment + coupon→loyalty → `references/payment-loyalty.md`
   - accounting reports + analytic → `references/account-analytic-reports.md`
   - EE subscription / appointment / rental pricing → `references/ee-sales-service.md`
   - other model/module renames + `ir_translation` → `references/models-mapping.md`
   - ORM & Python API → `references/orm-api.md`
   - views / QWeb (unchanged in 16) → `references/views-qweb.md`
   - security file & `res.groups` (unchanged) → `references/security.md`
   - codemod status & `migrations/16.0/` scripts → `references/upgrade-code.md`
6. **Data migrations** — `migrations/16.0/` (`pre-`/`post-`/`end-`). No
   `upgrade_code` run exists for 15→16.
7. **Validate** — re-run scanner (expect 0), then
   `odoo-bin -u <module> --test-tags /<module>` and `--dev=all`; clear every
   `DeprecationWarning` (`load_views` / `_fields_view_get` are deprecated aliases).
8. **Report** — per addon: manual edits (with reference anchor), remaining
   [EE-verify]/[verify] items, test status.

## Model changes (core business models)

### Framework / accounting

| Check | 15.0 | 16.0 | Action |
|---|---|---|---|
| `account.financial.html.report` / `.line` | EE report engine | **removed** → `account.report` + `account.report.line` | Rewrite; no equivalent parent class |
| `account.tax.report` / `.line` | models | → `account.report` / `.line` | Rename refs; rebuild lines as `expression_ids` |
| `account.aged.*` / `account.general.ledger` / `account.partner.ledger` / `account.coa.report` / +20 l10n reports | models | **removed** → `*.report.handler` | Rewrite custom reports |
| `account.account.type` | model | **removed** → `account.account.account_type` (Selection) | `user_type_id` → `account_type` |
| `account.analytic.tag` / `analytic_tag_ids` | model + m2m | **removed** → `analytic_distribution` (`fields.Json`) | Convert m2m to `{account_id: percent}` |
| `account.analytic.group` / `account.account.group_id` | model / field | → `account.analytic.plan` / `plan_id` | Both model and field rename |
| `account.analytic.default` / `.distribution` | 2 models | → `account.analytic.distribution.model` | Merge |
| `account.move.tax_totals_json` (Char) | field | → `tax_totals` (**Binary**) | Update every QWeb invoice template |
| `account.bank.statement.cashbox` family / `cash.box.out` | models | **removed** | Drop cashbox logic |
| `account.tax.carryover.line` / `tax.adjustments.wizard` | models | **removed** | — |

### Business models

| Check | 15.0 | 16.0 | Action |
|---|---|---|---|
| `payment.acquirer` | model | → `payment.provider` | + `acquirer_id`→`provider_id`, `acquirer_reference`→`provider_reference`, `acquirer_ref`→`provider_ref`, `provider`→`code`, `_handle_feedback_data`→`_handle_notification_data` |
| `payment_test` / `payment_transfer` | modules | → `payment_demo` / `payment_custom` | Fix manifest `depends` (module-not-found) |
| `coupon.*` | models | → `loyalty.program/reward/rule/card` | + modules `coupon*` → `loyalty*` |
| `gift.card` | model | → `loyalty.card` | Gift cards merged into loyalty |
| `coupon.program.discount_type` / `.discount_percentage` | fields | → **`loyalty.reward`** `discount_mode` / `discount` | Fields MOVED, not renamed in place |
| `stock.production.lot` | model | → `stock.lot` | Rename refs, xmlids, inheritance |
| `stock.location.route` | model | → `stock.route` | Model name only; `route_ids` unchanged |
| `mail.channel.partner` | model | → `mail.channel.member` | — |
| `mail.resend.cancel` / `sms.cancel` / `snailmail.letter.cancel` | models | **removed** → `template.reset.mixin` | — |
| `ir.translation` / `base.update.translations` | model | **removed** → jsonb columns | Use `get_field_translations` / `update_field_translations` |
| `sale.subscription` family (11 models, EE) | models | **removed** → `sale.order` + `sale.order.template` + `sale.order.stage/.log/.alert/.close.reason` | Rewrite (see ee-sales-service.md) |
| `calendar.appointment.*` (EE) | models | → `appointment.*` | Type/slot/question/answer/invite |
| `rental.pricing` (EE) | model | → `product.pricing` (`sale_temporal`) | — |

Cross-version model index: `Core_Models_Changelog.md`.

## Hard rules

- Do not invent XML-IDs or method names: look them up in the 16.0 tree (or the
  reference tables, which cite file+line). Unverifiable ids stay flagged.
- **`payment.acquirer` → `payment.provider` is the loudest rename**, but the
  quieter killers are `tax_totals_json`→`tax_totals`, `get_access_action`→
  `_get_access_action`, `fields_view_get`→`_get_view`, `analytic_tag_ids`→
  `analytic_distribution`. They fail **silently** — check all four even if the
  module "upgrades fine".
- **`coupon` → `loyalty` is not a prefix swap.** `discount_type`,
  `discount_percentage`, `reward_type`, `discount_line_product_id` moved from
  `program` to `reward`. Look up the host model before renaming a field.
- **`account.financial.html.report` has no successor model.** Reports must be
  rebuilt on `account.report` + handler methods; there is nothing to rename.
- **`ir_translation` is gone** — translations live in jsonb columns; read/write
  through `get_field_translations` / `update_field_translations`.
- **There is NO `upgrade_code` codemod for 15→16** — `odoo/upgrade_code/` first
  appears in 18.0. DB renames are OpenUpgrade's job, code renames are manual.
- **Views are unchanged in 15→16.** `attrs`/`states` (ir_ui_view.py:82) and
  `<tree>` (:237) are still valid. Do NOT rewrite attrs→inline expr, do NOT
  rename tree→list, do NOT use column_invisible — those are 16→17 / 17→18.
- **QWeb directives are unchanged in 15→16.** `t-out` has been the primary
  directive since 15.0; `t-esc`/`t-raw` are already deprecated there (warning
  text unchanged in 16.0). `t-raw` is NOT removed — do not present it as a
  15→16 break.
- **Do NOT migrate these in 15→16** (still valid in 16.0): `name_get` /
  `_name_search` / `check_access_rights` / `user_has_groups` / `check_recursion`
  (removed only in 18); `get_resource_path` (17); `attrs`/`states` (17);
  `<tree>`→`<list>` (18); `track_visibility` (removed only in **19.0**, still a
  `getattr` fallback in 16/17/18); `@api.multi` (removed in **13.0** — 15 code
  cannot contain it, flagging it is a false positive); `group_expand`
  (already in 15.0).
- **Security file & `res.groups` are UNCHANGED.** Keep
  `security/ir.model.access.csv` with `perm_*` columns; do not apply the 19→20
  `ir.access.csv` / `privilege_id` conversion.
- Python floor is **unchanged** (`MIN_PY_VERSION = (3, 7)` in both 15.0 and
  16.0); it jumps to 3.10 only in 17.0.
- When copying a value from a clipped/secondary source, verify it against the
  16.0 tree before committing — `references/orm-api.md` documents nine popular
  claims that source disproved.
