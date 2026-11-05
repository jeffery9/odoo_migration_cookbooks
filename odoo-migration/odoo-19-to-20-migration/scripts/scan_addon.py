#!/usr/bin/env python3
"""Scan Odoo addons for 19-only APIs / model names that Odoo 20 removed or renamed.

Part of the odoo-19-to-20-migration skill. Standard library only.

Usage:
    python3 scan_addon.py /path/to/addons [--addon NAME] [--json] [--quiet]
    python3 scan_addon.py --self-test

Exit code: 1 when findings exist (CI gate), 0 when clean.

Every finding carries: file, line, pattern id, the verified 20.0 replacement,
whether a bundled `odoo-bin upgrade_code` codemod fixes it, and the reference file.

Scope discipline
----------------
Only changes that first appear in [19.0, 20.0] are encoded here. Rules that
belong to an earlier pair (17.5 `<tree>`→`<list>`, 18.1 `_sql_constraints`,
19.0 `type='json'`→`jsonrpc`, `Domain`, `_name_search`, `fields_view_get`,
`self._context`, `env.user.company_id`, `user_has_groups`, `<tree>`) are either
omitted or explicitly labelled "still works in 20.0" so nobody wastes a sprint
on them. See ../../../cookbooks/Odoo_Migration_Cookbook_19_to_20.md §0.3.

Calibration
-----------
66 rules, all exercised by --self-test (positive sample must produce 0 findings,
negative sample must fire every rule). Measured on eight core addons
(sale, account, stock, hr, hr_holidays, payment, website_sale, mail):
3152 findings on 19.0 vs 3 on 20.0 — and those three are real leftovers
(`sale.order.line._get_rounding` still reads the deleted `uom.rounding`,
two stale `fa-` classes in account's JS).
"""
import argparse
import json
import re
import sys
from pathlib import Path

