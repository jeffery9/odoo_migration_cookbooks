#!/usr/bin/env python3
"""Scan Odoo addons for 15-only APIs that Odoo 16 renamed/removed.

Part of the odoo-15-to-16-migration skill. Stdlib only.
Usage:
    python3 scan_addon.py /path/to/addons [--addon NAME] [--json] [--quiet]
Exit code: 1 when findings exist (CI gate), 0 when clean.
Each finding carries: file, line, pattern id, the 16.0 replacement, and the
reference file.

IMPORTANT — version scope / red lines:
  16.0 has NO `upgrade_code` codemod module (verified: odoo/upgrade_code is
  absent in 15.0, 16.0 and 17.0; it first appears in 18.0). So EVERY finding
  here is 'manual' — there is no automated rewrite for 15->16.

  Deliberately NOT flagged (they are NOT 15->16 breaks; flagging them produces
  systematic false positives):
    - `@api.multi`        -> removed in 13.0, cannot exist in working 15 code
    - `track_visibility`  -> removed in 19.0 (16/17/18 still read it as fallback)
    - `t-raw` / `t-esc`   -> deprecated since 15.0, never removed
    - Selection `group_expand` -> already available in 15.0
    - attrs/states, <tree>, name_get, get_resource_path -> 16->17 / 17->18 work
"""
import argparse
import json
import re
import sys
from pathlib import Path

