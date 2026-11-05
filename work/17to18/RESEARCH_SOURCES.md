# 17→18 研究来源查证地图（中间产物 · 修订时复用）

> 本文件是 17→18 迁移 **Cookbook（`../../cookbooks/Odoo_Migration_Cookbook_17_to_18.md`）** 与 **Skill（`odoo-migration/odoo-17-to-18-migration/`）** 的"查证地图"。
> 用途：将来修订（核实 `[verify]` 项、补充内容、或把 Cookbook 渲染成 PDF）时，直接按本图复核，无需从零检索。
>
> **来源优先级（本轮确立）**：本地 git 仓库一手源码 > 官方 changelog / PR 号 > 社区文章。
> 社区文章只用于"提出待验证的说法"，**不得作为结论支撑**。上一版有多条结论直接采信社区指南，本轮被源码推翻 11 条（见 `VERIFY_TRACKER.md` D 表）。

## A. 一手来源（本轮全部结论的出处）

### A.1 本地仓库

```
CE  /Volumes/ssd-1tb/_repos/odoo               分支 17.0 / 18.0
EE  /Volumes/ssd-1tb/_repos/odoo-enterprise    分支 17.0 / 18.0
```

### A.2 实测规模（严格口径）

口径说明：`_name` 必须由**非标识符字符**引导（`(^|[^A-Za-z0-9_])_name *= *…`），
否则 `comodel_name='account.account'`、`aa_name = 'aa.name'` 会被误计为模型声明
（旧口径因此虚增约 30 个"模型"）。

| 版本 | CE 模型 | CE 模块 | EE 模型 | EE 模块 | CE+EE 去重模型 |
|---|---|---|---|---|---|
| 15.0 | 1014 | 466 | 493 | 379 | — |
| 16.0 | 1100 | 518 | 569 | 466 | — |
| 17.0 | 1186 | 612 | 762 | 603 | 1897 |
| 18.0 | 1318 | 656 | 884 | 683 | 2141 |

版本对 delta：

| 版本对 | CE 模型 | EE 模型 | CE 模块 | EE 模块 |
|---|---|---|---|---|
| 15→16 | −54 / +140 | −84 / +160 | — | — |
| 16→17 | −46 / +132 | −39 / +232 | −33 / +127 | −41 / +178 |
| **17→18** | **−36 / +168** | **−50 / +172** | **−36 / +80** | **−39 / +119** |

### A.3 关键取证位置对照

| 结论 | 位置 |
|---|---|
| 视图类型枚举去 `tree` | `18.0 odoo/addons/base/models/ir_ui_view.py:153-161`（17.0 `:163`） |
| type 由 arch 根标签推导 | `18.0 ir_ui_view.py:506` |
| `attrs`/`states` 硬拒 | `18.0 ir_ui_view.py:385-387` |
| `kanban-box` 弃用告警 | `18.0 ir_ui_view.py:1516-1517` |
| `VIEW_MODIFIERS`（`column_invisible`） | `18.0 :34`；`17.0 :37` |
| act_window `view_mode` 默认值 | `18.0 ir_actions.py:312`；`17.0 :280` |
| `view_mode` 校验只查重复/空格 | `18.0 ir_actions.py:294-300` |
| `ir.property` 模型定义 | `17.0 odoo/addons/base/models/ir_property.py:38` |
| company_dependent 存 jsonb | `18.0 odoo/fields.py:178-183`、`:774` |
| jsonb 字段约束（required/translate/index/prefetch） | `18.0 odoo/fields.py:461-471` |
| `get_company_dependent_fallback`（走 ir.default） | `18.0 odoo/fields.py:785-792` |
| `def name_get` | `17.0 odoo/models.py:1694` → 18.0 无 |
| 弃用巡检测试 | `18.0 odoo/addons/base/tests/test_deprecation.py:7-12,31-37` |
| `def _name_search` | `17.0 odoo/models.py:1773` |
| `_search_display_name` / `name_search` | `18.0 odoo/models.py:1823` / `:1885` / `:1911-1913` |
| 权限 API | `18.0 odoo/models.py:4442`（check_access）/`:4459`（has_access）/`:4503`（check_access_rights 弃用）/`:4520`（check_access_rule） |
| `user_has_groups` | `17.0 odoo/models.py:1559` → 18.0 无；`res_users.py:1159,1191` |
| `_check_recursion` → `_has_cycle` | `17.0 :5657` → `18.0 :6012` |
| `aggregator` / `group_operator` 兼容 | `18.0 odoo/fields.py:326` / `:480-482` |
| Python 地板 | `18.0 odoo/__init__.py:19-20`（`MIN_PY_VERSION=(3,10)`） |
| 产品类型枚举 | `18.0 addons/product/models/product_template.py:59-71`（17.0 `:50-59`） |
| `is_storable` | `18.0 addons/stock/models/product.py:714` |
| `product.priority` → `is_favorite` | `17.0 :148` → `18.0 :174` |
| `pos.combo` → `product.combo` | `17.0 point_of_sale/models/pos_combo.py:19` → `18.0 product/models/product_combo.py:8` |
| `mrp.document` → `product.document` | `17.0 mrp/models/mrp_document.py:11` → `18.0 mrp/models/product_document.py:10,13` |
| `res.device` / `res.device.log` | `18.0 odoo/addons/base/models/res_device.py:16,176` |
| `mail.push` | `18.0 addons/mail/models/mail_push.py:15` |
| `certificate.certificate` | `18.0 addons/certificate/models/certificate.py:21` |
| EE 预算新旧模型 | `17.0 account_budget/models/account_budget.py:16,35,71` → `18.0 budget_analytic.py:10`、`budget_line.py:10`、`reports/budget_report.py:7`、`wizards/budget_split_wizard.py:11` |
| `documents.folder` → `documents.document` | `17.0 documents/models/documents_folder.py:9` → `18.0 documents_document.py:87,131` |
| `documents.access` | `18.0 documents/models/documents_access.py:7` |
| `html_editor` 依赖关系 | `18.0 html_editor/__manifest__.py`、`web_editor/__manifest__.py:12` |
| OWL 运行时未变 | 两版 `addons/web/static/lib/owl/owl.js` 同 sha256 `284adc93…` |
| codemod 清单 | `18.0 odoo/upgrade_code/17.5-00-example.py`、`17.5-01-tree-to-list.py` |
| 路由 type 仍是 `json` | `18.0 odoo/http.py:702,2221` |