# (id, extensions, regex, mode, fix, reference)
# mode: 'auto' = a bundled codemod in odoo/upgrade_code/ rewrites it
#       'manual' = hand edit required
PATTERNS = [
    # --- security: ir.access (the #1 break) --------------------------------
    ('sec-file-name', {'csv'}, re.compile(r'^id,name,model_id:id,group_id:id,perm_read', re.M),
     'auto', 'file becomes security/ir.access.csv with columns '
             'id,name,model_id,group_id/id,operation,domain (codemod 19.4-00-ir-access)',
     'security-groups.md'),
    ('sec-perm-cols', {'csv'}, re.compile(r'\bperm_(read|write|create|unlink)\b'),
     'auto', 'perm_* columns are illegal in 20.0: one `operation` string from '
             'crud/cru/crd/cud/rud/cr/cu/cd/ru/rd/ud/c/r/u/d',
     'security-groups.md'),
    ('sec-irule-xml', {'xml'}, re.compile(r'<record[^>]*model=["\']ir\.rule["\']'),
     'auto', 'ir.rule XML rows move into ir.access.csv as a `domain` column '
             '(codemod 19.4-00-ir-access); the model ir.rule no longer exists',
     'security-groups.md'),
    ('sec-imodel-access-xml', {'xml'}, re.compile(r'<record[^>]*model=["\']ir\.model\.access["\']'),
     'auto', 'moves into ir.access.csv (codemod 19.4-00-ir-access)', 'security-groups.md'),
    ('sec-true-domain', {'csv', 'xml'}, re.compile(r"\[\s*\(\s*1\s*,\s*['\"]=['\"]\s*,\s*1\s*\)\s*\]"),
     'auto', 'always-true domains normalise to an empty domain in ir.access.csv', 'security-groups.md'),
    ('sec-false-domain', {'csv', 'xml'}, re.compile(r"\[\s*\(\s*0\s*,\s*['\"]=['\"]\s*,\s*1\s*\)\s*\]"),
     'manual', 'keep the always-false domain: deleting the row turns "never visible" '
               'into "always visible"', 'security-groups.md'),
    ('sec-group-public', {'csv'}, re.compile(r'base\.group_public'),
     'manual', 'ir.access.csv must not grant to base.group_public (20.0 lint fails it): '
               'use base.group_everyone', 'security-groups.md'),
    ('sec-empty-group-acl', {'csv'}, re.compile(r'^[^,\n]+,[^,\n]*,[^,\n]+,,[crud]{1,4},\s*$', re.M),
     'manual', 'empty group_id/id is no longer "everyone": it becomes a restriction, so an '
               'empty group + empty domain grants nobody anything — write base.group_everyone '
               'for a real grant (codemod 19.4-00-ir-access does this for you)',
     'security-groups.md'),
    ('sec-py-model-ref', {'py'}, re.compile(r"env\[['\"]ir\.(rule|model\.access)['\"]\]"),
     'manual', "models ir.rule / ir.model.access are gone: use env['ir.access'] "
               "with a domain filter", 'security-groups.md'),
    # --- ORM: removed model methods ---------------------------------------
    ('orm-check-access-rights', {'py'}, re.compile(r'\.check_access_rights\('),
     'manual', 'check_access(op) raises / has_access(op) returns bool', 'runtime-and-orm.md'),
    ('orm-check-access-rule', {'py'}, re.compile(r'\.check_access_rule\('),
     'manual', 'folded into check_access(op) / has_access(op)', 'runtime-and-orm.md'),
    ('orm-filter-access-rules', {'py'}, re.compile(r'\._filter_access_rules(_python)?\('),
     'manual', 'removed: internal _access_domain(op); python filter has no replacement',
     'runtime-and-orm.md'),
    ('orm-field-access-rights', {'py'}, re.compile(r'\.check_field_access_rights\('),
     'manual', 'signature changed: check_field_access(self._fields[name], op) — one field '
               'per call, op is Literal["read","write"]', 'runtime-and-orm.md'),
    ('orm-toggle-active', {'py'}, re.compile(r'\.toggle_active\('),
     'manual', 'action_archive() / action_unarchive()', 'runtime-and-orm.md'),
    ('orm-copy-translations', {'py'}, re.compile(r'\.copy_translations\('),
     'manual', 'removed, no public replacement', 'runtime-and-orm.md'),
    ('orm-check-recursion', {'py'}, re.compile(r'\._check_recursion\(|\._check_m2m_recursion\('),
     'manual', '_has_cycle(field_name=None)', 'runtime-and-orm.md'),
    # --- ORM: deprecated model attributes (20.0 lint) ----------------------
    ('attr-table-query', {'py'}, re.compile(r'\b_table_query\b'),
     'manual', 'overwrite the _table_sql property instead (20.0 lint) and declare _depends',
     'constraints-and-fields.md'),
    ('attr-name-get', {'py'}, re.compile(r'^\s*def name_get\s*\(', re.M),
     'manual', 'overwrite _compute_display_name and set record.display_name', 'constraints-and-fields.md'),
    ('attr-execute-sql', {'py'}, re.compile(r'\b_execute_sql\b'),
     'manual', 'use self.env.execute_query', 'constraints-and-fields.md'),
    ('attr-view-init', {'py'}, re.compile(r'^\s*def view_init\s*\(', re.M),
     'manual', 'deprecated model attribute in 20.0 (lint-banned)', 'constraints-and-fields.md'),
    ('attr-needaction', {'py'}, re.compile(r'\b_needaction\b'),
     'manual', 'deprecated model attribute in 20.0 (lint-banned)', 'constraints-and-fields.md'),
    # --- fields -----------------------------------------------------------
    ('fld-group-operator', {'py'}, re.compile(r'\bgroup_operator\s*='),
     'manual', "aggregator='sum' — the 19.0 compat alias is gone in 20.0 (hard fail)",
     'constraints-and-fields.md'),
    ('fld-sql-constraints', {'py'}, re.compile(r'\b_sql_constraints\s*='),
     'auto', 'models.Constraint("sql", "msg") as a named attribute; NOTE: 20.0 is still '
             'warn-only, so leaving this creates NO constraint (codemod 18.1-00-sql-constraint)',
     'constraints-and-fields.md'),
    ('fld-rec-names-search-list', {'py'}, re.compile(r'_rec_names_search\s*=\s*\['),
     'auto', 'tuple form (codemod 19.5-00-tuple-rec_names_search)', 'runtime-and-orm.md'),
    ('fld-uom-rounding', {'py'}, re.compile(
        r'(?:uom|uom_id|uom_uom|product_uom|product_uom_id)\.rounding\b'),
     'manual', 'uom.uom.rounding removed (19.0 kept it as a compat compute): uom.round(value) '
               'or 10 ** -env["decimal.precision"].precision_get("Product Unit")',
     'inventory-uom.md'),
    ('fld-product-uom', {'py', 'xml'}, re.compile(
        r'(?:\.\s*product_uom\b|\bproduct_uom\s*=\s*fields\.|name=["\']product_uom["\'])'),
     'manual', 'stock.move.product_uom renamed to uom_id — silent None via vals.get/read',
     'inventory-uom.md'),
    ('fld-provider-state', {'py', 'xml'}, re.compile(r'provider(\w*)\.state\b|\bstates?\s*[:=]\s*["\'](enabled|disabled)["\']'),
     'manual', 'payment.provider.state removed: is_live (bool) + is_published (bool)',
     'account-banking.md'),
    ('fld-company-registry', {'py', 'xml'}, re.compile(r'\bcompany_registry\b'),
     'manual', 'res.partner.company_registry removed: additional_identifiers (Json, keyed by '
               'localisation scheme)', 'constraints-and-fields.md'),
    ('fld-is-vat', {'py', 'xml'}, re.compile(r'\.is_vat\b'),
     'manual', 'renamed has_vat (computed)', 'constraints-and-fields.md'),
    ('fld-peppol', {'py', 'xml'}, re.compile(r'\bpeppol_(eas|endpoint)\b'),
     'manual', 'routing_scheme / routing_identifier / routing_endpoint', 'constraints-and-fields.md'),
    ('fld-acc-number', {'py', 'xml'}, re.compile(r'\bacc_(number|holder_name|type)\b'),
     'manual', 'account_number / holder_name / account_type '
               '(sanitized_acc_number -> sanitized_account_number)',
     'account-banking.md'),
    ('fld-attachment-datas', {'py', 'xml'}, re.compile(r'\.datas\b'),
     'manual', 'ir.attachment.datas removed: use .raw (BinaryValue) and BinaryBytes to write',
     'http-auth-binary.md'),
    ('fld-review-state', {'py'}, re.compile(r'\.checked\b'),
     'manual', 'account.move.checked -> review_state (Selection, not a boolean)',
     'account-banking.md'),
    # --- imports ----------------------------------------------------------
    ('imp-osv', {'py'}, re.compile(r'from\s+odoo\.osv\s+import|odoo\.osv\.'),
     'manual', 'odoo/osv/ removed in 20.0: from odoo import Domain', 'runtime-and-orm.md'),
    ('imp-tools-query', {'py'}, re.compile(r'from\s+odoo\.tools\s+import[^\n#]*\bQuery\b'),
     'manual', 'from odoo.orm.query import Query', 'runtime-and-orm.md'),
    ('imp-tools-ormcache', {'py'}, re.compile(r'from\s+odoo\.tools\s+import[^\n#]*\bormcache\b'),
     'manual', '@api.ormcache(...) — the odoo.tools shim still works but warns since 20.0',
     'runtime-and-orm.md'),
    ('imp-ormcache-context', {'py'}, re.compile(r'\bormcache_context\b'),
     'manual', 'removed entirely: fold context values into explicit cache-key arguments',
     'runtime-and-orm.md'),
    ('imp-api-deprecated', {'py'}, re.compile(r'from\s+odoo\.api\s+import[^\n#]*\bdeprecated\b'),
     'manual', 'odoo.api.deprecated removed: use stdlib warnings.deprecated', 'runtime-and-orm.md'),
    ('imp-api-self', {'py'}, re.compile(r'from\s+odoo\.api\s+import[^\n#]*\bSelf\b'),
     'manual', 'odoo.api.Self removed: use typing.Self', 'runtime-and-orm.md'),
    ('imp-convert-imports', {'py'}, re.compile(r'\bconvert_(xml|csv|sql)_import\b'),
     'manual', 'no longer exported from odoo.tools (only convert_file remains)',
     'runtime-and-orm.md'),
    ('imp-private-binary', {'py'}, re.compile(r'from\s+odoo\.tools\.binary\s+import'),
     'manual', 'public in 20.0: from odoo.tools import BinaryValue, BinaryBytes',
     'http-auth-binary.md'),
    ('imp-pytz', {'py'}, re.compile(r'^\s*(import|from)\s+pytz\b', re.M),
     'manual', 'zoneinfo + datetime.UTC; pytz.localize has no drop-in equivalent',
     'runtime-and-orm.md'),
    # --- cache ------------------------------------------------------------
    ('cache-clear-cache', {'py'}, re.compile(r'registry\.clear_cache'),
     'auto', 'self.env.transaction.invalidate_ormcache() '
             '(codemod 19.4-00-ormcache-on-transaction)',
     'runtime-and-orm.md'),
    # --- read_group (silent) ----------------------------------------------
    ('orm-read-group', {'py'}, re.compile(r'\.read_group\('),
     'manual', 'signature shifted: read_group(domain, groupby=(), aggregates=(), having=(), '
               'offset=, limit=, order=). Pass keywords — positional calls run silently wrong',
     'runtime-and-orm.md'),
    # --- models removed ---------------------------------------------------
    ('mdl-hr-leave-type', {'py', 'xml', 'csv'}, re.compile(r'hr\.leave\.type'),
     'manual', 'hr.leave.type merged into hr.work.entry.type: holiday_status_id -> '
               'work_entry_type_id (plus 4 more holiday_status_*/leave_type_* renames)',
     'hr-and-payroll.md'),
    ('fld-holiday-status', {'py', 'xml'},
     re.compile(r'\bholiday_status_id\b|\bleave_type_id\b|\bholiday_status_allocation_id\b'),
     'manual', 'renamed work_entry_type_id / leave_type_id -> work_entry_type_id '
               '(5 holiday_status_* / leave_type_* fields move to the work-entry-type model)',
     'hr-and-payroll.md'),
    ('mdl-hr-work-entry', {'py', 'xml', 'csv'}, re.compile(r'hr\.work\.entry(?!\.type)'),
     'manual', 'hr.work.entry removed: hr.time.rule computes intervals, nothing is materialised',
     'hr-and-payroll.md'),
    ('mdl-hr-overtime-rule', {'py', 'xml'}, re.compile(r'hr\.attendance\.overtime\.(line|rule|ruleset)'),
     'manual', 'overtime rule family removed: premium pay accumulates on the interval (pp)',
     'hr-and-payroll.md'),
    ('mdl-stock-scrap', {'py', 'xml', 'csv'}, re.compile(r'stock\.scrap(?!\.reason\.tag)'),
     'manual', 'stock.scrap removed: stock.move with is_scrap=True + scrap_reason_tag_ids',
     'inventory-uom.md'),
    ('mdl-stock-return-picking', {'py', 'xml'}, re.compile(r'stock\.return\.picking'),
     'manual', 'wizard removed: stock.picking._create_return()', 'inventory-uom.md'),
    ('mdl-account-group', {'py', 'xml', 'csv'}, re.compile(r'account\.group\b'),
     'auto', 'account.group removed: account.account.parent_id + computed parent_ids '
             '(codemod 19.3-00-account-groups)', 'account-banking.md'),
    ('mdl-res-bank', {'py', 'xml', 'csv'}, re.compile(r'\bres\.bank\b'),
     'manual', 'res.bank removed: res.partner.bank with flattened address + bank_name stored',
     'account-banking.md'),
    ('mdl-mail-thread-cc', {'py'}, re.compile(r'mail\.thread\.cc'),
     'manual', 'mixins removed: use mail.thread', 'http-auth-binary.md'),
    ('mdl-utm-source-mixin', {'py'}, re.compile(r'utm\.source\.mixin'),
     'manual', 'removed: use utm.mixin', 'business-models.md'),
    ('mdl-attr-exclusion', {'py', 'xml'}, re.compile(r'product\.template\.attribute\.exclusion'),
     'manual', 'removed: m2m excluded_value_ids on product.template.attribute.value',
     'business-models.md'),
    ('mdl-website-base-unit', {'py', 'xml'}, re.compile(r'website\.base\.unit'),
     'manual', 'moved to product.base.unit', 'inventory-uom.md'),
    ('fld-show-produce-all', {'py', 'xml'}, re.compile(r'show_produce_all'),
     'manual', 'mrp.production.show_produce_all removed: button_mark_done',
     'inventory-uom.md'),
    # --- views / frontend -------------------------------------------------
    ('view-base64-file', {'xml'}, re.compile(r'type=["\']base64["\'][^>]*file='),
     'auto', '20.0 loading form for base64 payloads (codemod 19.3-00-base64-in-xml)',
     'views-frontend.md'),
    ('view-oi-icon-class', {'xml'}, re.compile(r'class=["\'][^"\']*\boi-(?!filled|fw|stack|pulse|spin|rotate|flip|sm|lg|\d{1,2}x)[\w-]+'),
     'manual', 'obsolete oi-* icon class: data-icon="oi_<name>"', 'views-frontend.md'),
    ('view-icon-attr', {'xml'}, re.compile(r'icon=["\']fa-'),
     'manual', 'button icon= now takes a Material Symbols name (warning->warning, '
               'undo->undo, oi-arrow-right->east): no mechanical mapping',
     'views-frontend.md'),
    ('view-fa-icon-class', {'xml', 'js'}, re.compile(r'(?<![\w-])fa(?:-[\w-]+)+'),
     'manual', 'FontAwesome classes are 20.0 lint errors: <i class="oi" data-icon="…"/> '
               'with Material Symbols names from web/icons.py',
     'views-frontend.md'),
    # --- http / binary ----------------------------------------------------
    ('http-route-json', {'py'}, re.compile(r"type\s*=\s*['\"]json['\"]"),
     'auto', "type='jsonrpc'. NOTE: the alias still works in 20.0 (deprecated since 19.0); "
             "codemod 18.1-02-route-jsonrpc only rewrites `type='json',` in controllers",
     'http-auth-binary.md'),
    ('http-request-env', {'py'}, re.compile(r'\brequest\.env\b'),
     'manual', 'request may be unbound in models/report parsers: use the env you were given',
     'http-auth-binary.md'),
    ('http-request-website', {'py'}, re.compile(r'\brequest\.website\b'),
     'manual', 'self.env.website (context["website_id"])', 'http-auth-binary.md'),
    ('bin-xlwt', {'py'}, re.compile(r'^\s*(?:import\s+xlwt\b|from\s+xlwt\s+import)', re.M),
     'manual', "xlsxwriter + io.BytesIO() + BinaryBytes (xlwt is not in the 20.0 requirements)",
     'http-auth-binary.md'),
    # --- tests ------------------------------------------------------------
    ('test-queries-contain', {'py'}, re.compile(r'\bassertQueriesContain\b'),
     'manual', 'assertQueries / assertQueryCount + QueryLike matchers', 'business-models.md'),
]

