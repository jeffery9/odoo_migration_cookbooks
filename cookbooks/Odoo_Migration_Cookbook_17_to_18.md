# Odoo 18.0 迁移烹饪书（17.0 → 18.0）

> 单卷本。所有结论以本地源码为唯一依据：CE `/Volumes/ssd-1tb/_repos/odoo` 分支 `17.0`/`18.0`，EE `/Volumes/ssd-1tb/_repos/odoo-enterprise` 同分支。
> 标记约定：**CONFIRMED** = 已回源码逐行核实（附 `文件:行号`）；`[verify]` = 未定论，需在目标库复核。
> 本版为 2026-11-01 全量复盘重写版，推翻了上一版 6 条结论（见 0.4）。
> **编排**：全书按 **Core / CE / EE 三区域**排列（核心判据见 0.3），一条变更只写一次，跨区只留指针。

---

## 第 0 章 · 导言

### 0.1 一句话概括

17→18 的头号断裂**不是** `tree`→`list`（那只是最容易被发现的一条），而是 **`ir.property` 模型被删除、公司相关字段改为存在本表 jsonb 列**——这是一次存储层变更，凡是碰过 `company_dependent` 字段、写过 `env['ir.property']`、或依赖"属性表"做多公司配置的代码与数据，全部要过一遍。

第二梯队是四条"整族消失"：`name_get`（并被构建级测试主动检测）、`ir.cron` 的 `numbercall`/`doall`、`product.detailed_type`、以及 EE 的预算/合并报表/文档/证书四个子系统。

### 0.2 实测规模

口径：`_name` 声明式提取（正则要求 `_name` 前面不是标识符字符，避免把 `comodel_name='x'` 误当模型声明），模块按 `__manifest__.py` 路径提取。

| 指标 | 17.0 | 18.0 | 净变化 | 移除 / 新增 |
|---|---|---|---|---|
| CE 模型 | 1186 | 1318 | +132 | −36 / +168 |
| CE 模块 | 612 | 656 | +44 | −36 / +80 |
| EE 模型 | 762 | 884 | +122 | −50 / +172 |
| EE 模块 | 603 | 683 | +80 | −39 / +119 |
| CE+EE 去重模型 | 1897 | 2141 | +244 | — |

> **旧口径警告**：上一版本记录 1216/815/1951 等数字，是用 `_name *= *` 直接匹配得到的，会把 `comodel_name='account.account'`、`aa_name = 'aa.name'` 这类字符串当作模型声明，虚增约 30 个"模型"。上表为修正后口径。16→17 书的同类数字也已按此口径修正。

### 0.3 三区域读法：Core / CE / EE

全书按**改动归属**分三个区域，一条变更**只出现一次**，记在它所属的区域里：

| 区域 | 章节区间 | 章数 | 变更条目 | 先读理由 |
|---|---|---|---|---|
| 一 · Core（技术框架） | 1–6 | 6 | 25 | 装不上、跑不起来、写不出代码的问题先在这里（含 `base`/`web`/`mail`） |
| 二 · CE 应用 | 7–10 | 4 | 17 | 业务模型改名、合并与字段语义变化 |
| 三 · EE 应用 | 11–11 | 1 | 6 | 只在企业版发布的模块族 |

判据（按顺序，命中即止）：

1. **符号种类**——改的是包/导入/导出、运行环境下限、ORM·安全·视图·HTTP 引擎 API（方法、属性、装饰器、**字段参数**、视图类型、资产包）、`ir.*` 模型，还是 CLI/codemod？→ **Core**。
2. **基础设施模块**——改动落在 **`base` / `web`（含 `web_*`）/ `mail`** 上？→ **Core**。这三个是所有插件的公共底座（`res.partner`、`mail.thread`、`ir.cron`），住在 addons 目录里，但**不是应用**。
3. **仓库**——否则它就是业务模型或模块。18.0 里只有企业版仓库发布它？→ **EE**；否则 → **CE**。
4. **搬迁**——归属在 17.0→18.0 之间换过仓库或模块的，按**目标版本**归属记，并标 `[zone-moved]`（`mail.partner.device` → `res.device` 就是从 `mail` 搬进 `base`，两处都仍是 Core）。
5. **兜底**——仍拿不准 → **CE**。Core 是**受控名单**，不是「低层/重要」的同义词。

`变更条目` 的口径 = 该区域带编号的小节数（一小节一个主题）。跨区域的影响不重复正文，只用指针：`documents.folder` 并入 `documents.document` 是 EE 变更（§11.2），若 CE 侧自定义报表按旧模型取数，第二部分只给一行「跨区影响」。

### 0.4 十二条反例（本仓库旧结论 + 社区流传，逐条推翻）

| # | 流传说法 | 实际 | 证据 |
|---|---|---|---|
| 1 | "17→18 只是 `tree`→`list` 换名，框架很轻" | 存储层有 `ir.property` 移除，模型 API 有 `name_get`/`_name_search`/`user_has_groups` 三条移除 | `fields.py:774`、`models.py:1885`、`test_deprecation.py:31` |
| 2 | "`colors` 属性在 18.0 移除，改 `decoration-*`" | **不是 17→18 变更**。17.0 与 18.0 的 `colors=` 只出现在 `<progressbar colors='{json}'>`，与列表行着色无关；列表着色早已是 `decoration-*`（17.0 已有 520 处） | `crm_lead_views.xml:391`（两版同形） |
| 3 | "`fields_view_get()` 在 17→18 改名为 `get_views()`" | **不是 17→18 变更**。18.0 的 `odoo/models.py` 里没有 `def fields_view_get`，它早在 17.0 前就没了；两版残留都只在测试函数名里 | `18.0` 全树 3 处，皆为测试名 |
| 4 | "`kanban-box` 在 18.0 被移除，必须改 `card`" | **弃用而非移除**：仍能用，但安装/校验时打 warning 要求改 `card` | `ir_ui_view.py:1516-1517` |
| 5 | "`group_operator` 在 18.0 移除" | **弃用但自动兼容**：写入 `group_operator` 会映射到 `aggregator` 并发 `DeprecationWarning` | `fields.py:480-482` |
| 6 | "`check_access_rights` 在 18.0 移除，会 `AttributeError`" | **仍在**，只是标弃用：内部转调 `check_access`/`has_access` 并发 `DeprecationWarning` | `models.py:4503-4521` |
| 7 | "`mrp.document` 移除后改挂 `ir.attachment`，无搬迁" | **有搬迁**：并入 `product.document`，由 `mrp` 追加 `attached_on_mrp` 选择字段 | `mrp/models/product_document.py:10,13` |
| 8 | "Odoo 18 换掉了 OWL / 移除了 jQuery" | **OWL 运行时 17.0 与 18.0 逐字节相同**（同 SHA-256）；jQuery 仍在且行数一致，只是拆进独立 `web._assets_jquery` 包 | `owl.js` sha256 相同；`jquery.js` 10992 行两版一致 |
| 9 | "18.0 有 `models.Constraint` / `models.Index` 声明式约束" | **18.0 没有**（两版均 0 命中）；那是 18.1+ 的 saas 分支能力，17→18 不必改 | 全树 0 命中 |
| 10 | "`from odoo import Domain` 是 18 的新写法" | **18.0 没有**该导出（`odoo/__init__.py` 无此名）；属 18.1+ | `odoo/__init__.py` |
| 11 | "`column_invisible` 是 18.0 新要求" | **16/17/18 一直都有**（`VIEW_MODIFIERS` 元组自 17.0 即含它） | `ir_ui_view.py:34`（18.0）、`:37`（17.0） |
| 12 | "`attrs`/`states` 在 18.0 才被拒" | **17.0 就硬拒了**；18.0 只是沿用同一段校验 | `ir_ui_view.py:385-387`（18.0） |

