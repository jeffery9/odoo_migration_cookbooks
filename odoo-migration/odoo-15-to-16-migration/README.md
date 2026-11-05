# odoo-15-to-16-migration

This is the **15→16** member of the multi-version migration workspace
(see the root README.md). The 16→17 member lives in
`../odoo-16-to-17-migration/` and the 17→18 member in `../odoo-17-to-18-migration/`.

## What this skill is

A machine-callable agent skill that migrates custom Odoo **15.0** addons to
**16.0** (CE and EE), using mappings verified against the 15.0/16.0 source branches.
It is the companion to the human-readable cookbook `../../cookbooks/Odoo_Migration_Cookbook_15_to_16.md`.

15→16 is dominated by **an engine replacement plus model-family renames**:

1. **Accounting report engine rewrite** — 15.0 EE's `account.financial.html.report` family
   is gone; 16.0 has `account.report` (+`.line`/`.column`/`.expression`) and `*.report.handler`.
   There is no successor parent class, so reports are rebuilt, not renamed.
2. **Analytic de-tagging** — `account.analytic.tag` / `analytic_tag_ids` removed,
   replaced by `analytic_distribution` (`fields.Json`). A data-shape change.
3. **Payment + loyalty renames** — `payment.acquirer`→`payment.provider`,
   `coupon.*`→`loyalty.*`, `gift.card`→`loyalty.card`; some discount fields moved from
   `program` to `reward`.
4. **EE subscription rewrite** — `sale.subscription` family → `sale.order` +
   `sale.order.template`; `calendar.appointment.*`→`appointment.*`.
5. **Translation storage** — `ir.translation` removed → jsonb columns.

Unlike 16→17 (views) and 17→18 (removals), 15→16 has **no `upgrade_code` codemod**
(it first ships in 18.0) and the view/QWeb syntax is unchanged.

Measured scale (CE+EE merged): 1479 → 1647 models (−134 / +305); CE modules 465→517;
EE modules 379→466.

## Contents

- `SKILL.md` — frontmatter, workflow, model tables, and red lines for the 15→16 jump.
- `references/` — condensed, source-verified mapping tables (file+line cited):
  - `account-analytic-reports.md` — report engine rewrite + analytic de-tagging (the two
    biggest areas, neither automatable).
  - `payment-loyalty.md` — payment.acquirer→provider (+ module renames) and coupon→loyalty
    (+ gift cards, moved fields).
  - `ee-sales-service.md` — EE subscription / appointment / rental-pricing rewrites.
  - `models-mapping.md` — other model/module renames, removals, additions,
    `ir_translation`→jsonb.
  - `orm-api.md` — the four silent breakers, new field types/decorators, and the
    "disproved folklore" list.
  - `views-qweb.md` — what is unchanged in 16 (attrs/states/tree, t-out since 15.0).
  - `security.md` — res.groups / ir.model.access.csv unchanged in 15→16.
  - `upgrade-code.md` — 16.0 has zero codemods; what OpenUpgrade can and cannot do.
- `scripts/` — `scan_addon.py` (25 rules, detects 15-only APIs), `check_markdown.py`,
  `normalize_markdown.py` (stdlib-only QA).

## Zones (Core / CE / EE)

Every breaking change is filed under **exactly one** zone (the four-step criterion is
in cookbook §0.1). Each reference carries a `> Zone:` header on its second line so an
agent can load only the zone it needs:

| Reference | Zone | Serves (cookbook §) |
|---|---|---|
| `orm-api.md` | CORE | the four silent breakers, new field types/decorators (§1–6) |
| `views-qweb.md` | CORE | views/QWeb unchanged in 15→16 (scope guard) (§1–6) |
| `security.md` | CORE | `res.groups` / `ir.model.access.csv` unchanged (§1–6) |
| `upgrade-code.md` | CORE | 16.0 has zero codemods (§1–6) |
| `models-mapping.md` | CORE+CE+EE | renames/removals/additions; `ir.translation`→jsonb (CORE), account/stock/payment/loyalty (CE), calendar/rental/subscription (EE) |
| `account-analytic-reports.md` | CE | report engine rewrite + analytic de-tagging (§8, §9) |
| `payment-loyalty.md` | CE | `payment.acquirer`→`provider`, `coupon`→`loyalty` (§4, §5) |
| `ee-sales-service.md` | EE | subscription / appointment / rental-pricing rewrites (§12) |

## Usage

```bash
python3 scripts/scan_addon.py /path/to/addons            # triage (exit 1 = findings)
python3 scripts/scan_addon.py /path/to/addons --json     # machine-readable
python3 scripts/scan_addon.py /path/to/addons --addon my_module
```

Then apply the manual mappings from `references/*.md`, write data migrations in
each module's `migrations/16.0/`, re-scan (expect 0), and run
`odoo-bin -u <module> --test-tags /<module>` on a 16.0 sandbox.

Fix order that saves the most time: the four **silent** breakers first
(`tax_totals_json`, `get_access_action`, `fields_view_get`, `analytic_tag_ids`), then the
loud renames, then the two rewrites (reports, subscriptions).

## Scope guard

This skill is for **15.0 → 16.0 only**. Do NOT perform 16→17 work here
(attrs/states rejection, get_resource_path→file_path, Python ≥3.10) — that belongs to
`../odoo-16-to-17-migration/`. And do **not** flag `@api.multi` (removed in 13.0),
`track_visibility` (removed in 19.0), `t-raw` (never removed) or `group_expand`
(already in 15.0) as 15→16 items. See `SKILL.md` "Hard rules".
