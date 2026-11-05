# 18→19 研究来源查证地图（中间产物 · 修订时复用）

> 本文件是 18→19 迁移 **Cookbook（`../../cookbooks/Odoo_Migration_Cookbook_18_to_19.md`）** 与 **Skill（`odoo-migration/odoo-18-to-19-migration/`）** 的"查证地图"。将来修订（关闭待核项、补内容、渲染 PDF）时按图复核，不必从零检索。
>
> 原则：**结论只认本地源码**。社区文章一律降级为"待验证线索"，写进 B 表并逐条裁定。

## A. 一手来源

### A.1 本地仓库与分支

| 仓库 | 路径 | 分支 | 用途 |
|---|---|---|---|
| CE | `/Volumes/ssd-1tb/_repos/odoo` | `18.0`、`19.0`（另有 `17.0`、`20.0` 用于划界） | 框架、CE 业务模块、codemod |
| EE | `/Volumes/ssd-1tb/_repos/odoo-enterprise` | `18.0`、`19.0` | EE 模块与模型 |

取证一律用 `git show "${ref}:${path}"` / `git grep -n <pattern> <ref> -- <glob>`，不改工作区。

### A.2 规模基线（严格口径，可复现）

模型集用 `_name` 提取，正则**必须**带非标识符前导边界，否则 `comodel_name='account.account'` 会被误计：

```
(^|[^A-Za-z0-9_])_name *= *([A-Za-z_]+ *= *)*['"][a-z][a-z0-9_]*(\.[a-z0-9_]+)+['"]
```

模块数以 `__manifest__.py` 计（`git ls-tree -r --name-only <ref> | grep -E "__manifest__\.py$"`）。

| 分支 | CE 模型 | CE 模块 | EE 模型 | EE 模块 | CE+EE 去重模型 |
|---|---|---|---|---|---|
| 18.0 | 1318 | 656 | 884 | 683 | 2141 |
| 19.0 | 1350 | 665 | 1059 | 787 | 2345 |

18→19 delta：CE 模型 −207/+239、CE 模块 −51/+61、EE 模型 −79/+254、EE 模块 −63/+167、去重模型 −272/+476。

复现命令：

```bash
mkdir -p /tmp/v19 && cd /Volumes/ssd-1tb/_repos/odoo
for r in 18.0 19.0; do
  git grep -hoE "(^|[^A-Za-z0-9_])_name *= *([A-Za-z_]+ *= *)*['\"][a-z][a-z0-9_]*(\.[a-z0-9_]+)+['\"]" "$r" -- "*.py" \
    | sed -E "s/.*['\"]([a-z][a-z0-9_]*(\.[a-z0-9_]+)+)['\"].*/\1/" | sort -u > /tmp/v19/CE_M_$r.txt
  git ls-tree -r --name-only "$r" | grep -E "__manifest__\.py$" \
    | sed -E 's#(^|.*/)([^/]+)/__manifest__\.py#\2#' | sort -u > /tmp/v19/CE_MOD_$r.txt
done
# EE 同理，在 /Volumes/ssd-1tb/_repos/odoo-enterprise 下跑
comm -23 /tmp/v19/CE_M_18.0.txt /tmp/v19/CE_M_19.0.txt   # 移除
comm -13 /tmp/v19/CE_M_18.0.txt /tmp/v19/CE_M_19.0.txt   # 新增
```

### A.3 关键取证位置

