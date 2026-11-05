#!/usr/bin/env python3
"""Scan Odoo addons for 17-only APIs that Odoo 18 removed, renamed or relocated.

Part of the odoo-17-to-18-migration skill. Stdlib only.

Usage:
    python3 scan_addon.py /path/to/addons [--addon NAME] [--json] [--quiet]
Exit code: 1 when findings exist (CI gate), 0 when clean.

Each finding carries: file, line, pattern id, the 18.0 replacement, whether the
bundled `odoo-bin upgrade_code` codemod fixes it, and the reference file.

17->18 ships exactly ONE bundled codemod (`17.5-01-tree-to-list`), which covers
the <tree> tag, view_mode/mode strings, `//tree` xpath and tree_view_ref.
Everything else is 'manual' — there is no codemod for name_get, _name_search,
access APIs, aggregator, ir.property, product types, cron fields or module
merges in this flow (those, where they exist, ship in the 19.0 tree for 18->19).

Rules deliberately NOT included, because they are not 17->18 changes:
  colors=  -> decoration-*      (list colouring has been decoration-* for years)
  fields_view_get -> get_views  (gone before 17.0)
  type='json' -> jsonrpc        (18.1+)
  column_invisible              (present since at least 17.0)
"""
import argparse
import json
import re
import sys
from pathlib import Path