# id, extensions, regex, mode(always 'manual' for 15->16), fix, reference
PATTERNS = [
    # --- payment restructure (headline break) -----------------------------
    ('pay-acquirer-model', {'py', 'xml'}, re.compile(r'payment\.acquirer\b'),
     'manual', "rename model payment.acquirer -> payment.provider (payment restructure 16.0)", 'payment-loyalty.md'),
    ('pay-acquirer-id', {'py', 'xml'}, re.compile(r'\bacquirer_id\b'),
     'manual', "rename field acquirer_id -> provider_id (payment 16.0)", 'payment-loyalty.md'),
    ('pay-acquirer-ref', {'py', 'xml'}, re.compile(r'\bacquirer_reference\b|\bacquirer_ref\b'),
     'manual', "rename acquirer_reference -> provider_reference / acquirer_ref -> provider_ref (payment 16.0)", 'payment-loyalty.md'),
    ('pay-feedback-method', {'py'}, re.compile(r'_handle_feedback_data|_process_feedback_data'),
     'manual', "rename _handle_feedback_data/_process_feedback_data -> _handle_notification_data/_process_notification_data (payment 16.0)", 'payment-loyalty.md'),
    ('pay-acquirer-xmlid', {'py', 'xml'}, re.compile(r'payment\.payment_acquirer_'),
     'manual', "xmlid/ref payment.payment_acquirer_* -> payment.payment_provider_* (payment 16.0)", 'payment-loyalty.md'),
    ('dep-payment-test', {'py'}, re.compile(r"['\"](payment_test|payment_transfer)['\"]"),
     'manual', "manifest depends: payment_test -> payment_demo, payment_transfer -> payment_custom (module rename 16.0)", 'payment-loyalty.md'),

    # --- coupon -> loyalty ------------------------------------------------
    ('loy-coupon-model', {'py', 'xml'}, re.compile(r'coupon\.(program|reward|rule|coupon)\b'),
     'manual', "rename coupon.program/reward/rule/coupon -> loyalty.program/reward/rule/card (coupon->loyalty 16.0)", 'payment-loyalty.md'),
    ('loy-gift-card', {'py', 'xml'}, re.compile(r'gift\.card\b'),
     'manual', "rename model gift.card -> loyalty.card (gift cards absorbed by loyalty 16.0)", 'payment-loyalty.md'),
    ('loy-field-moved', {'py', 'xml'}, re.compile(r'\b(discount_percentage|discount_type|maximum_use_number|promo_applicability)\b'),
     'manual', "discount_percentage/discount_type/reward_type MOVED program -> loyalty.reward; maximum_use_number -> max_usage, promo_applicability -> applies_on on program (16.0)", 'payment-loyalty.md'),
    ('dep-coupon', {'py'}, re.compile(r"['\"](coupon|sale_coupon|sale_coupon_delivery|website_sale_coupon|website_sale_coupon_delivery|pos_coupon|pos_gift_card|gift_card|sale_gift_card|website_sale_gift_card)['\"]"),
     'manual', "manifest depends: coupon*/gift_card* -> loyalty/sale_loyalty/website_sale_loyalty/pos_loyalty (16.0)", 'payment-loyalty.md'),

    # --- accounting: report engine rewrite + account type -----------------
    ('acct-financial-html-report', {'py', 'xml'}, re.compile(r'account\.financial\.html\.report\b'),
     'manual', "account.financial.html.report family REMOVED in 16.0 — reports must be rebuilt on account.report + *.report.handler (no equivalent parent class)", 'account-analytic-reports.md'),
    ('acct-tax-report', {'py', 'xml'}, re.compile(r'account\.tax\.report\b'),
     'manual', "rename account.tax.report/account.tax.report.line -> account.report/account.report.line (16.0)", 'account-analytic-reports.md'),
    ('acct-report-removed', {'py', 'xml'}, re.compile(r'account\.(aged\.(partner|payable|receivable)|general\.ledger|partner\.ledger|coa\.report|cash\.flow\.report|sales\.report|generic\.tax\.report|intrastat\.report|multicurrency\.revaluation|assets\.report|analytic\.report|accounting\.report|common\.report|print\.journal|bank\.reconciliation\.report|disallowed\.expenses\.report)\b'),
     'manual', "standalone report model REMOVED in 16.0 -> corresponding *.report.handler (see reference table)", 'account-analytic-reports.md'),
    ('acct-account-type', {'py', 'xml'}, re.compile(r'account\.account\.type\b|\buser_type_id\b'),
     'manual', "account.account.type model REMOVED -> account.account.account_type Selection; rename user_type_id -> account_type (16.0)", 'account-analytic-reports.md'),
    ('acct-analytic-tag', {'py', 'xml'}, re.compile(r'analytic_tag_ids|account\.analytic\.tag\b'),
     'manual', "analytic tags REMOVED in 16.0 -> analytic_distribution (fields.Json, {account_id: percent}); see migration recipe", 'account-analytic-reports.md'),
    ('acct-tax-totals', {'py', 'xml'}, re.compile(r'tax_totals_json'),
     'manual', "rename tax_totals_json (Char) -> tax_totals (Binary) on account.move / sale.order; QWeb renders silently empty otherwise (16.0)", 'orm-api.md'),
    ('acct-cashbox', {'py', 'xml'}, re.compile(r'account\.bank\.statement\.cashbox|account\.cashbox\.line|\bcash\.box\.out\b|account\.bank\.statement\.closebalance'),
     'manual', "cashbox models REMOVED in 16.0 (account.bank.statement.cashbox / cash.box.out / ...) — drop the logic", 'account-analytic-reports.md'),

    # --- model renames ----------------------------------------------------
    ('model-stock-lot', {'py', 'xml'}, re.compile(r'stock\.production\.lot\b'),
     'manual', "rename model stock.production.lot -> stock.lot (16.0)", 'models-mapping.md'),
    ('model-stock-route', {'py', 'xml'}, re.compile(r'stock\.location\.route\b'),
     'manual', "rename model stock.location.route -> stock.route (16.0); field route_ids is unchanged", 'models-mapping.md'),
    ('model-analytic-group', {'py', 'xml'}, re.compile(r'account\.analytic\.group\b'),
     'manual', "rename model account.analytic.group -> account.analytic.plan, field group_id -> plan_id (16.0). NB: there is NO 'account_analytic' module", 'models-mapping.md'),
    ('model-channel-member', {'py', 'xml'}, re.compile(r'mail\.channel\.partner\b'),
     'manual', "rename model mail.channel.partner -> mail.channel.member (16.0)", 'models-mapping.md'),
    ('dep-fetchmail', {'py'}, re.compile(r"['\"](fetchmail|fetchmail_gmail|fetchmail_outlook)['\"]"),
     'manual', "manifest depends: fetchmail* -> mail/google_gmail/microsoft_outlook (module merge 16.0)", 'models-mapping.md'),
    ('dep-pad', {'py'}, re.compile(r"['\"](pad|pad_project|note_pad)['\"]"),
     'manual', "manifest depends: pad/pad_project/note_pad -> web_editor/project/note (module merge 16.0)", 'models-mapping.md'),

    # --- translation storage refactor -------------------------------------
    ('orm-ir-translation', {'py', 'xml'}, re.compile(r'ir_translation\b|ir\.translation\b'),
     'manual', "ir_translation table REMOVED in 16.0; translations are jsonb columns — use get_field_translations/update_field_translations", 'models-mapping.md'),

    # --- silent-failure APIs ---------------------------------------------
    ('api-get-access-action', {'py'}, re.compile(r'(?<![_A-Za-z])get_access_action\b'),
     'manual', "rename get_access_action -> _get_access_action(access_uid=None, force_website=False); overrides of the old name are silently ignored (16.0)", 'orm-api.md'),
    ('api-fields-view-get', {'py'}, re.compile(r'(?<![_A-Za-z])fields_view_get\b|(?<![_A-Za-z])load_views\b'),
     'manual', "fields_view_get -> get_view/_get_view, load_views -> get_views (16.0; old names remain as deprecated aliases)", 'orm-api.md'),

    # --- EE only ----------------------------------------------------------
    ('ee-sale-subscription', {'py', 'xml'}, re.compile(r'sale\.subscription\b'),
     'manual', "EE: sale.subscription family REMOVED in 16.0 -> sale.order + sale.order.template/.stage/.log/.alert/.close.reason (rewrite, not rename)", 'ee-sales-service.md'),
    ('ee-calendar-appointment', {'py', 'xml'}, re.compile(r'calendar\.appointment\b'),
     'manual', "EE: rename calendar.appointment.* -> appointment.* (type/slot/question/answer/invite) in 16.0", 'ee-sales-service.md'),
    ('ee-rental-pricing', {'py', 'xml'}, re.compile(r'rental\.pricing\b'),
     'manual', "EE: rename rental.pricing -> product.pricing (moved to the sale_temporal module in 16.0)", 'ee-sales-service.md'),

    # --- [verify] website controller routing ------------------------------
    ('http-website-true', {'py'}, re.compile(r"website\s*=\s*True"),
     'manual', "[verify] review @http.route(website=True,...) against the 16.0 website bundle (no source-level break found)", 'orm-api.md'),
]


