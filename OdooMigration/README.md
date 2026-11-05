# Odoo Migration Router

A **dispatcher skill** that sits on top of the 15 concrete `Odoo{X}to{Y}Migration`
skills. It detects the source/target Odoo major versions from a request, validates
the pair, decomposes multi-hop upgrades into sequential single-version hops, and
routes each hop to the correct concrete skill. It holds **no** migration facts —
those live in the per-version skills and their cookbooks.

## Covered range

Source and target must both be within **5.0 – 20.0**, upgrade-only (target > source).

## Single-version hop mapping

| Source → Target | Folder | Skill name |
|---|---|---|
| 5 → 6 | `OdooMigration/Odoo5to6Migration/` | `odoo_5_to_6_migration` |
| 6 → 7 | `OdooMigration/Odoo6to7Migration/` | `odoo_6_to_7_migration` |
| 7 → 8 | `OdooMigration/Odoo7to8Migration/` | `odoo_7_to_8_migration` |
| 8 → 9 | `OdooMigration/Odoo8to9Migration/` | `odoo_8_to_9_migration` |
| 9 → 10 | `OdooMigration/Odoo9to10Migration/` | `odoo_9_to_10_migration` |
| 10 → 11 | `OdooMigration/Odoo10to11Migration/` | `odoo_10_to_11_migration` |
| 11 → 12 | `OdooMigration/Odoo11to12Migration/` | `odoo_11_to_12_migration` |
| 12 → 13 | `OdooMigration/Odoo12to13Migration/` | `odoo_12_to_13_migration` |
| 13 → 14 | `OdooMigration/Odoo13to14Migration/` | `odoo_13_to_14_migration` |
| 14 → 15 | `OdooMigration/Odoo14to15Migration/` | `odoo_14_to_15_migration` |
| 15 → 16 | `OdooMigration/Odoo15to16Migration/` | `odoo_15_to_16_migration` |
| 16 → 17 | `OdooMigration/Odoo16to17Migration/` | `odoo_16_to_17_migration` |
| 17 → 18 | `OdooMigration/Odoo17to18Migration/` | `odoo_17_to_18_migration` |
| 18 → 19 | `OdooMigration/Odoo18to19Migration/` | `odoo_18_to_19_migration` |
| 19 → 20 | `OdooMigration/Odoo19to20Migration/` | `odoo_19_to_20_migration` |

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
python3 OdooMigration/scripts/route.py "14->16"
```

Outputs one JSON line per hop (`from`, `to`, `folder`, `skill_name`,
`skill_path`, `exists`) plus a stderr summary. Exit codes: `0` valid plan,
`1` invalid request, `2` valid plan but a folder is missing.

## Dispatch model

For each hop, prefer the Skill tool with the skill name (e.g.
`odoo_16_to_17_migration`) if it is registered; otherwise **Read**
`Odoo{X}to{X+1}Migration/SKILL.md` and its `references/` and follow those
instructions directly. Run that skill's quality gates before proceeding to the
next hop.
