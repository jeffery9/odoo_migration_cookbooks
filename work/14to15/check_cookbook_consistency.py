#!/usr/bin/env python3
"""Consistency checker: ../../cookbooks/Odoo_Migration_Cookbook_14_to_15.md  <->  odoo-migration/odoo-14-to-15-migration/references/*.md

Exit 0 when every core token appears in BOTH the cookbook and at least one reference
file, and all expected reference files exist. Exit 1 otherwise.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COOKBOOK = ROOT / "cookbooks/Odoo_Migration_Cookbook_14_to_15.md"
REFS_DIR = ROOT / "odoo-migration/odoo-14-to-15-migration" / "references"

TOKENS = [
    # QWeb directives + the escaping trap
    "t-raw", "t-out", "t-esc", "Markup",
    # data-access API (the real 14→15 break, not an access-control change)
    "ir.model.fields", "_xmlid_lookup", "_xmlid_to_res_id",
    # mail rendering engines
    "inline_template", "mail.template", "render_engine", "#77074",
    # frontend / assets
    ".esm.js", "@odoo-module", "qweb",
    # tests (deprecated, NOT removed)
    "SavepointCase", "TransactionCase", "Environment.manage",
    # red-line check: belongs to 13→14, must stay documented as such
    "subtype_xmlid", "message_post",
    # core business models
    "payment_method_line_ids", "amount_by_group", "tax_exigible",
    "stock.inventory", "phone.validation.mixin", "detailed_type",
    # tooling
    "upgrade_code",
]

EXPECTED_REFS = [
    "orm-api.md", "views-qweb.md", "models-mapping.md",
    "security.md", "http-rpc-mail.md", "upgrade-code.md",
]

REF_ANCHORS = [f"references/{r}" for r in EXPECTED_REFS]

# Every reference must declare its zone(s) on a `> Zone:` header (the three-zone
# contract shared with the cookbook §0.1). Accepted tokens: CORE / CE / EE, combined
# with '+', optionally followed by a parenthetical like "(CORE rows: ...)".
VALID_ZONE_TOKENS = {"CORE", "CE", "EE"}


def parse_zone(line: str):
    body = line.split(":", 1)[1]
    head = body.split("(")[0].strip()
    return [t for t in head.split("+") if t]


def main():
    errors = []
    if not COOKBOOK.exists():
        print(f"MISSING cookbook: {COOKBOOK}"); sys.exit(1)
    cookbook_text = COOKBOOK.read_text(encoding="utf-8")

    ref_files = sorted(REFS_DIR.glob("*.md"))
    ref_texts = {f.name: f.read_text(encoding="utf-8") for f in ref_files}

    for r in EXPECTED_REFS:
        if r not in ref_texts:
            errors.append(f"missing reference file: {r}")

    # Zone-header alignment: every reference must declare a valid > Zone: header
    # within its first 6 lines, and the cookbook must itself carry the §0.1 ledger.
    for name, text in ref_texts.items():
        head = text.splitlines()[:6]
        zone_line = next((ln for ln in head if ln.strip().startswith("> Zone:")), None)
        if zone_line is None:
            errors.append(f"reference '{name}' missing '> Zone:' header (first 6 lines)")
            continue
        tokens = parse_zone(zone_line)
        if not tokens:
            errors.append(f"reference '{name}' has empty Zone")
        for tok in tokens:
            if tok not in VALID_ZONE_TOKENS:
                errors.append(f"reference '{name}' invalid Zone token '{tok}'")
    if "### 0.1" not in cookbook_text and "0.1 三区域读法" not in cookbook_text:
        errors.append("cookbook missing §0.1 three-zone ledger")

    for tok in TOKENS:
        in_cb = tok in cookbook_text
        in_ref = any(tok in t for t in ref_texts.values())
        if not in_cb:
            errors.append(f"token '{tok}' MISSING from cookbook")
        if not in_ref:
            errors.append(f"token '{tok}' MISSING from all references")

    for anchor in REF_ANCHORS:
        if anchor not in cookbook_text:
            errors.append(f"cookbook does not reference '{anchor}'")

    if errors:
        print("CONSISTENCY FAILED:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print(f"CONSISTENCY OK: {len(TOKENS)} tokens aligned across cookbook + "
          f"{len(EXPECTED_REFS)} references; all references anchored.")
    sys.exit(0)


if __name__ == '__main__':
    main()