### 0.5 推荐工作流

1. **先看数据形状**（第 1 章）：`ir.property` 是否有自定义 `company_dependent` 字段要迁？
2. **跑 codemod**（第 3.3 节）：`17.5-01-tree-to-list` 是 18.0 树里**唯一**真实 codemod。
3. **改 ORM API**（第 2 章）：`name_get` → `_compute_display_name`，`_name_search` → `_search_display_name`，权限三合一。
4. **按领域过一遍**（第 6–11 章）：邮件底座、产品、制造、会计、支付、EE 四大子系统。
5. **过静默失效清单**（12.3 节）——不报错但行为变了的那些，比报错的更贵。
6. **收尾**：`odoo-bin -u MODULE --test-tags /MODULE`，特别注意 `deprecation` 标签的测试会主动扫全注册表。

### 0.6 按爆炸半径排序（本次实测）

排序只看后果，不看区域。最后一列指出它属于哪个区域、哪一章，可直接跳到对应部分。

| # | 变更 | 类型 | 谁受影响 | 区 | 章 |
|---|---|---|---|---|---|
| 1 | `ir.property` 移除 → 公司相关字段存 jsonb | 存储层 + 数据迁移 | 所有用 `company_dependent` 的模块与多公司配置 | CORE | §1 |
| 2 | `<tree>` → `<list>`（视图类型枚举移除） | 硬断裂 | 所有自定义/继承视图、Studio 记录、`view_mode` | CORE | §3 |
| 3 | `name_get` 移除 + 构建级检测 | 硬断裂 + 测试拦截 | 所有覆写 `name_get` 的模块 | CORE | §2 |
| 4 | EE 预算整族重写（`crossovered.budget` → `budget.analytic`） | 整族重写 | EE 用户、预算报表定制 | EE | §11.1 |
| 5 | 产品类型重构（`detailed_type` 移除、`is_storable`、`type='combo'`） | 字段语义变更 | 产品/库存/销售/电商全部 | CE | §7 |
| 6 | `ir.cron` 调度字段重排（`numbercall`/`doall` 移除） | 硬断裂 | 所有带 cron 数据的模块（XML 与迁移脚本） | CORE | §5 |
| 7 | `_name_search` / `user_has_groups` / `_check_recursion` 移除 | 硬断裂（静默降级） | 名称搜索与权限定制的模块 | CORE | §2 |
| 8 | 会计模块合并（`account_lock`/`account_audit_trail` → `account`） | manifest 断裂 | `depends` 里写了这两个模块的 | CE | §9.4 |
| 9 | 5 个支付提供方模块移除 | manifest 断裂 | 用 Alipay/Ogone/PayU Latam/PayU Money/SIPS 的商户与定制 | CE | §10.1 |
| 10 | EE 文档 `documents.folder` → `documents.document(type='folder')` | 数据模型重写 | Documents 应用定制 | EE | §11.2 |

### 0.7 明确**不属于** 17→18 的项（照着改反而会改坏）

| 项 | 真实归属 | 为什么容易被误当成 18.0 |
|---|---|---|
| `colors=` → `decoration-*` | 早已完成（多版本前） | 两版都只有 `<progressbar colors='{json}'>`；列表着色一直是 `decoration-*` |
| `fields_view_get()` → `get_views()` | 17.0 之前 | 18.0 `odoo/models.py` 里根本没有这个方法 |
| `column_invisible` 新要求 | 16.0 起 | 17.0 的 `VIEW_MODIFIERS` 已含它 |
| `attrs` / `states` 被拒 | 16→17 | 18.0 沿用 17.0 的同一段校验 |
| `type='json'` → `jsonrpc` | 18.1+ | 18.0 `odoo/http.py:702` 仍写 `'json'` |
| `models.Constraint` / `models.Index` | 18.1+ | 17.0 与 18.0 全树都是 0 命中 |
| `from odoo import Domain` | 18.1+ | 18.0 `odoo/__init__.py` 无此导出 |
| ORM 包拆分（`odoo/orm/`） | 18→19 | 18.0 顶层目录与 17.0 几乎一致（只多 `_monkeypatches`） |
| OWL 3 / 组件重写 | 18→19 | `owl.js` 两版 sha256 相同 |

---

# 第一部分 · 内核与技术框架（Core）

> **本部分收录**：`odoo/` 内核与框架级 API，以及 **`base`/`web`/`mail` 三个基础设施模块**——存储层、ORM、视图/前端引擎、`ir.*` 模型、消息底座。一句话判据：**改了它，任何插件都可能写不出能跑的代码**。分区判据见 §0.3。

---

## 第 1 章 · 存储层：`ir.property` 消失，公司相关字段改存 jsonb

### 1.1 `ir.property` 模型被整个删除 — CONFIRMED

```
17.0  odoo/addons/base/models/ir_property.py:38
      _name = 'ir.property'
```

18.0 全树 `ir.property` **0 命中**（17.0 是 77 处、35 个文件）。不是改名，是删除。

### 1.2 新存储形态：本表 jsonb 列，以公司 id 为键 — CONFIRMED

```
18.0  odoo/fields.py:178-183（docstring）
      :param bool company_dependent: ...
      The value is stored on the model table as jsonb dict with the company id as the key.
      The field's default values stored in model ir.default are used as fallbacks for
      unspecified values in the jsonb dict.

18.0  odoo/fields.py:774
      return ('jsonb', 'jsonb') if self.company_dependent or self.translate else self._column_type
```

字段初始化时被强制约束（`18.0 odoo/fields.py:461-471`）：

| 约束 | 行为 |
|---|---|
| `required=True` | 告警并忽略（company_dependent 不能 required） |
| `translate=True` | 告警并忽略 |
| 类型不在 `COMPANY_DEPENDENT_FIELDS` | 告警 |
| `copy` | 强制 `False` |
| `index` | 默认 `'btree_not_null'` |
| `prefetch` | 默认 `'company_dependent'` |
| `_depends_context` | 自动加 `('company',)` |

默认值回退走 `ir.default`：

```
18.0  odoo/fields.py:785-792
      def get_company_dependent_fallback(self, records):
          fallback = records.env['ir.default'].with_user(SUPERUSER_ID) \
              .with_company(records.env.company) \
              ._get_model_defaults(records._name).get(self.name)
```

### 1.3 迁移动作

**代码侧**（多数模块零改动，但要对一遍）：

| 17.0 写法 | 18.0 处理 |
|---|---|
| `field = fields.Char(company_dependent=True)` | 不用改，自动切 jsonb 存储 |
| `env['ir.property'].get(name, model)` | 直接读字段；或 `field.get_company_dependent_fallback(records)` 取默认 |
| `env['ir.property'].search([...])` | 改读模型字段，`company_dependent` 字段已按公司过滤 |
| `company_dependent=True, required=True` | 必须二选一：要么去掉 required，要么改普通字段 + 业务校验 |
| 自定义 `ir.property` 报表/导出 | 改为按模型字段读取 |

