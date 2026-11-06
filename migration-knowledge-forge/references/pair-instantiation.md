# Pipeline F — instantiate a new version pair

The forge is pair-parameterized: every pipeline takes the old/new refs explicitly, so a
new pair (17→18, 18→19, 19→20, …) can be started without re-discovery. This file is the
**procedure and tooling**; the **facts** (which branch has which package layout, who owns
which break) live in the workspace knowledge base — `Odoo_Version_Knowledge.md` (§2 matrix,
§3 ownership, §4 counter-examples). Never copy those facts into this skill's references.

## Procedure

1. **Read the pair's structural facts** in `Odoo_Version_Knowledge.md` §2 (models layout,
   orm/osv/http package era, `upgrade_code` availability, view type, Python floor).
2. **Build the ref pair** and run `scripts/branch_diff.py` with the preset for that pair
   (`Odoo_Version_Knowledge.md` §2.1) — or construct one from the §2 matrix wherever
   modules moved (old-path:new-path).
3. **Confirm every candidate** per `source-diff-mining.md` (successor grep,
   deprecated-vs-removed, EE/private flags) → delta tables with a provenance column.
4. **Check ownership** against `Odoo_Version_Knowledge.md` §3/§4 *before* writing any row:
   a change owned by another pair must not be re-listed as this pair's break.
5. **Codemods:** always run `upgrade_code` from the **target** branch — a release ships the
   scripts for the span that ends in it (per-branch availability: `Odoo_Version_Knowledge.md`
   §2). Targets without `upgrade_code` ⇒ manual mappings only.
6. **Scaffold (one shot):** `scripts/skill_scaffold.py --odoo --versions "X.0,Y.0"`.
   This writes *all three* artifacts at once — the zoned **cookbook skeleton**
   (`cookbooks/Odoo_Migration_Cookbook_X_to_Y.md`, already passes `check_zones.py`),
   the **skill** (`odoo-migration/odoo-{X}-to-{Y}-migration/` with `SKILL.md`,
   `README.md`, and three zoned `references/*.md` stubs), and the **consistency gate**
   (`work/{X}to{Y}/check_cookbook_consistency.py`). The folder name and `name:`
   frontmatter are auto-derived as `odoo-{X}-to-{Y}-migration` (identical — naming
   contract). Seed the scanner PATTERNS from the breaking rows (`auto` only when the
   target branch ships a codemod for it; **all `manual` for ≤17**).
7. **Cookbook** (fill the skeleton from step 6, *first*, before the skill is finished):
   author the content into the scaffolded skeleton via `scripts/booklib.py`
   (version-agnostic; cover/edition strings carry the pair); the skill `references/`
   are then derived from — and must stay aligned to — the cookbook.
8. **QA:** `check_markdown.py` 0 issues; `verify_pdf.py` 0 overflow spans (if rendered);
   scanner clean-addon exit 0 and smoke-addon exit 1 with every pattern hit; the pair's
   `check_cookbook_consistency.py` (Cookbook ↔ `references/` zero drift).
9. **Cross-version layer (2nd+ pair):** add the pair's business-model changes to
   `Core_Models_Changelog.md` per `cross-version-models.md`.

## `branch_diff.py` presets

Path shifts differ **per pair**, so the presets are kept with the branch facts in
`Odoo_Version_Knowledge.md` §2.1 — look them up there rather than copying them here.
Use `--kind defs|exports|classes|grep`; a 404 on one side is itself a finding.

## Discipline reminders

The full discipline (first-appears rule, Online/minor landing numbers, codemod-prefix
rule, deprecated-vs-removed, renamed-file caveat) is stated once in
`Odoo_Version_Knowledge.md` §1 — apply it there, don't fork it here. The only local
restatement worth keeping: **a change enters the X→Y artifact only if it first appears at
≥ X.0 and ≤ Y.0.**
