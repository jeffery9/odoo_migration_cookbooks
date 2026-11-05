# Odoo 19.0 迁移烹饪书（18.0 → 19.0）

> **适用范围**：Odoo **18.0 → 19.0** 自定义插件（CE 与 EE）升级。
> **体例说明**：本卷为原创，无外部 PDF 底本。全部结论回到本地 **CE / EE 的 18.0 与 19.0 分支**逐条取证（行号在正文与附录 A 里），不采信社区文章作为结论依据——社区说法只作为「待验证线索」出现在附录 B。
> **编排**：全书按 **Core / CE / EE 三区域**排列（核心判据见 §0.3），一条变更只写一次，跨区只留指针。
> **可信度标记**：`CONFIRMED` = 已在本机源码定位到具体行；`[verify]` = 有线索但未定位到判定行；`[EE-verify]` = Enterprise 专属、须对照 EE 19.0 树复核。

---

## 第 0 章 · 导言

### 0.1 一句话

18→19 不是「ORM 换个包名」，而是三件事同时发生：**成本估值从独立单据表（`stock.valuation.layer`）改成挂在库存移动上（`stock.move.value`）**、**约束声明机制换掉且旧写法静默失效**、**权限组从 category 改成 privilege**。视图/前端反而几乎没有动——Owl 在 18.0 与 19.0 是**同一份字节**。

### 0.2 规模基线（严格口径）

模型集用 `_name` 提取，正则必须带非标识符前导边界 `(^|[^A-Za-z0-9_])`，否则 `comodel_name='account.move'` 之类会被误计；模块以 `__manifest__.py` 计。

| 分支 | CE 模型 | CE 模块 | EE 模型 | EE 模块 | CE+EE 去重模型 |
|---|---|---|---|---|---|
| 18.0 | 1318 | 656 | 884 | 683 | 2141 |
| 19.0 | 1350 | 665 | 1059 | 787 | 2345 |

18→19 delta：CE 模型 −207/+239、CE 模块 −51/+61、EE 模型 −79/+254、EE 模块 −63/+167、去重模型 −272/+476。

**先看这条警告再读表格**：CE 侧「移除 207 个模型」里有 **200 多个是 `test_new_api.*`**——19.0 把测试模块 `test_new_api` 改名为 `test_orm`，模型随之改名。**这类改名不是断裂**。同理，`sale.order.template` 出现在 EE 移除名单里，只是因为 EE 侧不再重声明它（CE 侧仍在）。判断断裂一律回到 §0.7 与正文的逐条源码取证，不要拿模型集 diff 当清单。

### 0.3 三区域读法：Core / CE / EE

全书按**改动归属**分三个区域，一条变更**只出现一次**，记在它所属的区域里：

| 区域 | 章节区间 | 章数 | 变更条目 | 先读理由 |
|---|---|---|---|---|
| 一 · Core（技术框架） | 1–7 | 7 | 28 | 装不上、跑不起来、写不出代码的问题先在这里（含 `base`/`web`/`mail`） |
| 二 · CE 应用 | 8–12 | 5 | 19 | 业务模型改名、合并与字段语义变化 |
| 三 · EE 应用 | 13–13 | 1 | 4 | 只在企业版发布的模块族 |

判据（按顺序，命中即止）：

1. **符号种类**——改的是包/导入/导出、运行环境下限、ORM·安全·视图·HTTP 引擎 API（方法、属性、装饰器、**字段参数**、视图类型、资产包）、`ir.*` 模型，还是 CLI/codemod？→ **Core**。
2. **基础设施模块**——改动落在 **`base` / `web`（含 `web_*`）/ `mail`** 上？→ **Core**。这三个是所有插件的公共底座（`res.partner`、`mail.thread`），住在 addons 目录里，但**不是应用**。
3. **仓库**——否则它就是业务模型或模块。19.0 里只有企业版仓库发布它？→ **EE**；否则 → **CE**。
4. **搬迁**——归属在 18.0→19.0 之间换过仓库或模块的，按**目标版本**归属记，并标 `[zone-moved]`。
5. **兜底**——仍拿不准 → **CE**。Core 是**受控名单**，不是「低层/重要」的同义词。

`变更条目` 的口径 = 该区域带编号的小节数（一小节一个主题）。跨区域的影响不重复正文，只用指针：`res.partner` 的字段变更记在 Core（§7.1），人力/销售侧的自定义视图若 xpath 到旧字段，第二部分只给一行「跨区影响」。

### 0.4 十二条反例（看着像 18→19，但不是）

这十二条在本仓库旧版、或社区文章里被写成了 18→19 变更，源码核实**不成立**：

1. **Owl 2 → Owl 3**：18.0 与 19.0 的 `addons/web/static/lib/owl/owl.js` **sha256 完全相同**（`284adc93a9d044e338897b73e1e57250829f1dce4fb97842bb59b28b5c4d4b4e`）。20.0 才换成打包版（文件头从 UMD 变成 `var owl = (() => {`）。**Owl 3 是 19→20 的项**。
2. **`t-esc` 必须改 `t-out`**：19.0 `ir_qweb.py:2491` 仍在发「Found deprecated directive @t-esc … Replace by @t-out」。它自 15.0 就只是弃用，**从未移除**。
3. **`kanban-box` → `card` 是「Owl 3 重写」**：`card` 自 18.0 起就是主名（18.0 有 46 个文件用 `t-name="card"`）。真实变更是 **19.0 拆掉了 `kanban-box` 的兼容分支**（18.0 `kanban_arch_parser.js:25` 有 `LEGACY_KANBAN_BOX_ATTRIBUTE`，19.0 只剩 `:8 KANBAN_CARD_ATTRIBUTE = "card"`）。
4. **`Domain` API 自 18.1 可用**：18.0 全树没有 `Domain` 类（只有 `odoo/osv/expression.py:766 class expression`）。`Domain` 是 **19.0 新增**（`odoo/orm/domains.py:196`），经 `odoo/fields/__init__.py:20` 导出。
5. **`precompute` 默认 True / `compute_sudo` 默认 True**：两版一致——`compute_sudo = False`（18.0 `fields.py:309`、19.0 `orm/fields.py:286`），存储型 computed/related 才跟随 `store`（两版同为 `attrs.get('compute_sudo', store)`）。**不是 18→19 变更**。
6. **Python 下限抬到 3.11**：两版都是 `MIN_PY_VERSION = (3, 10)`。3.12 是 **20.0**。
7. **`account.move.line.tax_id` → `tax_ids`**：18.0 `account_move_line.py:192` 已是 `tax_ids`（m2m）。这行属于更早的版本对。
8. **`account.move.line.product_uom` → `product_uom_id`**：18.0 `:332` 已是 `product_uom_id`。
9. **`res.city.zip` → `zipcode`**：18.0 `base_address_extended/models/res_city.py` 里就是 `zipcode`。
10. **`check_access_rights` / `has_access` / `_filtered_access` 是 18→19 新增**：`check_access_rights` 在 19.0 `orm/models.py:4167` 的弃用文案自称「deprecated since 18.0」；`check_access` / `has_access` 是 18.0 引入。
11. **`group_operator` → `aggregator`**：17.2 的事，18.0 已按 `aggregator` 走。
12. **`mail.thread.cc` 移除、`res.partner.company_type` 移除**：两者在 19.0 都还在（`addons/mail/models/mail_thread_cc.py`、`odoo/addons/base/models/res_partner.py`），20.0 才没有。**属于 19→20**。

### 0.5 推荐工作流

1. **扫描**（triage）→ 2. **跑 codemod**（`upgrade_code --from 18.0`，从 19.0 安装运行）→ 3. **应用人工映射** → 4. **写 `migrations/19.0/` 数据迁移**（估值、权限组必做）→ 5. **校验**（重扫 0、`-u` + 测试、清 `DeprecationWarning`）→ 6. **出报告**。

### 0.6 爆炸半径排序

排序只看后果，不看区域——一次真迁移里，这十件事是交替撞上来的。每条末尾标出它属于哪个区域、哪一章，方便直接跳到对应部分。