**数据侧（必须做）**：`ir_property` 表的数据要按公司拆进各模型表的 jsonb 列。这一步不能靠模块升级脚本自动完成，须在 `migrations/18.0/pre-*.py` 里用 SQL 搬：

```python
# migrations/18.0/pre-migrate_property_to_jsonb.py（示意）
def migrate(cr, version):
    # 1) 先按 (model, field, company) 聚合旧值
    cr.execute("""
        SELECT res_id, name, company_id, value_text, value_integer, value_float, value_reference, value_datetime
          FROM ir_property
         WHERE res_id IS NOT NULL
    """)
    # 2) 逐字段 UPDATE 目标表 SET <field> = jsonb_set(coalesce(<field>,'{}'), '{<company>}', <value>)
    # 3) 校验行数一致后再 DROP TABLE ir_property
```

顺序上先备份 `ir_property` 全表（`CREATE TABLE ir_property_backup AS SELECT * FROM ir_property`），否则一旦升级失败无法回退。

### 1.4 兼容面提示

- `ir.default` **仍然存在**，仍是 company_dependent 的默认值来源，别一起删。
- `ir.property` 的 ACL、菜单、视图在 18.0 里也一并没了；自定义模块若引用了它的 XML ID，`env.ref` 会抛 `ValueError`。

---

## 第 2 章 · ORM 与模型 API

### 2.1 `name_get()` 被移除，且**构建级测试会主动抓它** — CONFIRMED

```
17.0  odoo/models.py:1694   def name_get(self):
18.0  odoo/models.py        无 def name_get（全树仅剩测试与一行注释）
```

比"移除"更狠的是 18.0 新增了一个**弃用扫描测试**：

```
18.0  odoo/addons/base/tests/test_deprecation.py:31-37
      def test_name_get(self):
          for model_name, Model in self.registry.items():
              if not hasattr(Model, 'name_get'):
                  continue
              module = inspect.getmodule(Model.name_get)
              self.fail(f"Deprecated name_get method found on {model_name} in {module.__name__}, "
                        f"you should override `_compute_display_name` instead")
```

只要注册表里**任何一个模型**还带 `name_get`，`--test-tags /base:TestModelDeprecations` 就红。这是"移除 + 主动巡检"的组合，别指望它沉默。

迁移写法：

```python
# 17.0
def name_get(self):
    return [(r.id, f"{r.code} - {r.name}") for r in self]

# 18.0
@api.depends('code', 'name')
def _compute_display_name(self):
    for rec in self:
        rec.display_name = f"{rec.code} - {rec.name}"
```

### 2.2 同一测试还抓四个已删属性 — CONFIRMED

```
18.0  odoo/addons/base/tests/test_deprecation.py:7-12
      DEPRECATED_MODEL_ATTRIBUTES = ['view_init', '_needaction', '_sql', '_execute_sql']
```

`getattr(Model, attr)` 拿得到就 `self.fail`。这四个在 17.0 就已边缘化，18.0 用测试把它们钉死。

### 2.3 `_name_search` 移除 → `_search_display_name` — CONFIRMED

```
17.0  odoo/models.py:1773   def _name_search(self, name, domain=None, operator='ilike', limit=None, order=None)
18.0  odoo/models.py:1823   def _search_display_name(self, operator, value)
18.0  odoo/models.py:1885   def name_search(self, name='', args=None, operator='ilike', limit=100)
```

**18.0 的 `name_search` 不再回落到 `_name_search`**，而是直接对 `display_name` 建域搜索：

```
18.0  odoo/models.py:1911-1913
      domain = expression.AND([[('display_name', operator, name)], args or []])
      records = self.search_fetch(domain, ['display_name'], limit=limit)
      return [(record.id, record.display_name) for record in records.sudo()]
```

这是**静默失效**的典型：模块里留着 `def _name_search` 不会报错，只是永远不被调用，客户端的联想搜索行为悄悄退化。

迁移：

```python
# 17.0
def _name_search(self, name, domain=None, operator='ilike', limit=None, order=None):
    domain = domain or []
    if name:
        domain = [('code', operator, name)] + domain
    return self._search(domain, limit=limit, order=order)

# 18.0
def _search_display_name(self, operator, value):
    return [('code', operator, value)]
```

### 2.4 权限 API 三合一（含"弃用≠移除"的精确边界）— CONFIRMED

| 17.0 | 18.0 | 状态 |
|---|---|---|
| `check_access_rights(op, raise_exception=True)` | `check_access(op)` / `has_access(op)` | **仍存在但弃用**，转调新 API 并发 `DeprecationWarning`（`models.py:4503-4521`） |
| `check_access_rule(op)` | `check_access(op)` | 仍存在（`:4520`），规则校验已并入 `check_access` |
| `_filter_access_rules(domain)` | `_filtered_access(operation, domain)` | 改名 |
| `user_has_groups(groups)` | `env.user.has_group(xml_id)` / `has_groups(spec)` | **移除**（17.0 `models.py:1559` → 18.0 无；新 API 在 `res_users.py:1159,1191`） |

```
18.0  odoo/models.py:4442   def check_access(self, operation: str) -> None
18.0  odoo/models.py:4459   def has_access(self, operation: str) -> bool
```

注意 `check_access_rights` 的**语义变化**：它内部改成 `self.browse().check_access(...)`——即从"模型级"变成"记录集级（空集）"，在 `raise_exception=False` 时返回 `has_access` 的布尔值。逻辑上等价，但如果你依赖它只看 `ir.model.access`、不触发记录规则，行为会变。

### 2.5 `_check_recursion` → `_has_cycle` — CONFIRMED

```
17.0  odoo/models.py:5657   def _check_recursion(self, parent=None)
18.0  odoo/models.py:6012   def _has_cycle(self, field_name=None) -> bool
```

两者都是私有方法。18.0 版返回 `bool`（有环 = True），17.0 版行为相反（无环返回 True 用于 `@api.constrains`）。**签名与返回值语义都变了**，不能只改名。

### 2.6 `group_operator` → `aggregator`（弃用但兼容）— CONFIRMED

```
18.0  odoo/fields.py:326   aggregator = None   # operator for aggregating values
18.0  odoo/fields.py:480-482
      if 'group_operator' in attrs:
          warnings.warn("Since Odoo 18, 'group_operator' is deprecated, use 'aggregator' instead",
                        DeprecationWarning, 2)
          attrs['aggregator'] = attrs.pop('group_operator')
```

所以：改成 `aggregator` 是**该做**的事（否则 `--dev=all` 下满屏 warning），但不改也不会坏。上一版把它写成"CONFIRMED 移除"，过重了。

### 2.7 域运算符 `inselect` 移除 — CONFIRMED

```
17.0: 30 处   →   18.0: 0 处
```

`('field', 'inselect', query)` / `'not inselect'` 在 18.0 完全不存在。改用 `'in'` + `Query` 或 `SQL(...)` 对象。带 `inselect` 的 domain 在 18.0 会抛 `ValueError: Invalid domain term`。

### 2.8 多记录 `copy()` 与 related 搜索

- `copy()` / `copy_data()` 在 18.0 支持对记录集调用（17.0 需单记录循环）。属**能力增强**，旧写法仍可用。
- 对非存储 related 字段做搜索，18.0 由"警告后忽略"改为**抛错**，须覆写 `search_fetch`/`_search_*`。`[verify]`——本条未逐行取证，实施时以 `--dev=all` 实测为准。

---

