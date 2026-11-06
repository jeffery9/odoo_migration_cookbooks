# 技能评审报告（Skill Review）

- **评审对象**：`odoo-migration/`（路由容器技能 + 15 个版本技能）、`migration-knowledge-forge/`（元技能）
- **评审时间**：2026-11-06
- **评审范围**：17 个技能的可加载性、命名合规、结构完整性、内部链接、参考文件、Zone 标注、事实对齐门禁、内容可加载性与一致性缺陷
- **方法论**：脚本实测（批量扫描 + 门禁执行）+ 内容级抽样审计，非主观臆断

---

## 1. 总体结论

**评级：A-（良好，可交付；存在 1 类系统性待办与 1 处已修复的一致性缺陷）**

17 个技能在**机械合规维度**近乎满分：命名 17/17 合规、frontmatter 完整、无断链、无孤儿参考、无 stub、对齐门禁 15/15 通过。内容质量抽样显示路由器与代表版本技能（19→20）均为**实质可执行**级别，非形式外壳。

唯一系统性缺口是 **9 对旧卷（5→6 至 13→14）未纳入三区域契约**（无 `Core/CE/EE` 结构、参考文件缺 `> Zone:` 头），属已知历史债，非回归。

---

## 2. 评审维度与结果

| # | 维度 | 结果 | 证据 |
|---|---|---|---|
| 1 | `name:` 字段合规（`^[a-z0-9-]+$`） | **17/17 ✅** | 全连字符小写，脚本逐文件校验 |
| 2 | frontmatter 完整（name+description） | **17/17 ✅** | 均含 `name`/`description`/`version` 等 |
| 3 | description 实质充实度 | **17/17 ✅** | 长度 569–1456 字符，均含具体断裂/触发条件 |
| 4 | SKILL.md 骨架（SKILL+README+references/） | **15/15 ✅** | 仅版本技能需此骨架，全部齐备 |
| 5 | 内部 `.md` 链接完整性 | **0 断链 ✅** | 全仓库 SKILL/README 链接实测解析 |
| 6 | references/ 孤儿文件（未被引用） | **0 ✅** | 反向+正向双向校验 |
| 7 | 内容 stub 检测（<300 字符） | **0 stub ✅** | 最小 106 行 / 569 字符 |
| 8 | Cookbook↔Skill 对齐门禁 | **15/15 ✅** | `check_cookbook_consistency.py` 全 exit 0 |
| 9 | 三区域结构门禁 `check_zones.py` | **6/15 ✅** | 14→15 至 19→20 通过；旧 9 对 FAIL |
| 10 | 参考文件 `> Zone:` 标注 | **53/107 ✅（分层）** | 现代 6 对 53/53；旧 9 对 0/54 |
| 11 | 路由器 `route.py` 派发 | **✅** | `14→20` 六跳全部 `exists=True` |
| 12 | 抽象记号与目录现实一致性 | **修复后 ✅** | 见缺陷 F1 |

---

## 3. 内容级抽样审计（ qualitative）

### 3.1 路由器 `odoo-migration/SKILL.md`
- **结论：优秀。** 清晰的"dispatcher 而非 engine"定位；含 Inputs 表、Routing algorithm（4 步）、When to use / Do not use 边界、版本解析与多跳拆分的精确规则。
- `route.py` 运行时路径已与重命名目录同步（`f"odoo-{a}-to-{b}-migration"`），实测派发正确。

### 3.2 版本技能代表 `odoo-19-to-20-migration/SKILL.md`
- **结论：优秀。** description 罗列了 11 类具体断裂（ir.access.csv、hr.leave.type 合并、stock.scrap 合并、Owl 3 等），正文"the ten things that actually break"含症状→参考文件的对照表，溯源锚点（`path:line`、PR#、codemod 名）齐备。
- 11 份 references 全部带 `> Zone:` 头，token 合法（`CORE`/`CE`/`EE`/`CE+EE`）。

### 3.3 元技能 `migration-knowledge-forge/SKILL.md`
- **结论：合规。** 8 份 references 均为方法论，**不应带 Zone**（Zone 仅用于版本事实），现状正确，符合契约红线。

---

## 4. 缺陷与发现（Findings）

### F1（已修复）— 抽象记号与目录现实不一致
- **现象**：`odoo-migration/SKILL.md`、`odoo-migration/README.md`、`odoo-migration/scripts/route.py`（docstring）、`AGENTS.md`、`cookbook.md` 共 **14 处**使用旧 CamelCase 概念名 `Odoo{X}to{Y}Migration` / `Odoo{X}to{X+1}Migration`。
- **根因**：上一轮全局连字符化只替换了带数字的实体文件夹名（`Odoo16to17Migration`）与 `name:` 字段，漏掉了用 `{X}` 占位符表达的**抽象记号**（非实际路径，故链接扫描与数字正则均未命中）。
- **影响**：非断链，但是与现状（`odoo-{X}-to-{Y}-migration` 实体文件夹）不一致的文档记述，易误导读者。
- **处置**：本次评审已统一替换为连字符记法 `odoo-{X}-to-{Y}-migration`（5 文件 / 14 处），复跑 `route.py` 与一致性门禁确认无回归。

### F2（已知债，未修复）— 9 对旧卷未纳入三区域契约
- **范围**：`odoo-5-to-6-migration` … `odoo-13-to-14-migration`（9 个）。
- **表现**：`check_zones.py` 统一 FAIL（缺第 0 章区域账本）；54 份 references 完全无 `> Zone:` 头。
- **补偿**：它们的**对齐门禁仍 PASS**（旧脚本只校验 token 双向一致，不校验 Zone），内容本身与 cookbook 对齐，缺的是区域元数据。
- **修复路径**：`migration-knowledge-forge/scripts/retrofit_zones.py --layout work/<ver>/zone-layout.json --book … --dry-run` 重排 + 补 Zone 头 + 同步 Zone 校验进一致性脚本。

### F3（观察，非缺陷）— 版本技能 reference 份数随版本递增
- 5→6 至 13→14：各 6 份；14→15：6；15→16：8；16→17：9；17→18：9；18→19：10；19→20：11。
- 反映新版事实密度更高，**符合预期**，无需干预。

---

## 5. 风险与建议

1. **优先补齐 F2（9 对旧卷三区域重排）**。若不补，`check_zones.py` 无法作为全量门禁统一执行，且 Zone 对齐维度在旧卷缺失。建议以 14→15 为样板批量推进。
2. **保持 F1 类一致性**。今后重构目录时，需同时替换 `{X}` 抽象记号，否则会重现本次缺陷。建议在 CI/预提交钩子里加一条"禁止 `Odoo{` CamelCase 技能名"的 lint。
3. **内容深度审计未覆盖**。本次评审聚焦契约与机械门禁 + 抽样内容级。若需逐本核实每条变更的溯源锚点真实性（如 `[verify]` 是否真无依据、PR# 是否真实），需对 15 本 cookbook 做逐条精读，属另一项较大工程，建议按需对最高风险版本（19→20）先行抽样。

---

## 6. 评审产生的改动（待提交）

| 文件 | 改动 |
|---|---|
| `odoo-migration/SKILL.md` | F1 修复（7 处抽象记号 → 连字符） |
| `odoo-migration/README.md` | F1 修复（2 处） |
| `odoo-migration/scripts/route.py` | F1 修复（docstring 1 处） |
| `AGENTS.md` | F1 修复（2 处） |
| `cookbook.md` | F1 修复（2 处） |

> 本次评审**仅修正了一处一致性缺陷**，未触碰任何技能的事实内容或结构。改动尚未提交。
