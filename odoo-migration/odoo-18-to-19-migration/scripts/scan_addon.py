#!/usr/bin/env python3
"""Scan Odoo addons for API that Odoo 19 removed, renamed or silently changed.

Part of the odoo-18-to-19-migration skill (18.0 -> 19.0). Stdlib only.
Usage:
    python3 scan_addon.py /path/to/addons [--addon NAME] [--json] [--quiet]
Exit code: 1 when findings exist (CI gate), 0 when clean.

Each finding carries: file, line, rule id, the 19.0 replacement, whether a bundled
`odoo-bin upgrade_code` codemod covers it, and the reference file.

Scope discipline: this scanner only reports things that are TRUE for 18.0 -> 19.0.
Anything that belongs to 17->18 or 19->20 is deliberately absent — see
references/modules-mapping.md and the cookbook's "explicitly not 18->19" table.
"""
import argparse
import json
import re
import sys
from pathlib import Path

# id, extensions, regex, mode(auto=bundled codemod covers it | manual), fix, reference
PATTERNS = [
    # --- constraints ------------------------------------------------------
    ('orm-sql-constraints', {'py'}, re.compile(r'\b_sql_constraints\s*='),
     'auto', "per-attribute models.Constraint('SQL', 'message') (codemod 18.1-00-sql-constraint); "
             "old list form only logs a warning and creates NO constraint", 'constraints-and-fields.md'),
    ('orm-constraints-list', {'py'}, re.compile(r'\b_constraints\s*='),
     'manual', "_constraints list form is dead in 19: use @api.constrains methods", 'constraints-and-fields.md'),

    # --- runtime / packaging ---------------------------------------------
    ('orm-self-cr', {'py'}, re.compile(r'\bself\._cr\b'),
     'auto', 'self.env.cr (codemod 18.5-00-deprecated-properties)', 'runtime-and-orm.md'),
    ('orm-self-uid', {'py'}, re.compile(r'\bself\._uid\b'),
     'auto', 'self.env.uid (codemod 18.5-00-deprecated-properties)', 'runtime-and-orm.md'),
    ('orm-self-context', {'py'}, re.compile(r'\bself\._context\b'),
     'auto', 'self.env.context (codemod 18.5-00-deprecated-properties)', 'runtime-and-orm.md'),
    ('orm-api-returns', {'py'}, re.compile(r'@api\.returns\b'),
     'manual', 'decorator removed in 19: delete the line (it was already a no-op in 18)', 'runtime-and-orm.md'),
    ('imp-api-internals', {'py'},
     re.compile(r'from\s+odoo\.api\s+import[^\n]*\b(Meta|Params|propagate)\b'),
     'manual', 'not exported by odoo/api/__init__.py in 19: ImportError at load', 'runtime-and-orm.md'),
    ('imp-registry', {'py'}, re.compile(r'from\s+odoo\s+import[^\n#]*\bregistry\b'),
     'manual', 'odoo/init.py in 19 only exposes SUPERUSER_ID/_/_lt/Command: '
               'use odoo.modules.registry', 'runtime-and-orm.md'),
    ('imp-odoo-conf', {'py'}, re.compile(r'from\s+odoo\.conf\b|import\s+odoo\.conf\b'),
     'manual', 'odoo/conf package is gone in 19', 'runtime-and-orm.md'),
    ('imp-get-module-resource', {'py'}, re.compile(r'\bget_module_resource\b'),
     'manual', 'helper removed (0 usages in 19): use pathlib / fileutil', 'runtime-and-orm.md'),

    # --- orm methods ------------------------------------------------------
    ('orm-apply-ir-rules', {'py'}, re.compile(r'\b_apply_ir_rules\s*\('),
     'manual', 'method removed in 19 (0 occurrences): no private replacement', 'runtime-and-orm.md'),
    ('orm-read-group', {'py'}, re.compile(r'\bread_group\s*\('),
     'manual', 'deprecated in 19: _read_group(domain, groupby, aggregates) in backend, '
               'formatted_read_group for UI', 'runtime-and-orm.md'),
    ('orm-field-access-rights', {'py'}, re.compile(r'\bcheck_field_access_rights\s*\('),
     'manual', 'deprecated in 19: _check_field_access(field, op) / _has_field_access(field, op)', 'runtime-and-orm.md'),
    ('orm-toggle-active', {'py'}, re.compile(r'\btoggle_active\s*\('),
     'manual', 'deprecated in 19: action_archive() / action_unarchive()', 'runtime-and-orm.md'),
    ('orm-read-group-groupby-hook', {'py'}, re.compile(r'def\s+_read_group_groupby\s*\(\s*self\s*,\s*groupby_spec'),
     'manual', 'signature gained an `alias` argument before groupby_spec: TypeError on call', 'runtime-and-orm.md'),

    # --- security / groups ------------------------------------------------
    ('sec-users-groups-id', {'py', 'xml'}, re.compile(r'\bgroups_id\b'),
     'manual', 'res.users.groups_id -> group_ids (18.0 res_users.py:386 -> 19.0 :257); '
               'res.groups never had groups_id', 'security-groups.md'),
    ('sec-groups-category', {'xml'},
     re.compile(r'model=["\']res\.groups["\'][\s\S]{0,600}?name=["\']category_id["\']'),
     'manual', 'res.groups.category_id is gone: create a res.groups.privilege carrying category_id '
               '(19.0 account_security.xml:40-44)', 'security-groups.md'),
    ('sec-groups-users-field', {'xml'}, re.compile(r'name=["\']users["\']\s+eval='),
     'manual', 'res.groups.users -> user_ids', 'security-groups.md'),
    ('sec-implied-trans', {'py', 'xml'}, re.compile(r'\btrans_implied_ids\b'),
     'manual', 'res.groups.trans_implied_ids -> all_implied_ids (recursive=True)', 'security-groups.md'),

    # --- uom / product ----------------------------------------------------
    ('uom-category-model', {'py', 'xml'}, re.compile(r'\buom\.category\b'),
     'manual', 'model removed in 19: uom.uom became a tree via relative_uom_id / _parent_store',
     'uom-and-product.md'),
    ('uom-factor-inv', {'py'}, re.compile(r'\bfactor_inv\b'),
     'manual', 'field removed: use relative_factor on the tree', 'uom-and-product.md'),
    ('uom-uom-type', {'py'}, re.compile(r'\buom_type\b'),
     'manual', 'field removed (bigger/reference/smaller replaced by the parent chain)', 'uom-and-product.md'),
    ('uom-factor-use', {'py'},
     re.compile(r'\b(?:uom|uom_id|product_uom[a-z_]*|relative_uom_id)\.factor\b|\.factor\s*[*/]'),
     'manual', 'uom.uom.factor CHANGED MEANING (was ratio inside a category, now recursive absolute '
               'quantity): use uom._compute_quantity() / _compute_price()', 'uom-and-product.md'),
    ('prod-packaging', {'py', 'xml'}, re.compile(r'\bproduct\.packaging\b|\bpackaging_ids\b'),
     'manual', 'model removed: stock.move.packaging_uom_id / stock.package replace it', 'uom-and-product.md'),
    ('prod-uom-po', {'py'}, re.compile(r'\buom_po_id\b|uom_po_id\b'),
     'manual', 'field removed: purchase UoM folded into uom_ids', 'uom-and-product.md'),

    # --- inventory / valuation -------------------------------------------
    ('inv-valuation-layer', {'py', 'xml'}, re.compile(r'\bstock[._]valuation[._]layer'),
     'manual', 'model removed in 19: valuation moved onto stock.move (value / remaining_qty / '
               'remaining_value / standard_price)', 'inventory-valuation.md'),
    ('inv-procurement-group', {'py', 'xml'}, re.compile(r'\bprocurement[._]group\b'),
     'manual', 'model removed with no successor: stock.reference is NOT a replacement', 'inventory-valuation.md'),
    ('inv-package-level', {'py', 'xml'}, re.compile(r'\bpackage_level\b'),
     'manual', 'stock.package_level removed: use stock.package / stock.move.package_ids',
     'inventory-valuation.md'),
    ('inv-quant-package', {'py', 'xml'}, re.compile(r'\bstock\.quant\.package\b'),
     'manual', 'renamed to stock.package', 'inventory-valuation.md'),
    ('inv-move-name', {'py'}, re.compile(r'\b(?:move|move_id|moves)\.name\b|\bmove\.name\b'),
     'manual', 'stock.move.name removed: use description_picking '
               '(compute + inverse, 19.0 stock_move.py:52)', 'inventory-valuation.md'),
    ('inv-picking-date', {'py', 'xml'}, re.compile(r'\bpicking(?:_id)?\.date\b'),
     'manual', 'stock.picking.date removed: scheduled_date (19.0 stock_picking.py:595) / '
               'date_deadline (:599)', 'inventory-valuation.md'),

    # --- account ----------------------------------------------------------
    ('acct-fp-tax', {'py', 'xml', 'csv'}, re.compile(r'\baccount\.fiscal\.position\.tax\b'),
     'manual', 'model removed: account.tax.original_tax_ids / replacing_tax_ids / '
               'fiscal_position_ids', 'business-models.md'),
    ('acct-journal-alias', {'py'}, re.compile(r'\bjournal[a-z_]*\.alias_id\b'),
     'manual', 'account.journal.alias_id -> alias_name (a plain string, no mail.alias record)',
     'business-models.md'),

    # --- hr / sales / mail ------------------------------------------------
    ('hr-contract', {'py', 'xml'}, re.compile(r'\bhr\.contract\b'),
     'manual', 'model removed: hr.version (contract data lives on employee versions)', 'business-models.md'),
    ('hr-candidate', {'py'}, re.compile(r'\bhr\.candidate\b'),
     'manual', 'removed in 19: back to hr.applicant', 'business-models.md'),
    ('hr-expense-sheet', {'py'}, re.compile(r'\bhr\.expense\.sheet\b'),
     'manual', 'model removed: approval state sits on hr.expense rows', 'business-models.md'),
    ('sale-order-option', {'py', 'xml'}, re.compile(r'\bsale\.order\.option\b'),
     'manual', 'removed in 19: no replacement', 'business-models.md'),
    ('sale-order-cancel', {'py', 'xml'}, re.compile(r'\bsale\.order\.cancel\b'),
     'manual', 'removed in 19: call action_cancel()', 'business-models.md'),
    ('biz-membership', {'py', 'xml', 'csv'}, re.compile(r'\bmembership\.(invoice|membership_line)\b|\breport\.membership\b'),
     'manual', 'the whole membership app is gone in 19 (with website_membership)', 'business-models.md'),
    ('mail-resend', {'py', 'xml'}, re.compile(r'\b(?:mail|sms)\.resend\b'),
     'manual', 'mail.resend.* / sms.resend.* removed in 19', 'business-models.md'),
    ('partner-mobile', {'py'}, re.compile(r'\bpartner[a-z_]*\.mobile\b'),
     'manual', 'res.partner.mobile removed in 19: use phone', 'business-models.md'),
    ('partner-title', {'py', 'xml'}, re.compile(r'\bres\.partner\.title\b'),
     'manual', 'model removed in 19', 'business-models.md'),
    ('partner-warn', {'py'}, re.compile(r'\b(?:picking_warn|sale_line_warn)\b'),
     'manual', 'inherited res.partner warning fields removed in 19', 'business-models.md'),

    # --- views / frontend -------------------------------------------------
    ('view-kanban-box', {'xml', 'js'}, re.compile(r't-name=["\']kanban-box["\']'),
     'manual', 'the kanban-box compatibility branch is gone in 19: t-name="card" '
               '(it was only a warning in 18.0)', 'views-frontend.md'),
    ('view-target-inline', {'xml', 'py'},
     re.compile(r'target\s*=\s*["\']inline["\']|name=["\']target["\']>\s*inline\s*<'),
     'manual', 'target="inline" rejected in 19: current / new / fullscreen / main', 'views-frontend.md'),
    ('dep-web-editor-assets', {'xml', 'py', 'js'},
     re.compile(r'\bweb_editor\b'),
     'manual', 'module web_editor removed in 19: html_editor (editor) / html_builder (builder). '
               'Asset bundles referencing web_editor 404 silently', 'views-frontend.md'),

    # --- http / auth ------------------------------------------------------
    ('http-route-json', {'py'}, re.compile(r'type\s*=\s*["\']json["\']'),
     'auto', "type='jsonrpc' (codemod 18.1-02-route-jsonrpc). GAP: the codemod only rewrites "
             "the form WITH a trailing comma and only files under a controllers/ dir",
     'http-auth-binary.md'),
    ('http-authenticate-db', {'py'}, re.compile(r'\.authenticate\s*\([^)\n]*\bdb\b'),
     'manual', 'res.users.authenticate is an instance method in 19: authenticate(credential, '
               'user_agent_env) — the db argument is gone', 'http-auth-binary.md'),

    # --- tests / modules --------------------------------------------------
    ('mod-test-new-api', {'py'}, re.compile(r'\btest_new_api\b'),
     'manual', 'test module renamed to test_orm in 19: a depends on test_new_api fails to install',
     'modules-mapping.md'),
]