## 第 3 章 · 视图层：`tree` → `list`（头号硬断裂）

### 3.1 类型枚举里 `tree` 被删掉 — CONFIRMED

17.0 的 `ir.ui.view.type` 仍含 `tree`：

```
17.0  odoo/addons/base/models/ir_ui_view.py:163
      type = fields.Selection([('tree', 'Tree'), ...])
```

18.0 改成：

```
18.0  odoo/addons/base/models/ir_ui_view.py:153-161
      type = fields.Selection([('list', 'List'),
                               ('form', 'Form'),
                               ('graph', 'Graph'), ...])
```

**关键机制**：视图类型不是显式传的，而是从 arch 根标签推导：

```
18.0  odoo/addons/base/models/ir_ui_view.py:506
      values['type'] = etree.fromstring(values.get('arch') or values.get('arch_base')).tag
```

所以 `<tree>...</tree>` 的 arch 会推出 `type='tree'`，而这个值已不在 Selection 内 → **写入即报 `ValueError: Wrong value for ir.ui.view.type: 'tree'`**。

18.0 全树 `<tree` 在 XML 里 **0 命中**（17.0 是 3000+ 处），说明官方自己完成了全量迁移。

### 3.2 必须一起改的五处

| 位置 | 17.0 | 18.0 | 漏改后果 |
|---|---|---|---|
| arch 根标签 | `<tree>` | `<list>` | 安装即 `ValueError` |
| `view_mode`（XML 字段值与 Python 字典值） | `tree,form` | `list,form` | **静默失效**：找不到 list 视图时回退默认，你的自定义列表视图被忽略 |
| `ir.actions.act_window.view_mode` 默认值 | `'tree,form'`（17.0 `ir_actions.py:280`） | `'list,form'`（18.0 `:312`） | 同上 |
| XPath | `//tree/field` | `//list/field` | 继承视图匹配不到 → 改动悄悄不生效 |
| 视图引用 | `tree_view_ref` | `list_view_ref` | 取不到视图，回退默认 |
| `<field mode="tree">`（o2m 内嵌） | `mode="tree"` | `mode="list"` | 内嵌列表用默认渲染 |

`view_mode` 这一条特别阴：18.0 的 `_check_view_mode`（`ir_actions.py:294-300`）只校验重复与空格，**不校验取值合法性**，所以 `tree` 不报错，只是解析不出视图。

### 3.3 codemod：`17.5-01-tree-to-list` 覆盖什么 — CONFIRMED

18.0 树里 `odoo/upgrade_code/` 只有两个文件：

```
18.0  odoo/upgrade_code/17.5-00-example.py      ← 模板示例，非真实 codemod
18.0  odoo/upgrade_code/17.5-01-tree-to-list.py ← 唯一对 17→18 生效的脚本
```

该脚本（`17.5-01-tree-to-list.py`）覆盖 11 类模式：

- XML 根标签 `<tree>` / `</tree>` / `/>`（含 `,tree` 形式）
- `<field name="view_mode">tree,form</field>`、`name="binding_view_types"`
- `<xpath expr="//tree/...">`
- `tree_view_ref` → `list_view_ref`
- `mode="tree"` → `mode="list"`
- XML 与 JS 里的 `view_mode` 字符串、`'views': {'tree': ...}`
- `'tree view'` / `'Tree View'` 文案、`env.ref('..._tree')`

**缺口（必须手工）**：

| 缺口 | 例子 | 为什么 codemod 不管 |
|---|---|---|
| Python 里 `{'type': 'tree'}` 字典 | `env['ir.ui.view'].create({'type': 'tree', ...})` | 只匹配 `views` 键与 `mode=`，不管 `type=` |
| 数据库存量视图 | Studio 改过的、`ir.ui.view` 表里 `type='tree'` 的行 | codemod 只改源码文件，不碰 DB |
| 自定义 SQL / 报表 | `SELECT ... FROM ir_ui_view WHERE type='tree'` | 同上 |
| `ir.model.data` 名含 tree 的 XML ID 引用 | 脚本刻意跳过，避免误改名 | 需人眼判断 |

存量 DB 行的迁移属于数据迁移，写在 `migrations/18.0/pre-*.py`；OpenUpgrade 有对应脚本，但**自定义 Studio 视图要单独核对**。

### 3.4 两个容易误判的"残留 tree"

- **`odoo/tests/form.py` 内部键名仍是 `'tree'`**（`:130` 注释、`:262` 返回值字典）。`Form` 辅助器的 `f._view['tree']` 不是视图类型，是内部命名，别跟着改。
- **`hr_timesheet/models/project_task.py:170`** 在 18.0 仍在判 `view[1] not in ['tree', 'kanban', 'form']`——这是官方自己漏改的死条件（永远为真）。看到它不代表 `tree` 还是合法类型。

### 3.5 `kanban-box` → `card`（弃用，不是移除）— CONFIRMED

```
18.0  odoo/addons/base/models/ir_ui_view.py:1516-1517
      if node.xpath("//t[@t-name='kanban-box']"):
          _logger.warning("'kanban-box' is deprecated, define a 'card' template instead")
```

- 仍然可用，只打 warning。
- 官方自己把 174 处压到 2 处（那 2 处就是这段检测代码）。
- 迁移动作：`<t t-name="kanban-box">` → `<t t-name="card">`。属"该改但不阻塞"的一类。

---

## 第 4 章 · 前端与资源

### 4.1 `html_editor` 成为独立模块 — CONFIRMED

```
18.0  addons/html_editor/__manifest__.py
      'name': "HTML Editor" ... 'depends': ['base', 'bus', 'web'], 'auto_install': True
18.0  addons/web_editor/__manifest__.py:12
      'depends': ['bus', 'web', 'html_editor'],
```

17.0 没有 `html_editor` 模块。18.0 把富文本编辑器抽成"可扩展组件 + 插件系统"，`web_editor` 反而依赖它。自定义编辑器插件（原 `wysiwyg` 体系）要迁到新插件 API；只调 `HtmlField` 的业务代码不受影响。

### 4.2 资源包新增三个键 — CONFIRMED

| 18.0 新键 | 说明 |
|---|---|
| `web.assets_jquery` | jQuery 从核心包拆出独立 bundle |
| `web.assets_backend_lazy` | 后端懒加载包 |
| `web.assets_backend_lazy_dark` | 暗色模式的懒加载包 |

17.0 只有 `web.assets_backend` / `web.assets_frontend*` 等。自定义模块若往 `assets_backend` 塞重型 JS，建议改挂 `assets_backend_lazy`。

### 4.3 OWL 运行时**没有**变化 — CONFIRMED（重要红线）

```
17.0  addons/web/static/lib/owl/owl.js  sha256 = 284adc93a9d044e338897b73e1e57250829f1dce4fb97842bb59b28b5c4d4b4e
18.0  addons/web/static/lib/owl/owl.js  sha256 = 284adc93a9d044e338897b73e1e57250829f1dce4fb97842bb59b28b5c4d4b4e
```

逐字节相同。同理 `jquery.js` 两版都是 10992 行。所以：

- "Odoo 18 升级了 OWL 导致前端全崩"——**不成立**
- "Odoo 18 移除了 jQuery"——**不成立**（只是拆包）
- OWL 3 / ORM 包拆分属 18→19，别提前改

---

## 第 5 章 · 调度层：`ir.cron` 字段重排

