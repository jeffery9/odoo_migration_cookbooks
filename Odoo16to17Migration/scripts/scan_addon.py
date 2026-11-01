#!/usr/bin/env python3
"""Scan Odoo addons for 16-only APIs that Odoo 17.0 removed, renamed or changed.

Part of the odoo_16_to_17_migration skill. Stdlib only.
Usage:
    python3 scan_addon.py /path/to/addons [--addon NAME] [--json] [--quiet]
Exit code: 1 when findings exist (CI gate), 0 when clean.

Each finding carries: file, line, pattern id, the 17.0 replacement, whether a
bundled codemod fixes it, and the reference file.

VERSION SCOPE / RED LINES
  16.0 and 17.0 both lack `odoo/upgrade_code/` (it ships in 18.0), so EVERY
  finding here is 'manual'.

  Deliberately NOT flagged (they are legal in 17.0 or predate 16.0):
    * <tree> / kanban-box            -> renamed in 18.0
    * column_invisible               -> existed in 16.0, unchanged
    * t-attf-                        -> deprecated since Owl 2 (16.0)
    * name_get removal               -> 18.0 (only a DeprecationWarning in 17.0)
    * check_access_rights / user_has_groups / check_recursion / inselect
    * field group_operator, @http.route(type='json')
    * ir.model.access.csv format, res.groups fields
  The scanner reports `name_get` as an advisory finding only where it is
  *defined* (def name_get), because 17.0 still runs it.
"""
import argparse
import json
import re
import sys
from pathlib import Path