1. **`stock.valuation.layer` 消失**，估值字段全部上移到 `stock.move`（含 `value`/`remaining_value`/`standard_price`…）。（**CE** · §9）
2. **`_sql_constraints` 静默失效**：19.0 只发一条 warning 就**不建约束**，库表上什么都没有，直到脏数据出现。（**CORE** · §2）
3. **`res.groups` privilege 重构**：`category_id` 没了、`users`→`user_ids`、`res.users.groups_id`→`group_ids`。（**CORE** · §4）
4. **`uom` 重写**：`uom.category` 模型消失、`factor` 字段**同名但语义反转**。（**CE** · §8）
5. **`web_editor` 模块消失**，`depends: ['web_editor']` 直接装不上。（**CORE** · §5）
6. **`procurement.group` 及其 `group_id` 链**（`stock.move` / `stock.picking` / `sale.order`）。（**CE** · §9）
7. **`hr.contract` → `hr.version`**，连带 6 个 CE 模块与 9 个 EE 模块消失。（**CE** · §11）
8. **`membership` 整个应用移除**（含 `website_membership`）。（**CE** · §12）
9. **`sale.order.option` / `sale.order.cancel` 移除**（报价可选行、取消向导）。（**CE** · §12）
10. **框架内部导入与旧属性**：`odoo/models.py` 变包、`_cr`/`_uid`/`_context` 移除、`@api.returns` 移除。（**CORE** · §1、§3）

### 0.7 明确不属于 18→19 的项

| 变更 | 真实归属 | 依据 |
|---|---|---|
| Owl 2 → Owl 3 | **20.0** | 18.0/19.0 `owl.js` sha256 相同；20.0 文件头不同 |
| Python 下限 3.12 | **20.0** | 18.0/19.0 `MIN_PY_VERSION = (3, 10)` |
| `security/ir.model.access.csv` → `ir.access.csv` | **19.4 / 19→20** | 19.0 有 224 个 `security/ir.model.access.csv`，0 个 `ir.access.csv` |
| `odoo/osv` 移除 | **20.0** | 19.0 仍有 `odoo/osv/__init__.py` + `expression.py` |
| `mail.thread.cc` 移除 | **20.0** | 19.0 仍有 `mail_thread_cc.py` |
| `res.partner.company_type` 移除 | **20.0** | 19.0 仍有该字段 |
| `stock.move.product_uom` → `uom_id` | **19→20** | 19.0 `stock_move.py:67` 仍是 `product_uom` |
| `t-esc` → `t-out` | **15.0 起弃用，从未移除** | 19.0 `ir_qweb.py:2491` 仍告警 |
| `group_operator` → `aggregator` | **17.2** | 18.0 已按 `aggregator` 走 |
| `Domain` API | **19.0（本步）**，不是 18.1 | 18.0 无 `Domain` 类 |
| `products.Constraint` 之外的 `crossovered.budget` 类 EE 重写 | **17→18** | 属上一对版本 |

---

# 第一部分 · 内核与技术框架（Core）

> **本部分收录**：`odoo/` 内核与框架级 API，以及 **`base`/`web`/`mail` 三个基础设施模块**——运行时与包结构、ORM/安全/视图/HTTP 引擎、框架数据模型。一句话判据：**改了它，任何插件都可能写不出能跑的代码**。分区判据见 §0.3。

---

## 第 1 章 · 框架与运行时

### 1.1 `odoo/models.py` 变成包 — CONFIRMED

18.0 的三个单体模块在 19.0 变成**包**（目录 + `__init__.py`），内部实现搬到 `odoo/orm/`：

| 18.0 | 19.0 | 说明 |
|---|---|---|
| `odoo/models.py` | `odoo/models/__init__.py` | 转发 `odoo.orm.models` / `model_classes` / `models_transient` / `table_objects` / `utils` |
| `odoo/api.py` | `odoo/api/__init__.py` | 转发 `odoo.orm.decorators` / `environments` / `identifiers` / `types` |
| `odoo/fields.py` | `odoo/fields/__init__.py` | 转发 `odoo.orm.fields*`，并额外导出 `Command`、`Domain` |
| `odoo/__init__.py` | `odoo/init.py` | `odoo` 目录变成命名空间包 |

`odoo/orm/` 共 22 个文件：`commands`、`decorators`、`domains`、`environments`、`fields`（+ `_binary`/`_misc`/`_numeric`/`_properties`/`_reference`/`_relational`/`_selection`/`_temporal`/`_textual`）、`identifiers`、`model_classes`、`models`、`models_transient`、`registry`、`table_objects`、`types`、`utils`。

**公共导入不受影响**：`from odoo import api, fields, models` 照旧可用——三个包的 `__init__.py` 就是在做这件事，注释原文是「This is a `__init__.py` file to avoid merge conflicts on `odoo/models.py`」。

### 1.2 内部导入被移除 — CONFIRMED

| 18.0 写法 | 19.0 | 判定 |
|---|---|---|
| `from odoo.api import Meta, Params, propagate` | 19.0 `odoo/api/__init__.py` 无这些名字 | 硬失效 |
| `odoo/conf/` 包 | 19.0 无 `odoo/conf/` | 硬失效 |
| `get_module_resource(...)` | 18.0 有 2 处使用，19.0 全树 0 处 | 硬失效 |
| `from odoo import registry` | 19.0 `odoo/init.py` 只暴露 `SUPERUSER_ID` / `_` / `_lt` / `Command` | 硬失效 |
| `from odoo.osv import expression` | 19.0 仍在（`odoo/osv/expression.py`），20.0 才删 | 可用，但应迁到 `Domain` |

**食谱**：

```bash
grep -rn "from odoo.api import\|from odoo import registry\|get_module_resource(\|import odoo.conf\|from odoo.conf" /path/to/addons
```

### 1.3 `@api.returns` 移除 — CONFIRMED

18.0 `odoo/api.py` 定义了 `returns`；19.0 `odoo/orm/decorators.py` 里没有它，`odoo/api/__init__.py` 也不导出。它在 18.0 已无运行时效果，**直接删掉装饰器即可**：

```python
# 18
@api.returns('my.model')
def action_do(self): ...
# 19 —— 删掉这一行
def action_do(self): ...
```

### 1.4 `Domain` 类新增 — CONFIRMED（19.0，不是 18.1）

19.0 新增 `odoo/orm/domains.py`：`Domain:196`、`DomainBool:475`、`DomainNot:531`、`DomainNary:576`、`DomainAnd:678`、`DomainOr:708`、`DomainCustom:738`、`DomainCondition:787`。经 `odoo/fields/__init__.py:20` 导出。

```python
# 19
from odoo.fields import Domain
domain = Domain('state', '=', 'sale') & Domain('amount_total', '>', 0)
```

注意：**`from odoo import Domain` 不成立**——`odoo/init.py` 只把 `SUPERUSER_ID` / `_` / `_lt` / `Command` 挂到 `odoo` 命名空间。社区文章里的 `from odoo import Domain` 是错的。

### 1.5 运行时要求（本步未变）

- Python：`MIN_PY_VERSION = (3, 10)`，18.0 与 19.0 相同；**不要按 3.11+ 排期**（3.12 是 20.0）。
- PostgreSQL、`pytz`→`zoneinfo`、`odoo/http` 包化：都不是本步的项。

---

## 第 2 章 · 约束：`_sql_constraints` 静默失效

### 2.1 机制换了，旧写法不报错也不生效 — CONFIRMED

18.0 `odoo/models.py:609` 把 `_sql_constraints: list[tuple[str, str, str]] = []` 当类属性收集（`:730` 取 `__dict__`，`:824-864` 合并父类并注册）。

19.0 换成**表对象**：`odoo/orm/models.py:428` 有 `_table_objects: dict[str, TableObject]`，`:3268-3273` 的 `_add_sql_constraints` 只遍历 `_table_objects`。

而旧属性走的是这条分支（`odoo/orm/model_classes.py:159-165`）：