> 本章原属「制造、库存与调度」章的一节。但 `ir.cron` 是 `base` 里的框架模型，受影响的也不只是制造——所有写 `numbercall`/`doall` 的模块都要迁数据，所以按判据第 1、2 条归 Core。

### 5.1 `ir.cron` 调度字段重排（重灾区）— CONFIRMED

| 17.0 | 18.0 |
|---|---|
| `numbercall`（Integer） | **移除** → `remaining`（Integer）+ `done`（Integer） |
| `doall`（Boolean） | **移除** → `remaining` 语义化 |
| `past_nextcall`（Datetime） | **移除** |
| — | `deactivate`（Boolean）、`failure_count`、`first_failure_date`、`timed_out_counter` 新增 |

任何写 `numbercall` 的 cron XML 在 18.0 安装时即报错（字段不存在）。数据迁移：`numbercall = -1` → `remaining = -1`；`numbercall = N` → `remaining = N`。

---

## 第 6 章 · 框架数据模型：`mail` 与 `base`

> 本章四条全落在 **`mail` / `base`** 上。它们住在 addons 目录里，却是**基础设施模块**：每个业务模型都继承 `mail.thread`，`res.device` 与 `mail.push` 是所有消息推送的落点，改这里等于改所有插件的底座，所以按 §0.3 判据第 2 条归 **Core**，不归 CE。

### 6.1 `mail.partner.device` → `res.device`（从 mail 迁到 base）— CONFIRMED

```
17.0  addons/mail/models/partner_devices.py:17   _name = 'mail.partner.device'
18.0  odoo/addons/base/models/res_device.py:176  _name = "res.device"
18.0  odoo/addons/base/models/res_device.py:16   _name = "res.device.log"
18.0  odoo/addons/base/models/res_users.py:388   device_ids = fields.One2many('res.device', 'user_id', ...)
```

设备（推送用的浏览器/手机注册）从 `mail` 提到 `base`，并多了一张 `res.device.log`（登录设备历史）。自定义推送模块要改模型名与模块依赖（`base` 而非 `mail`）。

### 6.2 `mail.notification.web.push` → `mail.push` — CONFIRMED

```
17.0  addons/mail/models/web_push.py:14      _name = 'mail.notification.web.push'
18.0  addons/mail/models/mail_push.py:15     _name = 'mail.push'
```

### 6.3 `mail.shortcode` 彻底移除 — CONFIRMED

17.0: 4 处 → 18.0: **0 处**（全树，含 `.py` 与 `.xml`）。SMS 营销的快捷短语功能随之消失，无同名替代模型。自定义短信模板若用 `shortcode` 占位，需改成普通字段。

### 6.4 `mail.message.description` 移除

17.0 有 `description`（Char）→ 18.0 无。属低频字段，但报表/导出若引用会断。

---

---

# 第二部分 · CE 应用（Community addons）

> **本部分收录**：社区版**业务插件**的模型、字段与工作流断裂，按依赖顺序排列（产品 → 制造库存 → 会计 → 支付）。框架级 API 与 `base`/`web`/`mail` 不在此列，见第一部分。

---

## 第 7 章 · 产品与组合

### 7.1 `detailed_type` 被删除 — CONFIRMED

```
17.0  addons/product/models/product_template.py:50-59
      detailed_type = fields.Selection([('consu', 'Consumable'), ('service', 'Service')], ...)
      type = fields.Selection([('consu', ...), ('service', ...)], compute='_compute_type', store=True, ...)
18.0  addons/product/models/product_template.py
      detailed_type: 0 命中（全树）
```

17.0 里 `type` 是 `detailed_type` 的计算镜像（storable 值由 `stock` 追加），18.0 把两者合成一个新枚举：

```
18.0  addons/product/models/product_template.py:59-71
      type = fields.Selection(string="Product Type",
          selection=[('consu', "Goods"), ('service', "Service"), ('combo', "Combo")],
          required=True, default='consu')
      combo_ids = fields.Many2many(string="Combo Choices", comodel_name='product.combo', check_company=True)
```

注意 18.0 的 `consu` 显示名从 "Consumable" 变成 **"Goods"**（语义扩了），并且**不再有 `'product'` 这个值**。

### 7.2 "是否可库存"改用 `is_storable`（在 `stock`，不在 `product`）— CONFIRMED

```
18.0  addons/stock/models/product.py:714   is_storable = fields.Boolean(...)
```

所以：

- 判断可库存：`product.is_storable`（17.0 写法 `detailed_type == 'product'` 在 18.0 恒为 False → **静默失效**）
- 装了 `stock` 才有该字段；纯 `product` 环境下访问会 `AttributeError`
- `sale.order.line` / `purchase.order.line` / `stock.move` 上有 `is_storable` 的 related 镜像（`sale_stock/models/sale_order_line.py:28` 等）

### 7.3 `pos.combo` → `product.combo`（POS 专属上移到核心）— CONFIRMED

```
17.0  addons/point_of_sale/models/pos_combo.py:19        _name = "pos.combo"
17.0  addons/point_of_sale/models/pos_combo_line.py:5    _name = "pos.combo.line"
18.0  addons/product/models/product_combo.py:8           _name = 'product.combo'
18.0  addons/product/models/product_combo_item.py:8      _name = 'product.combo.item'
18.0  addons/point_of_sale/models/product_combo.py:6     _name = 'product.combo'  + _inherit ['product.combo','pos.load.mixin']
```

数据要从 `pos_combo` / `pos_combo_line` 表迁到 `product_combo` / `product_combo_item`，并给 `product.template.type` 补 `'combo'`。销售侧同时新增 `sale.order.line.combo_item_id` / `selected_combo_items` / `linked_line_id` 等字段。

### 7.4 `priority` → `is_favorite` — CONFIRMED

```
17.0  addons/product/models/product_template.py:148   priority = fields.Selection([('0','Normal'),('1','Favorite')])
18.0  addons/product/models/product_template.py:174   is_favorite = fields.Boolean(string="Favorite")
```

类型从 Selection 变 Boolean。域里 `('priority','=','1')` 在 18.0 会因字段不存在而报错；Python 里 `if p.priority == '1'` 直接 `AttributeError`。数据迁移：`priority='1'` → `is_favorite=True`。

---

## 第 8 章 · 制造与库存

> 原「制造、库存与调度」章里的 `ir.cron` 调度字段重排已移到 §5（框架模型，不属制造业务）。

### 8.1 `mrp.document` 并入 `product.document` — CONFIRMED（推翻"无搬迁"说法）

```
17.0  addons/mrp/models/mrp_document.py:11   _name = 'mrp.document'   （_inherits ir.attachment）
18.0  addons/product/models/product_document.py:8   _name = 'product.document'
18.0  addons/mrp/models/product_document.py:10,13
      def _default_attached_on_mrp(self): ...
      attached_on_mrp = fields.Selection(...)
```

即：18.0 用 `product.document` + `attached_on_mrp ∈ {hidden, bom, ...}` 表达"这份文档挂在 BOM 还是产品上"。数据要按 `_inherits` 的 `ir_attachment_id` 关系搬，并补 `attached_on_mrp` 值。

### 8.2 `stock.assign.serial` 向导移除 — CONFIRMED

```
17.0  addons/stock/wizard/stock_assign_serial_numbers.py:9   _name = 'stock.assign.serial'
18.0  文件与模型均无（仅 i18n .po 残留旧字段名）
```

