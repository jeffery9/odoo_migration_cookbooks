---
name: odoo-16-to-17-migration
description: Migrates custom Odoo 16.0 addons to 17.0 (CE and EE). Use when the user asks to upgrade/migrate modules from 16 to 17, or fix 17.0 hard breaks — views reject attrs/states with ValidationError (rewrite as inline invisible/readonly/required Python expressions), mail.channel->discuss.channel, payment.icon->payment.method (provider payment_icon_ids->payment_method_ids, transaction fees removed), account.*.template family removed so chart templates become CSV data, account.invoice.send->account.move.send, repair.fee/repair.line folded into sale orders and stock moves, note app removed (project_todo), sms.api replaced by an SmsApi class, hr.plan->mail.activity.plan, stock.immediate.transfer and mrp.immediate.production wizards removed, product.document, message_post body defaults to text/Markdown, hooks (cr,registry)->env, get_resource_path->file_path, name_get deprecation. Also use when reviewing 16-to-17 migration diffs or grepping for leftover 16-only APIs. Note 17.0 has NO upgrade_code codemod (it ships in 18.0) — all fixes are manual. Do NOT flag tree->list, name_get removal, check_access_rights/user_has_groups/check_recursion/inselect removal, group_operator->aggregator, type='json'->jsonrpc or column_invisible as 16->17 items; those belong to later versions or predate 16.0.
version: 17.1.0
author: Independent (companion to the Odoo Migration Cookbook series)
category: migration
odoo_versions: ["16.0", "17.0"]
tags: [odoo, migration, upgrade, views, attrs, orm, hooks, mail, discuss, payment, accounting, repair, sms, codemod]
---

# Odoo 16 → 17 Migration

## Goal

Take a 16.0 custom addon (or a whole addons tree) to 17.0 with no leftover 16-only API,
using **source-verified manual mappings** — 16.0 and 17.0 both lack `upgrade_code`, so
automation is zero.

> **Scope note.** This skill covers the **16.0 → 17.0** jump only. `odoo-17-to-18-migration/`
> owns the next step (`tree`→`list`, `name_get` removal, `check_access_rights` /
> `user_has_groups` / `check_recursion` / `inselect` removal, `kanban-box`→`card`).
> Items owned by later versions are listed here only as red lines.

## What actually breaks in 17.0 (ranked by blast radius)

1. **`attrs` / `states` in views are rejected** — `ValidationError: Since 17.0, the
   "attrs" and "states" attributes are no longer used.` Every custom view must be
   rewritten as inline Python expressions.
2. **`mail.channel` → `discuss.channel`** (with `.member`, `.rtc.session`). This IS a
   17.0 rename — the opposite of what several community guides claim. Stored
   `mail.message.model = 'mail.channel'` rows become orphans.
3. **The `account.*.template` family is gone** — chart templates are now CSV data loaded
   through `_get_chart_template_data()`; every self-built `l10n_*` package must be
   rewritten. `l10n_generic_coa` and `l10n_multilang` no longer exist.
4. **`payment.icon` → `payment.method`** — `provider.payment_icon_ids` becomes
   `payment_method_ids`, provider `fees_*` fields are removed, `payment.transaction.fees`
   is removed and `payment_method_id` / `payment_method_code` are added.
5. **Whole app/model families removed** — `note` (→ `project_todo`), `hr.plan`
   (→ `mail.activity.plan`), `repair.fee`/`repair.line` (→ sale order + stock moves),
   `sms.api` (→ `SmsApi` class), `stock.immediate.transfer`, `mrp.immediate.production`,
   `ir.server.object.lines` (→ `update_path`), `account.invoice.send`
   (→ `account.move.send`).

## Sources (authoritative)

- Local source trees, branches `16.0` / `17.0` (CE and EE). Every table in
  `references/*.md` cites a file:line or a model-set diff.
- Model/module scale for this pair: CE models 1135 → 1216 (−55 / +136), EE models
  612 → 815; CE modules 517 → 611 (−33 / +127).
- Items tagged `[verify]` come from a single community source or unresolved ambiguity
  (Bootstrap/jQuery scope, PostgreSQL floor, Owl 1 leftovers, `<setting>` rendering).
  Items tagged `[EE-verify]` need the EE 17.0 tree.

## Workflow

1. **Triage** — `python3 scripts/scan_addon.py /path/to/addons` (`--json` for machines,
   `--addon NAME` to narrow). Findings are grouped by file and every one is `manual`.
2. **Kill the hard rejection first** — rewrite `attrs`/`states`; nothing else is testable
   until views install (`references/views-qweb.md`).
3. **Then the family rewrites**, in blast-radius order:
   - discussion / mail → `references/http-rpc-mail.md`
   - accounting → `references/account-chart.md`
   - payment → `references/payment-methods.md`
   - products / sales / stock / mrp / repair / hr / notes / sms →
     `references/business-models.md`
   - module + model maps → `references/modules-mapping.md`
   - ORM / hooks / name_get → `references/orm-api.md`
   - ACL rows for renamed models → `references/security.md`