```python
if hasattr(model_def, '_constraints'):
    _logger.warning("Model attribute '_constraints' is no longer supported, "
                    "please use @api.constrains on methods instead.")
if hasattr(model_def, '_sql_constraints'):
    _logger.warning("Model attribute '_sql_constraints' is no longer supported, "
                    "please define models.Constraint on the model.")
```

**只 warning，不抛错，也不建约束。** 升级完模块能装、能跑、测试能过，唯一的表现是数据库里没有那条唯一索引/检查约束——直到脏数据进来。

### 2.2 迁移配方

```python
# 18
class MyModel(models.Model):
    _name = 'my.model'
    _sql_constraints = [
        ('name_uniq', 'UNIQUE(name)', 'Name must be unique.'),
        ('qty_pos', 'CHECK(quantity >= 0)', 'Quantity must be positive.'),
    ]

# 19
class MyModel(models.Model):
    _name = 'my.model'
    _name_uniq = models.Constraint('UNIQUE(name)', 'Name must be unique.')
    _qty_pos = models.Constraint('CHECK(quantity >= 0)', 'Quantity must be positive.')
```

三个表对象类都在 `odoo/orm/table_objects.py`：`TableObject:26`、`Constraint:79`、`Index:125`、`UniqueIndex:185`，由 `odoo/models/__init__.py` 导出为 `models.Constraint` / `models.Index` / `models.UniqueIndex`。

- `models.Constraint(sql, message)`：`sql` 里不写约束名，**属性名就是约束名**（去掉前导下划线后的部分参与命名）。
- `models.Index(definition)`：索引定义；`models.UniqueIndex(definition, message)` 带报错文案。
- 19.0 自身就在用这套：`uom/models/uom_uom.py:44` 的 `_factor_gt_zero = models.Constraint('CHECK (relative_factor!=0)', ...)`、`res_groups.py:39` 的 `_name_uniq = models.Constraint("UNIQUE (privilege_id, name)", ...)`。

### 2.3 症状与自检

- **症状**：升级后重复数据能写进去；`ir.model.constraint` 里查不到你模块的约束；`pg_indexes` / `pg_constraint` 缺条目。
- **自检**：

```bash
grep -rn "_sql_constraints" /path/to/addons        # 有命中就必改
psql -c "select conname from pg_constraint where conname like '%your_table%'"
```

- `_constraints`（更早的 list 式 Python 约束）同样被这条分支处理，也要清。

---

## 第 3 章 · ORM 与模型 API

### 3.1 `_cr` / `_uid` / `_context` 移除 — CONFIRMED

18.0 `odoo/models.py:6270-6272` 还留着三个兼容 property：

```python
_cr = property(lambda self: self.env.cr)
_uid = property(lambda self: self.env.uid)
_context = property(lambda self: self.env.context)
```

19.0 `odoo/orm/models.py` 里**一个都没有**。所以这不是「弃用告警」，是 `AttributeError`。

```python
# 18（会挂）
self._cr.execute(...)
# 19
self.env.cr.execute(...)
```

### 3.2 `read_group` 弃用，`formatted_read_group` 新增 — CONFIRMED

- 18.0 `models.py:2819` 是普通方法；19.0 `orm/models.py:2754-2755` 加了装饰器：

  ```python
  @api.deprecated("Since 19.0, read_group is deprecated. Please use _read_group in the backend code or formatted_read_group for a complete formatted result")
  def read_group(self, domain, fields, groupby, offset=0, limit=None, orderby=False, lazy=True):
  ```

- `formatted_read_group` 在 18.0 **根本不存在**（全树 0 处），19.0 才出现，例如 `addons/web/models/models.py:802`、`addons/im_livechat/report/im_livechat_report_channel.py:243`。
- 后端统计请用 `_read_group(domain, groupby, aggregates)`；要给 UI 的带格式结果用 `formatted_read_group`。
- `_read_group` 的**签名重写**（`_read_grouping_sets` 等）属 19→20，本步不动。

### 3.3 字段权限：三方法并存，旧名弃用 — CONFIRMED

| 18.0 | 19.0 | 判定 |
|---|---|---|
| `check_field_access_rights(op, names)`（`models.py:3790`） | `orm/models.py:3442`，且带 `@api.deprecated("Deprecated since 19.0, use _check_field_access on models. To get the list of allowed fields, use fields_get.")` | 弃用，仍可用 |
| — | `_has_field_access(field, operation)`（`:3375`） | 新增，布尔判定 |
| — | `_check_field_access(field, operation)`（`:3390`） | 新增，不通过就抛 |

社区常把「`_check_field_access` 在 19.0 不存在」当结论——**错的**，它就在 `:3390`。

### 3.4 `toggle_active` 弃用；`_apply_ir_rules` 移除 — CONFIRMED

- `toggle_active`：18.0 普通方法；19.0 `:5802-5803` 加 `@api.deprecated("Deprecated since 19.0, use action_archive or action_unarchive")`。**是弃用，不是移除**。
- `_apply_ir_rules`：18.0 4 处引用，19.0 `orm/models.py` **0 处**。要绕过权限规则请用 `with_context(active_test=False)` 之外的显式路径，或 `sudo()`；19.0 没有对等私有方法可调。

### 3.5 `_read_group_*` 钩子签名变化 — CONFIRMED

如果你覆写过这些私有钩子，签名对不上就是 `TypeError`：

| 钩子 | 18.0 | 19.0 |
|---|---|---|
| `_read_group_groupby` | `(self, groupby_spec, query)` | `(self, alias, groupby_spec, query)` |

19.0 `_read_group` 本身也补了完整类型注解与 `_read_grouping_sets`，行为对齐 20.0 的重写前奏。

### 3.6 本步不该碰的

`check_access_rights` / `check_access_rule`（18.0 起弃用，19.0 `:4167` 仍在）、`check_access` / `has_access`（18.0 新增）、`_filtered_access`（18.0 已有）——**都不要当成 18→19 的改造项**，改成它们只是顺手清理。

---

## 第 4 章 · 安全：`res.groups` 重构为 privilege

### 4.1 模型与字段 — CONFIRMED

18.0 的 `res.groups` 与 `res.users` 挤在同一个文件 `odoo/addons/base/models/res_users.py` 里（`class Groups` 在 `:176`）。19.0 拆成三个文件：`res_users.py`、`res_groups.py`、`res_groups_privilege.py`。

| 18.0 | 19.0 | 位置 |
|---|---|---|
| `res.groups.users` | `res.groups.user_ids` | 18.0 `res_users.py:184` → 19.0 `res_groups.py:17` |
| `res.groups.category_id` → `ir.module.category` | `res.groups.privilege_id` → `res.groups.privilege` | 18.0 `:191` → 19.0 `res_groups.py:36` |
| `res.groups.trans_implied_ids` | `res.groups.all_implied_ids`（`recursive=True`） | 18.0 `:1464` → 19.0 `res_groups.py:71` |
| `res.groups` 的唯一约束 `(category_id, name)` | `UNIQUE (privilege_id, name)` | 18.0 `:199` → 19.0 `res_groups.py:39` |
| `res.users.groups_id` | `res.users.group_ids` | 18.0 `res_users.py:386` → 19.0 `:257` |
| — | `res.users.all_group_ids`（含隐含组） | 19.0 `res_users.py` 同名两字段之一 |
| — | **新模型** `res.groups.privilege` | 19.0 `res_groups_privilege.py:5` |

`res.groups.privilege` 自己的字段：`name:9`、`description:10`、`placeholder:11`、`sequence:12`、`category_id:13`（仍指向 `ir.module.category`）、`group_ids:14`。

注意 `res.groups` **没有** `groups_id` 字段——18.0 和 19.0 都没有。仓库旧版把 `res.groups.groups_id → group_ids` 写成一行，是凭空的。

### 4.2 XML 配方

先建 privilege，再让 group 挂上去。19.0 官方模块就是这么写的（`addons/account/security/account_security.xml:40-44`、`:59`）：