# Modules removed in 20.0 (CE). Custom addons depending on them cannot install.
DEPENDS_REMOVED = {
    'base_iban': 'merged into base',
    'base_vat': 'merged into base',
    'stock_picking_batch': 'merged into stock (model name unchanged)',
    'delivery_stock_picking_batch': 'removed',
    'website_sale_wishlist': 'merged into website_sale',
    'website_sale_comparison': 'merged into website_sale',
    'website_sale_stock_wishlist': 'merged into website_sale',
    'website_sale_comparison_wishlist': 'merged into website_sale',
    'website_sale_collect_wishlist': 'removed',
    'website_sale_autocomplete': 'use website_address_autocomplete',
    'website_sale_mondialrelay': 'removed',
    'delivery_mondialrelay': 'removed',
    'hr_work_entry_holidays': 'folded into hr_work_entry + hr_holidays',
    'hr_homeworking': 'removed',
    'hr_homeworking_calendar': 'removed',
    'hr_holidays_homeworking': 'removed',
    'hr_hourly_cost': 'removed',
    'hr_org_chart': 'removed',
    'l10n_latam_base': 'removed (l10n_latam.identification.type gone)',
    'l10n_cn_city': 'removed',
    'l10n_tr_nilvera': 'moved to Enterprise',
    'l10n_tr_nilvera_base_vat': 'moved to Enterprise',
    'l10n_tr_nilvera_edispatch': 'moved to Enterprise',
    'l10n_tr_nilvera_einvoice': 'moved to Enterprise',
    'l10n_tr_nilvera_einvoice_extended': 'moved to Enterprise',
    'l10n_ec_stock': 'removed',
    'l10n_lk_invoice': 'removed',
    'l10n_sa_withholding_tax': 'removed',
    'l10n_ro_edi_stock_batch': 'removed',
    'l10n_ro_cpv_code': 'removed',
    'l10n_pl_bank_verification': 'removed',
    'l10n_hu_edi_receive': 'folded into l10n_hu_edi',
    'l10n_dk_nemhandel': 'removed',
    'l10n_dk_nemhandel_response': 'removed',
    'l10n_dk_oioubl': 'removed',
    'iot_base': 'use iot_webserial',
    'iot_box_image': 'removed',
    'transifex': 'removed',
    'account_add_gln': 'removed',
    'account_peppol_advanced_fields': 'removed',
    'account_peppol_response': 'removed',
    'mrp_subcontracting_repair': 'removed',
    'purchase_requisition_sale': 'use purchase_alternative_sale',
    'pos_restaurant_adyen': 'removed',
    'pos_restaurant_stripe': 'removed',
    'pos_self_order_adyen': 'use pos_self_order_bancontact_pay / pos_bancontact_pay',
    'pos_self_order_stripe': 'removed',
    'pos_self_order_viva_com': 'removed',
    'l10n_uy_pos': 'removed',
    'l10n_fr_hr_work_entry_holidays': 'removed',
    # Enterprise-only, still worth catching in a mixed tree
    'industry_fsm': 'renamed planning_field_service (Project app -> Planning app)',
    'industry_fsm_sale': 'renamed planning_field_service_sale*',
    'industry_fsm_stock': 'renamed planning_field_service_stock',
    'industry_fsm_repair': 'renamed planning_field_service_repair',
    'industry_fsm_report': 'removed',
    'industry_fsm_sms': 'renamed planning_field_service_sms',
    'industry_fsm_sale_report': 'removed',
    'industry_fsm_sale_subscription': 'renamed planning_field_service_sale_subscription',
    'helpdesk_fsm': 'renamed helpdesk_planning_field_service',
    'helpdesk_fsm_report': 'removed',
    'helpdesk_fsm_sale': 'removed',
    'documents_fsm': 'removed',
    'l10n_din5008_industry_fsm': 'renamed l10n_din5008_planning_field_service',
    'ai_app': 'replaced by the ai_agentic / ai_* family',
    'esg_csrd': 'merged into ai_esg',
    'esg_csrd_ai': 'merged into ai_esg',
    'esg_csrd_hr': 'merged into ai_esg',
    'esg_csrd_hr_fleet': 'merged into ai_esg',
    'esg_project': 'merged into ai_esg',
    'hr_work_entry_attendance': 'folded into hr_work_entry + planning',
    'hr_work_entry_enterprise': 'folded into hr_work_entry',
    'hr_work_entry_holidays_enterprise': 'folded into hr_work_entry + hr_holidays',
    'hr_work_entry_planning': 'folded into hr_work_entry + planning',
    'hr_work_entry_planning_attendance': 'folded into hr_work_entry + planning',
    'hr_payroll_holidays': 'removed',
    'hr_payroll_planning': 'removed',
    'hr_payroll_sale_commission': 'removed',
    'pos_blackbox_be': 'removed',
    'pos_iot_ingenico': 'removed',
    'pos_urban_piper_enhancements': 'removed',
    'pos_urban_piper_ubereats': 'removed',
    'pos_restaurant_urban_piper': 'removed',
    'mrp_workorder_iot': 'use mrp_iot / obox_mrp',
    'mrp_workorder_expiry': 'removed',
    'quality_mrp_workorder_iot': 'use quality_control_iot_webserial',
    'quality_control_picking_batch': 'removed',
    'stock_barcode_picking_batch': 'removed',
    'stock_barcode_quality_control_picking_batch': 'removed',
    'voip_onsip': 'removed',
    'whatsapp_oauth': 'removed',
    'account_winbooks_import': 'removed',
    'account_accountant_batch_payment': 'removed',
    'l10n_es_reports_2024': 'removed',
    'l10n_es_reports_2025': 'removed',
    'l10n_mx_reports_closing': 'removed',
    'l10n_mx_xml_polizas': 'removed',
    'l10n_nl_returns': 'removed',
    'l10n_se_returns': 'removed',
    'l10n_pk_reports': 'removed',
    'l10n_pl_reports_account_saft': 'removed',
    'l10n_pl_reports_jpk_fa': 'removed',
    'l10n_pl_reports_vat_eu': 'removed',
    'l10n_us_hr_payroll_adp': 'removed',
    'l10n_fr_hr_payroll': 'removed',
    'l10n_fr_hr_payroll_account': 'removed',
    'l10n_hk_hr_payroll_empf': 'removed',
    'l10n_it_hr_payroll_sd_worx': 'removed',
    'l10n_be_coda_extension_number': 'removed',
    'l10n_be_intervat': 'removed',
    'l10n_be_pos_blackbox': 'removed',
    'l10n_br_edi_fiscal_reform': 'removed',
    'l10n_br_edi_pos_fiscal_reform': 'removed',
    'l10n_br_edi_sale_fiscal_reform': 'removed',
    'l10n_br_website_sale_fiscal_reform': 'removed',
    'l10n_co_dian': 'removed',
    'l10n_co_edi_mandate': 'removed',
    'l10n_de_reports_elster': 'removed',
    'l10n_ar_reports_simple': 'removed',
}

