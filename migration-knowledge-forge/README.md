# migration-knowledge-forge — meta-skill

Forges migration knowledge artifacts: repaired/rebuilt cookbook PDFs, new
cookbook volumes mined from two version branches, migration agent skills, and a
cross-version core-model changelog. It encapsulates the pipelines that produced the
Odoo **5.0 → 20.0** body of work — 15 version-pair cookbooks + skills (5→6 … 19→20,
pure-hand ≤17, codemod-assisted 18→20), the 19→20 Volume I (fixed) / Volume II
*Closing the Gaps*, and the `Core_Models_Changelog.md` index — parameterized so other
version pairs/products can reuse them.

**Product contract:** each version pair ships exactly **two** artifacts, in order —
a **Cookbook** (authored first, the source of truth) then a **Migration Skill**
(forged second, fact-aligned to the Cookbook). See `SKILL.md`. Cookbooks are
**zoned**: every change chapter sits in one of three parts — **Core** (framework,
including the `base` / `web` / `mail` infrastructure modules), **CE** (community
applications), **EE** (enterprise applications) — with a zone ledger in chapter 0 and
exactly one cross-zone chapter. See `references/cookbook-zoning.md`.

## Contents

```
migration-knowledge-forge/
├── SKILL.md                        # meta-skill: pipelines, provenance hierarchy, hard rules
├── README.md
├── references/
│   ├── cookbook-zoning.md          # C/D: three-zone structure (Core / CE / EE), decision rules, heading contract
│   ├── cookbook-pipeline.md        # A: clipped-PDF repair → model → completion → render → verify
│   ├── source-diff-mining.md       # B: two-ref diff mining + S1–S6 research ranking
│   ├── skill-authoring.md          # D: skill layout, frontmatter, references, scanner, QA
│   ├── design-system.md            # C: house CSS tokens, anti-clipping rules, zone part dividers
│   ├── pair-instantiation.md       # F: procedure, branch_diff presets, codemod-target rule
│   ├── cross-version-models.md     # G: cross-version core-model index pattern + diff tool
│   └── intermediate-archive.md     # work/<version>/ convention: research map, verify tracker, consistency script
└── scripts/
    ├── pdf_extract.py              # PDF → model.json (geometry-driven, clip detection)
    ├── booklib.py                  # design system + HTML emitters + WeasyPrint render
    ├── verify_pdf.py               # overflow-span + required-string QA gate
    ├── branch_diff.py              # defs/classes/exports/grep diffs between two refs
    ├── skill_scaffold.py           # new skill folder skeleton (+ QA scripts copied in); Odoo one-shot --odoo builds cookbook+skill+consistency gate
    ├── check_markdown.py           # markdown compatibility linter (strict renderers)
    ├── check_zones.py              # three-zone structure gate (parts, ledger, section numbering)
    ├── normalize_markdown.py       # blank-line boundary normalizer (idempotent)
    └── diff_core_models.py         # G: model/field-level cross-version diff (branch_diff specialisation)
```

**Scope boundary:** this skill ships **method only**. It deliberately holds no Odoo version
facts — no branch matrix, no change-ownership table, no counter-example list. Those are
knowledge-base content and live at the workspace root: `Odoo_Version_Knowledge.md` (framework/
API-level ownership + branch structure) and `Core_Models_Changelog.md` (core business models).
When a new version fact is confirmed, write it there and link to it from the artifact; a
`references/` file that grows version facts has stopped being pair-agnostic.

## Install & use

Copy the folder into your skills/plugins directory. Typical invocations:

```bash
python3 scripts/pdf_extract.py --pdf broken.pdf --out model.json
python3 scripts/branch_diff.py --repo odoo/odoo --a 19.0 --b 20.0 --pairs "odoo/tools/__init__.py" --kind exports
python3 scripts/diff_core_models.py --repo /path/to/odoo --ref-a 19.0 --ref-b 20.0 --model res.partner   # local git, no network
python3 scripts/skill_scaffold.py --dir ./NewSkill --name new_migration --title "New 1→2" --description "…"
python3 scripts/skill_scaffold.py --odoo --versions "20.0,21.0"   # one-shot: cookbook skeleton + odoo-20-to-21-migration skill + work/20to21 consistency gate
python3 scripts/verify_pdf.py --pdf book.pdf --must-file completed.txt
python3 scripts/check_markdown.py SKILL.md references/*.md
python3 scripts/check_zones.py ../cookbooks/Odoo_Migration_Cookbook_19_to_20.md   # three-zone gate, exit 1 on violations
python3 scripts/check_zones.py --self-test                           # gate the gate
```

Python deps for rendering: `pymupdf`, `weasyprint`; system deps (Debian):
`apt-get install libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libharfbuzz-subset0 fontconfig`
plus the house fonts (Libre Baskerville, IBM Plex Mono) via `fc-cache` — see
`references/design-system.md`. All other scripts are stdlib.

## Provenance & honesty rules

Completed values record their tier (corpus doc / public source / reconstruction);
vendor-private items stay **[EE-verify]**. Books ship a verification appendix;
skills carry a provenance column per mapping row.