def scan(root: Path, addon_filter=None):
    findings = []
    for path in sorted(root.rglob('*')):
        if not path.is_file() or '__pycache__' in path.parts:
            continue
        ext = {'.py': 'py', '.xml': 'xml', '.js': 'js'}.get(path.suffix)
        if not ext:
            continue
        if addon_filter and addon_filter not in path.parts:
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError):
            continue
        seen = set()
        for pid, exts, rx, mode, fix, ref in PATTERNS:
            if ext not in exts:
                continue
            for m in rx.finditer(text):
                line = text.count('\n', 0, m.start()) + 1
                if (pid, line) in seen:
                    continue
                seen.add((pid, line))
                snippet = text[m.start():m.start() + 90].splitlines()[0].strip()
                findings.append({'file': str(path), 'line': line, 'id': pid, 'mode': mode,
                                 'snippet': snippet, 'fix': fix, 'ref': ref})
    return findings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('addons_path')
    ap.add_argument('--addon', help='only report files under this addon directory name')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--quiet', action='store_true', help='only print the summary line')
    args = ap.parse_args()

    findings = scan(Path(args.addons_path), args.addon)
    if args.json:
        print(json.dumps(findings, indent=1))
    else:
        by_file = {}
        for f in findings:
            by_file.setdefault(f['file'], []).append(f)
        for fname in sorted(by_file):
            print(f'\n## {fname}')
            for f in sorted(by_file[fname], key=lambda x: x['line']):
                print(f"  L{f['line']:<5} [manual] {f['id']}: {f['snippet']}")
                if not args.quiet:
                    print(f"         -> {f['fix']}  (ref: references/{f['ref']})")
        print(f"\nSUMMARY: {len(findings)} finding(s) — ALL manual (16.0 has NO upgrade_code codemod).")
        if findings:
            print('NEXT: fix the silent breakers first (tax_totals_json / get_access_action / '
                  'fields_view_get / analytic_tag_ids), then the loud renames. Apply mappings from '
                  'references/*, re-scan (expect 0). Run OpenUpgrade for table/column renames; write '
                  'custom data migrations in module migrations/16.0/.')
    sys.exit(1 if findings else 0)


if __name__ == '__main__':
    main()