EXT_MAP = {'.py': 'py', '.xml': 'xml', '.csv': 'csv', '.js': 'js'}
MANIFESTS = ('__manifest__.py', '__openerp__.py')

# `stock.scrap` is a model name AND a sequence code ('ir.sequence'.next_by_code),
# so a bare text match is not enough: require a model-reference context.
MODEL_CTX_RULES = {p[0] for p in PATTERNS if p[0].startswith('mdl-')}
MODEL_CTX_HINTS = (
    "env[", "model='", 'model="', "model':", '_name', '_inherit', 'comodel_name',
    'relation=', 'Many2one(', 'Many2many(', 'One2many(', 'model_id',
)
# A controller file uses request.env legitimately; a model/report file does not.
HTTP_IMPORT = re.compile(r'^\s*(?:from\s+odoo\s+import[^\n]*\bhttp\b'
                         r'|from\s+odoo\.http\s+import|import\s+odoo\.http\b)', re.M)

# Patterns with a high false-positive rate on legitimate 20.0-style code.
# Each entry documents why it is deliberately not a rule.
NOT_RULES = {
    'type="json" on a non-route decorator': 'only @http.route/tour/js use it; codemod handles routes',
    'base.group_public in XML': 'still legal outside ir.access.csv (view/menu groups)',
    '_context / env.user.company_id / user_has_groups': 'already removed before 19.0',
    'fields_view_get': 'absent from the 19.0 tree as well — not a 19→20 item',
    '<tree>': 'absent in both 19.0 and 20.0 (removed in 17.5)',
    'kanban-box': 'absent in both (removed in 18.0)',
    'view_*_kanban ids': 'measured 103 files in 19.0 vs 111 in 20.0 — card is ADDITIVE '
                         '(ir_ui_view.py:164 registers a new type, <kanban card_id="…"/> '
                         'inlines it), so no view id was renamed',
    'currency.rounding / cash.rounding': 'different field: uom.rounding is matched only when '
                                         'the receiver is a uom (see fld-uom-rounding)',
    "dict keys such as {'product_uom': …}": 'JSON payload keys are not model fields',
    'import PyPDF2': 'still pinned in 20.0 requirements.txt (2.12.1 / PyPDF 5.4.0) — '
                     'the odoo.tools.pdf advice is a 15→16 item, not 19→20; only xlwt left '
                     'the requirements',
}