18.0 的序列号录入改在 `stock.move.line` 的明细里直接填（`lot_name` / `lot_id`），无向导。自定义"批量分配序列号"按钮要重写。

> 冷知识：18.0 自己的 `addons/mrp/tests/test_performance.py:96` 仍在 `self.env['stock.assign.serial']`——官方漏改的测试，不代表模型还在。

### 8.3 `stock.move` 字段变更 — CONFIRMED

移除：`product_type`（related Selection）、`show_reserved`（Boolean）。
新增：`is_storable`、`location_final_id`、`never_product_template_attribute_value_ids`。

`product_uom` 在 18.0 **没有**改成 `product_uom_id`（仍是 `stock_move.py:68` 的 `product_uom`）——这一改名属 19.0，别提前改。

---

## 第 9 章 · 会计

### 9.1 `account.move` 字段重排（含一处语义反转）— CONFIRMED

| 17.0 | 18.0 | 性质 |
|---|---|---|
| `to_check`（Boolean） | `checked`（Boolean） | **语义反转**：`to_check=True` ≈ `checked=False` |
| `made_sequence_hole` | `made_sequence_gap` | 改名 |
| `payment_id`（Many2one） | `origin_payment_id` / `matched_payment_ids` / `reconciled_payment_ids` | 一拆三 |
| `reversal_move_id`（One2many） | `reversal_move_ids` | 改名（单数→复数） |
| `send_and_print_values`（Json） | `sending_data`（Json） | 改名 |
| `string_to_hash` | — | 移除（发票哈希改走 `secured` + 审计轨迹） |
| — | `secured`、`audit_trail_message_ids`、`move_sent_values`、`status_in_payment`、`invoice_currency_rate`、`expected_currency_rate` | 新增 |

`to_check` → `checked` 是最容易写错的一条：直接改名换字段，**逻辑必须取反**。

```python
# 17.0
invoices.filtered(lambda m: m.to_check)
# 18.0
invoices.filtered(lambda m: not m.checked)
```

### 9.2 `account.move.line` 的税务内部字段被清掉 — CONFIRMED

移除：`blocked`、`compute_all_tax`（Binary）、`compute_all_tax_dirty`、`tax_key`（Binary）。
新增：`is_imported`、`account_code`、`account_name`、`product_category_id`、`journal_group_id`、`today`。

`compute_all_tax` 是 17.0 缓存税额明细的内部 Binary 字段，18.0 换成实时计算。任何读它做报表的定制都会断。

### 9.3 伙伴对账状态字段移除 — CONFIRMED

```
has_unreconciled_entries        17.0: 6 处 → 18.0: 0
last_time_entries_checked       17.0: 6 处 → 18.0: 0
```

改用 `account.move.line` 上 `('reconciled','=',False)` 聚合。注意旧字段是**缓存值**（有延迟），新做法是实时计算，报表性能要重新评估。

### 9.4 两个模块并入 `account`（manifest 断裂）— CONFIRMED

`account_lock`（不可逆锁账）与 `account_audit_trail`（审计轨迹）在 18.0 **不再是独立模块**，逻辑并入 `account`：

```
18.0  addons/account/models/account_lock_exception.py   ← 原 account_lock 的模型
18.0  addons/account/models/company.py                  ← SOFT_LOCK_DATE_FIELDS
18.0  addons/account/models/ir_ui_menu.py
```

迁移：`depends: ['account_lock']` / `['account_audit_trail']` 全部删掉（`account` 已是依赖）。`account.lock.exception` 模型仍在，只是换了模块归属。

### 9.5 `account.unreconcile` 向导移除 — CONFIRMED

17.0: 1 处定义 → 18.0: 0。撤销核销改走 `account.move` / `account.move.line` 上的 reset 方法，无同名模型可平替。自定义按钮若 `return {'res_model': 'account.unreconcile', ...}`，点击即 500。

---

## 第 10 章 · 支付与模块合并

### 10.1 五个支付提供方模块被移除 — CONFIRMED

| 17.0 有 | 18.0 |
|---|---|
| `payment_alipay` | 移除 |
| `payment_ogone` | 移除 |
| `payment_payulatam` | 移除 |
| `payment_payumoney` | 移除 |
| `payment_sips` | 移除 |
| — | `payment_nuvei` 新增 |

18.0 剩下的提供方：`adyen / aps / asiapay / authorize / buckaroo / custom / demo / flutterwave / mollie / nuvei / paypal / razorpay / stripe / worldline / xendit`。

对国内用户最直接的影响是 **Alipay 不再随 CE 发行**：要么留在 17.0，要么自建 `payment_custom` 子类。

### 10.2 `payment.provider` 的 9 个 `show_*` 字段全移除 — CONFIRMED

`show_credentials_page`、`show_allow_tokenization`、`show_allow_express_checkout`、`show_auth_msg`、`show_cancel_msg`、`show_done_msg`、`show_pending_msg`、`show_pre_msg`、`require_currency` —— 18.0 全无（字段数 42 → 33）。可见性改由视图层按 `state` / `payment_method_ids` 条件控制。自定义 provider 模块里覆写这些字段的地方要删。

### 10.3 `payment.transaction` 的 `callback_*` 全移除 — CONFIRMED

`callback_hash`、`callback_is_done`、`callback_method`、`callback_model_id`、`callback_res_id` —— 18.0 无。旧的"支付完成回调到指定模型记录"机制被移除，改由各 provider 自己实现 `_process_notification_data` 后的业务挂钩。

### 10.4 三个 product_configurator 模块并入宿主 — CONFIRMED

| 17.0 模块 | 18.0 去向 | 证据 |
|---|---|---|
| `sale_product_configurator` | 并入 `sale` | `18.0 addons/sale/controllers/product_configurator.py`、`static/src/js/product_configurator_dialog/` |
| `pos_sale_product_configurator` | 并入 `pos_sale` | `pos_sale/` 下无独立模块 |
| `website_sale_product_configurator` | 并入 `website_sale` | 模块集 diff 中已移除 |

`depends` 里的这三项要删；代码不用改（模型与 JS 都在）。

### 10.5 测试模块合并（不是业务变更）

`test_impex` / `test_xlsx_export` / `test_base_import` → 合并为新的 `test_import_export`。`export.group_operator` 等"模型消失"其实是**测试夹具模型**消失，不是业务模型——别写进迁移清单。

---

---

# 第三部分 · EE 应用（Enterprise modules）

> **本部分收录**：只在企业版仓库中发布的模块族。CE 侧不受影响；EE 在**同名 CE 模型**上加字段这类改动，所有权仍按定义处算（记在第二部分），第三部分只留跨区指针。

---

## 第 11 章 · EE 专属断裂

### 11.1 预算整族重写（EE 头号断裂）— CONFIRMED

```
17.0  account_budget/models/account_budget.py:16   _name = "account.budget.post"
17.0  account_budget/models/account_budget.py:35   _name = "crossovered.budget"
17.0  account_budget/models/account_budget.py:71   _name = "crossovered.budget.lines"

18.0  account_budget/models/budget_analytic.py:10       _name = "budget.analytic"
18.0  account_budget/models/budget_line.py:10           _name = 'budget.line'
18.0  account_budget/reports/budget_report.py:7         _name = 'budget.report'
18.0  account_budget/wizards/budget_split_wizard.py:11  _name = 'budget.split.wizard'
18.0  account_budget/models/analytic_plan_fields_mixin.py
```

