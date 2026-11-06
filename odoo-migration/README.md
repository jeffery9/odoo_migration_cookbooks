# Odoo Migration Router

A **dispatcher skill** that sits on top of the 15 concrete `odoo-{X}-to-{Y}-migration`
skills. It detects the source/target Odoo major versions from a request, validates
the pair, decomposes multi-hop upgrades into sequential single-version hops, and
routes each hop to the correct concrete skill. It holds **no** migration facts —
those live in the per-version skills and their cookbooks.

## Covered range

Source and target must both be within **5.0 – 20.0**, upgrade-only (target > source).

## Single-version hop mapping

| Source → Target | Folder | Skill name |
|---|---|---|
| 5 → 6 | `odoo-migration/odoo-5-to-6-migration/` | `odoo-5-to-6-migration` |
| 6 → 7 | `odoo-migration/odoo-6-to-7-migration/` | `odoo-6-to-7-migration` |
| 7 → 8 | `odoo-migration/odoo-7-to-8-migration/` | `odoo-7-to-8-migration` |
| 8 → 9 | `odoo-migration/odoo-8-to-9-migration/` | `odoo-8-to-9-migration` |
| 9 → 10 | `odoo-migration/odoo-9-to-10-migration/` | `odoo-9-to-10-migration` |
| 10 → 11 | `odoo-migration/odoo-10-to-11-migration/` | `odoo-10-to-11-migration` |
| 11 → 12 | `odoo-migration/odoo-11-to-12-migration/` | `odoo-11-to-12-migration` |
| 12 → 13 | `odoo-migration/odoo-12-to-13-migration/` | `odoo-12-to-13-migration` |
| 13 → 14 | `odoo-migration/odoo-13-to-14-migration/` | `odoo-13-to-14-migration` |
| 14 → 15 | `odoo-migration/odoo-14-to-15-migration/` | `odoo-14-to-15-migration` |
| 15 → 16 | `odoo-migration/odoo-15-to-16-migration/` | `odoo-15-to-16-migration` |
| 16 → 17 | `odoo-migration/odoo-16-to-17-migration/` | `odoo-16-to-17-migration` |
| 17 → 18 | `odoo-migration/odoo-17-to-18-migration/` | `odoo-17-to-18-migration` |
| 18 → 19 | `odoo-migration/odoo-18-to-19-migration/` | `odoo-18-to-19-migration` |
| 19 → 20 | `odoo-migration/odoo-19-to-20-migration/` | `odoo-19-to-20-migration` |

## Multi-hop example

`14 → 20` decomposes to six sequential hops:

```
14→15 → 15→16 → 16→17 → 17→18 → 18→19 → 19→20
```

Each hop runs its concrete skill in order; the output of one hop is the input to
the next. Do not skip intermediate hops.

## Helper

```bash
# Plan a migration and verify every target folder exists
python3 odoo-migration/scripts/route.py "14->16"
```

Outputs one JSON line per hop (`from`, `to`, `folder`, `skill_name`,
`skill_path`, `exists`) plus a stderr summary. Exit codes: `0` valid plan,
`1` invalid request, `2` valid plan but a folder is missing.

## Dispatch model

For each hop, prefer the Skill tool with the skill name (e.g.
`odoo-16-to-17-migration`) if it is registered; otherwise **Read**
`odoo-{X}-to-{X+1}-migration/SKILL.md` and its `references/` and follow those
instructions directly. Run that skill's quality gates before proceeding to the
next hop.
