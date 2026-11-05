#!/usr/bin/env python3
"""Bidirectional consistency check: ../../cookbooks/Odoo_Migration_Cookbook_15_to_16.md <-> odoo-migration/odoo-15-to-16-migration/references/*.md

Verifies that every core 15->16 breaking-surface token appears in BOTH the
cookbook (the human-readable fact baseline) and at least one reference file
(the machine-readable skill). A drift on either side fails the check.

Stdlib only. Exit 0 = consistent, 1 = drift found.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COOKBOOK = ROOT / "cookbooks/Odoo_Migration_Cookbook_15_to_16.md"
REF_DIR = ROOT / "odoo-migration/odoo-15-to-16-migration" / "references"

# Each concept: a label and a list of regex alternatives. The concept passes only
# if at least one alternative is found in the cookbook AND in >=1 reference file.
CONCEPTS = [
    # --- payment ---------------------------------------------------------
    ("payment.acquirer -> payment.provider", [r"payment\.acquirer", r"payment\.provider"]),
    ("acquirer_id -> provider_id", [r"acquirer_id", r"provider_id"]),
    ("acquirer_reference -> provider_reference", [r"acquirer_reference", r"provider_reference"]),
    ("acquirer_ref -> provider_ref", [r"acquirer_ref", r"provider_ref"]),
    ("acquirer provider field -> code", [r"`code`", r"provider\.code"]),
    ("_handle_feedback_data -> _handle_notification_data",
     [r"_handle_feedback_data", r"_handle_notification_data"]),
    ("payment_test -> payment_demo", [r"payment_test", r"payment_demo"]),
    ("payment_transfer -> payment_custom", [r"payment_transfer", r"payment_custom"]),
    # --- loyalty ---------------------------------------------------------
    ("coupon.program -> loyalty.program", [r"coupon\.program", r"loyalty\.program"]),
    ("coupon.reward -> loyalty.reward", [r"coupon\.reward", r"loyalty\.reward"]),
    ("coupon.coupon -> loyalty.card", [r"coupon\.coupon", r"loyalty\.card"]),
    ("gift.card -> loyalty.card", [r"gift\.card", r"loyalty\.card"]),
    ("discount fields moved program -> reward", [r"discount_percentage", r"discount_mode"]),
    ("product.tag added (16.0)", [r"product\.tag"]),
    # --- accounting / analytic -------------------------------------------
    ("account.financial.html.report removed -> account.report",
     [r"account\.financial\.html\.report", r"account\.report"]),
    ("account.tax.report -> account.report", [r"account\.tax\.report", r"account\.report\.line"]),
    ("account.account.type removed -> account_type", [r"account\.account\.type", r"account_type"]),
    ("analytic tags -> analytic_distribution", [r"analytic_tag_ids", r"analytic_distribution"]),
    ("account.analytic.group -> account.analytic.plan",
     [r"account\.analytic\.group", r"account\.analytic\.plan"]),
    ("tax_totals_json -> tax_totals (Binary)", [r"tax_totals_json", r"tax_totals"]),
    # --- model renames ---------------------------------------------------
    ("stock.production.lot -> stock.lot", [r"stock\.production\.lot", r"stock\.lot"]),
    ("stock.location.route -> stock.route", [r"stock\.location\.route", r"stock\.route"]),
    ("mail.channel.partner -> mail.channel.member",
     [r"mail\.channel\.partner", r"mail\.channel\.member"]),
    ("cancel models -> template.reset.mixin", [r"sms\.cancel", r"template\.reset\.mixin"]),
    # --- translation -----------------------------------------------------
    ("ir_translation removed -> jsonb", [r"ir_translation"]),
    ("get_field_translations / update_field_translations",
     [r"get_field_translations", r"update_field_translations"]),
    # --- ORM / API -------------------------------------------------------
    ("get_access_action -> _get_access_action", [r"get_access_action", r"_get_access_action"]),
    ("fields_view_get -> get_view", [r"fields_view_get", r"get_view"]),
    ("flush/invalidate recordset added in 16.0", [r"invalidate_recordset", r"flush_recordset"]),
    ("fields.Json / Properties added", [r"fields\.Json", r"fields\.Properties"]),
    ("@api.private added", [r"api\.private"]),
    # --- EE --------------------------------------------------------------
    ("sale.subscription -> sale.order family (EE)",
     [r"sale\.subscription", r"sale\.order\.template"]),
    ("calendar.appointment -> appointment (EE)", [r"calendar\.appointment", r"appointment\.type"]),
    ("rental.pricing -> product.pricing (EE)", [r"rental\.pricing", r"product\.pricing"]),
    # --- scope guards ----------------------------------------------------
    ("zero upgrade_code codemod (16.0)", [r"upgrade_code"]),
    ("attrs/states still valid in 16 (scope guard)", [r"attrs"]),
    ("<tree> still valid in 16 (scope guard)", [r"tree"]),
    ("api.multi is NOT 15->16 (counter-example)", [r"api\.multi"]),
    ("track_visibility is NOT 15->16 (counter-example)", [r"track_visibility"]),
    ("t-raw NOT removed (counter-example)", [r"t-raw"]),
    ("group_expand already in 15.0 (counter-example)", [r"group_expand"]),
]

# Every reference must declare its zone(s) on a `> Zone:` header (the three-zone
# contract shared with the cookbook §0.1). Accepted tokens: CORE / CE / EE, combined
# with '+', optionally followed by a parenthetical like "(CORE rows: ...)".
VALID_ZONE_TOKENS = {"CORE", "CE", "EE"}


def parse_zone(line: str):
    body = line.split(":", 1)[1]
    head = body.split("(")[0].strip()
    return [t for t in head.split("+") if t]


def main():
    if not COOKBOOK.exists():
        print(f"MISSING cookbook: {COOKBOOK}")
        sys.exit(1)
    refs = sorted(REF_DIR.glob("*.md")) if REF_DIR.exists() else []
    if not refs:
        print(f"MISSING references: {REF_DIR}")
        sys.exit(1)

    cookbook_text = COOKBOOK.read_text(encoding="utf-8")
    ref_text = "\n".join(r.read_text(encoding="utf-8") for r in refs)

    failures = []
    # Zone-header alignment: every reference must declare a valid > Zone: header
    # within its first 6 lines, and the cookbook must itself carry the §0.1 ledger.
    for r in refs:
        text = r.read_text(encoding="utf-8")
        head = text.splitlines()[:6]
        zone_line = next((ln for ln in head if ln.strip().startswith("> Zone:")), None)
        if zone_line is None:
            failures.append(f"  [zone missing] reference '{r.name}' has no '> Zone:' header")
            continue
        tokens = parse_zone(zone_line)
        if not tokens:
            failures.append(f"  [zone empty] reference '{r.name}' has empty Zone")
        for tok in tokens:
            if tok not in VALID_ZONE_TOKENS:
                failures.append(f"  [zone invalid] reference '{r.name}' invalid Zone token '{tok}'")
    if "### 0.1" not in cookbook_text and "0.1 三区域读法" not in cookbook_text:
        failures.append("  [zone missing] cookbook missing §0.1 three-zone ledger")

    checked = 0
    for label, alts in CONCEPTS:
        rx = re.compile("|".join(alts))
        in_cb = bool(rx.search(cookbook_text))
        in_ref = bool(rx.search(ref_text))
        checked += 1
        if not in_cb:
            failures.append(f"  [cookbook missing] {label}")
        if not in_ref:
            failures.append(f"  [reference missing] {label}")

    print(f"Checked {checked} core concepts across cookbook + {len(refs)} reference files.")
    if failures:
        print("CONSISTENCY FAILED:")
        for f in failures:
            print(f)
        sys.exit(1)
    print(f"OK — all {checked} core 15->16 concepts present in BOTH cookbook and references (zero drift).")
    sys.exit(0)


if __name__ == "__main__":
    main()