语义变了：旧模型按**会计科目跨期**对比理论/实际金额；新模型挂在**分析计划**上（`analytic_plan_fields_mixin`），是"分析账户预算"。字段不是一一映射，需重新设计预算结构，并把历史预算转成基线（`budget.analytic` 支持 `parent_id` 修订链）。

> 判断模型存在性只看 `*.py`。18.0 的 `account_budget/i18n/*.po` 里仍有 `crossovered_budget` 字样，那是没重生成的翻译文件。

### 11.2 `documents.folder` 并入 `documents.document` — CONFIRMED

```
17.0  documents/models/documents_folder.py:9    _name = 'documents.folder'
18.0  无 documents.folder
18.0  documents/models/documents_document.py:87
      type = fields.Selection([('url','URL'), ('binary','File'), ('folder','Folder')], ...)
18.0  documents/models/documents_document.py:131-134
      folder_id = fields.Many2one('documents.document', ...)
      children_ids = fields.One2many('documents.document', 'folder_id')
```

文件夹从独立模型降级为 `documents.document` 的一种 `type`，自引用 `folder_id` 建树。**所有 `documents.folder` 的权限行、菜单、报表都要改**。

同时移除：`documents.workflow.rule`、`documents.workflow.action`、`documents.share`、`documents.facet`、`documents.shared.spreadsheet`；新增 `documents.access`（`documents_access.py:7`，按文档+伙伴授 viewer/editor 角色，带 `expiration_date`）。

### 11.3 `account_consolidation` 整模块移除 — CONFIRMED

17.0 的 `consolidation.chart/account/group/journal/journal.line/period/period.composition/rate/company_period/trial.balance.report.handler` 共 10 个模型 → 18.0 全无（`account_consolidation` 模块整个不在模块集中）。合并报表用户需评估替代方案。

### 11.4 `sale_ebay` 整模块移除 — CONFIRMED

`ebay.category / item.condition / link.listing / policy / site` → 18.0 全无。

### 11.5 各国证书模型统一到 `certificate` 模块 — CONFIRMED

```
18.0  addons/certificate/__manifest__.py     depends ['base_setup'], category Hidden/Tools
18.0  addons/certificate/models/certificate.py:21   _name = 'certificate.certificate'
18.0  addons/certificate/models/key.py
```

17.0 各本地化模块自建的证书模型（`l10n_es_edi.certificate`、EE 的 `l10n_es_edi_facturae.certificate`、`l10n_cl.certificate`、`l10n_ec_edi.certificate`、`l10n_it_edi.certificate`、`l10n_mx_edi.certificate`、`l10n_pe_edi.certificate`）在 18.0 统一为 `certificate.certificate`。自定义证书读取/上传逻辑要改。

### 11.6 EE 其余整模块移除

`account_bacs` / `account_sepa` / `hr_payroll_account_sepa`（SEPA 迁走）、`hr_payroll.advice*` 与 `hr.salary.attachment.*`（工资条附件重构）、`data_merge`、`account_taxcloud` 全家、`l10n_br_edi_services` 等一批本地化服务模块。

---

---

# 跨区域 · 迁移作业

> 清单不按区域拆：一次真实迁移必然同时穿过 Core、CE、EE 三段。读完三部分再来执行这一章。

---

## 第 12 章 · 迁移实战清单

### 12.1 grep 速查

```
<tree                          → <list（含 </tree>、/> 自闭合）
view_mode.*tree                → view_mode.*list（XML 字段值也要改）
tree_view_ref                  → list_view_ref
//tree                         → //list（XPath）
mode="tree"                    → mode="list"
'type': 'tree'                 → 'type': 'list'（codemod 不管，手工）
kanban-box                     → card（弃用警告，可延后）
def name_get                   → @api.depends(...) def _compute_display_name
def _name_search               → def _search_display_name
user_has_groups(               → env.user.has_group( / has_groups(
check_access_rights(           → check_access( / has_access(
_filter_access_rules           → _filtered_access
_check_recursion               → _has_cycle（注意返回值语义反向）
group_operator=                → aggregator=
detailed_type                  → type + is_storable
priority.*Favorite             → is_favorite
pos.combo / pos.combo.line     → product.combo / product.combo.item
mrp.document                   → product.document + attached_on_mrp
mail.partner.device            → res.device
mail.notification.web.push     → mail.push
numbercall / doall             → remaining / done
to_check                       → checked（逻辑取反）
made_sequence_hole             → made_sequence_gap
reversal_move_id               → reversal_move_ids
send_and_print_values          → sending_data
has_unreconciled_entries       → account.move.line 聚合
crossovered.budget             → budget.analytic + budget.line（EE）
documents.folder               → documents.document(type='folder')（EE）
account_lock / account_audit_trail  → 删依赖，逻辑已在 account
```

### 12.2 端到端流程

1. **备份 `ir_property`**：`CREATE TABLE ir_property_backup AS SELECT * FROM ir_property;`（第 1 章）
2. **跑 codemod**：18.0 安装下 `odoo-bin upgrade_code --from 17.0 --addons-path ... --dry-run`，只跑 `17.5-01-tree-to-list`；逐文件审 `git diff`（重点 `editable`/`create`/`default_order` 是否被挪出标签）
3. **手工补 codemod 缺口**：Python 的 `{'type':'tree'}`、DB 存量视图、`view_mode` 字符串
4. **改 ORM 三件套**：`name_get` → `_compute_display_name`；`_name_search` → `_search_display_name`；权限 API
5. **按领域过**：邮件底座（第 6）、产品（第 7）、制造库存（第 8）、会计（第 9）、支付（第 10）、EE（第 11）
6. **过静默失效清单**（12.3）
7. **测试**：`odoo-bin -u MODULE --test-tags /MODULE`，并额外跑 `--test-tags /base:TestModelDeprecations,deprecation`（会主动抓 `name_get` 等四属性）
8. **清 warning**：`--dev=all` 启动，`group_operator` / `kanban-box` / `check_access_rights` 都会提示

### 12.3 静默失效清单（不报错但行为变了）

| # | 现象 | 根因 | 检查点 |
|---|---|---|---|
| 1 | 自定义列表视图不生效，显示默认列表 | `view_mode="tree,form"` 在 18.0 解析不到 tree 视图，回退默认 | 搜索所有 `view_mode` |
| 2 | 继承视图的改动"消失" | XPath `//tree/...` 匹配不到 | 搜索 `//tree` |
| 3 | 下拉联想搜索行为退化 | `_name_search` 不再被调用 | 搜索 `def _name_search` |
| 4 | 非存储相关字段过滤"不过滤了" | 该字段判断被跳过（18.0 相关字段搜索行为变化） | 用 `[verify]` 实测 |
| 5 | 产品"可库存"判断恒为假 | `detailed_type == 'product'` 在 18.0 永假 | 搜索 `detailed_type` / `== 'product'` |
| 6 | 多公司配置读不到值 | `ir.property` 数据未搬到 jsonb 列 | 升级后核对目标表 jsonb 内容 |
| 7 | 会计"待检查"筛选结果反了 | `to_check` 语义被 `checked` 反转 | 搜索 `to_check` |
| 8 | cron 不跑 / 跑一次就停 | `numbercall` 未迁到 `remaining` | 检查 `ir_cron` 表 `remaining` |
| 9 | 设备推送收不到 | `mail.partner.device` 数据未迁到 `res.device` | 检查 `res_device` 行数 |
| 10 | Documents 目录树全平 | `documents.folder` 数据未转 `documents.document(type='folder')` | 检查 `documents_document` 的 `folder_id` |