# id, extensions, regex, mode(auto=codemod exists | manual), fix, reference
PATTERNS = [
    # --- views: tree -> list ---------------------------------------------
    ('view-tree-tag', {'xml'}, re.compile(r'<tree(\s|>|/)'),
     'auto', '<list> (codemod 17.5-01-tree-to-list)', 'views-list.md'),
    ('view-tree-xpath', {'xml'}, re.compile(r'//tree[\s/\[]'),
     'auto', '//list (codemod 17.5-01-tree-to-list)', 'views-list.md'),
    ('view-tree-view-ref', {'xml', 'py'}, re.compile(r'tree_view_ref'),
     'auto', 'list_view_ref (codemod 17.5-01-tree-to-list)', 'views-list.md'),
    ('view-mode-tree', {'xml', 'py', 'js'}, re.compile(r'view_mode[^\n]{0,40}?\btree\b'),
     'auto', "view_mode 'tree' -> 'list' (codemod 17.5-01-tree-to-list)", 'views-list.md'),
    ('view-mode-attr-tree', {'xml'}, re.compile(r'\bmode\s*=\s*["\']tree["\']'),
     'auto', 'mode="list" (codemod 17.5-01-tree-to-list)', 'views-list.md'),
    ('view-type-tree-pydict', {'py'}, re.compile(r"""['"]type['"]\s*:\s*['"]tree['"]"""),
     'manual', "use 'list' — the codemod does NOT rewrite a bare 'type' key", 'views-list.md'),
    ('view-kanban-box', {'xml', 'js'}, re.compile(r'kanban-box'),
     'manual', "t-name=\"card\" ('kanban-box' is deprecated in 18.0 and logs a warning; still works)", 'views-list.md'),

    # --- storage: ir.property -> jsonb -----------------------------------
    ('prop-ir-property-model', {'py', 'xml'}, re.compile(r"ir[._]property"),
     'manual', 'read the company_dependent field directly; ir.property no longer exists', 'ir-property-jsonb.md'),
    # NOTE: `company_dependent=True` on its own is valid 18.0 code — the field
    # just switches storage to jsonb. Only *data* needs migrating, so it is not
    # a finding. See references/ir-property-jsonb.md §4.

    # --- orm / python ----------------------------------------------------
    ('orm-name-get', {'py'}, re.compile(r'def\s+name_get\s*\('),
     'manual', '_compute_display_name + display_name (removed; a deprecation test fails the build)', 'orm-api.md'),
    ('orm-name-search', {'py'}, re.compile(r'def\s+_name_search\s*\('),
     'manual', '_search_display_name(operator, value) — silently ignored if left as-is', 'orm-api.md'),
    ('orm-check-access-rights', {'py'}, re.compile(r'\.check_access_rights\s*\('),
     'manual', 'check_access(op) / has_access(op) (old name still works but warns)', 'orm-api.md'),
    ('orm-check-access-rule', {'py'}, re.compile(r'\.check_access_rule\s*\('),
     'manual', 'folded into check_access(op)', 'orm-api.md'),
    ('orm-filter-access-rules', {'py'}, re.compile(r'_filter_access_rules'),
     'manual', '_filtered_access(operation, domain)', 'orm-api.md'),
    ('orm-user-has-groups', {'py'}, re.compile(r'\.user_has_groups\s*\('),
     'manual', 'self.env.user.has_group(...) / has_groups(spec) — REMOVED in 18.0', 'orm-api.md'),
    ('orm-check-recursion', {'py'}, re.compile(r'_?check_recursion\s*\('),
     'manual', '_has_cycle(field_name=None) — return value is INVERTED', 'orm-api.md'),
    ('orm-group-operator', {'py'}, re.compile(r'\bgroup_operator\s*='),
     'manual', "aggregator='sum' (deprecated in 18.0, auto-mapped, warns)", 'orm-api.md'),
    ('orm-inselect', {'py'}, re.compile(r'\binselect\b'),
     'manual', "'in' with a Query/SQL object (operator gone in 18.0)", 'orm-api.md'),
    ('orm-view-init', {'py'}, re.compile(r'def\s+view_init\s*\('),
     'manual', 'removed; the deprecation test fails on it', 'orm-api.md'),
    ('orm-copy-data', {'py'}, re.compile(r'def\s+copy_data\s*\('),
     'manual', 'self may be a multi-recordset; return a LIST of dicts', 'orm-api.md'),

    # --- product ---------------------------------------------------------
    ('prod-detailed-type', {'py', 'xml'}, re.compile(r'\bdetailed_type\b'),
     'manual', "'type' + is_storable (detailed_type removed in 18.0)", 'business-models.md'),
    ('prod-type-product', {'py'}, re.compile(r"""type['"]?\s*[=!]=\s*['"]product['"]"""),
     'manual', 'is_storable (the "product" type value no longer exists)', 'business-models.md'),
    ('prod-priority', {'py', 'xml'}, re.compile(r"""['"]priority['"]"""),
     'manual', 'is_favorite (Boolean) on product.template', 'business-models.md', 'product'),
    ('prod-pos-combo', {'py', 'xml', 'js'}, re.compile(r'pos[._]combo'),
     'manual', 'product.combo / product.combo.item (moved to the product module)', 'business-models.md'),
    ('prod-mrp-document', {'py', 'xml'}, re.compile(r'mrp[._]document'),
     'manual', 'product.document + attached_on_mrp (merged, not dropped)', 'business-models.md'),

    # --- cron / stock ----------------------------------------------------
    ('cron-numbercall', {'xml', 'py'}, re.compile(r'\bnumbercall\b'),
     'manual', "'remaining' (+ 'done') — numbercall removed in 18.0", 'business-models.md'),
    ('cron-doall', {'xml', 'py'}, re.compile(r'\bdoall\b'),
     'manual', "expressed via 'remaining' — doall removed in 18.0", 'business-models.md'),
    ('stock-assign-serial', {'py', 'xml'}, re.compile(r'stock[._]assign[._]serial'),
     'manual', 'wizard removed; enter serials on stock.move.line', 'business-models.md'),

    # --- accounting ------------------------------------------------------
    ('acct-to-check', {'py', 'xml'}, re.compile(r'\bto_check\b'),
     'manual', "'checked' — INVERTED logic (to_check=True ~ checked=False)", 'business-models.md'),
    ('acct-unreconcile', {'py', 'xml'}, re.compile(r'account[._]unreconcile'),
     'manual', 'wizard removed; use reversal/reset methods on account.move', 'business-models.md'),
    ('acct-partner-reconciled', {'py', 'xml'},
     re.compile(r'has_unreconciled_entries|last_time_entries_checked'),
     'manual', 'aggregate account.move.line where reconciled = False', 'business-models.md'),

    # --- mail / devices --------------------------------------------------
    ('mail-partner-device', {'py', 'xml', 'js'}, re.compile(r'mail[._]partner[._]device'),
     'manual', 'res.device (moved from mail to base)', 'http-rpc-mail.md'),
    ('mail-web-push', {'py', 'xml'}, re.compile(r'mail[._]notification[._]web[._]push'),
     'manual', 'mail.push', 'http-rpc-mail.md'),
    ('mail-shortcode', {'py', 'xml'}, re.compile(r'mail[._]shortcode'),
     'manual', 'removed with no replacement', 'http-rpc-mail.md'),

    # --- payment ---------------------------------------------------------
    ('pay-show-fields', {'py', 'xml'},
     re.compile(r'show_credentials_page|show_allow_tokenization|show_allow_express_checkout|'
                r'show_auth_msg|show_cancel_msg|show_done_msg|show_pending_msg|show_pre_msg'),
     'manual', "removed; visibility is expressed in the view via state / payment_method_ids", 'payment-modules.md'),
    ('pay-callback-fields', {'py', 'xml'},
     re.compile(r'callback_hash|callback_is_done|callback_method|callback_model_id|callback_res_id'),
     'manual', 'removed; hook after _process_notification_data instead', 'payment-modules.md'),
]