### A.4 可复用的测量手法

```bash
# 模型集（注意前导边界，避免 comodel_name 污染）
git grep -h -oE "(^|[^A-Za-z0-9_])_name *= *([A-Za-z_]+ *= *)*['\"][a-z][a-z0-9_]*(\.[a-z0-9_]+)+['\"]" REF -- '*.py' \
  | grep -oE "['\"][a-z][a-z0-9_]*(\.[a-z0-9_]+)+['\"]" | tr -d "'\"" | sort -u

# 模块集
git ls-tree -r --name-only REF | grep '__manifest__.py$' \
  | sed -E 's#^(odoo/addons/|addons/)##; s#/__manifest__.py$##' | sort -u

# 字段级 diff（必须容忍 18.0 的类型注解写法）
#   name: Model = fields.Char(...)   ← 18.0 新增风格
```

**三条踩过的坑**：

1. `git show "${r}:addons/..."` 必须加引号，否则 `$r:addons` 被 shell 拆成变量 + `ddons`。
2. `_name` 正则必须以非标识符字符做前导边界，否则 `comodel_name=` / `xxx_name=` 全被当成模型声明。
3. 字段 diff 必须能处理 `name: Type = fields.X(...)`；且**文件拆分**会造成大量"假移除"（`res_partner.py`、`hr_leave.py` 都是），判"字段是否移除"必须回模型级确认。

## B. 二手来源裁定

| 来源 | 用法 | 裁定 |
|---|---|---|
| Odoo ORM Changelog（18.0 docs，含 PR 号） | 待验证清单 | PR 号可作线索，结论必须回源码复核 |
| OCA `maintainer-tools`《Migration to version 18.0》 | 待验证清单 | 承认"不罗列数据模型变更"，框架层条目可信度较高 |
| ODIWARE / Cybrosys / DeployMonkey 迁移指南 | 待验证清单 | **单源不可信**：`colors`、`fields_view_get`、`states` 三条均被源码推翻 |

## C. 纠偏记录（本轮 9 条社区说法）

| 说法 | 实际 |
|---|---|
| `colors` → `decoration-*` 是 18.0 变更 | 早已完成，两版 `colors=` 只用于 `<progressbar>` |
| `fields_view_get` → `get_views` 是 18.0 变更 | 17.0 之前就没了 |
| `states` 字段属性在 18.0 移除 | 16→17 即移除 |
| `kanban-box` 在 18.0 移除 | 只是弃用 + 告警 |
| `check_access_rights` / `check_access_rule` 移除 | 仍在，仅弃用 + 告警 |
| `check_recursion` → `has_cycle` 纯改名 | 私有方法改名且返回值语义反转 |
| `type='json'` → `jsonrpc` 属 18.0 | 18.1+ |
| Odoo 18 换 OWL / 移除 jQuery | `owl.js` 同 sha256；jQuery 仍在，只是拆进 `web.assets_jquery` |
| `models.Constraint` / `Domain` 是 18.0 新 API | 18.1+，18.0 全树 0 命中 |

## D. 红线（写入文档时的硬约束）

1. 变更归属看**首次出现版本**；跨版本 grep（15.0–20.0）定位，不在本版本对就不写。
2. 模型是否存在只看 `*.py`；`.po` 里的旧名字是翻译残留（`crossovered_budget` 就是例子）。
3. "弃用"（warn + 兼容）与"移除"（hard fail）必须分开写，禁止混用。
4. "文件改名/拆分" ≠ "内容消失"；"静默失效" ≠ "硬断裂"。二者都要单独标注。
5. 任何无法逐行取证的项一律标 `[verify]`，不得以确证语气陈述。