---

## 附录 A · 溯源

- **CE 源码**：`/Volumes/ssd-1tb/_repos/odoo`，分支 `17.0` / `18.0`。
- **EE 源码**：`/Volumes/ssd-1tb/_repos/odoo-enterprise`，分支 `17.0` / `18.0`。
- **关键取证位置一览**：

| 结论 | 位置 |
|---|---|
| 视图类型枚举去 `tree` | `18.0 odoo/addons/base/models/ir_ui_view.py:153-161` |
| 类型由 arch 根标签推导 | `18.0 ir_ui_view.py:506` |
| `attrs`/`states` 硬拒 | `18.0 ir_ui_view.py:385-387` |
| `kanban-box` 弃用警告 | `18.0 ir_ui_view.py:1516-1517` |
| `column_invisible` 两版都有 | `ir_ui_view.py:34`（18）、`:37`（17） |
| act_window `view_mode` 默认值 | `18.0 ir_actions.py:312` / `17.0 :280` |
| `ir.property` 定义 | `17.0 odoo/addons/base/models/ir_property.py:38` |
| company_dependent 存 jsonb | `18.0 odoo/fields.py:178-183`、`:774` |
| jsonb 字段约束 | `18.0 odoo/fields.py:461-471` |
| 默认值回退走 `ir.default` | `18.0 odoo/fields.py:785-792` |
| `name_get` 定义 / 移除 | `17.0 odoo/models.py:1694` → 18.0 无 |
| 弃用巡检测试 | `18.0 odoo/addons/base/tests/test_deprecation.py:7-37` |
| `_name_search` / `_search_display_name` | `17.0 models.py:1773` → `18.0 :1823` |
| `name_search` 直接搜 display_name | `18.0 odoo/models.py:1911-1913` |
| `check_access` / `has_access` | `18.0 odoo/models.py:4442,4459` |
| `check_access_rights` 弃用实现 | `18.0 odoo/models.py:4503-4521` |
| `_has_cycle` | `18.0 odoo/models.py:6012` |
| `aggregator` 及兼容 shim | `18.0 odoo/fields.py:326,480-482` |
| Python 版本地板 | `18.0 odoo/__init__.py:19-20`（`MIN_PY_VERSION = (3, 10)`，3.10 ≤ v < 3.14） |
| 产品类型枚举 | `18.0 addons/product/models/product_template.py:59-71` |
| `is_storable` | `18.0 addons/stock/models/product.py:714` |
| `pos.combo` → `product.combo` | `17.0 pos_combo.py:19` → `18.0 product/models/product_combo.py:8` |
| `mrp.document` → `product.document` | `17.0 mrp_document.py:11` → `18.0 mrp/models/product_document.py:10,13` |
| `res.device` | `18.0 odoo/addons/base/models/res_device.py:16,176` |
| `mail.push` | `18.0 addons/mail/models/mail_push.py:15` |
| `certificate.certificate` | `18.0 addons/certificate/models/certificate.py:21` |
| EE 预算新旧模型 | `17.0 account_budget/models/account_budget.py:16,35,71` → `18.0 budget_analytic.py:10` 等 |
| `documents.folder` 并入 | `17.0 documents_folder.py:9` → `18.0 documents_document.py:87,131` |
| `html_editor` 依赖关系 | `18.0 html_editor/__manifest__.py`、`web_editor/__manifest__.py:12` |
| OWL 运行时未变 | 两版 `owl.js` 同 sha256 |
| codemod 清单 | `18.0 odoo/upgrade_code/17.5-00-example.py`、`17.5-01-tree-to-list.py` |

## 附录 B · 待核清单

| # | 项 | 现状 | 核实方法 |
|---|---|---|---|
| V1 | 非存储 related 字段搜索是否改为抛错 | `[verify]` | 在 18.0 对 related 非存储字段做 domain 搜索实测 |
| V2 | `copy()` 多记录支持的确切边界 | `[verify]` | 读 `18.0 odoo/models.py` 的 `copy` 实现 |
| V3 | PostgreSQL 最低版本 | `[verify]` | 18.0 未在 `release.py` 硬编码 PG 版本，需查官方 setup/文档 |
| V4 | POS 前端是否已整体 OWL 化（自定义 widget 失效面） | 未取证 | 对比 `point_of_sale/static/src/` 目录结构 |
| V5 | `payment.provider` 的 9 个 `show_*` 是否有视图层替代字段 | 部分 | 读 `payment/views/payment_provider_views.xml` |
| V6 | EE `hr_payroll` 工资条附件重构的字段级差异 | 未取证 | 对比 EE 两版 `hr_payroll/models/hr_payslip.py` |
| V7 | `l10n_*` 各本地化模块的证书迁移脚本是否存在 | 未取证 | 查各 `l10n_*` 的 `migrations/18.0/` |
| V8 | `account.move.send` 向导在 18.0 是否再改 | 未取证 | 对比两版 `account/wizard/account_move_send.py` |
| V9 | `ir.attachment` 与 `product.document` 的 `_inherits` 迁移路径 | 部分 | 读 OpenUpgrade 18.0 脚本 |

## 附录 C · 配套参考表索引

| 文件 | 内容 | 对应章节 | 区 |
|---|---|---|---|
| `references/views-list.md` | tree→list 的五处改法、codemod 覆盖与缺口、存量 DB 处理、kanban-box | 第 3 章 | CORE |
| `references/orm-api.md` | `name_get`/`_name_search`/权限三合一/`_has_cycle`/`aggregator`、弃用巡检测试 | 第 2 章 | CORE |
| `references/ir-property-jsonb.md` | `ir.property` → jsonb 的存储机制、字段约束、数据迁移配方 | 第 1 章 | CORE |
| `references/business-models.md` | 产品类型与 combo、`mrp.document`、`stock.move`、`ir.cron`、`account.move`、EE 预算与文档 | 第 5、7–9、11 章 | CE+EE（含 CORE：`ir.cron`） |
| `references/payment-modules.md` | 支付提供方移除、provider/tx 字段、三模块合并、测试模块合并 | 第 10 章 | CE |
| `references/http-rpc-mail.md` | 路由与 RPC、`res.device`、`mail.push`、`mail.shortcode` | 第 6 章 | CORE |
| `references/modules-mapping.md` | 模块增删总表、manifest 依赖改法 | 第 7–11 章、全篇 | CE+EE |
| `references/security.md` | 权限 API 迁移、模型改名后的 ACL 行、`documents.access` | 第 2.4、11.2 章 | CORE（含 EE：`documents.access`） |
| `references/upgrade-code.md` | codemod 用法、必写的数据迁移五类、迁移脚本骨架 | 第 12 章（跨区域） | CORE |

---

*本烹饪书覆盖 17.0 → 18.0：存储层（`ir.property` → jsonb）、视图层（tree→list）、ORM API（`name_get`/`_name_search`/权限/`_has_cycle`/`aggregator`）、产品与会计字段重排、`ir.cron` 调度、邮件设备、支付模块收缩、EE 四大子系统（预算/文档/合并/证书）、前端 `html_editor`。机器可读映射与扫描器见同目录 `odoo-migration/odoo-17-to-18-migration/`。下一跳 18→19（OWL 3 / ORM 包拆分）由对应技能处理。*