```xml
<record model="res.groups.privilege" id="privilege_my_app">
    <field name="name">My App</field>
    <field name="category_id" ref="base.module_category_accounting"/>
    <field name="sequence">7</field>
</record>

<record id="group_my_user" model="res.groups">
    <field name="name">User</field>
    <field name="privilege_id" ref="privilege_my_app"/>
    <field name="implied_ids" eval="[(4, ref('base.group_user'))]"/>
</record>
```

- 旧 `<field name="category_id" ref="..."/>` 写在 `res.groups` 上是**错的**：19.0 该字段已不存在，会直接报字段错误。
- 成员关系：`<field name="user_ids" eval="[(4, ref('base.user_admin'))]"/>`（18.0 是 `users`）。
- 权限位里的 `res.groups` 引用（`ir.model.access.csv` 的 `group_id:id`）**不受影响**，续用 group 的 XML-ID。

### 4.3 ACL 文件格式不变 — 红线

19.0 树里有 **224 个** `security/ir.model.access.csv`，**0 个** `ir.access.csv`。`perm_read` / `perm_write` / `perm_create` / `perm_unlink` 四列照旧。

**不要**在这里套 19→20 的 `ir.access.csv` + `operation` 转换：那是 19.4 / 19→20 的项（旧 codemod `19.4-00-ir-access`，19.0 树里根本不存在）。

---

## 第 5 章 · 视图与前端

> 本章收**视图与前端引擎**的变更。`kanban-box` 的兼容分支移除（§5.4）原写在销售章下，但它改的是视图解析器、与销售业务无关，按判据第 1 条归 Core。

### 5.1 Owl 在 18→19 没有变化 — 红线

```bash
# 两版同一份字节
git show 18.0:addons/web/static/lib/owl/owl.js | shasum -a 256
git show 19.0:addons/web/static/lib/owl/owl.js | shasum -a 256
```

两者 sha256 都是 `284adc93a9d044e338897b73e1e57250829f1dce4fb97842bb59b28b5c4d4b4e`。20.0 的文件头从 UMD 变成 `"use strict"; var owl = (() => {`，那才是 Owl 3。

**所以：不要为 18→19 重写 JS 组件。** 旧版本卷把「Owl 2→3」写成「18→19 最高工作量区」，是错的；照它排期会白干一遍，还会在 20.0 再干一遍。

### 5.2 `web_editor` 消失，拆成 `html_editor` / `html_builder` — CONFIRMED

| 版本 | `html_editor` | `web_editor` | `html_builder` |
|---|---|---|---|
| 18.0 | 有 | **有** | 无 |
| 19.0 | 有 | **无** | **新增** |

`'depends': ['web_editor']` 在 19.0 直接装不上（模块不存在）。重指向：

- 富文本 / 编辑器内核 → `html_editor`（18.0 已有，19.0 保留）。
- 网站构建器 / 片段 → `html_builder`（19.0 新模块）。

### 5.3 动作 `target='inline'` 移除 — CONFIRMED

18.0 `odoo/addons/base/models/ir_actions.py` 里有 1 处 `'inline'`；19.0 为 0。`ir.actions.act_window.target` 只接受 `current` / `new` / `fullscreen` / `main`。扫 XML 与 py 里的 `target='inline'`，改到合法值。

### 5.4 `kanban-box` 兼容分支移除 — CONFIRMED

18.0 `addons/web/static/src/views/kanban/kanban_arch_parser.js:25` 有 `LEGACY_KANBAN_BOX_ATTRIBUTE = "kanban-box"`，`:153` 打 `console.warn("'kanban-box' is deprecated, define a 'card' template instead")`。19.0 同文件只剩 `:8 KANBAN_CARD_ATTRIBUTE = "card"`——**兼容分支没了**。

自定义看板卡片必须改成 `t-name="card"`；`t-name="kanban-box"` 在 19.0 不再是「告警但能跑」。

### 5.5 `t-esc` 不是本步的事

19.0 `ir_qweb.py:2491-2492` 仍在打「Found deprecated directive @t-esc … Replace by @t-out」。它自 15.0 起就是弃用状态，两版行为一致。顺手清可以，但**别把它记成 18→19 的断裂**。

---

## 第 6 章 · HTTP、认证与二进制

### 6.1 `type='json'` → `type='jsonrpc'` — CONFIRMED（弃用别名）

19.0 `odoo/http.py:815` 有这句：

```
"Since 19.0, @route(type='json') is a deprecated alias to @route(type='jsonrpc')"
```

18.0 的 `http.py` 没有这条路径。所以：**19.0 起 `type='json'` 会告警**，线协议不变，JS 侧不用改。

```python
# 19
@app.route('/my/endpoint', type='jsonrpc', auth='user')
def my_endpoint(self): ...
```

codemod `18.1-02-route-jsonrpc` 会自动改。

### 6.2 `authenticate` 从 classmethod 变成实例方法 — CONFIRMED

| 版本 | 位置 | 签名 |
|---|---|---|
| 18.0 | `odoo/addons/base/models/res_users.py:951` | `def authenticate(cls, db, credential, user_agent_env)` |
| 19.0 | `:784` | `def authenticate(self, credential, user_agent_env)` |

`db` 参数没了——调用方从「传 `request.session.db`」变成「在当前 env 上调用」。自定义登录控制器要同步改。

### 6.3 外部 RPC 弃用（非断裂）

自 19.0 起 XML-RPC / JSON-RPC 端点被标记弃用，但**仍可用**。真正的移除在 20.0 之后。18→19 只是「知道有这么回事」，不要动集成代码。

### 6.4 二进制 / 报表 / 时间

`fields.Binary`、Excel/PDF 渲染、`zoneinfo` 用法在 18→19 无破坏性变化。若报表模板依赖 `web_editor` 的编辑器，见 §5.2。

---

## 第 7 章 · 框架数据模型：`base` 与 `mail`

> 本章两条都落在 **`base` / `mail`** 上。它们住在 addons 目录里，却是**基础设施模块**：每个业务模型都继承 `res.partner` 与 `mail.thread`，改这里的字段等于改所有插件的底座，所以按 §0.3 的判据第 2 条归 **Core**，不归 CE。这两条原先分别写在「人力资源」与「销售、会员与邮件」章下——按定义处归属，它们属于框架。

### 7.1 `res.partner` 侧字段 — CONFIRMED

移除：`mobile`（用 `phone`）、`shortcut`、`title`（`res.partner.title` 模型一并移除）。新增：`main_user_id`、`type_address_label`、`company_registry_placeholder`、`application_statistics`。

同时移除的还有继承字段：`picking_warn`（`18.0 addons/stock/models/res_partner.py:20`）、`sale_line_warn`（`18.0 addons/sale/models/product_template.py:23`）。

### 7.2 `mail.resend.*` / `sms.resend.*` 移除 — CONFIRMED

`mail.resend.message`、`mail.resend.partner`、`sms.resend`、`sms.resend.recipient` 在 19.0 全部不存在。原来「重发失败通知」的入口改由 `mail.notification` / `sms.sms` 侧的重试方法承担（`[verify]`：具体入口需按你们的重发流程在 19.0 里再定位一次）。

---

---

# 第二部分 · CE 应用（Community addons）

> **本部分收录**：社区版**业务插件**的模型、字段与工作流断裂，按依赖顺序排列（`uom`/`product` → 库存与估值 → 会计 → 人力 → 销售会员）。框架级 API 与 `base`/`web`/`mail` 不在此列，见第一部分。

---

## 第 8 章 · 单位与产品

### 8.1 `uom` 被重写成层级模型 — CONFIRMED（高杀伤）

18.0 `uom/models/uom_uom.py` 里有两个模型：`uom.category:12` 与 `uom.uom:45`，`uom.uom` 靠 category 分组：`category_id:51`、`factor:54`、`factor_inv:57`、`uom_type:66`（`bigger`/`reference`/`smaller`）、`ratio:71`。

19.0 同一个文件里**只剩 `uom.uom:18`**，`uom.category` 整个消失，改成树：