# Manifest-only rules: (id, module name, fix, reference)
DEPENDS_RULES = [
    ('account_lock', 'merged into `account`', 'business-models.md'),
    ('account_audit_trail', 'merged into `account`', 'business-models.md'),
    ('account_payment_term', 'merged into `account`', 'payment-modules.md'),
    ('sale_product_configurator', 'merged into `sale`', 'payment-modules.md'),
    ('pos_sale_product_configurator', 'merged into `pos_sale`', 'payment-modules.md'),
    ('website_sale_product_configurator', 'merged into `website_sale`', 'payment-modules.md'),
    ('payment_alipay', 'provider module removed in 18.0', 'payment-modules.md'),
    ('payment_ogone', 'provider module removed in 18.0', 'payment-modules.md'),
    ('payment_payulatam', 'provider module removed in 18.0', 'payment-modules.md'),
    ('payment_payumoney', 'provider module removed in 18.0', 'payment-modules.md'),
    ('payment_sips', 'provider module removed in 18.0', 'payment-modules.md'),
    ('pos_mercury', 'module removed in 18.0', 'payment-modules.md'),
    ('account_consolidation', 'EE module removed in 18.0', 'business-models.md'),
    ('sale_ebay', 'EE module removed in 18.0', 'business-models.md'),
    ('data_merge', 'EE module removed in 18.0', 'business-models.md'),
    ('test_xlsx_export', 'merged into test_import_export', 'payment-modules.md'),
    ('test_base_import', 'merged into test_import_export', 'payment-modules.md'),
]

EXT_MAP = {'.py': 'py', '.xml': 'xml', '.csv': 'csv', '.js': 'js'}


def scan(root: Path, addon_filter=None):
    findings = []
    for path in sorted(root.rglob('*')):
        if not path.is_file() or '__pycache__' in path.parts:
            continue
        ext = EXT_MAP.get(path.suffix)
        if not ext:
            continue
        if addon_filter and addon_filter not in path.parts:
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError):
            continue
        seen = set()
        for rule in PATTERNS:
            pid, exts, rx, mode, fix, ref = rule[:6]
            hint = rule[6] if len(rule) > 6 else None
            if ext not in exts:
                continue
            if hint and hint not in str(path).lower():
                continue
            for m in rx.finditer(text):
                line = text.count('\n', 0, m.start()) + 1
                if (pid, line) in seen:
                    continue
                seen.add((pid, line))
                snippet = text[m.start():m.start() + 90].splitlines()[0].strip()
                findings.append({'file': str(path), 'line': line, 'id': pid, 'mode': mode,
                                 'snippet': snippet, 'fix': fix, 'ref': ref})
        if path.name == '__manifest__.py':
            for mod, fix, ref in DEPENDS_RULES:
                pat = re.compile(r"""['"]%s['"]""" % re.escape(mod))
                for m in pat.finditer(text):
                    line = text.count('\n', 0, m.start()) + 1
                    if ('dep-removed-module', line) in seen:
                        continue
                    seen.add(('dep-removed-module', line))
                    findings.append({'file': str(path), 'line': line,
                                     'id': 'dep-removed-module', 'mode': 'manual',
                                     'snippet': f'depends on {mod}', 'fix': fix, 'ref': ref})
    return findings


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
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
                tag = 'codemod' if f['mode'] == 'auto' else 'manual '
                print(f"  L{f['line']:<5} [{tag}] {f['id']}: {f['snippet']}")
                if not args.quiet:
                    print(f"         → {f['fix']}  (ref: references/{f['ref']})")
        auto = sum(1 for f in findings if f['mode'] == 'auto')
        print(f"\nSUMMARY: {len(findings)} finding(s) — {auto} fixable by "
              f"`odoo-bin upgrade_code --from 17.0` (tree->list only), "
              f"{len(findings) - auto} manual.")
        if findings:
            print('NEXT: snapshot ir_property → upgrade_code --from 17.0 --dry-run → real run → '
                  'git diff review → manual mappings → data migrations → re-scan (expect 0).')
    sys.exit(1 if findings else 0)


if __name__ == '__main__':
    main()
