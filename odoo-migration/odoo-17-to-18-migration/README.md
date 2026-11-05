# odoo-17-to-18-migration — agent skill

An agent skill (agent-skills `SKILL.md` format, compatible with the
`odoo-agent-pro-kit` plugin layout) for migrating custom Odoo **17.0** addons to
**18.0**, CE and EE.

This is the **17→18** member of the multi-version migration workspace (see the
root `../README.md`). The 18→19 member lives in `../odoo-18-to-19-migration/`.

> Every table here was re-verified on 2026-11-01 against local git checkouts of
> `odoo` and `odoo-enterprise` at branches `17.0` / `18.0`. Community guides were
> used as a list of claims to test, never as support.

## The five things that actually break

| # | Change | Type | Who is hit |
|---|---|---|---|
| 1 | `ir.property` deleted → company-dependent fields stored as jsonb | storage + data migration | any module with `company_dependent` fields, multi-company config |
| 2 | `<tree>` → `<list>` (view type removed from the enum) | hard break | every custom/inherited view, `view_mode`, Studio records |
| 3 | `name_get` removed, enforced by a deprecation test | hard break + test gate | every module overriding `name_get` |
| 4 | EE budget family rewritten (`crossovered.budget` → `budget.analytic`) | whole-family rewrite | EE users, budget report customisations |
| 5 | product type refactor (`detailed_type` gone, `is_storable`, `type='combo'`) | field semantics | product / stock / sales / e-commerce |

## Zones (Core / CE / EE)

The companion cookbook is split into three parts, and these tables mirror them so a
question can be routed without opening all nine files. See
`migration-knowledge-forge/references/cookbook-zoning.md` for the classification rules
(`base`, `web` and `mail` are **Core** even though they live in an addons directory,
which is why `ir.cron` and the `mail.*` rows sit in Core, not in the manufacturing or
business chapter).

| Zone | Cookbook part | Chapters | Reference files |
|---|---|---|---|
| CORE | 第一部分 · 内核与技术框架 | 1–6 | `ir-property-jsonb`, `orm-api`, `views-list`, `http-rpc-mail`, `upgrade-code`, `security` |
| CE | 第二部分 · CE 应用 | 7–10 | `payment-modules`, `business-models` (CE rows), `modules-mapping` |
| EE | 第三部分 · EE 应用 | 11 | `business-models` (EE rows), `modules-mapping`, `security` (`documents.access`) |
| cross-zone | 跨区域 · 迁移作业 | 12 | — (the playbook only) |

Rule of thumb: a scanner hit on a framework API sends you to a CORE file; a hit on a
model or field defined in a business module sends you to a CE file; EE-only modules go
to the EE rows of `business-models` / `modules-mapping`.

## Contents

```
odoo-17-to-18-migration/
├── SKILL.md                      # frontmatter + blast-radius ranking + workflow + hard rules
├── references/                   # progressive-disclosure tables (source-verified)
│   ├── views-list.md             # CORE  tree→list: 5 places, codemod gaps, DB rows, kanban-box, frontend
│   ├── orm-api.md                # CORE  name_get + deprecation test, _search_display_name, access APIs, _has_cycle, aggregator, inselect
│   ├── ir-property-jsonb.md      # CORE  ir.property removal, jsonb storage, field constraints, data-migration recipe
│   ├── business-models.md        # CE+EE product/combo, mrp.document, stock.move, account.move, EE budget + documents (ir.cron row is CORE)
│   ├── payment-modules.md        # CE    5 provider modules removed, provider/tx field drops, 3 module merges
│   ├── http-rpc-mail.md          # CORE  route type unchanged in 18.0, res.device, mail.push, mail.shortcode
│   ├── modules-mapping.md        # CE+EE rename table + depends removals + 26-row symptom index
│   ├── security.md               # CORE  ACL file/groups unchanged; ACL rows for renamed models
│   └── upgrade-code.md           # CORE  codemod usage, the 5 data migrations, migration skeleton
└── scripts/
    ├── scan_addon.py             # stdlib scanner, 30 rules, CI-friendly exit code
    ├── check_markdown.py         # markdown compatibility linter for these docs
    └── normalize_markdown.py     # inserts missing blank lines at block boundaries
```

## Scanner contract

```bash
python3 odoo-migration/odoo-17-to-18-migration/scripts/scan_addon.py /path/to/addons
python3 odoo-migration/odoo-17-to-18-migration/scripts/scan_addon.py /path/to/addons --addon my_module --json
# exit code 1 = findings, 0 = clean
```

30 rules in five groups: views (7), storage (1), ORM (10), business models
(8, incl. cron/account), mail+payment (4). Only **3** are codemod-fixable
(`<tree>` tag, `view_mode`/`mode` strings, `//tree` xpath); everything else is
manual.

Smoke test: a 17.0-era sample addon yields **21 findings / 18 manual**; an
already-migrated 18.0 addon yields **0 findings** (exit 0).

Deliberately **not** flagged, because they are not 17→18 changes: `colors=`,
`fields_view_get`, `type='json'`, `column_invisible`.

## Install

- **odoo-agent-pro-kit plugin**: copy the folder into `plugin/skills/`.
- **Claude Code / generic agent skills**: copy into your skills directory
  (e.g. `~/.claude/skills/`) or reference the folder in your plugin manifest.
- No dependencies: the scanner is Python stdlib; the skill itself is markdown.

## Use

1. Triage an addons tree:
   `python3 odoo-migration/odoo-17-to-18-migration/scripts/scan_addon.py /path/to/addons`.
2. Ask the agent: *"migrate addon `my_module` from 17 to 18 using the
   odoo-17-to-18-migration skill"* — the skill drives: snapshot data → scan →
   codemod (`odoo-bin upgrade_code --from 17.0`, only `17.5-01-tree-to-list`) →
   manual mappings → data migrations → validate (`-u` + tests, incl. the
   `deprecation` tag) → report.

## Scope & provenance

- Covers the **17.0 → 18.0** jump only. Anything that changed *before* 18
  (`aggregator`, `attrs` rejection, `column_invisible`) is marked as such and
  never presented as new in 18. Anything that changed *after* 18
  (`type='json'`→`jsonrpc`, `models.Constraint`, `Domain`, OWL 3, ORM package
  split) is listed in the "not 17→18" table so nobody pre-applies it.
- 18→19 codemods (`18.1-00-sql-constraint`, `18.1-02-route-jsonrpc`) are **not**
  in the 18.0 tree; 17→18 has exactly one codemod.
- Rows tagged `[verify]` are not line-verified — confirm in your own tree.
  Rows tagged `[EE-verify]` are Enterprise-only and must be re-checked against
  the Enterprise 18.0 checkout.
