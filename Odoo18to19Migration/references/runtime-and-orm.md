# 18→19 运行时与 ORM 迁移表

> Zone: CORE

覆盖：`odoo` 包结构、框架内部导入、`@api.returns`、`Domain`、记录级旧属性、`read_group` 家族、字段权限、`toggle_active` / `_apply_ir_rules`、`_read_group_*` 钩子签名。

所有行号来自本地分支：CE 18.0 / 19.0。取证方式见 `work/18to19/RESEARCH_SOURCES.md`。

## 1. 包结构（18.0 → 19.0）

| 18.0 | 19.0 | 说明 |
|---|---|---|
| `odoo/models.py` | `odoo/models/__init__.py` | 转发 `odoo.orm.models` / `model_classes` / `models_transient` / `table_objects` / `utils` |
| `odoo/api.py` | `odoo/api/__init__.py` | 转发 `odoo.orm.decorators` / `environments` / `identifiers` / `types` |
| `odoo/fields.py` | `odoo/fields/__init__.py` | 转发 `odoo.orm.fields*` + 导出 `Command`、`Domain` |
| `odoo/__init__.py` | `odoo/init.py` | `odoo` 目录变命名空间包；`init.py` 只挂 `SUPERUSER_ID` / `_` / `_lt` / `Command` |
| — | `odoo/orm/`（22 文件） | `commands`、`decorators`、`domains`、`environments`、`fields`(+9 个分片)、`identifiers`、`model_classes`、`models`、`models_transient`、`registry`、`table_objects`、`types`、`utils` |

**公共导入照旧**：`from odoo import api, fields, models` 在 19.0 仍可用——三个包的 `__init__.py` 注释写明是为了「avoid merge conflicts on `odoo/models.py`」。

## 2. 内部导入（硬失效）

| 18.0 写法 | 19.0 状态 | 处理 |
|---|---|---|
| `from odoo.api import Meta, Params, propagate` | 不导出 | 改用 `from odoo import api, fields, models` |
| `import odoo.conf` / `from odoo.conf import ...` | `odoo/conf/` 不存在 | 用 `odoo.tools.config` |
| `get_module_resource(...)` | 18.0 有 2 处使用，19.0 0 处 | `pathlib` 或 `odoo.modules.get_resource_from_path` |
| `from odoo import registry` | 不导出 | `from odoo.modules.registry import Registry` |
| `from odoo.osv import expression` | 仍在（`odoo/osv/expression.py`），20.0 才删 | 建议迁 `Domain` |

```bash
grep -rn "from odoo.api import\|from odoo import registry\|get_module_resource(\|from odoo.conf\|import odoo.conf" /path/to/addons
```

## 3. `@api.returns` 移除

| 版本 | 定义处 |
|---|---|
| 18.0 | `odoo/api.py`（`def returns`） |
| 19.0 | `odoo/orm/decorators.py` 无；`odoo/api/__init__.py` 不导出 |

18.0 里它已无运行时效果，删掉装饰器即可。

## 4. `Domain` 类（19.0 新增）

`odoo/orm/domains.py`：`Domain:196`、`DomainBool:475`、`DomainNot:531`、`DomainNary:576`、`DomainAnd:678`、`DomainOr:708`、`DomainCustom:738`、`DomainCondition:787`。

```python
from odoo.fields import Domain
```

- **`from odoo import Domain` 不成立**：`odoo/init.py` 不导出它。
- 18.0 全树没有 `Domain` 类，只有 `odoo/osv/expression.py:766 class expression`。所以「Domain API 自 18.1 可用」是误传，它是 19.0 的项。

## 5. 记录级旧属性（移除，非弃用）

| 18.0 | 19.0 |
|---|---|
| `self._cr`（`models.py:6270` property） | 无 |
| `self._uid`（`:6271`） | 无 |
| `self._context`（`:6272`） | 无 |

```python
self.env.cr / self.env.uid / self.env.context
```

读旧名是 `AttributeError`，不是告警。

## 6. `read_group` 家族

| 项 | 18.0 | 19.0 |
|---|---|---|
| `read_group` | `models.py:2819` 普通方法 | `orm/models.py:2754-2755` + `@api.deprecated("Since 19.0, read_group is deprecated. Please use _read_group in the backend code or formatted_read_group for a complete formatted result")` |
| `formatted_read_group` | 不存在（全树 0 处） | 新增，见 `addons/web/models/models.py:802` |
| `_read_group` | `(domain, groupby, aggregates, having, offset, limit, order)` | 同参，补全类型注解；另有 `_read_grouping_sets:1613` |

后端统计用 `_read_group`；给 UI 的带格式结果用 `formatted_read_group`。`_read_group` 的**签名重写**属 19→20。

## 7. 字段权限

| 名称 | 18.0 | 19.0 | 判定 |
|---|---|---|---|
| `check_field_access_rights(op, names)` | `models.py:3790` 普通方法 | `orm/models.py:3442` + `@api.deprecated("Deprecated since 19.0, use _check_field_access on models. To get the list of allowed fields, use fields_get.")` | 弃用 |
| `_has_field_access(field, op)` | — | `:3375` | 新增（布尔） |
| `_check_field_access(field, op)` | — | `:3390` | 新增（不通过即抛） |

社区「`_check_field_access` 在 19.0 不存在」是错的。

## 8. 其它方法级变化

| 名称 | 18.0 | 19.0 |
|---|---|---|
| `toggle_active` | 普通方法 | `orm/models.py:5802-5803` + `@api.deprecated("Deprecated since 19.0, use action_archive or action_unarchive")` |
| `_apply_ir_rules` | 4 处引用 | 0 处（移除） |
| `check_access_rights` | 普通方法 | `orm/models.py:4167` 弃用（文案自称「deprecated since 18.0」） |

`check_access_rights` 的弃用从 **18.0** 就开始了——它是本步之前的状态，不是 18→19 的改造项。

## 9. `_read_group_*` 钩子签名

| 钩子 | 18.0 | 19.0 |
|---|---|---|
| `_read_group_groupby` | `(self, groupby_spec, query)` | `(self, alias, groupby_spec, query)`（`:2021`） |
| `_read_group` | `:1978` | `:1867`（含 `_read_grouping_sets`） |

覆写过这些私有钩子的模块，签名对不上就是 `TypeError`。

## 10. 运行时下限（本步未变）

| 项 | 18.0 | 19.0 | 20.0 |
|---|---|---|---|
| `MIN_PY_VERSION` | `(3, 10)` | `(3, 10)` | `(3, 12)` |

不要按「19 要 3.11+」排期。

## 11. 红线

- 不要把 `odoo/osv` 的移除算进本步（20.0 才删）。
- 不要把 `Domain` 记成 18.1 的项。
- `from odoo import api, fields, models` 不用改，改了反而增加风险。
