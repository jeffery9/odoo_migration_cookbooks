---
name: migration-knowledge-forge
description: Meta-skill that manufactures migration knowledge artifacts for ANY Odoo version pair (17→18, 18→19, 19→20, …; other products by parameterization). Enforces a two-artifact contract per version pair — a Cookbook (authored first, the source of truth) and a Migration Skill (forged second, fact-aligned to the Cookbook) — and a mandatory three-zone cookbook structure (Core framework / CE applications / EE applications). Use when asked to (a) repair a clipped/broken source PDF book and rebuild it as a clean cookbook, (b) author a new migration cookbook volume from two version branches, (c) mine verified API deltas between two versions (def/export/keyword diffs with provenance), or (d) scaffold a new migration agent skill (SKILL.md + references + scanner + markdown QA). Encapsulates the pipelines, design system, provenance rules and QA gates used to produce the Odoo 19→20 cookbook Volume I (fixed edition), Volume II and the odoo-19-to-20-migration skill. Carries **method only**: Odoo version facts (branch structure matrix, change ownership, counter-examples) live in the workspace knowledge base `Odoo_Version_Knowledge.md`, never in this skill's references.
version: 1.2.0
author: Independent (forge of the Odoo Migration Cookbook I/II + odoo-19-to-20-migration skill)
category: meta
odoo_versions: ["any"]
tags: [meta, cookbook, pdf-repair, weasyprint, skill-authoring, source-diff, provenance, markdown-qa]
---

# Migration Knowledge Forge (meta-skill)

## Goal

Turn *raw migration evidence* (a clipped PDF book, two source branches, a set of
deprecation greps) into *shippable migration artifacts*: a typeset cookbook PDF
and/or an agent skill with verified reference tables and a CI scanner.

## Product contract (two artifacts, strict order)

A version pair (Odoo X.0 → Y.0) always ships **exactly two artifacts, in this order**:

1. **Cookbook** — the human-readable authoritative migration book: every real X→Y
   breaking change, written "background + Before/After + source + verify status",
   **and organised into three zones** (Core / CE / EE, see below).
   Produced **first**; it is the single source of truth for facts.
2. **Migration Skill** (`OdooXXtoYYMigration/`) — the executable agent skill: Cookbook
   facts compressed into provenance-tagged `references/` tables + an `upgrade_code`
   codemod hook. Produced **second**; must stay fact-aligned to the Cookbook (no new claims).

Order is non-negotiable: the Skill is the Cookbook's *executable compression*, not an
independent source. On any conflict, the Cookbook + upstream sources (S1–S3 in
`references/source-diff-mining.md`) win and the Skill is patched back.

## Cookbook zones — Core / CE / EE (mandatory)

Every cookbook splits its change chapters into **three parts, in this order**:

| Zone | Part heading | Holds |
|---|---|---|
| Core | `第一部分 · 内核与技术框架（Core）` | kernel/runtime, package layout, exports, ORM engine, security engine, view/frontend engine, HTTP/binary/report engine, **`base` / `web` / `mail`** infrastructure modules, tooling (`upgrade_code`) |
| CE | `第二部分 · CE 应用（Community addons）` | community business modules: `product`, `uom`, `stock`, `mrp`, `purchase`, `sale`, `account`, `payment`, `hr*`, `website*` |
| EE | `第三部分 · EE 应用（Enterprise modules）` | modules shipped only by the enterprise repository |

`base`, `web` and `mail` are **Core** even though they live in an addons directory:
they are the substrate every business model inherits (`res.partner`, `res.bank`,
`res.partner.bank`, `mail.thread`), so a rename there breaks the whole tree.

Rules that make the split decidable (full procedure, hard cases and heading contract
in `references/cookbook-zoning.md`):

1. Classify by **symbol kind first** (package/import/export, runtime floor, engine API,
   field *parameter*, view type, `ir.*` model, CLI/codemod → Core).
