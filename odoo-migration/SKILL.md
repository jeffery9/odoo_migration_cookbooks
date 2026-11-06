---
name: odoo-migration
description: Routes an Odoo addon migration request to the correct concrete migration skill (odoo-migration/odoo-{X}-to-{Y}-migration). Use whenever a user asks to migrate, upgrade, or port Odoo custom modules/addons across major versions — e.g. "migrate from 14 to 15", "upgrade 16→17", "port my 14.0 modules to 20.0", "fix 17.0 hard breaks after upgrading from 16". Detects the source and target major versions, validates the pair against the covered 5.0–20.0 range, decomposes multi-hop upgrades into sequential single-version hops (14→16 becomes 14→15 then 15→16), and dispatches each hop to the matching odoo-migration/odoo-{X}-to-{X+1}-migration skill folder. Rejects downgrades and out-of-range versions. It does NOT hold migration facts itself — it only routes to the authoritative per-version skill.
version: 1.0.0
author: Independent (companion to the Odoo Migration Cookbook series)
category: migration
odoo_versions: ["5.0", "6.0", "7.0", "8.0", "9.0", "10.0", "11.0", "12.0", "13.0", "14.0", "15.0", "16.0", "17.0", "18.0", "19.0", "20.0"]
tags: [odoo, migration, router, orchestration, upgrade, dispatcher]
---

# Odoo Migration (router)

## Goal

You are a **dispatcher**, not a migration engine. Given a request to move Odoo
custom addons from one major version to another, you:

1. Detect the **source** and **target** major versions.
2. Validate the request (covered range, upgrade-only, both ends present).
3. Decompose a multi-hop upgrade into **sequential single-version hops**.
4. For each hop, dispatch to the matching concrete skill
   `odoo-migration/odoo-{X}-to-{X+1}-migration/` and let *it* own the actual migration work.

All migration rules, code mappings, and red lines live in the per-version
skills and their cookbooks — this router holds none of them. Never invent
migration facts; always point to the concrete skill.

---

## When to use

- "Migrate our 14.0 addons to 15.0" / "upgrade 16→17" / "port to 18".
- "We just upgraded from 13 to 14, what breaks?" → route to `13to14`.
- "Move these modules all the way to 20" → multi-hop: 14→15→…→20.
- Ambiguous single-version mentions ("fix the 17.0 attrs errors") → infer the
  target is 17.0; ask the user for the **source** (or read it from the addon's
  `__manifest__.py` `version` field / the running instance) before dispatching.

Do **not** use this router for: new feature development, normal bug fixing
unrelated to a version jump, or downgrades.

---

## Inputs you need

| Input | Required? | How to obtain |
|---|---|---|
| Target major version | Yes | Parse from the request; if absent, ask. |
| Source major version | Yes | Parse from the request; else infer from `__manifest__.py` `version` / running instance; else ask. |

The router works on **major versions only** (the skills are one major-version
jump each). Patch/minor differences (14.0 vs 14.1) are irrelevant to routing.

---

## Routing algorithm

### Step 1 — Parse the two versions

Extract the two distinct integers from the request. These directional tokens
all count as a separator: `→`, `->`, `to`, `升级到`, `迁移到`, `upgrade to`,
`migrate to`. Examples that must all work:

- `"14 to 15"` → (14, 15)
- `"14.0 -> 15.0"` → (14, 15)
- `"migrate from 14 to 20"` → (14, 20)
- `"upgrade 16 to 17"` → (16, 17)

If exactly one version is present, treat it as the **target** and resolve the
source as described above. If neither is present, ask the user.

> **Optional but recommended:** run the helper to compute the plan and verify
> folder existence:
> ```bash
> python3 odoo-migration/scripts/route.py "14->16"
> ```
> It prints one JSON line per hop (`from`, `to`, `folder`, `skill_name`,
> `skill_path`, `exists`) and a human summary on stderr. Exit code 0 = valid
> plan, 2 = valid but a folder is missing, 1 = invalid request.

### Step 2 — Validate

- **Range:** both versions must be within `[5, 20]` (the covered matrix).
  Outside → tell the user the range and stop.
- **Upgrade only:** target must be **greater** than source. Equal → "nothing
  to migrate". Lower → reject: these skills cover upgrades, not downgrades.
- **Contiguity:** every intermediate single-version pair `v→v+1` for
  `v = src..tgt-1` must have a folder `odoo-{v}-to-{v+1}-migration/`. For the
  covered 5–20 range all consecutive pairs exist; if one is somehow missing,
  report it and stop rather than guessing.

### Step 3 — Decompose into hops

For a request `src → tgt` (tgt > src), the hop list is:

```
(src, src+1), (src+1, src+2), ..., (tgt-1, tgt)
```

Each hop maps to exactly one folder `odoo-migration/odoo-{X}-to-{X+1}-migration` and one skill
name `odoo_{X}_to_{X+1}_migration`.

### Step 4 — Dispatch each hop

For every hop, in order:

1. **Load the concrete skill.** Prefer the Skill tool with the skill name
   `odoo_{X}_to_{X+1}_migration` if it is registered in the session. If it is
   not registered, **Read** `<workspace>/odoo-migration/odoo-{X}-to-{X+1}-migration/SKILL.md`
   (and any `references/` it points to) and follow its instructions directly.
2. **Execute** that hop's migration against the current addon set. The output
   of hop *k* (the migrated code / upgraded database) is the input to hop
   *k+1* — do **not** skip intermediate hops, even if the user only cares
   about the final version. OpenUpgrade and these skills assume sequential
   single-version jumps.
3. **Gate before continuing:** run that skill's quality checks if present
   (e.g. its `scripts/scan_addon.py`, `check_markdown.py`, and the cookbook's
   `check_zones.py` / `work/{ver}/check_cookbook_consistency.py`). Only proceed
   to the next hop once the current one is clean.

---

## Canonical mapping (single-version hops)

| Source → Target | Skill folder | Skill name |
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

Multi-hop example: **14 → 20** =
`14→15 → 15→16 → 16→17 → 17→18 → 18→19 → 19→20` (six sequential hops).

---

## Edge cases & red lines

- **Downgrade requested** (e.g. 17→15): reject. These skills are upgrade-only.
- **Out of range** (< 5.0 or > 20.0): reject with the supported range.
- **Only one version given**: assume it is the target; resolve source from the
  addon manifest / running instance, or ask. Never assume a source.
- **No migration facts here**: if the user asks "what changes in 17?", do **not**
  answer from memory — route to `odoo-16-to-17-migration` (or the relevant hop)
  and let that skill answer from its cookbook.
- **Version-scope discipline**: a per-version skill only covers its own jump.
  Do not let a 16→17 discussion leak 18→19 items; the concrete skill enforces
  this via its own red lines. The router's job is only to pick the right skill.

---

## Companion resources

- `scripts/route.py` — version parser + hop planner + folder-existence check.
- `README.md` — same mapping table, quick-reference form.
- Each `odoo-migration/odoo-{X}-to-{Y}-migration/` folder owns the real migration knowledge and its
  `references/` (each carrying a `> Zone:` header for Core/CE/EE alignment).
