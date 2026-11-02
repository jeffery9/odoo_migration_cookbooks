# upgrade_code Codemods (18.0 → 19.0)

> Zone: CORE

`odoo/cli/upgrade_code.py` 是 Odoo 自带的源码改写工具。18→19 必须**用 19.0 的安装**去跑，改的是你 18 的 addons 源码。

---

## 1. CLI 契约

参数定义在 `odoo/cli/upgrade_code.py:183-215`，**只有六个**：

| 参数 | 说明 |
|---|---|
| `--script NAME` | 单跑一个脚本；与 `--from` 互斥、必选其一 |
| `--from VERSION` | 起始版本（含），如 `18.0` |
| `--to VERSION` | 结束版本（含），默认 `release.version`（即 19.0） |
| `--glob PATTERN` | 选择要改的文件，默认 `**/*` |
| `--dry-run` | 只列出会被改的文件，不写盘 |
| `--addons-path PATH,...` | 逗号分隔；standalone 运行时必填 |

**没有 `-m` / `--module`**。要限定单个模块只能用 `--glob "my_module/**/*"`。

脚本筛选逻辑（`:132-136`）：

```python
version = parse_version(script_path.name.partition('-')[0])
if from_version <= version <= to_version:
```

所以 `--from 18.0` 会跳过 `17.5-*`，执行 `18.1`–`18.5` 共 7 个。

**退出码**：`sys.exit(int(is_dirty))`——只要有文件被改写就返回 **1**。CI 里别把它当失败，改成看 `git diff --stat`。

```bash
# 1) dry-run，确认影响面
odoo-bin upgrade_code --from 18.0 --addons-path /path/to/addons --dry-run

# 2) 真实运行（干净 git 分支）
odoo-bin upgrade_code --from 18.0 --addons-path /path/to/addons

# 3) 只跑一个模块
odoo-bin upgrade_code --from 18.0 --addons-path /path/to/addons --glob "my_module/**/*"

# 4) 只跑一个脚本
odoo-bin upgrade_code --script 18.1-00-sql-constraint --addons-path /path/to/addons
```

---

## 2. 19.0 树里的全部脚本（9 个）

`odoo/upgrade_code/` 在 19.0 只有这 9 个文件，**没有任何 `19.x-*`**：

| 脚本 | 实际行为 | 18→19 |
|---|---|---|
| `17.5-00-example.py` | 骨架示例 | 否 |
| `17.5-01-tree-to-list.py` | `<tree>` → `<list>` | 否（`--from 18.0` 跳过） |
| `18.1-00-sql-constraint.py` | `_sql_constraints = [...]` → `models.Constraint` | 是 |
| `18.1-02-route-jsonrpc.py` | 路由 `type='json'` → `jsonrpc` | 是（有缺口） |
| `18.2-00-l10n-translate.py` | l10n 翻译/模型名 | 是（仅 l10n） |
| `18.3-00-l10n-fiscal-position-taxes.py` | 按 `FP_LOOKUP` 重写税位引用 | 是（仅 l10n） |
| `18.5-00-deprecated-properties.py` | `._cr/._uid/._context` → `.env.*` | 是 |
| `18.5-00-domain-dynamic-dates.py` | 域内动态日期常量 | 是 |
| `18.5-00-no-tax-tag-invert.py` | 税标签反向符号 | 是 |

### 2.1 `18.1-00-sql-constraint`

```python
sql_expression_re = re.compile(r"\b_sql_constraints\s*=\s*\[([^\]]+)]")
```

把列表式声明拆成一个个 `models.Constraint(...)` 属性；用 `ast.literal_eval` 解析元组，解析失败就跳过并记日志。

- **只处理「值里没有 `]`」的列表**。属性里带 `]` 的表达式（比如 `CHECK(x IN (1,2))` 之外的复杂字符串）可能被截断——改完务必看 diff。
- **不动 `_constraints`**（更早的 list 式 Python 约束）。它同样已失效，要手工清。

### 2.2 `18.1-02-route-jsonrpc` — 两个缺口

```python
files = [f for f in file_manager
         if 'controllers' in f.path.parts
         if f.path.suffix == '.py']
file.content = file.content.replace('type="json",', 'type="jsonrpc",').replace("type='json',", "type='jsonrpc',")
```