2. Then by **infrastructure module** (`base` / `web*` / `mail` → Core).
3. Then by **repository in the target tree** (enterprise-only → EE, else CE).
4. When in doubt → **CE**; Core is a curated list, never "anything low-level".
5. **One change, one home.** It appears in full exactly once, in its owning zone; other
   zones carry a two-line cross-zone pointer, never a duplicate entry.
6. Inside a zone, order chapters by **dependency**, not importance.
7. `第 0 章` carries a **zone ledger** table (区域 / 章节区间 / 章数 / 变更条目), and
   exactly one cross-zone chapter (`迁移实战清单`) closes the numbered chapters.

The Skill mirrors the split: each `references/*.md` declares `> Zone: CORE|CE|EE|CE+EE`
and the Skill README ships a reference → zone → cookbook-chapter table.

## Pipelines (pick by input)

| Input | Pipeline | Entry points |
|---|---|---|
| PDF whose tables/code are clipped at a container edge | A. Repair & rebuild | `scripts/pdf_extract.py` → completion pass → `scripts/booklib.py` → `scripts/verify_pdf.py`; procedure in `references/cookbook-pipeline.md` |
| Two version branches (git refs) of a product | B. Mine verified deltas | `scripts/branch_diff.py` + rules in `references/source-diff-mining.md` |
| Verified delta notes that must become a book | C. Author a cookbook volume | `scripts/booklib.py` (design system in `references/design-system.md`) + three-zone structure in `references/cookbook-zoning.md` |
| Verified delta notes that must become an agent skill | D. Forge a skill | `scripts/skill_scaffold.py` (Odoo one-shot `--odoo --versions "X.0,Y.0"` builds cookbook skeleton + skill + consistency gate) + conventions in `references/skill-authoring.md` |
| Any markdown/PDF artifact produced here | E. QA gate | `scripts/check_markdown.py`, `scripts/normalize_markdown.py`, `scripts/check_zones.py`, `scripts/verify_pdf.py` |
| A new Odoo version pair (5→6 … 19→20, or any future pair) | F. Instantiate pair | `references/pair-instantiation.md` (procedure, presets, codemod-target rule) + `scripts/skill_scaffold.py --odoo` (one-shot cookbook+skill+gate) + `scripts/branch_diff.py`; branch facts in `Odoo_Version_Knowledge.md` §2 |
| Cross-version core-model tracking (≥2 pairs exist) | G. Cross-version index | `references/cross-version-models.md` + `scripts/diff_core_models.py`; ownership rulings in `Odoo_Version_Knowledge.md` §3/§4 |

## Scope boundary — what this skill does NOT hold

This skill holds **method** only: pipelines, provenance rules, design system, QA gates,
tooling. It holds **no Odoo version facts**. Which branch ships `odoo/orm`, which pair owns
`account.invoice`→`account.move`, which folklore is wrong — all of that lives in the
workspace knowledge base, not here:

| Question | Where it lives |
|---|---|
| Who owns a breaking change (5→20)? Any counter-examples? | `Odoo_Version_Knowledge.md` §3 / §4 |
| What does branch X.0 look like structurally? | `Odoo_Version_Knowledge.md` §2 |
| What changed at the core **business-model** layer? | `Core_Models_Changelog.md` |
| What changed in one specific pair? | that pair's `../cookbooks/Odoo_Migration_Cookbook_X_to_Y.md` + `OdooXXtoYYMigration/references/` |

Rule: when a new version fact is confirmed, write it to the knowledge base and *link* to it
from the artifact — never grow a facts table inside `references/`. A skill that starts
accumulating version knowledge has stopped being reusable across pairs.

## Instantiating a version pair (pipeline F)

1. Read the pair's structural facts in `Odoo_Version_Knowledge.md` §2 (models layout,
   orm/osv/http package era, upgrade_code availability, view type, Python floor).