# id, extensions, regex, fix, reference
PATTERNS = [
    # --- views -----------------------------------------------------------
    ('view-attrs-xml', {'xml'}, re.compile(r'\battrs\s*='),
     "rewrite as inline invisible=/readonly=/required= Python expression (attrs is rejected since 17.0)", 'views-qweb.md'),
    ('view-states-xml', {'xml'}, re.compile(r'\bstates\s*='),
     "remove states=; use invisible=\"state not in (...)\" (states is rejected since 17.0)", 'views-qweb.md'),
    ('view-expr-domain', {'xml'}, re.compile(r'\b(invisible|readonly|required|column_invisible)\s*=\s*["\']\s*\['),
     "a domain list is not a valid expression; write Python (e.g. invisible=\"state == 'done'\") — a list is always truthy and fails silently", 'views-qweb.md'),
    ('view-active-expr', {'xml'},
     re.compile(r'\b(invisible|readonly|required)\s*=\s*["\'][^"\']*\bactive_(id|ids|model)\b'),
     "active_id/active_ids/active_model in view expressions are deprecated in 17.0; use id or context.get('active_id')", 'views-qweb.md'),
    ('view-settings-pane', {'xml'}, re.compile(r'o_setting_(right|left)_pane'),
     "drop the o_setting_*_pane divs; wrap fields in <setting title=... help=...>", 'views-qweb.md'),
    ('view-app-setting-block', {'xml'}, re.compile(r'app_setting_block'),
     "replace app_setting_block with <block>", 'views-qweb.md'),
    # --- orm / python ----------------------------------------------------
    ('orm-name-get', {'py'}, re.compile(r'\bdef\s+name_get\b'),
     "override _compute_display_name instead (name_get warns since 17.0, removed in 18.0)", 'orm-api.md'),
    ('orm-field-states', {'py'}, re.compile(r'^\s*states\s*=\s*\{', re.M),
     "field states no longer applies in 17.0 (warning only, no modifier): move the condition into the view", 'orm-api.md'),
    ('hook-init-cr-registry', {'py'},
     re.compile(r'def\s+(pre_init_hook|post_init_hook|uninstall_hook)\s*\(\s*(cr|registry)\b'),
     "change the signature to def hook(env): (hook argument is env since 17.0)", 'orm-api.md'),
    ('orm-get-resource-path', {'py'}, re.compile(r'\bget_resource_path\b'),
     "from odoo.tools import file_path; file_path('module/path/file.xml') (get_resource_path removed in 17.0)", 'orm-api.md'),
    # --- accounting ------------------------------------------------------
    ('acct-template-model', {'py', 'xml'},
     re.compile(r'\baccount\.(account|tax|group|fiscal\.position(\.account|\.tax)?|reconcile\.model(\.line)?|tax\.repartition\.line)\.template\b'),
     "the *.template model family is removed: chart templates are data/template/*.csv loaded by _get_chart_template_data()", 'account-chart.md'),
    ('acct-invoice-send', {'py', 'xml'}, re.compile(r'\baccount\.invoice\.send\b'),
     "replaced by account.move.send (multi-invoice wizard; the old fields do not exist)", 'account-chart.md'),
    ('acct-server-action-lines', {'py', 'xml'}, re.compile(r'\bir\.server\.object\.lines\b'),
     "ir.server.object.lines is removed; use ir.actions.server update_path / update_field_id", 'account-chart.md'),
    # --- payment ---------------------------------------------------------
    ('pay-icon-model', {'py', 'xml'}, re.compile(r'\bpayment\.icon\b|\bpayment_icon_ids\b'),
     "payment.icon -> payment.method; provider.payment_icon_ids -> payment_method_ids", 'payment-methods.md'),
    ('pay-provider-fees', {'py'},
     re.compile(r'\b(support_fees|fees_active|fees_dom_fixed|fees_dom_var|fees_int_fixed|fees_int_var)\b'),
     "provider fee fields were removed in 17.0; implement charging yourself or use payment.method data", 'payment-methods.md'),
    ('pay-tx-fees', {'py'}, re.compile(r'\bfees\b\s*=\s*fields\.|\.fees\b'),
     "payment.transaction.fees was removed; use payment_method_id / payment_method_code", 'payment-methods.md'),
    # --- discuss / mail --------------------------------------------------
    ('mail-channel-model', {'py', 'xml'}, re.compile(r'\bmail\.channel\b'),
     "renamed in 17.0: mail.channel -> discuss.channel (also .member, .rtc.session, and stored mail.message.model values)", 'http-rpc-mail.md'),
    ('mail-message-post-body', {'py'}, re.compile(r'message_post\s*\([^)]*body\s*=\s*["\'][^"\']*<'),
     "body defaults to text/Markdown in 17.0; pass a markupsafe.Markup body (body_is_html=True only as a bridge)", 'http-rpc-mail.md'),
    ('mail-contact-subscription', {'py', 'xml'}, re.compile(r'\bmailing\.contact\.subscription\b'),
     "renamed to mailing.subscription in 17.0", 'business-models.md'),
    # --- business models -------------------------------------------------
    ('stock-immediate', {'py', 'xml'},
     re.compile(r'\bstock\.immediate\.transfer\b|\bimmediate_transfer\b|\bshow_mark_as_todo\b|\bshow_validate\b'),
     "immediate-transfer wizard and picking flags were removed; call button_validate() and drive visibility from state", 'business-models.md'),
    ('mrp-immediate', {'py', 'xml'}, re.compile(r'\bmrp\.immediate\.production\b'),
     "mrp.immediate.production was removed; use the mrp.production action", 'business-models.md'),
    ('repair-models', {'py', 'xml'}, re.compile(r'\brepair\.(fee|line)\b|\bfees_lines\b'),
     "repair.fee/repair.line were removed: fees -> sale.order.line, operations -> stock.move", 'business-models.md'),
    ('hr-plan', {'py', 'xml'}, re.compile(r'\bhr\.plan\b'),
     "hr.plan family removed; use mail.activity.plan / .template / mail.activity.schedule (all new in 17.0)", 'business-models.md'),
    ('note-model', {'py', 'xml'}, re.compile(r'\bnote\.(note|stage|tag)\b'),
     "the note app was removed; notes become project.task via the new project_todo module", 'business-models.md'),
    ('sms-api-model', {'py', 'xml'}, re.compile(r'\bsms\.api\b'),
     "sms.api is gone: subclass SmsApi (odoo.addons.sms.tools.sms_api) and override res.company._get_sms_api_class()", 'business-models.md'),
    # --- manifest --------------------------------------------------------
    ('dep-removed-module', {'py'},
     re.compile(r'["\'](l10n_generic_coa|l10n_multilang|account_sequence|pos_cache|note|sale_quotation_builder|website_payment_paypal|l10n_de_skr03|l10n_de_skr04|purchase_price_diff|association)["\']'),
     "module removed/merged/renamed in 17.0 — see references/modules-mapping.md before keeping it in depends", 'modules-mapping.md'),
    # --- enterprise ------------------------------------------------------
    ('ee-voip-phonecall', {'py', 'xml'}, re.compile(r'\bvoip\.phonecall\b'),
     "[EE] voip.phonecall -> voip.call in 17.0", 'modules-mapping.md'),
    ('ee-hr-advantage', {'py', 'xml'}, re.compile(r'\bhr\.contract\.salary\.advantage\b'),
     "[EE] hr.contract.salary.advantage -> hr.contract.salary.benefit in 17.0", 'modules-mapping.md'),
]

# Patterns that only make sense inside __manifest__.py
MANIFEST_ONLY = {'dep-removed-module'}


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
        is_manifest = path.name == '__manifest__.py'
        try:
            text = path.read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError):
            continue
        seen = set()
        for pid, exts, rx, fix, ref in PATTERNS:
            if ext not in exts:
                continue
            if pid in MANIFEST_ONLY and not is_manifest:
                continue
            for m in rx.finditer(text):
                line = text.count('\n', 0, m.start()) + 1
                if (pid, line) in seen:
                    continue
                seen.add((pid, line))
                snippet = text[m.start():m.start() + 90].splitlines()[0].strip()
                findings.append({'file': str(path), 'line': line, 'id': pid, 'mode': 'manual',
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
        print(f"\nSUMMARY: {len(findings)} finding(s) — ALL manual (16.0 and 17.0 have NO upgrade_code codemod).")
        if findings:
            print('NEXT: fix view attrs/states first (hard rejection), then the family rewrites '
                  '(discuss / accounting / payment / repair / note / sms), then data migrations in '
                  'module migrations/17.0/. Re-scan expecting 0.')
    sys.exit(1 if findings else 0)


if __name__ == '__main__':
    main()
