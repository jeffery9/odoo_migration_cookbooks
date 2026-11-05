#!/usr/bin/env python3
"""18->19 Cookbook 与 Skill references 的事实一致性校验（中间产物 · 修订时可复用）。

目的：修订 Cookbook 或 references 任一侧时，防止两边对"18->19 核心变更"的覆盖漂移，
并确保 references 目录里的每份文件都被 Cookbook 附录 C 显式引用（无孤儿参考表）。

用法：
    python3 work/18to19/check_cookbook_consistency.py
退出码：0 = 一致；1 = 存在漂移（详见输出）。
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COOKBOOK = os.path.join(ROOT, "cookbooks/Odoo_Migration_Cookbook_18_to_19.md")
REF_DIR = os.path.join(ROOT, "odoo-migration/odoo-18-to-19-migration", "references")

# 18->19 核心变更 token：必须同时出现在 Cookbook 与 references 中。
# 分 10 组，便于定位漂移来源。修订时若新增/移除核心变更，同步维护此列表。
TOKENS = [
    # --- valuation (headline break) ---
    "stock.valuation.layer",
    "product.value",
    "remaining_value",
    "standard_price",
    # --- constraints (silent failure) ---
    "_sql_constraints",
    "models.Constraint",
    "models.Index",
    "_table_objects",
    # --- security / groups ---
    "privilege_id",
    "res.groups.privilege",
    "user_ids",
    "group_ids",
    "all_implied_ids",
    "trans_implied_ids",
    # --- uom / product ---
    "uom.category",
    "relative_uom_id",
    "relative_factor",
    "factor_inv",
    "_compute_quantity",
    "product.packaging",
    "uom_po_id",
    # --- inventory ---
    "procurement.group",
    "stock.reference",
    "stock.package",
    "package_level",
    "description_picking",
    "scheduled_date",
    # --- business models ---
    "hr.version",
    "hr.contract",
    "hr.candidate",
    "hr.expense.sheet",
    "sale.order.option",
    "sale.order.cancel",
    "membership",
    "mail.resend",
    "account.fiscal.position.tax",
    "alias_name",
    # --- runtime / orm ---
    "odoo/orm",
    "odoo/init.py",
    "_cr",
    "@api.returns",
    "get_module_resource",
    "read_group",
    "formatted_read_group",
    "_apply_ir_rules",
    "toggle_active",
    "Domain",
    # --- frontend ---
    "web_editor",
    "html_editor",
    "html_builder",
    "kanban-box",
    "target='inline'",
    "owl.js",
    # --- http / codemod ---
    "jsonrpc",
    "authenticate",
    "18.1-00-sql-constraint",
    "18.1-02-route-jsonrpc",
    "18.5-00-deprecated-properties",
    # --- scope red lines ---
    "MIN_PY_VERSION",
    "ir.model.access.csv",
    "ir.access.csv",
    "test_new_api",
    "test_orm",
]

# 必须被 Cookbook 引用的参考表（文件名）
REF_FILES = [
    "runtime-and-orm.md",
    "constraints-and-fields.md",
    "security-groups.md",
    "uom-and-product.md",
    "inventory-valuation.md",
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

    # 3) 区域一致性：附录 C 的「区」列 vs 各参考表头部的 "> Zone:"
    #    Core/CE/EE 分区（见 migration-knowledge-forge/references/cookbook-zoning.md）
    #    要求"一本书里同一件事只归一个区"，所以附录 C 与文件头必须给同一个答案。
    ZONE_ROW = re.compile(
        r'^\|\s*`([\w./-]+\.md)`\s*\|.*\|\s*(CE\+EE|CORE|CE|EE)\b', re.M)
    declared = {}
    for m in ZONE_ROW.finditer(cookbook):
        declared[os.path.basename(m.group(1))] = m.group(2)
    for fn in ref_names:
        body = read(os.path.join(REF_DIR, fn))
        m = re.search(r'^> Zone:\s*(CE\+EE|CORE|CE|EE)\b', body, re.M)
        if not m:
            issues.append(f"[zone-missing]  {fn} 缺少 \"> Zone:\" 声明")
            continue
        header = m.group(1)
        if fn not in declared:
            issues.append(f"[zone-uncited]  {fn} 未出现在附录 C 的区域列")
        elif declared[fn] != header:
            issues.append(f"[zone-drift]    {fn}: 附录 C 标 {declared[fn]}，文件头写 {header}")

    if issues:
        print("一致性漂移:")
        for it in issues:
            print("  -", it)
        print(f"\n共 {len(issues)} 处漂移；请同步 Cookbook 与 references 后重跑。")
        return 1

    zones = {}
    for z in declared.values():
        zones[z] = zones.get(z, 0) + 1
    zsum = "、".join(f"{k}×{v}" for k, v in sorted(zones.items()))
    print(f"OK: {len(TOKENS)} 个 token 双向一致；{len(ref_names)} 份参考表全部被 Cookbook 引用；"
          f"区域对齐（{zsum}）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