```python
_parent_name = 'relative_uom_id'
_parent_store = True
relative_factor = fields.Float('Contains', default=1.0, digits=0, required=True)
relative_uom_id = fields.Many2one('uom.uom', 'Reference Unit', ondelete='cascade')
related_uom_ids = fields.One2many('uom.uom', 'relative_uom_id', 'Related UoMs')
factor = fields.Float('Absolute Quantity', digits=0, compute='_compute_factor', recursive=True, store=True)
parent_path = fields.Char(index=True)
```

对照表：

| 18.0 | 19.0 | 注意 |
|---|---|---|
| `uom.category` 模型 | **移除** | 无同名替代 |
| `uom.uom.category_id` | `uom.uom.relative_uom_id` | 指向父单位本身，不再是分类 |
| `uom.uom.factor_inv` | **移除** | 不再有「比你大多少倍」的对偶字段 |
| `uom.uom.factor` | `uom.uom.factor` | **同名，语义变了**：18.0 = 分类内比值；19.0 = 沿树递归算出的绝对量 |
| `uom.uom.uom_type` | **移除** | 层级关系取代 bigger/reference/smaller |
| `uom.uom.ratio` | **移除** | — |
| `uom.uom.relative_factor` | — | **新增**：相对父单位的「含多少个」 |
| `uom.uom.parent_path` | — | **新增**：`_parent_store` 的物化路径 |

`factor` 这条最阴：字段还在、类型还是 Float、代码不报错，但**取值含义变了**。任何 `qty * uom.factor` 的换算逻辑都必须重读。

### 8.2 `product.packaging` 移除 — CONFIRMED

18.0 有 `product.packaging`（POS 侧 `point_of_sale/models/product.py` 声明），19.0 全树 0 处。连带：

- `product.template.packaging_ids` 移除（18.0 有，19.0 无）。
- `stock.move.product_packaging_id` / `product_packaging_qty` / `product_packaging_quantity` 移除，改由 `packaging_uom_id` / `packaging_uom_qty` 承担（见 §9.6）。

### 8.3 `product.template` 字段变化 — CONFIRMED

| 18.0 | 19.0 | 说明 |
|---|---|---|
| `uom_po_id` | **移除** | 采购单位并入 `uom_ids` |
| `uom_category_id` | **移除** | category 没了 |
| `packaging_ids` | **移除** | 见 §8.2 |
| `pricelist_item_count` | **移除** | 改名 `pricelist_rule_ids` |
| — | `uom_ids`（新增） | 一个产品可挂多个单位 |

### 8.4 迁移配方

1. 先把所有 `uom.category` 引用清掉（`env['uom.category']`、`category_id` domain、`product.template.uom_category_id`）。
2. 换算统一走 19.0 提供的方法，不要自己乘 `factor`：

   ```python
   qty_in_target = uom_from._compute_quantity(qty, uom_to)
   ```

   19.0 `uom_uom.py:147` `_compute_quantity`、`:196` `_compute_price` 是唯一正确入口。

3. 数据侧：`relative_uom_id` 必须按业务语义重建（一个产品族一条父链），`product.value`/`migrations/19.0/` 里补一条初始化脚本。
4. 包装：把 `product.packaging` 记录迁到新的单位体系（`packaging_uom_id`），或干脆改用 `stock.package`（§9.4）。

---

## 第 9 章 · 库存与成本估值（头号硬断裂）

### 9.1 `stock.valuation.layer` 消失 — CONFIRMED

18.0 的估值是「一张单据表」：`addons/stock_account/models/stock_valuation_layer.py:16` `_name = 'stock.valuation.layer'`。19.0 **整个文件不存在**，`stock_account/models/` 里换成 `product_value.py`。

估值字段全部上移到 `stock.move`（`19.0 addons/stock_account/models/stock_move.py`）：

| 行 | 字段 | 说明 |
|---|---|---|
| `:24` | `value` | 本次移动的估值金额（`copy=False`） |
| `:29` | `value_justification` | 估值说明（compute） |
| `:31` | `value_computed_justification` | 计算口径说明（compute） |
| `:34` | `value_manual` | 手工调值（compute + inverse） |
| `:36` | `standard_price` | 该移动上的单位成本（compute） |
| `:40` | `price_unit` | 注释写着「To remove and only use value」 |
| `:42-45` | `is_in` / `is_out` / `is_dropship` / `is_valued` | 估值方向与是否计价 |
| `:47` | `remaining_qty` | 剩余数量（compute + search） |
| `:50` | `remaining_value` | 剩余金额（compute） |
| `:52` | `analytic_account_line_ids` | 分析行 |
| `:53` | `account_move_id` | 关联凭证 |

**这意味着**：所有按 `stock.valuation.layer` 聚合的成本报表、`_create_valuation_layer` 的覆写、`stock_valuation_layer_ids` 的读取全部失效。这是 18→19 最贵的一条改造。

### 9.2 `product.value` 新增 — CONFIRMED

`19.0 addons/stock_account/models/product_value.py:17` `_name = 'product.value'`，`_description = 'Product Value'`。它是**手工调值的历史表**（标准价调整、批次价调整、移动价调整），不是估值单据的替代品：

- `product_id:19`、`lot_id:20`、`move_id:21`、`value:21`、`company_id:23-26`、`date:29`、`user_id:30`、`description:32`。
- 取值展示用 `current_value`（related 到 `move_id.value`）、`current_value_details`、`computed_value_description`。

### 9.3 `procurement.group` 与整条 `group_id` 链 — CONFIRMED

18.0 有 `procurement.group`（把同一销售单的移动聚成一个 picking）。19.0 移除，且带走三处外键：

| 18.0 | 19.0 |
|---|---|
| `procurement.group` 模型 | 移除 |
| `stock.move.group_id` | 移除 |
| `stock.picking.group_id` | 移除 |
| `sale.order.procurement_group_id` | 移除 |
| — | `stock.reference`（新增，**不是**替代品） |

`stock.reference` 是「库存单据引用链」：`19.0 addons/stock/models/stock_reference.py`，`_description = 'Reference between stock documents'`，`move_ids` m2m + 计算 `picking_ids`。它承接的是原来写在 `origin` 字符串里的单据关系，**不含采购分组语义**。

**迁移动作**：

1. 报表：按 `group_id` 聚合的改按 `origin` 或 `move.sale_line_id.order_id`。
2. 代码：删掉所有 `group_id` 引用；需要「同源单据」时用 `reference_ids`。
3. 数据：升级前导出 `procurement_group` 与 `stock_move.group_id` 映射，否则历史统计口径永久丢失。

### 9.4 包装：`stock.package` 上位，`package_level` 出局 — CONFIRMED

| 18.0 | 19.0 |
|---|---|
| `stock.quant.package` | `stock.package`（`19.0 addons/stock/models/stock_package.py:18`） |
| `stock.package_level` | **移除**（模型与 `stock.picking.package_level_ids`、`stock.move.package_level_id` 一并消失） |
| — | `stock.package.history` 新增；`stock.picking.package_history_ids`、`packages_count` 新增 |
| `stock.move.picking_type_entire_packs` | 移除 |
| — | `stock.move.package_ids`（新增） |

### 9.5 `stock.picking` 字段 — CONFIRMED

移除：`date`、`group_id`、`has_packages`、`package_level_ids`、`package_level_ids_details`、`move_ids_without_package`、`move_line_ids_without_package`、`move_line_exist`。

新增：`is_date_editable`、`package_history_ids`、`packages_count`、`partner_country_id`、`picking_warning_text`、`reference_ids`、`set_package_type`。

`date`（18.0 `stock_picking.py:599` 的旧「计划日期」）在 19.0 没有同名后继；`scheduled_date:595` 与 `date_deadline:599` 仍在。**筛「今天该发的单」用 `scheduled_date`，别再写 `date`。**

### 9.6 `stock.move` 字段 — CONFIRMED