| 主题 | 18.0 | 19.0 |
|---|---|---|
| 包结构 | `odoo/models.py`、`odoo/api.py`、`odoo/fields.py`、`odoo/__init__.py` | `odoo/models/__init__.py`、`odoo/api/__init__.py`、`odoo/fields/__init__.py`、`odoo/init.py` |
| ORM 实现 | 三个单体文件 | `odoo/orm/`（22 个文件） |
| `@api.returns` | `odoo/api.py` 有 `def returns` | `odoo/orm/decorators.py` 无；`odoo/api/__init__.py` 不导出 |
| `Domain` | 无该类（`odoo/osv/expression.py:766 class expression`） | `odoo/orm/domains.py:196`；导出 `odoo/fields/__init__.py:20` |
| `_sql_constraints` | `odoo/models.py:609/730/824-864` | warn-only：`odoo/orm/model_classes.py:159-165`；收集源 `odoo/orm/models.py:428/3268-3273` |
| 表对象 | 无 | `odoo/orm/table_objects.py:26/79/125/185` |
| `_cr/_uid/_context` | `odoo/models.py:6270-6272` | 无 |
| `read_group` | `odoo/models.py:2819` | `odoo/orm/models.py:2754-2755`（deprecated） |
| 字段权限 | `odoo/models.py:3790` | `odoo/orm/models.py:3375/3390/3442` |
| `toggle_active` / `_apply_ir_rules` | 普通方法 / 4 处引用 | `:5802-5803`（deprecated）/ 0 处 |
| `registry` 导出 | `odoo/__init__.py` 有 | `odoo/init.py` 只有 `SUPERUSER_ID`/`_`/`_lt`/`Command` |
| `get_module_resource` | 2 处使用 | 0 处（`get_resource_from_path` 两版都有） |
| `res.groups` | `res_users.py:176/184/191/199/1464` | `res_groups.py:17/36/39/71`、`res_groups_privilege.py:5-14` |
| `res.users` 组字段 | `res_users.py:386`（`groups_id`） | `res_users.py:257`（`group_ids`） |
| privilege XML 范式 | — | `addons/account/security/account_security.xml:40-44/59` |
| ACL | `security/ir.model.access.csv` | 同（19.0 共 224 个，`ir.access.csv` 0 个） |
| `uom` | `uom/models/uom_uom.py:12/45/51/54/57/66/71` | `uom/models/uom_uom.py:18/20/35/39/40/41/42/44/147/196` |
| 估值 | `stock_account/models/stock_valuation_layer.py:16` | `stock_account/models/stock_move.py:24-53`、`product_value.py:17` |
| 包装 | `stock.quant.package`、`stock.package_level` | `stock/models/stock_package.py:18` |
| `stock.move` | 有 `name` | 无 `name`；`description_picking:52` |
| `stock.picking` | `date` `:599` | `scheduled_date:595`、`date_deadline:599` |
| 会计 | `account.fiscal.position.tax` 存在 | 不存在；`account.tax.original_tax_ids`/`replacing_tax_ids` |
| `hr` | `hr_contract` 模块 + `hr.contract` | `hr.version`；模块并入 `hr` |
| `web_editor` | 模块在 | 无；`html_builder` 新增 |
| Owl | `addons/web/static/lib/owl/owl.js` | 同文件，**sha256 相同**（`284adc93…4b4e`） |
| kanban | `kanban_arch_parser.js:25/153` | `:8` 仅 `card` |
| `target` 选单 | `ir_actions.py:311` 含 `inline` | 不含 |
| 路由 `json` | 无弃用路径 | `odoo/http.py:815` |
| `authenticate` | `res_users.py:951`（classmethod + `db`） | `:784`（实例方法） |
| `track_visibility` | `mail_thread.py:591` 有 `getattr` 回退 | 全树 0 |
| codemod | 2 个（`17.5-*`） | 9 个（`17.5-*` + `18.1`–`18.5`） |
| codemod CLI | — | `odoo/cli/upgrade_code.py:183-215`（无 `-m`）、`:132-136`（版本筛选） |
| Python 下限 | `MIN_PY_VERSION = (3, 10)` | 同 |

### A.4 可复用测量手法与踩坑

1. **模型集正则必须带前导边界**。第一版用 `_name *= *` 裸匹配，把 `comodel_name='account.account'`、`aa_name = 'aa.name'` 都算成模型声明，CE 侧虚增约 30 个 —— 这个错误已经污染过一次 15→16、16→17 的已发布数字，事后回溯修正过。
2. **字段级 diff 要容忍类型注解、并回模型级确认**。18.0+ 的写法是 `child_ids: Partner = fields.One2many(...)`；且模型会被拆到多个文件（`res_partner.py`、`hr_leave.py`），naive `^    name = fields.` 会报出一大批假"移除"。正确做法：先按 `_name` 定位主定义文件（用模块名前缀过滤），再 diff。
3. **`.po` 不是证据**。`i18n/*.po` 里仍会写着已经删掉的模型名（如 18.0 的 `crossovered_budget`）。判断模型存否只 grep `*.py`。
4. **`git show $r:path` 会被 shell 吃掉**。`$r:addons` 会被解析成变量名 `r:addons` 之外的东西，必须写成 `"${r}:addons/..."`。
5. **`/tmp` 会被系统清理**。扫描器冒烟的正反样本要现建，别指望上一轮的目录还在。
6. **CE 的 base 模型在 `odoo/addons/base/models/`**，不是 `addons/base/`；`addons/` 下只有业务模块。