def parse_depends(text):
    """Extract the 'depends' list literal from a manifest, tolerating f-strings."""
    m = re.search(r'[\'"]depends[\'"]\s*:\s*\[(.*?)\]', text, re.S)
    if not m:
        return []
    return re.findall(r'[\'"]([A-Za-z0-9_]+)[\'"]', m.group(1))


def _rg_is_positional(text, start):
    """True when a `.read_group(...)` call does NOT use groupby=/aggregates= keywords."""
    i = text.find('(', start)
    if i < 0:
        return False
    depth = 0
    for j in range(i, len(text)):
        ch = text[j]
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
            if depth == 0:
                seg = text[i:j]
                return 'groupby=' not in seg and 'aggregates=' not in seg
    return False


def _names_model(text, start):
    """True when the match at `start` really names a model, not a sequence code,
    a view name or a JSON payload key (`next_by_code('stock.scrap')`,
    `<field name="stock.scrap.move.form"/>`, `{'product_uom': ...}`)."""
    window = text[max(0, start - 80):start]
    last_hint = max((window.rfind(h) for h in MODEL_CTX_HINTS), default=-1)
    if last_hint < 0:
        return False
    # a tag / call boundary after the hint means we are in a different expression
    return not any(window.rfind(b) > last_hint for b in ('<', '>', '('))