2. Run the pair preset of `scripts/branch_diff.py` (old-path:new-path pairs where modules moved).
3. Codemods: always run `upgrade_code` from the **target** branch; no codemods for targets ≤17.
4. Continue with pipelines **B → C (cookbook first) → D (skill second)**. The fastest
   correct start is the one-shot scaffold `scripts/skill_scaffold.py --odoo --versions
   "<old>.0,<new>.0"` (step 6 of `references/pair-instantiation.md`): it materialises
   the zoned cookbook skeleton, the skill folder, and the consistency gate in one command,
   with the folder/`name:` auto-derived as `odoo-<old>-to-<new>-migration`. Then fill the
   cookbook first and derive the skill `references/` from it. If a cookbook already exists,
   B → D suffices. The Skill must derive from the Cookbook — never authored independently.
5. Split the cookbook into the three zones before writing prose: sort the mined changes
   through the Core/CE/EE tests (`references/cookbook-zoning.md` §2), then fill chapters
   in dependency order inside each zone. Retrofitting a topic-ordered book means
   renumbering chapters **and** every `§N.M` reference in one commit.

## Completion / provenance hierarchy (mandatory)

When source content is missing (clipped cells, renamed APIs), complete it in this order and
record the tier for every completed value:

1. **Uploaded/derived doc** — the same value visible elsewhere in the corpus (cross-page, appendix).
2. **Public source tree** — verify against the target branch file (fetch raw, grep, quote the file).
3. **Reconstruction** — semantics/parallel phrasing; MUST be flagged in the book changelog and,
   for Enterprise-only items, tagged **[EE-verify]** (never presented as verified).

Never invent identifiers: an xml-id/method name that cannot be located in the target tree stays
unwritten or flagged.

## Hard rules

- **Version-scope red lines (mandatory, first check):** before listing any breaking change
  in an X→Y artifact, confirm it *first appears at ≥ X.0 and ≤ Y.0*. Consult the workspace
  knowledge base `Odoo_Version_Knowledge.md` §3/§4 — the single canonical ownership table
  (this skill deliberately does not carry its own copy). A change owned by another pair
  (e.g. `account.invoice`→`account.move` is 12→13, not 11→12; `openerp`→`odoo` is 9→10,
  not 11→12) must **not** be re-listed as a new break. Mis-attribution is the #1 error this
  forge guards against.
- Books: no text may cross the content right edge — `verify_pdf.py` enforces 0 overflow spans;
  tables use fixed page-width layout with wrapping chips/code (`overflow-wrap: anywhere`).
- Books: keep the house design system (`references/design-system.md`); strip publisher PII/branding
  on request via a sanitize pass over the model before rendering.
- Skills: `SKILL.md` frontmatter + progressive-disclosure `references/` + stdlib `scripts/`;
  scanner exits 1 on findings (CI gate); every mapping row cites its reference anchor.
- Markdown: strict-renderer safe — run `check_markdown.py` (0 issues) after `normalize_markdown.py`.
- Every artifact ships a provenance appendix: branches/files/commands and the date checked.
- **Zone red line (cookbook):** every change is classified into exactly one zone, listed
  in full once there, and cross-referenced (two lines) from the others. `base`, `web`,
  `mail` are Core regardless of directory. A book without the three part dividers, a zone
  ledger, and contiguous per-chapter section numbers fails `check_zones.py` and is not
  shippable — run it beside `check_markdown.py`.
- **Scanner smoke test (per skill):** build a minimal addon that exercises every PATTERNS
  entry, run `scan_addon.py`; it MUST exit 1 with **all** pattern ids hit (none silently
  missed). A clean addon (no patterns present) MUST exit 0. This is the skill's CI gate.
- **Bidirectional consistency (per pair):** after edits, run the pair's
  `check_cookbook_consistency.py` — the Cookbook and `references/` must cover each other's
  core change tokens with zero drift. This catches Skill/Cookbook divergence.

