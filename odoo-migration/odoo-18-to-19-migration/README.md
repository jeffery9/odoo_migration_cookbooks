# odoo-18-to-19-migration — agent skill

An agent skill (agent-skills `SKILL.md` format) for migrating custom Odoo **18.0** addons to **19.0**, CE and EE.

This is the **18→19** member of the multi-version migration workspace (root [`README.md`](../README.md)). The 17→18 member lives in `../odoo-17-to-18-migration/`; the 19→20 member in `../odoo-19-to-20-migration/`.

## The five breaks that matter

| # | Break | Failure mode |
|---|---|---|
| 1 | `stock.valuation.layer` removed, valuation fields move to `stock.move` | reports go empty; needs a data migration |
| 2 | `_sql_constraints` stops building constraints | **silent** — warning only, no index created |
| 3 | `res.groups` → privilege (`category_id` gone, `users`→`user_ids`) | group XML errors loudly, memberships fail quietly |
| 4 | `uom` becomes a tree; `factor` keeps its name but changes meaning | numbers wrong, nothing raises |
| 5 | `web_editor` module removed → `html_editor` / `html_builder` | install fails, or assets 404 into a blank UI |

## Zones (Core / CE / EE)

The companion cookbook is split into three parts, and these tables mirror them so a
question can be routed without opening all ten files. See
`migration-knowledge-forge/references/cookbook-zoning.md` for the classification rules
(`base`, `web` and `mail` are **Core** even though they live in an addons directory).

| Zone | Cookbook part | Chapters | Reference files |
|---|---|---|---|
| CORE | 第一部分 · 内核与技术框架 | 1–7 | `runtime-and-orm`, `constraints-and-fields`, `security-groups`, `views-frontend`, `http-auth-binary`, `upgrade-code` |
| CE | 第二部分 · CE 应用 | 8–12 | `uom-and-product`, `inventory-valuation`, `business-models` (`res.partner` / `mail.resend` rows → Core) |
| EE | 第三部分 · EE 应用 | 13 | `modules-mapping` (EE rows), `business-models` |
| cross-zone | 跨区域 · 迁移作业 | 14 | — (the playbook only) |

Rule of thumb: a scanner hit on a framework API sends you to a CORE file; a hit on a
model or field defined in a business module sends you to a CE file; EE-only modules go
to the EE rows of `modules-mapping` / `business-models`.

## Contents

```
odoo-18-to-19-migration/
├── SKILL.md                          # frontmatter + blast-radius ranking + hard rules
├── references/                       # 10 progressive-disclosure tables, all source-verified
│   ├── runtime-and-orm.md            # CORE  package layout, internal imports, Domain, _cr family,
│   │                                 #   read_group, field-access, _read_group hooks
│   ├── constraints-and-fields.md     # CORE  _sql_constraints → models.Constraint, field attrs
│   ├── security-groups.md            # CORE  res.groups.privilege, field map, XML recipe, ACL red line
│   ├── uom-and-product.md            # CE    uom tree, factor semantics, packaging, product fields
│   ├── inventory-valuation.md        # CE    valuation move, product.value, procurement.group, picking/move
│   ├── business-models.md            # CE    account, hr, sales, membership (mail/res.partner rows are CORE)
│   ├── views-frontend.md             # CORE  Owl red line, web_editor split, kanban-box, target='inline'
│   ├── http-auth-binary.md           # CORE  route jsonrpc, authenticate signature, binary/report
│   ├── modules-mapping.md            # CE+EE 51 CE + 63 EE removed modules, renames, symptom index
│   └── upgrade-code.md               # CORE  CLI contract, 9 real scripts, migrations/19.0 skeleton
└── scripts/
    ├── scan_addon.py                 # 49 code rules + 39 manifest depends rules, stdlib only
    ├── check_markdown.py             # markdown compatibility linter for these docs
    └── normalize_markdown.py         # inserts missing blank lines at block boundaries
```

## Install

- **plugin layout**: copy the folder into `plugin/skills/odoo-18-to-19-migration/`.
- **generic agent skills**: copy into your skills directory (e.g. `~/.claude/skills/`) or reference it from your plugin manifest.
- No dependencies: the scanner is Python stdlib; the skill itself is markdown.

## Use

1. Triage an addons tree:
   `python3 odoo-migration/odoo-18-to-19-migration/scripts/scan_addon.py /path/to/addons`
   (`--addon my_module`, `--json`, `--quiet`; exit 1 = findings).
2. Ask the agent: *"migrate addon `my_module` from 18 to 19 using the odoo-18-to-19-migration skill"* — the skill drives scan → codemod (`upgrade_code --from 18.0`) → manual mappings from `references/` → `migrations/19.0/` → validate → report.

## Scanner contract

- Every finding prints: file, line, rule id, the 19.0 replacement, whether a bundled codemod covers it, and the reference file.
- `[codemod]` = `odoo-bin upgrade_code --from 18.0` rewrites it. `[manual ]` = human edit.
- Two rules carry explicit gaps in their fix text: `http-route-json` (the codemod needs a trailing comma and only scans `controllers/` files) and `dep-web-editor-assets` (asset bundles referencing `web_editor` fail silently).
- Exit code 1 = findings, 0 = clean. Smoke-tested both ways: an 18.0-style addon yields **49 findings (6 codemod / 43 manual)**; a 19.0-style addon yields **0**.

## Scope & provenance

- Covers the **18.0 → 19.0** jump only. Anything that changed earlier (17.2 `aggregator`, 17→18 `to_check`→`checked` and `tree`→`list`) or later (19→20 Owl 3, Python 3.12, `ir.access.csv`, `odoo/osv` removal, `stock.move.uom_id`) is listed in a dedicated **"explicitly NOT 18→19"** table so it never leaks into a 18→19 plan.
- All rows were derived from local CE/EE `18.0` and `19.0` branches; line numbers are in the cookbook appendix A and in each reference file.
- Rows still needing source confirmation are tagged `[verify]`; Enterprise-only rows are `[EE-verify]` and must be re-checked against the Enterprise 19.0 tree.
- Method: `../work/18to19/RESEARCH_SOURCES.md`. Verification log: `../work/18to19/VERIFY_TRACKER.md`.
