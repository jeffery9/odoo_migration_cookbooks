#!/usr/bin/env python3
"""17->18 Cookbook 与 Skill references 的事实一致性校验（中间产物 · 修订时可复用）。

目的：修订 Cookbook 或 references 任一侧时，防止两边对"17->18 核心变更"的覆盖漂移，
并确保 references 目录里的每份文件都被 Cookbook 附录 C 显式引用（无孤儿参考表）。

用法：
    python3 work/17to18/check_cookbook_consistency.py
退出码：0 = 一致；1 = 存在漂移（详见输出）。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COOKBOOK = os.path.join(ROOT, "Odoo_Migration_Cookbook_17_to_18.md")
REF_DIR = os.path.join(ROOT, "Odoo17to18Migration", "references")

# 17->18 核心变更 token：必须同时出现在 Cookbook 与 references 中。
# 分 8 组，便于定位漂移来源。修订时若新增/移除核心变更，同步维护此列表。
TOKENS = [
    # --- views ---
    "<list>",
    "list_view_ref",
    "kanban-box",
    "column_invisible",
    "colors",
    "fields_view_get",
    "17.5-01-tree-to-list",
    # --- storage ---
    "ir.property",
    "jsonb",
    "get_company_dependent_fallback",
    "company_dependent",
    # --- orm ---
    "name_get",
    "_search_display_name",
    "has_access",
    "user_has_groups",
    "_has_cycle",
    "aggregator",
    "inselect",
    "models.Constraint",
    "Domain",
    "MIN_PY_VERSION",
    # --- product / stock / cron ---
    "detailed_type",
    "is_storable",
    "product.combo",
    "pos.combo",
    "mrp.document",
    "attached_on_mrp",
    "stock.assign.serial",
    "numbercall",
    "remaining",
    # --- accounting ---
    "to_check",
    "checked",
    "account.unreconcile",
    "account_lock",
    "account_audit_trail",
    # --- mail / payment ---
    "res.device",
    "mail.push",
    "mail.shortcode",
    "payment_alipay",
    "sale_product_configurator",
    "test_import_export",
    # --- EE ---
    "crossovered.budget",
    "budget.analytic",
    "documents.folder",
    "documents.document",
    "certificate.certificate",
    # --- frontend / scope red lines ---
    "html_editor",
    "owl.js",
    "jsonrpc",
]

# 必须被 Cookbook 引用的参考表（文件名）
REF_FILES = [
    "views-list.md",
    "orm-api.md",
    "ir-property-jsonb.md",
    "business-models.md",
    "payment-modules.md",
    "http-rpc-mail.md",
    "modules-mapping.md",
    "security.md",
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