## Intermediate artifact archive (work/{version}/)

Keep each pair's research & QA assets under **`work/{version}/`** (e.g. `work/18to19/`)
so later revisions (confirm `[verify]` items, extend content, render PDF) reuse them
instead of re-deriving. At minimum archive three (see `references/intermediate-archive.md`):

- `RESEARCH_SOURCES.md` — official Changelog PR map + which community source proved which
  change + CE/EE verification entry points.
- `VERIFY_TRACKER.md` — per-item `[verify]`/`[EE-verify]` status, action and progress; on
  confirmation, remove the flag from **both** the Cookbook and `references/`.
- a consistency script (e.g. `check_cookbook_consistency.py`) — run after edits to prove the
  Cookbook and `references/` cover each other's core change tokens (no drift).

## Quality gates (per version pair)

**Cookbook (artifact 1)** — single volume; covers the X→Y breaking surface
(background + Before/After + source + verify status); **three parts in the canonical
order with a zone ledger, one cross-zone chapter, no duplicated entries**;
version-scope verified (no pre-X.0 or non-X→Y rows); `[verify]`/`[EE-verify]` flagged;
ships a provenance appendix; `check_zones.py` ⇒ 0 violations; `verify_pdf.py` ⇒ 0
overflow spans (if rendered).

**Skill (artifact 2)** — `references/` covers the same surface (topics/files as needed,
not a fixed set); every row carries a provenance anchor; `[verify]`/`[EE-verify]` match the
Cookbook; `upgrade_code` list names only scripts that actually fire for `--to Y.0`;
`check_markdown.py` ⇒ 0 issues; scanner clean-addon ⇒ exit 0; SKILL.md frontmatter
parses as YAML; consistency script ⇒ Cookbook ↔ `references/` no drift.

## Worked examples (this forge's output)

- **15 version pairs, 5.0 → 20.0** — each ships the two-artifact contract (Cookbook +
  `OdooXXtoYYMigration/` skill with 6 references + scanner): `../cookbooks/Odoo_Migration_Cookbook_*_to_*.md`
  plus `odoo-migration/odoo-5-to-6-migration/` … `odoo-migration/odoo-19-to-20-migration/`. Pairs ≤17 are **pure-hand** (no
  `upgrade_code`); 18→20 ship codemods (see `Odoo_Version_Knowledge.md` §2).
- `../cookbooks/Odoo_Migration_Cookbook_19_to_20.md` — the **first zoned book** (v1.2 contract):
  14 chapters in three parts + one cross-zone chapter, zone ledger in §0.3, `check_zones.py`
  clean. `base`/`mail` items moved out of the CE part into Core ch. 7 — the split is a
  factual claim, not a layout choice.
- `pdf/Odoo_Migration_Cookbook_19_to_20_fixed.pdf` — pipeline A (45 clipped spans restored).
- `pdf/Odoo_Migration_Cookbook_19_to_20_Vol2_Closing_the_Gaps.pdf` — pipelines B+C (8 chapters).
- `odoo-migration/odoo-19-to-20-migration/` — pipeline D (skill with 6 references + scanner).
- `Core_Models_Changelog.md` + `scripts/diff_core_models.py` — pipeline G: the cross-version
  core-model index (5→20) and its model/field diff tool.

### Codemod reality (settles the hand-vs-automated split)

`odoo-bin upgrade_code` exists only in the **18.0+** tree. Therefore:

- **5 → 17: pure hand** — every break is a manual mapping row / OpenUpgrade script; the
  skill ships a `manual` scanner with no `auto` patterns.
- **18 → 20: codemod-assisted** — run `upgrade_code` from the *target* branch; `auto`
  scanner patterns mirror the firing codemod scripts (version-stamped prefixes).
- Forging a pair ≤17: do **not** invent `auto` patterns; mark all PATTERNS `manual`.