## B. 二手来源裁定

降级使用：只作"待验证线索"，逐条裁定，不进入结论。

| 来源 | 采纳的 | 裁定为错的 / 不属本版本对 |
|---|---|---|
| Cybrosys | `web_editor` 拆分、`res.groups` privilege、`_sql_constraints`、UoM 改名、`res.partner.title`/`mobile`、`authenticate` 签名 | `t-esc→t-out`（自 15.0 只弃用）、`odoo.osv` 弃用（属 19→20 移除） |
| SDLC Corp | `uom.category` 删除、`stock.quant.package→stock.package`、`hr.contract→hr.version`、`web_editor` 拆分 | `procurement.group→stock.reference`（**不是**替代关系）、`tax_id→tax_ids`、`product_uom→product_uom_id`、`kanban-box→card` 说成"18.0 已移除" |
| ERP Consulting 24 | `res.groups` privilege、`web_editor` 拆分、`_sql_constraints`、`authenticate()` | `tax_id→tax_ids`、`product_uom→product_uom_id`（均属更早版本对）、`_apply_ir_rules→_search`（无对等私有方法） |
| Octura | `uom.category` 删除、UoM 字段改名 | — |
| LineScripts | `odoo/orm` 包拆分、内部 import 移除、`@api.returns` 移除、`get_module_resource`、`odoo/conf`、`toggle_active` | `t-set` hoist（codemod `19.1-00`，属 19.x Online）、`19.4-00-ir-access`（19.0 树里不存在） |
| DeployMonkey | `web_editor` 拆分、`_sql_constraints` | `@api.model_create_multi` 强制（源码无硬告警）、`precompute` 默认化（两版一致） |
| mindscript | `res.partner.mobile` 删除、`type='json'` 线协议不变 | `res.city` `zip→zipcode`（18.0 已是 `zipcode`） |

## C. 本轮纠偏（9 条）

1. **头号断裂不是 `uom` 也不是 `web_editor`，是 `stock.valuation.layer` 模型删除**。旧书把它写在"字段改名"级别，实际是整张单据表消失 + 估值语义上移。
2. **`_sql_constraints` 是"静默失效"级别的坑**，不是"写法变更"。19.0 只 warning、不建约束，旧书未标出"库表上什么都不会有"这一层。
3. **Owl 在 18.0/19.0 是同一份字节**（sha256 相同）。旧书把 "Owl 2→3" 写成 18→19 最高工作量区，会让人白干一遍。
4. **Python 下限没变**（两版都是 3.10），3.11/3.12 是 20.0。
5. **`Domain` 类属 19.0**，不是 18.1；且 `from odoo import Domain` 不成立（要从 `odoo.fields` 导）。
6. **`type='json'`→`jsonrpc` 属 19.0**，不是 18.1；线协议不变。
7. **`_sql_constraints` 的 codemod 名是 `18.1-*`**，但纯 CE 18.0 根本没有 `models.Constraint`，所以对 CE 而言这就是 18→19 的活。
8. **`procurement.group` 没有后继**。`stock.reference` 是"单据引用链"，把分组语义映射过去会丢业务含义。
9. **`res.groups` 没有 `groups_id`**。真正改名的是 `res.users.groups_id → group_ids`；旧表里那一行是凭空造的。

## D. 五条红线

1. 任何一条"移除"结论，必须在 19.0 全树 grep 到 0 才成立；只在一处 grep 不到不算。
2. 任何一条"弃用"结论，必须能在 19.0 找到 `@api.deprecated` 或逐字 warning 文本，否则按"移除"处理是危险的。
3. 任何一条"改名"，必须同时确认旧名消失、新名存在，且**语义一致**（`uom.factor`、`_check_recursion` 就是反例）。
4. 版本归属一律记**首次出现**的版本对，不记"我读到它"的版本。
5. 社区文章永远不进结论区。它只能进 B 表并被裁定。