移除：`name`、`group_id`、`package_level_id`、`picking_type_entire_packs`、`product_packaging_id`、`product_packaging_qty`、`product_packaging_quantity`、`product_uom_category_id`、`scrapped`。

新增：`description_picking`（compute + inverse）、`description_picking_manual`、`package_ids`、`packaging_uom_id`、`packaging_uom_qty`、`reference_ids`、`allowed_uom_ids`、`product_category_id`、`inventory_name`、`procurement_values`。

**`stock.move.name` 消失是本步最容易被低估的一条**：19.0 `stock_move.py` 里 `name` 的字段声明数是 **0**，取而代之的是 `description_picking:52`（`compute='_compute_description_picking'` + `inverse`）与 `description_picking_manual:53`。所有 `move.name` 的读取（拣货单、报表、条码界面）都要改成 `description_picking`。

---

## 第 10 章 · 会计

### 10.1 `account.fiscal.position.tax` 移除 — CONFIRMED

18.0 有该模型（税位→税的多对多映射表），19.0 全树 0 处。税位改为直接挂税标签 / 替代税：

- `account.tax.original_tax_ids`、`account.tax.replacing_tax_ids` 新增（19.0）。
- `account.tax.fiscal_position_ids` 新增。
- 任何 `env['account.fiscal.position.tax']`、`fiscal_position.tax_ids` 的读写都要重写。

### 10.2 `account.journal` 字段 — CONFIRMED

移除：`account_control_ids`、`alias_id`、`autocheck_on_post`。

新增：`alias_name`（邮筒别名从 `mail.alias` 记录降为字符串）、`has_invalid_statements`、`is_self_billing`、`non_deductible_account_id`、`incoming_einvoice_notification_email`、`invoice_template_pdf_report_id`（+ 相关 `display_*` / `available_*`）、`account_fiscal_country_group_codes`。

`alias_id` → `alias_name` 是**降维**：原来是有 `mail.alias` 记录可配的，现在只是名字。定制过「日记账专用收件地址」的模块要重做。

### 10.3 `account.tax` 字段 — CONFIRMED

移除：`name_searchable`。新增：`tax_label`、`is_domestic`、`company_country_code`、`original_tax_ids`、`replacing_tax_ids`、`fiscal_position_ids`、`display_alternative_taxes_field`。

### 10.4 `account.move` 字段 — CONFIRMED

移除：`partner_credit`。新增（节选）：`taxable_supply_date`（+ `show_taxable_supply_date`、`taxable_supply_date_placeholder`）、`adjusting_entries_move_ids`（+ 计数/来源字段）、`journal_line_ids`、`alerts`、`exchange_diff_partial_ids`、`sanitize_payment_reference`、`is_exact_move_duplicate`、`no_followup`、`show_journal`、`display_send_button`、`highlight_send_button`。

> 注意：`to_check` → `checked` 是 **17→18** 的事，别在本步再改一次。19.0 里字段名就是 `checked`。

---

## 第 11 章 · 人力资源

> 本章只剩业务侧（`hr.*`）。原章末的 `res.partner` 字段变更属 `base`，已移到 §7.1。

### 11.1 `hr.contract` → `hr.version` — CONFIRMED（连带模块大户）

| 18.0 | 19.0 |
|---|---|
| 模块 `hr_contract` | **消失**，并入 `hr` |
| 模型 `hr.contract` | `hr.version`（19.0 新增） |
| 模型 `hr.contract.history` | 移除 |
| 模型 `hr.employee.base` | 移除 |
| 模块 `hr_holidays_contract`、`hr_work_entry_contract` | 移除 |

合同数据变成「员工版本」：薪酬、工时、排班都挂在 `hr.version` 上。所有 `_inherit = 'hr.contract'` 的定制要迁到 `hr.version`，`contract_ids` 类反向字段改成版本链。

### 11.2 `hr.candidate` → `hr.applicant` — CONFIRMED

18.0 有 `hr.candidate`、`hr.candidate.skill`；19.0 两者都没有，`hr.applicant` 在 18.0/19.0 都存在。也就是**求职者模型回到 `hr.applicant`**（`hr_candidate` 那一轮的生命周期结束了）。

仓库旧版把这一条标成「作用域风险，疑非 18→19」——**现在可以确定它是 18→19**：18.0 有候选模型、19.0 没有。

### 11.3 `hr.expense.sheet` → `hr.expense` — CONFIRMED

18.0 有 `hr.expense.sheet`（报销单头），19.0 没有；`hr.expense` 两版都在。费用单不再有「单据头」这一层，审批状态直接落在一行费用上。

---

## 第 12 章 · 销售与会员

> 原「销售、会员与邮件」章里的 `mail.resend.*` / `sms.resend.*`（§7.2）与 `kanban-box`（§5.4）不属应用层，已移到第一部分。

### 12.1 两个销售向导/模型移除 — CONFIRMED

| 18.0 | 19.0 | 影响 |
|---|---|---|
| `sale.order.option`（`sale_management/models/sale_order_option.py:8`） | 移除 | 报价单「可选产品」功能消失，`sale.order.option` 相关按钮/视图全删 |
| `sale.order.cancel`（`sale/wizard/sale_order_cancel.py:9`） | 移除 | 取消订单向导消失，改调 `action_cancel` |

`sale.order.template` / `sale.order.template.option` 在 CE 19.0 仍存在（`sale.order.template.option` 只在 EE 移除名单里出现，是重声明差异，不是断裂）。

### 12.2 `membership` 整个应用移除 — CONFIRMED

CE 模块移除名单里同时出现 `membership` 与 `website_membership`，模型侧 `membership.invoice`、`membership.membership_line`、`report.membership` 全部消失。**这是本步唯一被整个砍掉的业务应用**；仓库旧版只字未提。

依赖它的模块必须先决定：迁到 `sale` 的订阅/会员方案，还是自己重建。

---

---

# 第三部分 · EE 应用（Enterprise modules）

> **本部分收录**：只在企业版仓库中发布的模块族。CE 侧不受影响；EE 在**同名 CE 模型**上加字段这类改动，所有权仍按定义处算（记在第二部分），第三部分只留跨区指针。

---

## 第 13 章 · EE 专属

### 13.1 `account_disallowed_expenses` → `account_fiscal_categories` — CONFIRMED

EE 模块移除名单：`account_disallowed_expenses`、`account_disallowed_expenses_fleet`、`l10n_be_account_disallowed_expenses_fleet`、`l10n_be_disallowed_expenses`。

EE 新增：`account_fiscal_categories`、`account_fiscal_categories_fleet`、`l10n_be_fiscal_categories`、`l10n_be_fiscal_categories_fleet`。

模型侧：`account.disallowed.expenses.category`、`.rate`、`.report.handler`、`.fleet.report.handler` 全部移除。**这是 EE 会计侧的头号改名**，配套的税率/科目映射数据要重灌。

### 13.2 `account_auto_transfer` → `account_transfer` — CONFIRMED

18.0 有 `account_auto_transfer`，19.0 无；19.0 新增 `account_transfer`。`account.journal.autocheck_on_post` 字段同时移除（见 §10.2）。

### 13.3 `*_contract` 模块族塌缩 — CONFIRMED

移除（EE）：`hr_contract_reports`、`hr_contract_sign`、`hr_appraisal_contract`、`hr_holidays_contract_gantt`、`hr_work_entry_contract_attendance`、`hr_work_entry_contract_enterprise`、`hr_work_entry_contract_planning`、`hr_work_entry_contract_planning_attendance`、`documents_hr_contract`、`documents_hr_recruitment`、`planning_contract`、`project_enterprise_hr_contract`、`base_automation_hr_contract`、`l10n_be_hr_contract_salary_mobility_budget`。

新增（EE）：`hr_work_entry_attendance`、`hr_work_entry_enterprise`、`hr_work_entry_planning`、`hr_work_entry_planning_attendance`、`hr_sign`、`planning_attendance`。

规律：**模块名里的 `contract` 中缀被去掉**，因为 `hr.contract` 不再是模型名的锚点。

### 13.4 其它 EE 移除

