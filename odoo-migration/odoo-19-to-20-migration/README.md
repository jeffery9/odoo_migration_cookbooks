# odoo-19-to-20-migration — agent skill

An agent skill (Claude/agent-skills `SKILL.md` format, compatible with the
`odoo-agent-pro-kit` plugin layout) for migrating custom Odoo **19.0** addons
to **20.0**, CE and EE.

## Contents

```
odoo-19-to-20-migration/
├── SKILL.md                      # frontmatter + workflow + hard rules
├── references/                   # 11 progressive-disclosure tables, each tagged "> Zone: …"
│   ├── security-groups.md        # CORE  ir.model.access + ir.rule -> ir.access (the #1 break)
│   ├── runtime-and-orm.md        # CORE  odoo/osv, odoo/http pkg, exports, pytz, read_group
│   ├── constraints-and-fields.md # CORE  _sql_constraints, group_operator, _table_sql, JSON
│   ├── views-frontend.md         # CORE  Owl 3, the new <card> view type, icons, xpaths
│   ├── http-auth-binary.md       # CORE  routes, request.website, BinaryValue, xlwt
│   ├── upgrade-code.md           # CORE  odoo-bin upgrade_code usage + script contract
│   ├── inventory-uom.md          # CE    stock.scrap, uom.rounding, product_uom -> uom_id
│   ├── account-banking.md        # CE    account.group, acc_* fields, review_state (bank rows are CORE)
│   ├── hr-and-payroll.md         # CE+EE hr.leave.type -> hr.work.entry.type, hr.time.rule
│   ├── business-models.md        # CE+EE sale / website model churn, model-set index
│   └── modules-mapping.md        # CE+EE per-module model/field/xml-id maps + symptom index
└── scripts/
    ├── scan_addon.py             # 66 rules + 118 depends rules, --self-test, CI exit code
    ├── check_markdown.py         # markdown compatibility linter for these docs
    └── normalize_markdown.py     # inserts missing blank lines at block boundaries
```

## Zones (Core / CE / EE)

The companion cookbook is split into three parts, and these tables mirror them so a
question can be routed without opening all eleven files. See
`migration-knowledge-forge/references/cookbook-zoning.md` for the classification rules
(`base`, `web` and `mail` are **Core** even though they live in an addons directory).

| Zone | Cookbook part | Chapters | Reference files |
|---|---|---|---|
| CORE | 第一部分 · 内核与技术框架 | 1–8 | `security-groups`, `runtime-and-orm`, `constraints-and-fields`, `views-frontend`, `http-auth-binary`, `upgrade-code` |
| CE | 第二部分 · CE 应用 | 9–12 | `inventory-uom`, `account-banking` (bank rows → Core), `hr-and-payroll`, `business-models`, `modules-mapping` |
| EE | 第三部分 · EE 应用 | 13 | `hr-and-payroll` (payroll), `business-models`, `modules-mapping` |
| cross-zone | 跨区域 · 迁移作业 | 14 | — (the playbook only) |

Rule of thumb: a scanner hit on a framework API sends you to a CORE file; a hit on a
model or field defined in a business module sends you to a CE file; EE-only modules go
to the EE rows of `business-models` / `modules-mapping`.

## Install

- **odoo-agent-pro-kit plugin**: copy the folder into `plugin/skills/`
  (`plugin/skills/odoo-19-to-20-migration/`).
- **Claude Code / generic agent skills**: copy into your skills directory
  (e.g. `~/.claude/skills/`) or reference the folder in your plugin manifest.
- No dependencies: the scanner is Python stdlib; the skill itself is markdown.

## Use

1. Triage an addons tree:
   `python3 odoo-migration/odoo-19-to-20-migration/scripts/scan_addon.py /path/to/addons`
   (`--addon my_module`, `--json`, `--quiet`; exit 1 = findings).
2. Ask the agent: *"migrate addon `my_module` from 19 to 20 using the
   odoo-19-to-20-migration skill"* — the skill drives: scan → codemod
   (`odoo-bin upgrade_code --from 19.0`) → manual mappings from `references/`
   → validate (`-u` + tests) → report.

## Provenance

Tables are condensed from the companion cookbooks (Volume I fixed edition +
Volume II *Closing the Gaps*), whose entries were verified against the
`odoo/odoo` branches `19.0`/`20.0` on 2026-11-01. Enterprise-only rows carry
**[EE-verify]** and must be re-checked against the Enterprise 20.0 tree.