4. **Data migrations** — `migrations/17.0/` (`pre-`/`post-`/`end-`); see
   `references/upgrade-code.md` for the five you will almost certainly write.
5. **Validate** — re-run the scanner (expect 0), `odoo-bin -u MODULE
   --test-tags /MODULE` (substitute the addon name), start with `--dev=all` and
   clear every `DeprecationWarning` (`name_get`, `active_*` in expressions,
   field `states`).
6. **Report** — per addon: manual edits with anchors, remaining `[verify]` /
   `[EE-verify]`, test status.

## Model changes (verified)

| Change | 16.0 | 17.0 | Action |
|---|---|---|---|
| `account.account.template` + 8 sibling template models | models | **removed** | rewrite as `data/template/*.csv`; implement `_get_chart_template_data()`; drop `l10n_generic_coa` / `l10n_multilang` deps |
| `account.invoice.send` | wizard | `account.move.send` | rewrite: multi-invoice, download/print switches; old fields do not exist |
| `ir.server.object.lines` | model | removed | use `ir.actions.server.update_path` / `update_field_id` |
| `mail.channel` / `.member` / `.rtc.session` | models | `discuss.channel*` | rename everywhere + migrate `mail_message.model` |
| `payment.icon` | model | `payment.method` | rebuild methods; `payment_icon_ids` → `payment_method_ids` |
| `payment.transaction.fees` | field | removed | compute fees yourself; use `payment_method_id` |
| `product.document` | — | new (`_inherits` `ir.attachment`) | product attachments now live here |
| `sale.order.discount` | — | new wizard | order-level discounts; avoid duplicate custom implementations |
| `stock.immediate.transfer`, `mrp.immediate.production` | wizards | **removed** | call `button_validate()` / the production action |
| `stock.picking.immediate_transfer` / `show_validate` / `show_mark_as_todo` | fields | removed | drive visibility from `state` |
| `repair.fee` / `repair.line` | models | removed | fees → `sale.order.line`, operations → `stock.move` |
| `hr.plan` / `.activity.type` / `.wizard` | models | removed | `mail.activity.plan` / `.template` / `mail.activity.schedule` (all new) |
| `note.note` / `.stage` / `.tag` | models | removed | new module `project_todo` (notes as `project.task`) |
| `sms.api` | model | removed | subclass `SmsApi` + override `res.company._get_sms_api_class()` |
| `sale_quotation_builder` | module | `sale_pdf_quote_builder` | update `depends` |
| `mailing.contact.subscription` | model | `mailing.subscription` | rename |

Cross-version index: `Core_Models_Changelog.md`; ownership table:
`Odoo_Version_Knowledge.md`.

## Hard rules

- **`attrs` / `states` are a hard rejection**, not a deprecation. Rewrite them as
  `invisible` / `readonly` / `required` Python expressions. A domain list written into
  those attributes silently evaluates as a non-empty list (always true).
- **`column_invisible` is not a 17.0 change.** It already existed in 16.0. Do not
  bulk-rewrite `invisible="1"` as a "17.0 fix".
- **`mail.channel` → `discuss.channel` belongs to 17.0**, contrary to community claims
  that put it in 18.0. `17.0:addons/mail/models/discuss/discuss_channel.py:32` is the
  proof; 16.0 has no `discuss.channel`.
- **`note.note` existed in 16.0** and was removed in 17.0 — it is not a phantom model.
  The replacement app is `project_todo`.
- **There is NO `upgrade_code` codemod for 16→17.** Do not tell the user to run
  `odoo-bin upgrade_code --from 16.0`.
- **`<tree>` and `kanban-box` are STILL valid in 17.0.** Do not rename them here.
- **SCSS still compiles in 17.0** (`libsass` in `requirements.txt`). Do not convert
  `.scss` → `.css` in this step.
- **Do NOT migrate these in 16→17** (still valid in 17.0; owned by 17→18 or later):
  `check_access_rights` / `check_access_rule` / `user_has_groups` / `check_recursion` /
  `_name_search` / `inselect`; field `group_operator`; `@http.route(type='json')`;
  `ir.model.access.csv` format; `res.groups` fields. `name_get` is only *deprecated* in
  17.0 (it warns) — migrate the recipe but do not treat it as removed.
- **Python field `states` fails silently**: only a `UserWarning`, no modifier. Grep `.py`
  for `states=` — a missing fix produces a wrong UI, not an error.
- **`message_post(body=...)` defaults to text/Markdown in 17.0.** Use a `Markup` object;
  `body_is_html=True` is a migration bridge that logs a warning for internal users.
- Python 3.10+ is required.
- Never invent XML ids or method names — look them up in the 17.0 tree; unverifiable
  values stay flagged.