def scan(root: Path, addon_filter=None):
    findings = []
    for path in sorted(root.rglob('*')):
        if not path.is_file() or '__pycache__' in path.parts:
            continue
        if addon_filter and addon_filter not in path.parts:
            continue
        ext = EXT_MAP.get(path.suffix)
        if not ext:
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError):
            continue

        if path.name == 'ir.model.access.csv':
            findings.append({'file': str(path), 'line': 1, 'id': 'sec-file-name',
                             'mode': 'auto', 'snippet': 'file name ir.model.access.csv',
                             'fix': PATTERNS[0][4], 'ref': PATTERNS[0][5]})

        if path.name in MANIFESTS:
            for lineno, line in enumerate(text.splitlines(), start=1):
                for mod in parse_depends(text):
                    if mod in DEPENDS_REMOVED:
                        findings.append({
                            'file': str(path), 'line': lineno, 'id': 'dep-removed-module',
                            'mode': 'manual', 'snippet': f"depends on '{mod}'",
                            'fix': f'module {mod} is gone in 20.0: {DEPENDS_REMOVED[mod]}',
                            'ref': 'modules-mapping.md'})
                break

        seen = set()
        is_controller = bool(HTTP_IMPORT.search(text))
        for pid, exts, rx, mode, fix, ref in PATTERNS:
            if ext not in exts:
                continue
            for m in rx.finditer(text):
                if pid == 'orm-read-group' and not _rg_is_positional(text, m.start()):
                    continue
                if pid in MODEL_CTX_RULES and ext != 'csv' and not _names_model(text, m.start()):
                    continue
                if pid == 'http-request-env' and (is_controller or 'tests' in path.parts):
                    continue
                line = text.count('\n', 0, m.start()) + 1
                if (pid, line) in seen:
                    continue
                seen.add((pid, line))
                snippet = text[m.start():m.start() + 90].splitlines()[0].strip()
                findings.append({'file': str(path), 'line': line, 'id': pid, 'mode': mode,
                                 'snippet': snippet, 'fix': fix, 'ref': ref})
    # de-duplicate the depends scan (one row per (file, module))
    uniq, keys = [], set()
    for f in findings:
        k = (f['file'], f['id'], f['snippet'])
        if f['id'] == 'dep-removed-module':
            if k in keys:
                continue
            keys.add(k)
        uniq.append(f)
    return uniq


