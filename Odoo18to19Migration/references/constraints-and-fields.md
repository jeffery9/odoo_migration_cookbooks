# 18→19 约束与字段声明

> Zone: CORE

覆盖：`_sql_constraints` → 表对象、`models.Constraint` / `Index` / `UniqueIndex`、`_constraints`、字段属性实况（`precompute` / `compute_sudo` / `aggregator`）。

## 1. 机制对比

| 项 | 18.0 | 19.0 |
|---|---|---|
| 类属性 | `_sql_constraints: list[tuple[str, str, str]] = []`（`odoo/models.py:609`） | 已废 |
| 收集时机 | `:730` 取 `__dict__`，`:824-864` 合并父类并注册 | — |
| 新载体 | — | `_table_objects: dict[str, TableObject]`（`odoo/orm/models.py:428`） |
| 应用时机 | `_auto_init` 内建约束 | `_add_sql_constraints`（`:3268-3273`）遍历 `_table_objects.values()` 逐个 `apply_to_database` |
| 表对象类 | 无 `table_objects.py` | `odoo/orm/table_objects.py`：`TableObject:26`、`Constraint:79`、`Index:125`、`UniqueIndex:185` |
| 导出面 | — | `odoo/models/__init__.py` 导出 `Constraint` / `Index` / `UniqueIndex` |

## 2. 旧写法为什么是「静默失效」

`odoo/orm/model_classes.py:159-165`：

```python
if hasattr(model_def, '_constraints'):
    _logger.warning("Model attribute '_constraints' is no longer supported, "
                    "please use @api.constrains on methods instead.")
if hasattr(model_def, '_sql_constraints'):
    _logger.warning("Model attribute '_sql_constraints' is no longer supported, "
                    "please define models.Constraint on the model.")
```

只打警告，不抛异常，也不注册约束。后果：

- 模块能装、能跑、测试能过。
- 数据库里**没有**那条唯一索引 / CHECK 约束。
- `ir.model.constraint` 里查不到，报错文案也不存在。

## 3. 迁移写法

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

- `models.Constraint(sql, message)`：**属性名即约束名来源**，`sql` 内不写约束名。
- `models.Index(definition)`：普通索引。
- `models.UniqueIndex(definition, message)`：唯一索引 + 报错文案。

官方自用样例：

| 位置 | 写法 |
|---|---|
| `uom/models/uom_uom.py:44` | `_factor_gt_zero = models.Constraint('CHECK (relative_factor!=0)', ...)` |
| `base/models/res_groups.py:39` | `_name_uniq = models.Constraint("UNIQUE (privilege_id, name)", ...)` |

## 4. `_constraints`（更早的写法）

同样是「不再支持 + 只警告」。改用方法级装饰器：

```python
@api.constrains('quantity')
def _check_quantity(self):
    ...
```

## 5. 字段属性实况（不是 18→19 变更）

这几项常年被写成「19 的新行为」，实际两版一致，**不要当成迁移项**：

| 属性 | 18.0 | 19.0 |
|---|---|---|
| `compute_sudo` 默认 | `False`（`fields.py:309`） | `False`（`orm/fields.py:286`） |
| 存储型 computed 的 `compute_sudo` | `attrs.get('compute_sudo', store)`（`:443`） | 同（`:448`） |
| related 的 `compute_sudo` | `attrs.get('compute_sudo', attrs.get('related_sudo', True))`（`:451`） | 同（`:456`） |
| `precompute` | 文档默认 False，需显式 `precompute=True` | 同 |
| `group_operator` | 已按 `aggregator` 走（17.2 起） | 同 |

## 6. 自检清单

1. `grep -rn "_sql_constraints\|_constraints" /path/to/addons` —— 有命中就必改。
2. 升级后查库：

   ```sql
   select conname from pg_constraint where conname like '%_my_table_%';
   ```

3. 查 `ir.model.constraint`：19.0 的约束记录由 `_table_objects` 生成，旧写法不会产生记录。
4. 对比 18.0 与 19.0 两次 `pg_dump --schema-only` 的约束段，差集就是漏迁移的约束。

## 7. 红线

- **不要**只加 `models.Constraint` 而不删 `_sql_constraints`：两者同时存在时旧属性仍会打「no longer supported」警告，日志噪音会掩盖真问题。
- **不要**假设 codemod 会重建数据库约束：`18.1-00-sql-constraint` 只改源码，存量库需要 `-u` 触发 `_add_sql_constraints`，历史脏数据会在这时炸出来——先清数据再升级。