`pos_preparation_display`（含 `pos_hr_preparation_display`）、`account_intrastat_services`、`l10n_nl_reports_sbr*`（5 个）、`l10n_in_reports_gstr*`（4 个）、`l10n_it_xml_export`、`l10n_dk_rsu`、`l10n_cz_reports_2025`、`website_sale_shiprocket` 等。

这些是整模块移除，没有同名替代；依赖它们的定制要找官方后继或自行重建。模型侧对应的 `*_report.handler` / `*.wizard` 一并消失（见 EE 模型移除清单）。

---

---

# 跨区域 · 迁移作业

> 清单不按区域拆：一次真实迁移必然同时穿过 Core、CE、EE 三段。读完三部分再来执行这一章。

---

## 第 14 章 · codemod 与迁移实战清单

### 14.1 运行

```bash
# dry-run，干净 git 分支上
odoo-bin upgrade_code --from 18.0 --addons-path /path/to/addons --dry-run
# 真实运行
odoo-bin upgrade_code --from 18.0 --addons-path /path/to/addons
# 只改单个模块（没有 -m 参数，用 --glob）
odoo-bin upgrade_code --from 18.0 --addons-path /path/to/addons --glob "my_module/**/*"
```

必须从 **19.0** 安装运行。它只改源码，不做数据迁移。

CLI 只有这几个参数（`odoo/cli/upgrade_code.py:183-215`）：`--script`（与 `--from` 互斥，单跑一个）、`--from`、`--to`（默认当前 `release.version`）、`--glob`（默认 `**/*`）、`--dry-run`、`--addons-path`。**没有 `-m`/`--module`**——旧版文档写的 `-m my_module` 会直接参数错误，要用 `--glob`。

脚本选择逻辑在 `:132-136`：`from_version <= parse_version(script_name.split('-')[0]) <= to_version`。退出码是 `sys.exit(int(is_dirty))`——**只要有文件被改写就返回 1**，别把它当失败。

### 14.2 19.0 树里真实存在的脚本（全部 9 个）

`odoo/upgrade_code/` 在 19.0 只有这些文件：

| 脚本 | 实际做的改写 | 属 18→19？ |
|---|---|---|
| `17.5-00-example.py` | 示例骨架 | 否（17→18 段） |
| `17.5-01-tree-to-list.py` | `tree` → `list` | 否（17→18 段；`--from 18.0` 不会跑） |
| `18.1-00-sql-constraint.py` | 正则 `\b_sql_constraints\s*=\s*\[([^\]]+)]` → `models.Constraint` | **是** |
| `18.1-02-route-jsonrpc.py` | 只扫路径含 `controllers` 的 `.py`，替换 `type="json",` / `type='json',` | **是**（有缺口，见下） |
| `18.2-00-l10n-translate.py` | 本地化翻译与部分会计模型名改写 | **是**（只关乎 l10n） |
| `18.3-00-l10n-fiscal-position-taxes.py` | 按 `FP_LOOKUP` 表重写税位引用 | **是**（只关乎 l10n） |
| `18.5-00-deprecated-properties.py` | 正则 `\._(cr\|uid\|context)\b` → `.env.\1` | **是** |
| `18.5-00-domain-dynamic-dates.py` | 域里的动态日期常量 | **是** |
| `18.5-00-no-tax-tag-invert.py` | 税标签反向符号（带 `manual` 表） | **是** |

两个必须自己补的缺口：

1. **`18.1-02-route-jsonrpc` 依赖尾逗号**。它只做 `'type="json",'` / `"type='json',"` 的字面替换，所以 `@route('/x', type='json')`（`type` 是最后一个参数，**没有逗号**）**不会被改**。而 `--from 18.0` 从不重跑，缺口就留在代码里。跑完自己再 grep 一遍 `type=['\"]json['\"]`。
2. **`18.5-00-deprecated-properties` 只覆盖三个属性**。`_cr`/`_uid`/`_context` 会被改成 `self.env.cr/uid/context`——但 `@api.returns`、`from odoo.api import Meta`、`get_module_resource` 都得手工（§1.2、§1.3）。

**19.0 树里没有任何 `19.x-*` 脚本**。社区文章提到的 `19.1-00-t-call`、`19.3-00-account-groups`、`19.4-00-ir-access` 等，在这个分支上并不存在——它们属于发布后再滚动发布的 Online 分支，`--from 18.0` 的纯 CE 升级碰不到。

### 14.3 Codemod 修不了的

- `stock.valuation.layer` → `stock.move.value` 的全部代码改造（§9.1）。
- `_sql_constraints` 的**数据侧**（约束要不要重建、旧脏数据要不要先清）。
- `res.groups` 的 XML 重写（privilege 记录要人写）。
- `uom` 的换算逻辑重写与数据重建。
- `web_editor` → `html_editor`/`html_builder` 的 depends 重指向。
- `kanban-box` → `card`、`target='inline'`、`move.name` → `description_picking`。
- `hr.contract` → `hr.version` 的继承改写（§11.1）。

### 14.4 Grep 速查

```
_sql_constraints               → models.Constraint（第 2 章）
from odoo.api import Meta      → 删除（第 1.2）
from odoo import registry      → odoo.modules.registry（第 1.2）
get_module_resource(           → pathlib（第 1.2）
@api.returns                   → 删除（第 1.3）
self._cr/_uid/_context         → self.env.*（第 3.1）
read_group(                    → _read_group / formatted_read_group（第 3.2）
check_field_access_rights(     → _check_field_access（第 3.3）
_apply_ir_rules(               → 移除（第 3.4）
res.groups 的 category_id/users → privilege_id/user_ids（第 4 章）
uom.category / uom_type / factor_inv → relative_uom_id / relative_factor（第 8.1）
stock.valuation.layer          → stock.move.value（第 9.1）
procurement.group / group_id   → origin / sale_id（第 9.3）
package_level / has_packages   → stock.package（第 9.4）
move.name                      → move.description_picking（第 9.6）
account.fiscal.position.tax    → 税标签 / 替代税（第 10.1）
hr.contract / hr.candidate     → hr.version / hr.applicant（第 11 章）
sale.order.option / .cancel    → 移除（第 12.1）
membership                     → 整模块移除（第 12.2）
kanban-box                     → card（第 5.4）
depends: web_editor            → html_editor / html_builder（第 5.2）
target='inline'                → current/new/fullscreen/main（第 5.3）
type='json' 路由               → jsonrpc（第 6.1）
authenticate(db, ...)          → authenticate(credential, ...)（第 6.2）
```

### 14.5 端到端

1. **Triage**：`python3 odoo-migration/odoo-18-to-19-migration/scripts/scan_addon.py /path/to/addons`。
2. **Codemod**：干净分支 + dry-run + 逐文件 `git diff` 审查 + 提交。
3. **人工映射**：按 13.4 的表逐项落。
4. **数据迁移**：`migrations/19.0/` 里至少写三个——估值（`stock.valuation.layer` → `stock.move.value`）、权限组（category → privilege）、单位（category → relative 树）。**这三条没有厂商脚本**。
5. **校验**：重扫期望 0；`odoo-bin -u <module> --test-tags /<module>`；`--dev=all` 清掉每个 `DeprecationWarning`；最后修 domain `TypeError` 与视图校验错误（最吵）。
6. **报告**：逐模块汇总 codemod 改动 / 人工编辑（附章节锚点）/ 剩余 `[verify]` / 测试状态。

### 14.6 静默失效清单（最值得警惕的十项）