POSITIVE_SAMPLE = r'''
# 20.0-legal sample: must produce zero findings.
from odoo import api, fields, models
from odoo.orm.domains import Domain
from odoo.tools import BinaryBytes, BinaryValue, SQL
from odoo.orm.query import Query


class MyModel(models.Model):
    _name = 'my.model'
    _depends = {'sale.order': ('amount_total',)}
    _unique_code = models.Constraint('unique(code)', 'Code must be unique.')

    amount = fields.Monetary(aggregator='sum')
    _rec_names_search = ('name',)

    def _check(self):
        self.check_access('read')
        if not self.has_access('write'):
            return
        self.check_field_access(self._fields['name'], 'write')
        self.env['ir.access'].search([('domain', '!=', False)])
        self.env.transaction.invalidate_ormcache()
        self.read_group([('id', '!=', 0)], groupby=['partner_id'], aggregates=['amount:sum'])
        self._has_cycle('parent_id')


class MyReport(models.Model):
    _name = 'my.report'

    @property
    def _table_sql(self):
        return SQL("(SELECT 1)")

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = 'x'
'''

NEGATIVE_SAMPLE = r'''
# 19.0-style sample: every py rule that should fire has a marker below.
from odoo.osv import expression
from odoo.tools import Query, ormcache, ormcache_context, convert_xml_import
from odoo.tools.binary import base64_to_stream
from odoo.api import deprecated, Self
import pytz
import xlwt
import PyPDF2  # deliberately NOT a rule: still pinned in 20.0 requirements


class MyModel(models.Model):
    _name = 'my.model'
    _inherit = [
        'mail.thread.cc',
        'utm.source.mixin',
    ]
    _sql_constraints = [('uniq', 'unique(code)', 'dup')]
    _table_query = '0'
    _rec_names_search = ['name']
    _needaction = True

    amount = fields.Monetary(group_operator='sum')

    def view_init(self, fields_list):
        return []

    def name_get(self):
        return []

    @http.route('/my/route', type='json', auth='user')
    def _route(self):
        return {}

    def _x(self):
        self.check_access_rights('read')
        self.check_access_rule('read')
        self.check_field_access_rights('write', ['name'])
        self._filter_access_rules('read')
        self._execute_sql('SELECT 1')
        self.toggle_active()
        self.copy_translations(self)
        self._check_recursion()
        self.env['ir.rule'].search([])
        self.env['ir.model.access'].search([])
        self.env['stock.scrap'].search([])
        self.env['stock.return.picking'].create({})
        self.env['hr.leave.type'].search([])
        self.env['hr.work.entry'].search([])
        self.env['hr.attendance.overtime.line'].search([])
        self.env['account.group'].search([])
        self.env['res.bank'].search([])
        self.env['product.template.attribute.exclusion'].search([])
        self.env['website.base.unit'].search([])
        vals.get('product_uom')
        uom.rounding
        rec.company_registry
        partner.is_vat
        partner.peppol_eas
        bank.acc_number
        attachment.datas
        move.checked
        payment.provider.state
        production.show_produce_all
        self.read_group(domain, ['a:sum'], ['b'])
        registry.clear_cache()
        assertQueriesContain('x')
        request.env.cr
        request.website
        return True
'''

POSITIVE_XML = r'''<?xml version="1.0"?>
<odoo>
  <record id="view_my_model_list" model="ir.ui.view">
    <field name="arch" type="xml">
      <list>
        <button name="action_x" icon="undo" data-icon="oi_undo"/>
        <i class="oi" data-icon="add"/>
      </list>
    </field>
  </record>
</odoo>
'''

# 20.0 shape: ir.access.csv, one `operation` string, group_id never empty.
POSITIVE_CSV = '''id,name,model_id:id,group_id:id,operation,domain
access_my_model_user,my.model user,model_my_model,base.group_user,crud,
access_my_model_admin,my.model admin,model_my_model,base.group_system,crud,
'''

