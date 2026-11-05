#!/usr/bin/env python3
"""Bidirectional consistency check: ../../cookbooks/Odoo_Migration_Cookbook_16_to_17.md <-> odoo-migration/odoo-16-to-17-migration/references/*.md

Each canonical 16->17 token must appear in BOTH the cookbook (human narrative)
and at least one reference file (machine-readable mapping). Case-insensitive.
Every reference file must also be cited by the cookbook (no orphan reference).
Exit code 1 on any failure (CI gate), 0 when fully aligned.

Stdlib only.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COOKBOOK = ROOT / "cookbooks/Odoo_Migration_Cookbook_16_to_17.md"
REFS_DIR = ROOT / "odoo-migration/odoo-16-to-17-migration" / "references"

# Tokens (lowercased) that MUST appear in both the cookbook and the references.
# They encode the verified 16->17 breaking surface plus the red lines that keep
# the pair honest; drift means one artifact was edited without the other.
TOKENS = [
    # views
    "attrs", "states", "column_invisible", "o_setting", "invisible",
    # orm / framework
    "post_init_hook", "uninstall_hook", "get_resource_path", "file_path",
    "name_get", "_compute_display_name", "python 3.10", "upgrade_code",
    "libsass", "sql()",
    # discuss / mail
    "mail.channel", "discuss.channel", "message_post", "body_is_html",
    "mail.alias.domain", "mail.message.translation",
    # accounting
    "account.tax.template", "_get_chart_template_data", "account.invoice.send",
    "account.move.send", "ir.server.object.lines", "update_path",
    "l10n_generic_coa",
    # payment
    "payment.method", "payment.icon", "payment_icon_ids", "payment_method_ids",
    # business models
    "repair.fee", "note.note", "project_todo", "sms.api", "smsapi",
    "mail.activity.plan", "hr.plan", "product.document", "sale.order.discount",
    "stock.immediate.transfer", "mrp.immediate.production",
    "mailing.subscription", "spreadsheet.mixin", "ir.model.inherit",
    "sale_quotation_builder", "sale_pdf_quote_builder",
    # red lines / scope guards
    "tree", "kanban-box", "group_operator", "check_access_rights",
    "bootstrap", "jquery", "werkzeug",
]

# Zone-alignment contract: every reference file must declare a `> Zone:` header
# (within its first 6 lines) using only the valid tokens below (combinable with +).
VALID_ZONE_TOKENS = {"CORE", "CE", "EE"}
ZONE_HEADER_RE = None  # lazy import re inside helper to keep stdlib-only clarity


def parse_zone(line: str):
    """Return the set of zone tokens declared on a '> Zone: ...' line, or empty set."""
    import re
    m = re.match(r">\s*Zone:\s*(.+)", line.strip())
    if not m:
        return set()
    return {t.strip().upper() for t in m.group(1).split("+") if t.strip()}


def main():
    if not COOKBOOK.exists():
        print(f"MISSING cookbook: {COOKBOOK}")
        sys.exit(1)
    cookbook = COOKBOOK.read_text(encoding="utf-8").lower()

    ref_text = ""
    ref_files = sorted(REFS_DIR.glob("*.md")) if REFS_DIR.exists() else []
    for f in ref_files:
        ref_text += f.read_text(encoding="utf-8").lower() + "\n"

    missing_cookbook = [t for t in TOKENS if t not in cookbook]
    missing_refs = [t for t in TOKENS if t not in ref_text]

    print(f"Cookbook: {COOKBOOK.name}  ({len(cookbook)} chars)")
    print(f"References: {len(ref_files)} file(s)  ({len(ref_text)} chars)")
    print(f"Tokens checked: {len(TOKENS)}")

    ok = True
    if missing_cookbook:
        ok = False
        print(f"\n[FAIL] tokens MISSING from cookbook ({len(missing_cookbook)}):")
        for t in missing_cookbook:
            print(f"   - {t}")
    if missing_refs:
        ok = False
        print(f"\n[FAIL] tokens MISSING from references ({len(missing_refs)}):")
        for t in missing_refs:
            print(f"   - {t}")

    orphan = []
    for f in ref_files:
        if f.stem.lower() not in cookbook:
            orphan.append(f.stem)
    if orphan:
        ok = False
        print(f"\n[FAIL] reference files NOT cited in cookbook ({len(orphan)}):")
        for s in orphan:
            print(f"   - references/{s}.md")

    # Zone-header alignment: every reference must declare a valid > Zone: header
    # within its first 6 lines, and the cookbook must itself carry the §0.1 ledger.
    for f in ref_files:
        text = f.read_text(encoding="utf-8")
        head = text.splitlines()[:6]
        zone_line = next((ln for ln in head if ln.strip().startswith("> Zone:")), None)
        if zone_line is None:
            ok = False
            print(f"\n[FAIL-zone] reference '{f.name}' has no '> Zone:' header")
            continue
        tokens = parse_zone(zone_line)
        if not tokens:
            ok = False
            print(f"\n[FAIL-zone] reference '{f.name}' has empty Zone")
        for tok in tokens:
            if tok not in VALID_ZONE_TOKENS:
                ok = False
                print(f"\n[FAIL-zone] reference '{f.name}' invalid Zone token '{tok}'")
    if "### 0.1" not in cookbook and "0.1 三区域" not in cookbook and "三区域账本" not in cookbook:
        ok = False
        print("\n[FAIL-zone] cookbook missing §0.1 three-zone ledger")

    if ok:
        print(f"\nPASS: all {len(TOKENS)} tokens present in BOTH cookbook and "
              f"references; all {len(ref_files)} reference files cited.")
        sys.exit(0)
    print("\nCONSISTENCY FAILED — fix drift between cookbook and references.")
    sys.exit(1)


if __name__ == "__main__":
    main()