1. `_sql_constraints`：只 warning，**不建约束**（第 2 章）。
2. `uom.uom.factor`：同名，语义从「分类内比值」变成「递归绝对量」（§8.1）。
3. `stock.move.name`：字段消失，读它不会在加载期报错，只在运行到那行时 `AttributeError`（§9.6）。
4. `kanban-box`：18.0 告警但能渲染，19.0 兼容分支消失（§5.4）。
5. `type='json'`：仍工作，只多一条弃用日志——容易在日志噪音里被忽略（§6.1）。
6. `check_field_access_rights` / `toggle_active`：仍可用，弃用警告不阻断（§3.3、§3.4）。
7. `res.groups.trans_implied_ids` → `all_implied_ids`：读旧名会 `AttributeError`，但只在你真跑那段代码时（§4.1）。
8. `account.journal.alias_id` → `alias_name`：降维后原「别名可配」的定制逻辑静默退化成固定字符串（§10.2）。
9. `stock.picking.date`：定时/看板筛选写 `date` 的，19.0 直接 `Invalid field`，但如果只是排序用的 `_order` 字符串则静默退化（§9.5）。
10. `web_editor`：装不上是硬错误，但若你的模块只是 `assets` 里引了它而没写 depends，表现是**前端资源 404 后界面空白**（§5.2）。

---

## 附录 A · 溯源

全部结论的取证入口（本地仓库 `/Volumes/ssd-1tb/_repos/odoo`、`/Volumes/ssd-1tb/_repos/odoo-enterprise`，分支 `18.0` / `19.0`）：

| 主题 | 18.0 位置 | 19.0 位置 |
|---|---|---|
| 包结构 | `odoo/models.py`、`odoo/api.py`、`odoo/fields.py`、`odoo/__init__.py` | `odoo/models/__init__.py`、`odoo/api/__init__.py`、`odoo/fields/__init__.py`、`odoo/init.py` |
| ORM 实现 | 三个单体文件 | `odoo/orm/`（22 个文件） |
| `@api.returns` | `odoo/api.py` 有 `def returns` | `odoo/orm/decorators.py` 无；`odoo/api/__init__.py` 不导出 |
| `Domain` | 无该类 | `odoo/orm/domains.py:196` |
| `_sql_constraints` | `odoo/models.py:609/730/824-864` | `odoo/orm/model_classes.py:159-165`（warn）；`odoo/orm/models.py:428/3268-3273`（`_table_objects`） |
| 表对象类 | 无 | `odoo/orm/table_objects.py:26/79/125/185` |
| `_cr/_uid/_context` | `odoo/models.py:6270-6272` | 无 |
| `read_group` | `odoo/models.py:2819` | `odoo/orm/models.py:2754-2755`（deprecated） |
| 字段权限 | `odoo/models.py:3790` | `odoo/orm/models.py:3375/3390/3442` |
| `toggle_active` | 普通方法 | `odoo/orm/models.py:5802-5803`（deprecated） |
| `res.groups` | `res_users.py:176/184/191/1464` | `res_groups.py:17/36/39/69/71`、`res_groups_privilege.py:5-14` |
| `res.users` 组字段 | `res_users.py:386` | `res_users.py:257` |
| privilege XML | — | `addons/account/security/account_security.xml:40-44/59` |
| ACL 文件 | `security/ir.model.access.csv` | 同（19.0 共 224 个） |
| `uom` | `uom/models/uom_uom.py:12/45/51/54/57/66/71` | `uom/models/uom_uom.py:18/20/35/39/40/41/42/44` |
| 估值 | `stock_account/models/stock_valuation_layer.py:16` | `stock_account/models/stock_move.py:24-53`、`product_value.py:17` |
| `procurement.group` | 存在 | 不存在；`stock/models/stock_reference.py` 为新增 |
| 包装 | `stock.quant.package`、`stock.package_level` | `stock/models/stock_package.py:18` |
| `stock.picking` | `stock_picking.py:599`（`date`） | `:595/599`（`scheduled_date`/`date_deadline`），`date` 无 |
| `stock.move` | `name` 有 | `name` 无；`description_picking:52` |
| 会计 | `account.fiscal.position.tax` 存在 | 不存在；`account.tax` 替代税字段 |
| `hr` | `hr_contract` 模块 + `hr.contract` | `hr.version`；模块并入 `hr` |
| `membership` | 模块在 | 模块与模型全无 |
| `web_editor` | 模块在 | 无；`html_builder` 新增 |
| Owl | `addons/web/static/lib/owl/owl.js` | 同文件，**sha256 相同** |
| `kanban` | `kanban_arch_parser.js:25/153` | `:8` 仅 `card` |
| `target='inline'` | `ir_actions.py` 1 处 | 0 处 |
| `type='json'` | 无弃用路径 | `odoo/http.py:815` |
| `authenticate` | `res_users.py:951` | `:784` |
| codemod | 2 个（`17.5-*`） | 9 个（`17.5-*` + `18.1`–`18.5`） |

可复现的测量命令见 `work/18to19/RESEARCH_SOURCES.md`。

## 附录 B · 待核清单

| 编号 | 待核内容 | 为什么没定论 |
|---|---|---|
| V1 | `mail.resend.*` 移除后，官方推荐的「重发失败通知」入口 | 需要按真实重发流程在 19.0 里定位调用点 |
| V2 | `account.journal.account_control_ids` 移除后的替代（是否 `account_fiscal_categories` 承担） | CE 与 EE 都在动，需要业务场景 |
| V3 | `stock.valuation.layer` 存量数据到 `stock.move.value` 的官方迁移脚本 | 19.0 树内没有 `migrations/`；可能只在 upgrade 服务侧 |
| V4 | `pos_preparation_display` 移除后是否有后继模块 | 移除名单确认，替代未确认 |
| V5 | `uom.category` 存量数据到 `relative_uom_id` 树的映射规则 | 需要按客户实际单位体系定 |
| V6 | `l10n_nl_reports_sbr*` 5 个模块的后继 | 本地化模块合并方向未逐一比对 |
| V7 | EE `hr_work_entry_*` 新族与旧 `*_contract` 族的字段级对应 | 需要 EE 侧的字段 diff 逐模块做 |
| V8 | `sale.order.option` 移除后「可选产品」功能的官方替代 | 可能迁到 `sale.order.template`，未证实 |
| V9 | `res.groups.privilege` 对 `ir.module.category` 的承继关系（是否仍需 category 记录） | 19.0 privilege 仍带 `category_id`，语义边界需确认 |

## 附录 C · 配套参考表索引

| 参考表 | 覆盖内容 | 对应章节 | 区 |
|---|---|---|---|
| `references/runtime-and-orm.md` | 包结构、内部导入、`@api.returns`、`Domain`、`_cr` 族、`read_group`、权限方法、`_read_group` 钩子签名 | 第 1、3 章 | CORE |
| `references/constraints-and-fields.md` | `_sql_constraints` → 表对象、字段属性、`precompute`/`compute_sudo` 实况 | 第 2 章 | CORE |
| `references/security-groups.md` | privilege 模型、字段对照、XML 配方、ACL 红线 | 第 4 章 | CORE |
| `references/uom-and-product.md` | uom 层级化、换算入口、包装与产品字段 | 第 8 章 | CE |
| `references/inventory-valuation.md` | 估值上移、`product.value`、`procurement.group`、包装与 picking/move 字段 | 第 9 章 | CE |
| `references/business-models.md` | 会计、人力、销售、会员、邮件、`res.partner` | 第 7、10–12 章 | CE（含 CORE：`res.partner`、`mail.resend`、`sms.resend`） |
| `references/views-frontend.md` | Owl 红线、`web_editor` 拆分、`kanban-box`、`target='inline'`、`t-esc` 实况 | 第 5 章 | CORE |
| `references/http-auth-binary.md` | 路由 `jsonrpc`、`authenticate`、外部 RPC、二进制/报表 | 第 6 章 | CORE |
| `references/modules-mapping.md` | CE 51 个移除模块 + EE 63 个移除模块、改名对照、症状索引 | 第 8–13 章、全篇 | CE+EE |
| `references/upgrade-code.md` | codemod 用法、19.0 真实脚本清单、必写数据迁移 | 第 14 章（跨区域） | CORE |

---

*本卷覆盖 18.0 → 19.0 的框架、约束、ORM、安全、单位、库存估值、会计、人力、销售/会员、前端、HTTP、EE 与 codemod。机器可读映射与扫描器见同目录 `odoo-migration/odoo-18-to-19-migration/`。*