NEGATIVE_XML = r'''<?xml version="1.0"?>
<odoo>
  <record id="rule_a" model="ir.rule">
    <field name="domain_force">[(1, '=', 1)]</field>
  </record>
  <record id="acl_a" model="ir.model.access">
    <field name="perm_read" eval="True"/>
  </record>
  <record id="view_task_kanban" model="ir.ui.view">
    <field name="arch" type="xml">
      <list>
        <button name="action_x" icon="fa-star"/>
        <i class="oi-arrow-right"/>
        <i class="fa fa-check"/>
      </list>
      <field name="datas" type="base64" file="my_module/static/src/x.png"/>
      <field name="product_uom"/>
      <field name="holiday_status_id"/>
      <field name="company_registry"/>
      <field name="peppol_eas"/>
      <field name="acc_number"/>
      <field name="show_produce_all"/>
      <field name="state" states="enabled"/>
      <field name="domain">[(0, '=', 1)]</field>
    </field>
  </record>
</odoo>
'''

# 19.0 file: one column per operation, grants to the public group.
NEGATIVE_CSV_OLD = '''id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_a,Access A,model_my_model,base.group_public,1,1,1,1
access_b,Access B,model_my_model,base.group_user,1,0,0,0
'''

# 20.0 shape but with the two classic mistakes: empty group_id, 1=1 / 0=1 domains.
NEGATIVE_CSV_NEW = '''id,name,model_id:id,group_id:id,operation,domain
access_c,Access C,model_my_model,,crud,[(1, '=', 1)]
access_d,Access D,model_my_model,base.group_user,r,[(0, '=', 1)]
access_e,Access E,model_my_model,,crud,
'''

NEGATIVE_JS = r'''/** @odoo-module **/
const icon = 'fa fa-spinner';
export default icon;
'''

POSITIVE_FILES = {
    'models/a.py': POSITIVE_SAMPLE,
    'views/a.xml': POSITIVE_XML,
    'security/ir.access.csv': POSITIVE_CSV,
}
NEGATIVE_FILES = {
    'models/a.py': NEGATIVE_SAMPLE,
    'views/a.xml': NEGATIVE_XML,
    'security/ir.model.access.csv': NEGATIVE_CSV_OLD,
    'security/ir.access.csv': NEGATIVE_CSV_NEW,
    'static/src/a.js': NEGATIVE_JS,
}


def _materialise(root: Path, files):
    p = root / 'myaddon'
    for rel, body in files.items():
        f = p / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body)
    return p


def self_test():
    import tempfile
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / 'addons'
        p = _materialise(root, POSITIVE_FILES)
        (p / '__manifest__.py').write_text(
            "{'name': 'x', 'depends': ['base', 'base_vat', 'industry_fsm']}\n")

        found = [f for f in scan(root) if f['id'] != 'dep-removed-module']
        if found:
            ok = False
            print('SELF-TEST FAIL (positive sample produced findings):')
            for f in found:
                print('  ', f['line'], f['id'], f['snippet'])
        else:
            print('self-test: positive sample -> 0 findings')

        _materialise(root, NEGATIVE_FILES)
        ids = {f['id'] for f in scan(root) if f['id'] != 'dep-removed-module'}
        expected = {p_[0] for p_ in PATTERNS}
        missing = sorted(expected - ids)
        if missing:
            ok = False
            print('SELF-TEST FAIL (rules that never fired):', ', '.join(missing))
        else:
            print(f'self-test: negative sample -> {len(expected)}/{len(expected)} rules fired')

        dep = [f for f in scan(root) if f['id'] == 'dep-removed-module']
        if len(dep) != 2 or 'base_vat' not in (dep[0]['snippet'] + dep[1]['snippet']):
            ok = False
            print('SELF-TEST FAIL (depends rules):', dep)
        else:
            print(f'self-test: depends -> {len(dep)} removed module(s)')
    print('SELF-TEST', 'OK' if ok else 'FAILED')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('addons_path', nargs='?')
    ap.add_argument('--addon', help='only report files under this addon directory name')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--quiet', action='store_true', help='only print the summary line')
    ap.add_argument('--self-test', action='store_true', help='run the built-in samples')
    args = ap.parse_args()

    if args.self_test:
        sys.exit(self_test())
    if not args.addons_path:
        ap.error('addons_path is required (or pass --self-test)')

    findings = scan(Path(args.addons_path), args.addon)
    if args.json:
        print(json.dumps(findings, indent=1))
    else:
        by_file = {}
        for f in findings:
            by_file.setdefault(f['file'], []).append(f)
        for fname in sorted(by_file):
            print(f'\n## {fname}')
            for f in sorted(by_file[fname], key=lambda x: (x['line'], x['id'])):
                tag = 'codemod' if f['mode'] == 'auto' else 'manual '
                print(f"  L{f['line']:<5} [{tag}] {f['id']}: {f['snippet']}")
                if not args.quiet:
                    print(f"         -> {f['fix']}  (ref: references/{f['ref']})")
        auto = sum(1 for f in findings if f['mode'] == 'auto')
        print(f"\nSUMMARY: {len(findings)} finding(s) — {auto} fixable by "
              f"`odoo-bin upgrade_code --from 19.0`, {len(findings) - auto} manual.")
        if findings:
            print('NEXT: upgrade_code --dry-run -> real run -> git diff review -> '
                  'manual mappings -> re-scan (expect 0).')
    sys.exit(1 if findings else 0)


if __name__ == '__main__':
    main()