缺口 1：**只扫路径里带 `controllers` 目录的 `.py`**。控制器写在别处（如 `models/`、`http.py`）不会被改。

缺口 2：**只替换带尾逗号的形态**。`@route('/x', type='json')`（`type` 是最后一个参数）**完全不会被改**，而且不报警。

跑完自己补一遍：

```bash
grep -rn --include=*.py -E "type=['\"]json['\"]" /path/to/addons
```

### 2.3 `18.5-00-deprecated-properties` — 只有三个属性

```python
model_properties_re = re.compile(r"\._(cr|uid|context)\b")
content = model_properties_re.sub(r'.env.\1', content)
```

覆盖 `self._cr` / `self._uid` / `self._context` 全域替换。**但它不管**：`@api.returns`、`from odoo.api import Meta`、`from odoo import registry`、`get_module_resource(`——这些都要手工（见 `runtime-and-orm.md` §2）。

风险：正则不区分上下文，`obj._context` 这种非 `self` 的写法也会被替换——多数情况正好对，但如果对方是别的库的同名属性就会改错。看 diff。

### 2.4 两个 l10n 脚本

`18.2` 与 `18.3` 只对本地化数据的模型名/税位引用做映射（`FP_LOOKUP`、`MODELS` 是硬编码表）。**如果你的 addon 不是 l10n 包，它们不会碰你的代码。**

---

## 3. Codemod 修不了的（全部手工）

| 项 | 参考 |
|---|---|
| `stock.valuation.layer` → `stock.move.value` 的代码改造 | `inventory-valuation.md` §1 |
| `_sql_constraints` 的**数据侧**（旧脏数据先清、约束是否重建） | `constraints-and-fields.md` §1 |
| `res.groups` XML 重写为 privilege 记录 | `security-groups.md` §2 |
| `uom` 换算逻辑 + `relative_uom_id` 数据重建 | `uom-and-product.md` §1 |
| `web_editor` → `html_editor`/`html_builder` 的 depends | `views-frontend.md` §2 |
| `kanban-box` → `card`、`target='inline'` | `views-frontend.md` §3–4 |
| `move.name` → `description_picking`、`picking.date` | `inventory-valuation.md` §3–4 |
| `hr.contract` → `hr.version` 继承 | `business-models.md` §2 |
| `@api.returns` / 内部导入 / `get_module_resource` | `runtime-and-orm.md` §2 |
| `authenticate(db, ...)` 签名 | `http-auth-binary.md` §2 |

---

## 4. 必写的 `migrations/19.0/` 数据迁移

三条**没有厂商脚本**（19.0 树内无 `migrations/` 目录，只在 upgrade 服务侧）：

1. **估值**：`stock_valuation_layer` 存量 → `stock_move.value`。先 `pre-` 导出 CSV，再 `post-` 回填。
2. **权限组**：`res_groups.category_id` → 新建 `res_groups_privilege` 并回填 `privilege_id`。
3. **单位**：`uom_category` + `factor` → `relative_uom_id` 树 + `relative_factor`。

骨架：

```
my_module/migrations/19.0/
├── pre-migrate.py     # 改表结构前：导出/快照
├── post-migrate.py    # 本模块表就绪后：回填
└── end-migrate.py     # 全部模块升级完后：清理旧表/校验
```

```python
# post-migrate.py
import logging
_logger = logging.getLogger(__name__)

def migrate(cr, version):
    if not version:
        return
    cr.execute("SELECT count(*) FROM stock_valuation_layer")
    _logger.info("SVL rows to migrate: %s", cr.fetchone()[0])
    # ... 回填 stock_move.value / remaining_qty / remaining_value
```

四条安全规则：

1. `pre-` 里**不要**依赖 ORM 新字段（schema 还没改）；用裸 SQL。
2. `post-` 里可以用 ORM，但要 `env = api.Environment(cr, SUPERUSER_ID, {})`。
3. 单条 `UPDATE` 超过 10 万行就分批，否则锁表到超时。
4. 迁移脚本里不写 `_logger.error` 之外的告警——失败必须让升级中断，不能静默。

---

## 5. 扫描器

```bash
python3 scripts/scan_addon.py /path/to/addons --json
# 退出码 1 = 有 findings；0 = 干净
```

每条 finding 会打印「命中行 + 19.0 替换建议 + 是否有 codemod 覆盖」，`--json` 给 CI 用。规则清单见 `../README.md`。