# module -> (19.0 replacement or None, note)
DEPENDS_RULES = {
    'web_editor': ('html_editor + html_builder', 'split into editor core + website builder'),
    'membership': (None, 'whole app removed'),
    'website_membership': (None, 'removed with membership'),
    'hr_contract': (None, 'merged into hr; model is hr.version'),
    'hr_holidays_contract': (None, 'merged into hr'),
    'hr_work_entry_contract': (None, 'merged into hr'),
    'hw_drivers': ('iot_drivers', 'IoT layer renamed'),
    'hw_escpos': ('iot_base + iot_drivers', 'IoT layer renamed'),
    'hw_posbox_homepage': ('iot_box_image', 'IoT layer renamed'),
    'product_images': (None, 'removed'),
    'sale_async_emails': (None, 'removed'),
    'website_jitsi': (None, 'meeting family removed'),
    'website_event_jitsi': (None, 'meeting family removed'),
    'website_event_meet': (None, 'meeting family removed'),
    'website_event_meet_quiz': (None, 'meeting family removed'),
    'payment_razorpay_oauth': (None, 'payment_razorpay itself is kept'),
    'website_payment_authorize': (None, 'payment_authorize itself is kept'),
    'pos_epson_printer': (None, 'removed'),
    'pos_self_order_epson_printer': (None, 'removed'),
    'pos_paytm': (None, 'removed'),
    'pos_six': (None, 'removed'),
    'pos_viva_wallet': ('pos_viva_com', 'renamed'),
    'test_new_api': ('test_orm', 'test module renamed'),
    'account_auto_transfer': ('account_transfer', 'EE'),
    'account_disallowed_expenses': ('account_fiscal_categories', 'EE'),
    'account_disallowed_expenses_fleet': ('account_fiscal_categories_fleet', 'EE'),
    'account_intrastat_services': (None, 'EE, removed'),
    'pos_preparation_display': (None, 'EE, removed'),
    'pos_hr_preparation_display': (None, 'EE, removed'),
    'documents_hr_contract': (None, 'EE, removed with hr_contract'),
    'documents_hr_recruitment': (None, 'EE, removed'),
    'planning_contract': (None, 'EE, removed with hr_contract'),
    'hr_appraisal_contract': (None, 'EE, removed with hr_contract'),
    'hr_contract_reports': (None, 'EE, removed with hr_contract'),
    'hr_contract_sign': ('hr_sign', 'EE, sign family reshuffled'),
    'project_enterprise_hr_contract': (None, 'EE, removed with hr_contract'),
    'base_automation_hr_contract': (None, 'EE, removed with hr_contract'),
    'account_no_followup': ('whatsapp_account_followup', 'EE, moved into the WhatsApp channel'),
    'pos_no_followup': ('whatsapp_account_followup', 'EE, moved into the WhatsApp channel'),
}

