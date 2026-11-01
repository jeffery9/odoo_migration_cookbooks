#!/usr/bin/env python3
"""19->20 Cookbook 与 Skill references 的事实一致性校验（中间产物 · 修订时可复用）。

目的：修订 Cookbook 或 references 任一侧时，防止两边对"19->20 核心变更"的覆盖漂移，
并确保 references 目录里的每份文件都被 Cookbook 附录 C 显式引用（无孤儿参考表）。

与 18to19 版本的区别：TOKENS 按"断裂类型"分组，而不是按章节顺序罗列——19->20
的头号断裂是安全模型重写，其次是人力与视图层，分组能让漂移一眼定位到责任章节。

用法：
    python3 work/19to20/check_cookbook_consistency.py
退出码：0 = 一致；1 = 存在漂移（详见输出）。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COOKBOOK = os.path.join(ROOT, "Odoo_Migration_Cookbook_19_to_20.md")
REF_DIR = os.path.join(ROOT, "Odoo19to20Migration", "references")

# 19->20 核心变更 token：必须同时出现在 Cookbook 与 references 中。
TOKENS = [
    # --- security rewrite (headline break) ---
    "ir.access",
    "ir.access.csv",
    "ir.model.access.csv",
    "base.group_everyone",
    "group_id",
    "operation",
    "domain_force",
    # --- ORM / access-control API ---
    "check_access_rights",
    "check_access",
    "has_access",
    "check_field_access",
    "_filter_access_rules",
    "toggle_active",
    "_table_query",
    "_table_sql",
    "_has_cycle",
    # --- runtime / imports / cache ---
    "odoo/osv",
    "odoo.orm.query",
    "ormcache",
    "ormcache_context",
    "odoo.tools.Query",
    "pytz",
    "zoneinfo",
    "CommandValue",
    "typing.Self",
    "warnings.deprecated",
    # --- fields / constraints ---
    "group_operator",
    "aggregator",
    "_sql_constraints",
    "models.Constraint",
    "_rec_names_search",
    "product_uom",
    "uom_id",
    "rounding",
    "company_registry",
    "additional_identifiers",
    "peppol_eas",
    "sanitized_acc_number",
    "review_state",
    "is_live",
    "is_published",
    # --- read_group family ---
    "read_group",
    "aggregates",
    "having",
    # --- HR (second-largest break) ---
    "hr.leave.type",
    "hr.work.entry.type",
    "holiday_status_id",
    "work_entry_type_id",
    "hr.work.entry",
    "hr.time.rule",
    "hr.attendance.overtime",
    # --- inventory / unit ---
    "stock.scrap",
    "is_scrap",
    "stock.return.picking",
    "website.base.unit",
    "product.base.unit",
    "show_produce_all",
    # --- accounting / banking ---
    "account.group",
    "res.bank",
    "res.partner.bank",
    # --- views / frontend ---
    "owl.js",
    "data-icon",
    "card_id",
    "t-set",
    "fa-",
    # --- http / binary ---
    "jsonrpc",
    "request.website",
    "PyPDF2",
    "xlwt",
    "BinaryValue",
    "BinaryBytes",
    # --- codemods ---
    "upgrade_code",
    "19.4-00-ir-access",
    "19.3-00-account-groups",
    "19.5-00-tuple-rec_names_search",
    "19.4-00-ormcache-on-transaction",
    # --- module inventory ---
    "industry_fsm",
    "planning_field_service",
]

# 必须被 Cookbook 引用的参考表（文件名）
REF_FILES = [
    "runtime-and-orm.md",
    "constraints-and-fields.md",
    "security-groups.md",
    "inventory-uom.md",
    "account-banking.md",
    "hr-and-payroll.md",
    "business-models.md",
    "views-frontend.md",
    "http-auth-binary.md",
    "modules-mapping.md",
    "upgrade-code.md",
]


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def main():
    if not os.path.exists(COOKBOOK):
        print(f"缺失 Cookbook: {COOKBOOK}")
        return 1
    if not os.path.isdir(REF_DIR):
        print(f"缺失 references 目录: {REF_DIR}")
        return 1

    cookbook = read(COOKBOOK)
    ref_names = sorted(fn for fn in os.listdir(REF_DIR) if fn.endswith(".md"))
    ref_text = "".join(read(os.path.join(REF_DIR, fn)) for fn in ref_names)

    issues = []

    # 1) 双向 token 覆盖
    for tok in TOKENS:
        in_cb = tok in cookbook
        in_ref = tok in ref_text
        if in_cb and not in_ref:
            issues.append(f"[cookbook-only] {tok!r} 出现在 Cookbook 但不在 references")
        elif in_ref and not in_cb:
            issues.append(f"[ref-only]      {tok!r} 出现在 references 但不在 Cookbook")

    # 2) 参考表孤儿检查
    for fn in ref_names:
        if fn not in cookbook:
            issues.append(f"[orphan-ref]    {fn} 未被 Cookbook 引用")
    for fn in REF_FILES:
        if fn not in ref_names:
            issues.append(f"[missing-ref]   {fn} 在 references 目录中不存在")
        elif fn not in cookbook:
            issues.append(f"[uncited-ref]   {fn} 未出现在 Cookbook 附录 C")

    # 3) 作用域红线：被推翻的说法不得再被"当作 19->20 变更"陈述。
    #    允许出现，但同一行必须带否定/归属限定词（附录 A 的反例表就是这么写的）。
    FORBIDDEN = {
        "17.5-01-tree-to-list": "`<tree>`→`<list>` 属 17.5",
        "20.0-00-search-date-filters": "该 codemod 不存在（纯臆造）",
        "sale.order.state = 'done'": "`state='done'` 在 19.0 就不存在",
    }
    DISMISS = ("17.5", "18.0", "18.1", "19.0 就不存在", "不存在", "臆造",
               "不属于", "反例", "not a 19", "no such", "There is no",
               "does not exist", "never created")
    for needle, why in FORBIDDEN.items():
        for lineno, line in enumerate(ref_text.splitlines(), start=1):
            if needle in line and not any(d in line for d in DISMISS):
                issues.append(f"[scope-red-line] references:{lineno} 把 {needle!r} "
                              f"当作 19->20 陈述（{why}）")

    if issues:
        print("一致性漂移:")
        for it in issues:
            print("  -", it)
        print(f"\n共 {len(issues)} 处漂移；请同步 Cookbook 与 references 后重跑。")
        return 1

    print(f"OK: {len(TOKENS)} 个 token 双向一致；{len(ref_names)} 份参考表全部被 Cookbook 引用。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