EXT_MAP = {'.py': 'py', '.xml': 'xml', '.csv': 'csv', '.js': 'js'}


def scan(root: Path, addon_filter=None):
    findings = []
    for path in sorted(root.rglob('*')):
        if not path.is_file() or '__pycache__' in path.parts:
            continue
        if addon_filter and addon_filter not in path.parts:
            continue
        ext = EXT_MAP.get(path.suffix)
        # manifest check needs its own handling (no extension match)
        if path.name == '__manifest__.py':
            try:
                text = path.read_text(encoding='utf-8')
            except (UnicodeDecodeError, OSError):
                continue
            for mod, (repl, note) in DEPENDS_RULES.items():
                if re.search(r'[\'"]' + re.escape(mod) + r'[\'"]', text):
                    line = text.count('\n', 0, text.find(mod)) + 1
                    findings.append({
                        'file': str(path), 'line': line, 'id': f'depends-{mod}', 'mode': 'manual',
                        'snippet': f"depends contains '{mod}'",
                        'fix': (f"repoint to {repl}" if repl else 'module removed: drop the dependency '
                                                                  'and replace the feature'),
                        'ref': 'modules-mapping.md', 'note': note,
                    })
            continue
        if not ext:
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
                    print(f"         -> {f['fix']}  (ref: references/{f['ref']})")
        auto = sum(1 for f in findings if f['mode'] == 'auto')
        print(f"\nSUMMARY: {len(findings)} finding(s) — {auto} covered by "
              f"`odoo-bin upgrade_code --from 18.0`, {len(findings) - auto} manual.")
        if findings:
            print('NEXT: upgrade_code --dry-run -> real run -> git diff review -> '
                  'manual mappings -> migrations/19.0 -> re-scan (expect 0).')
    sys.exit(1 if findings else 0)


if __name__ == '__main__':
    main()
