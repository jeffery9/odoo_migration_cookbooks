# Odoo 20.0 迁移烹饪书（19.0 → 20.0）

> **适用范围**：Odoo **19.0 → 20.0** 自定义插件（CE 与 EE）升级。
> **核实基准**：`/Volumes/ssd-1tb/_repos/odoo`（CE）与 `…/odoo-enterprise`（EE）的 **19.0 / 20.0** 两个分支，`git show` / `git grep` 逐条取证，基准日 2026-11-01。文中 `路径:行号` 均指对应分支上的真实位置，可直接 `git show "20.0:path" | sed -n 'N,Mp'` 复核。
> **体例**：本卷为原创单卷，按 **Core / CE / EE 三区域**编排（判据见 §0.3），与同目录 `odoo-migration/odoo-19-to-20-migration/`（Skill，11 份 references）保持事实一致；本书可读性强，Skill 可被 agent 直接调用。
> **可信度标记**：`CONFIRMED` = 已用 19.0/20.0 源码逐行核实；`[verify]` = 单一二手来源、源码未坐实；`[EE-verify]` = Enterprise 专属、必须对照 EE 20.0 树复核，部署前不得当作已验证内容呈现。
> **红线**：绝不臆造 XML-ID 或方法名；查不到的标识符一律标 `[verify]` / `[EE-verify]`；只收录首次出现在 **[19.0, 20.0]** 的变更。

---

## 第 0 章 · 导言

### 0.1 这一版到底断了什么

Odoo 20 不是"又一次 ORM 重底座"，而是**两条线同时落地**：

1. **安全模型整体重写**（真正的头号断裂）：`ir.model.access` 与 `ir.rule` 两个模型在 20.0 **被删除**，合并为单一 `ir.access`（`odoo/addons/base/models/ir_access.py:71`）。访问控制不再分"权限表 + 规则表"，而是一张带 `domain` 列的表，用 `kind`（`permission` / `restriction`）区分语义。配套地，数据文件从 `security/ir.model.access.csv` 换成 `security/ir.access.csv`，列结构完全变了。
2. **前端 Owl 2 → Owl 3**（`owl.js` 从 2.8.4 升到 3.0.0，sha256 与 17/18/19 三版彻底分叉）。

叠加在这两条之上的是**一批"早该死了的 API 终于被删"**：`check_access_rights` / `check_access_rule` / `_filter_access_rules*` / `toggle_active` / `copy_translations` / `_check_recursion` / `group_operator` 别名 / `_table_query` / `odoo.osv` / `pytz` / `ormcache_context` / `odoo.tools.Query` / `odoo.api.deprecated`。以及一个容易被忽略但影响所有部署的底座变化：**Python 3.12、PostgreSQL 16**。

同时 20.0 是**产品线大重组**的一版：EE 的 `industry_fsm` 整族改名为 `planning_field_service*` 并从 Project 迁到 Planning；`esg_csrd*` 并入 `ai_esg`；CE 新增一整个 `ai_*` 家族；HR 的 `hr.work.entry` / `hr.leave.type` 被 `hr.time.rule` / `hr.work.entry.type` 取代。这些是**模型级**断裂，不是 API 级，扫码器抓不到，只能靠映射表。

### 0.2 规模基线（严格口径，可复现）

模型集用 `_name` 提取，正则**必须带非标识符前导边界**，否则 `comodel_name='account.account'` 会被误计：

```
(^|[^A-Za-z0-9_])_name *= *([A-Za-z_]+ *= *)*['"][a-z][a-z0-9_]*(\.[a-z0-9_]+)+['"]
```

模块数以 `__manifest__.py` 计。

| 分支 | CE 模型 | CE 模块 | EE 模型 | EE 模块 | CE+EE 去重模型 |
|---|---|---|---|---|---|
| 19.0 | 1350 | 665 | 1059 | 787 | 2345 |
| 20.0 | 1491 | 660 | 1266 | 862 | 2687 |

19→20 delta：**CE 模型 −80/+221、CE 模块 −63/+58、EE 模型 −125/+332、EE 模块 −91/+166、去重模型 −191/+533**。

复现命令：

```bash
mkdir -p /tmp/v20 && cd /Volumes/ssd-1tb/_repos/odoo
for r in 19.0 20.0; do
  git grep -hoE "(^|[^A-Za-z0-9_])_name *= *([A-Za-z_]+ *= *)*['\"][a-z][a-z0-9_]*(\.[a-z0-9_]+)+['\"]" "$r" -- "*.py" \
    | sed -E "s/.*['\"]([a-z][a-z0-9_]*(\.[a-z0-9_]+)+)['\"].*/\1/" | sort -u > /tmp/v20/CE_M_$r.txt
  git ls-tree -r --name-only "$r" | grep -E "__manifest__\.py$" \
    | sed -E 's#(^|.*/)([^/]+)/__manifest__\.py#\2#' | sort -u > /tmp/v20/CE_MOD_$r.txt
done
# EE 同理，在 /Volumes/ssd-1tb/_repos/odoo-enterprise 下跑
comm -23 /tmp/v20/CE_M_19.0.txt /tmp/v20/CE_M_20.0.txt   # 移除
comm -13 /tmp/v20/CE_M_19.0.txt /tmp/v20/CE_M_20.0.txt   # 新增
```

> **读数字的纪律**：CE 移除的 80 个模型里，约 30 个是测试模型改名（`test_orm.*`、`test_convert.*`、`test_converter.*`、`test.translation.import.*`、`decimal.precision.test`、`my.model`），另有 9 个是各本地化 EDI 的向导/日志模型因模块合并而消失。真正的业务模型断裂只有十几条，全部列在第 9–13 章。

**扫描器标定（同一把尺子量两个版本）**：`scripts/scan_addon.py` 的 66 条规则在 8 个核心 addon
（sale / account / stock / hr / hr_holidays / payment / website_sale / mail）上的命中数：

```
19.0  3152 findings / 36 条规则命中
20.0     3 findings
```

20.0 那 3 条全是**真**的遗留缺陷，不是误报：`sale.order.line._get_rounding` 仍在读已删除的
`uom.rounding`（§9.3），`account` 的 JS 里还留着两个 `fa-` 类。规则若在目标版本上大面积命中，
说明规则写错了——标定比断言更有说服力。

### 0.3 三区域读法：Core / CE / EE

全书按**改动归属**分三个区域，一条变更**只出现一次**，记在它所属的区域里：

| 区域 | 章节区间 | 章数 | 变更条目 | 先读理由 |
|---|---|---|---|---|
| 一 · Core（技术框架） | 1–8 | 8 | 38 | 改错了任何插件都写不出能跑的代码：底座、包结构、ORM/安全/视图/HTTP 引擎、`base`/`web`/`mail`、codemod 工具链 |
| 二 · CE 应用 | 9–12 | 4 | 19 | 业务模型改名/合并/字段类型变化，按依赖顺序排列（`base`/`web`/`mail` 不在其中） |
| 三 · EE 应用 | 13–13 | 1 | 5 | 只在企业版发布的模块族整体重组 |

判据（按顺序，命中即止）：

1. **符号种类**——改的是包/导入/导出、运行环境下限、ORM·安全·视图·HTTP 引擎 API（方法、属性、装饰器、**字段参数**、视图类型、资产包）、`ir.*` 模型，还是 CLI/codemod？→ **Core**。
2. **基础设施模块**——改动落在 **`base` / `web`（含 `web_*`）/ `mail`** 上？→ **Core**。这三个是所有插件的公共底座：`res.partner`、`res.bank`、`res.partner.bank`、`mail.thread` 都在这条线上。它们住在 addons 目录里，但**不是应用**。
3. **仓库**——否则它就是业务模型或模块。目标版本里只有企业版仓库发布它？→ **EE**；否则 → **CE**。
4. **搬迁**——归属在 19.0→20.0 之间换过仓库或模块的，按**目标版本**归属记，并标 `[zone-moved]`。
5. **兜底**——仍拿不准 → **CE**。Core 是**受控名单**，不是"低层/重要"的同义词。

`变更条目` 的口径 = 该区域带编号的小节数（一小节一个主题）。跨区域的影响不重复正文，只用指针：`res.partner.bank` 的字段改名记在 Core（§7.2），会计/支付侧的自定义视图若 xpath 到旧字段，第二部分只给一行"跨区影响"。

### 0.4 明确不属于 19→20 的变更（最重要的一张表）

> **纪律**：变更归属于它**首次出现**的版本。19→20 只收 [19.0, 20.0] 的新断裂。下表每一条都曾在二手资料里被标成"19→20"，全部**已被源码推翻**。

| 说法 | 真实归属 | 取证 |
|---|---|---|
| `<tree>` → `<list>` | **17.5**（codemod `17.5-01-tree-to-list`） | 19.0 树内 `<tree` 计数 **0**、`<list` 588（口径：`addons/*/views/*.xml`）；19.0/20.0 都已无 `<tree>` |
| `<kanban>` → `<card>`，`view_*_kanban` 改名 | **20.0 是新增视图类型，不是改名** | `<kanban` 19.0 **167** → 20.0 **175**（不降反升）；`view_*_kanban` 文件名 19.0 **103** → 20.0 **111**；`<card` 0 → 6；`ir_ui_view.py:164` 新增 `('card', "Card")`，`:1766-1770` 用 `card_id` 把 card 内联进 kanban |
| `_sql_constraints = [...]` → `models.Constraint(...)` | **18.1**（codemod `18.1-00-sql-constraint`） | 19.0 已是 warn-only（`odoo/orm/model_classes.py:162`），20.0 仍是 warn-only（同文件 `:175`）——**20.0 没有变** |
| `type='json'` → `type='jsonrpc'` | **19.0** 弃用（codemod 名 `18.1-02` 与源码注释不符） | 19.0 `odoo/http.py:815`、20.0 `odoo/http/routing_map.py:191` 同一句 "Since 19.0, … deprecated alias"；**20.0 仍是可用的别名，未删除** |
| `Domain` 类 / `from odoo import Domain` | **19.0** | `odoo/fields/__init__.py:20` 两版**同一行** `from odoo.orm.domains import Domain` |
| `check_access` / `has_access` | **19.0** | 19.0 `odoo/orm/models.py:4106/4123`，20.0 `:3443/3464`，两版都在 |
| `_name_search` → `_rec_names_search` / `_search_display_name` | **19.0** | 两版 `def _name_search` 计数都是 **0**；19.0 已有 `_rec_names_search` |
| `_read_group_stage_ids` 去掉 `order` 参数 | **18→19** | 两版签名都是 `(self, stages, domain)`（`crm/models/crm_lead.py` 19.0:1055 / 20.0:986） |
| `_render_qweb_pdf(template_xmlid)` → `(action_xmlid)` | **18→19 或更早** | 两版参数名都是 `report_ref`（`ir_actions_report.py` 19.0:1033 / 20.0:675），签名未变 |
| `res.users.groups_id` → `group_ids` | **18→19** | 19.0/20.0 都只有 `group_ids`；19→20 无变化 |
| `hr.contract` → `hr.version`、`hr.expense.sheet` → `hr.expense`、`stock.quant.package` → `stock.package` | **18→19** | 19.0 与 20.0 两版都已是新名 |
| `account.analytic.account.group_id` → `plan_id` | **15→16** | — |
| `crossovered.budget` → `budget.analytic` | **17→18**（EE） | 19.0 已无 `crossovered.budget` |
| `note.note` → `project.task` | **不存在** | `note.note` 在 17/18/19/20 四版均无 |
| `project.task.user_id` → `user_ids` | **不成立** | `user_ids` 自 16.0 已存在 |
| `sale.order.state = 'done'` 被移除 | **早于 19.0** | 19.0 `sale/models/sale_order.py:27-31` 的 `SALE_ORDER_STATE` 只有 `draft/sent/sale/cancel`，本来就没有 `done` |
| `stock.move.name` 字段移除 | **18→19** | 19.0 声明数已为 0 |
| `ir.rule` 的 `groups` 是 m2m | 19.0 事实 | 20.0 变成 `ir.access.group_id`（**m2o**）——一条多组规则要拆成多行 |

**反过来的错误也要纠**：`Owl 2 → Owl 3` **是** 19→20（旧文本把它写成 19.0 已完成，实测 sha256 证明 19.0 仍是 2.8.4）。

### 0.5 弃用 ≠ 移除：三条"同代人"的不同结局

这是 19→20 最容易踩空的地方——三条都在 18/19 被标 deprecated，但 20.0 的处理**完全不同**：

| 遗留写法 | 19.0 行为 | 20.0 行为 | 判据 |
|---|---|---|---|
| `fields.X(group_operator='sum')` | DeprecationWarning，静默改名 `aggregator` | **硬失败**（`TypeError: unexpected keyword`） | 19.0 `odoo/orm/fields.py:485-487` 有别名；20.0 全文 `group_operator` 计数 **0** |
| `_sql_constraints = [...]` | warning，**不建约束** | warning，**仍不建约束** | 两版 `model_classes.py` 同一段 warn-only；20.0 在 `:175` |
| `@http.route(..., type='json')` | warning，视为 `jsonrpc` | **仍可用**（还是 warning） | 20.0 `odoo/http/routing_map.py:189-191` |
| `from odoo.tools import ormcache` | 正常 | **仍可用**，但发 DeprecationWarning | 20.0 `odoo/tools/__init__.py:22-28` 的 `__getattr__` shim |
| `from odoo.tools import ormcache_context` | 正常 | **硬失败**（ImportError） | shim 只认 `cache`/`ormcache`，不含 `_context` 变体 |

**结论**：不要拿"19 里会 warning"当成"19→20 会断"，也不要拿"deprecated since 18"当成"20 里还能用"。逐条查 20.0 树。

### 0.6 爆炸半径（按"装了就跑不起来"排序）

排序只看后果，不看区域——一次真迁移里，这三件事是交替撞上来的。`区` 列指出该条目属于哪一部分。

| # | 断裂 | 症状 | 区 | 章 |
|---|---|---|---|---|
| 1 | `ir.access.csv` 未转换 | 装模块即崩；`<record model="ir.rule">` 抛 `KeyError`/`ValueError: Invalid model name 'ir.rule'` | CORE | §2 |
| 2 | `hr.leave.type` 删除 | `KeyError: 'hr.leave.type'`、`holiday_status_id` 全链失效（HR/请假/工时/薪酬） | CE | §11 |
| 3 | `stock.scrap` 删除 | 报废菜单/按钮/报表全断，`scrap_id` 外键失效 | CE | §9 |
| 4 | `stock.move.product_uom` → `uom_id` | 静默取到 `False`；库存/制造/采购全面错量 | CE | §9 |
| 5 | `payment.provider.state` 删除 | 支付配置页空白、`is_live`/`is_published` 未赋值 → 线上支付直接不可用 | CE | §10 |
| 6 | `account.move.checked` → `review_state` | 对账/审阅队列失效 | CE | §10 |
| 7 | `account.group` 删除 | 科目分组树消失，`group_id` 全链失效 | CE | §10 |
| 8 | `read_group` 签名换位 | **不报错**，第 2/3 个位置参数被当成 `groupby`/`aggregates`，结果全错 | CORE | §3 |
| 9 | `res.bank` 删除 + `res.partner.bank` 字段改名 | 银行账户页崩、汇款模板失效 | CORE | §7.2 |
| 10 | Owl 3 | 组件不渲染、`t-call` 变量丢失、图标空白 | CORE | §5 |
| 11 | Python 3.12 / PG 16 | 容器起不来 | CORE | §1 |
| 12 | EE FSM 改名 | 整个现场服务模块组无法安装 | EE | §13 |

### 0.7 推荐工作流

1. **扫描**（triage）→ 2. **codemod 先跑**（`upgrade_code --from 19.0`）→ 3. **人工映射**（安全文件残留域、业务模型/字段改名、视图 xpath、残留旧 API）→ 4. **校验**（`-u` + 测试 + 逐个清 `KeyError` / `ImportError` / `TypeError`）→ 5. **出报告**。

底座先决条件写在最前面：**Python ≥ 3.12、PostgreSQL ≥ 16**（见 §1.1），否则后面全是噪声。

---

# 第一部分 · 内核与技术框架（Core）

> **本部分收录**：`odoo/` 内核与框架级 API，以及 **`base`/`web`/`mail` 三个基础设施模块**——运行时底座、包结构、ORM/安全/视图/HTTP 引擎、框架数据模型、`upgrade_code` 工具链。一句话判据：**改了它，任何插件都可能写不出能跑的代码**。分区判据见 §0.3。

---

## 第 1 章 · 框架与运行时

### 1.1 底座抬升：Python 3.12 + PostgreSQL 16 — CONFIRMED

```
19.0: MIN_PY_VERSION = (3, 10)  MAX_PY_VERSION = (3, 14)  MIN_PG_VERSION = 13
20.0: MIN_PY_VERSION = (3, 12)  MAX_PY_VERSION = (3, 14)  MIN_PG_VERSION = 16
```

出处：`odoo/release.py`，两版文件末尾三行。

- **Python**：下限 3.10 → **3.12**。上界两版都是 3.14（不是"抬到 3.12"就完事，3.15 会拒绝启动）。
- **PostgreSQL**：13 → **16**。这一条被几乎所有二手资料漏掉，但它是**部署级硬门槛**：`pg_dump`/`pg_restore` 跨大版本、扩展兼容性、`CREATE INDEX … NULLS NOT DISTINCT` 等都受影响。
- 影响：CI 镜像、`docker-compose`、客户服务器全部要动。旧代码里依赖 3.10/3.11 行为的写法（如 `asyncio` 的 `get_event_loop` 语义、`datetime.utcnow()` 的 deprecation 时机）需复核。

> 常见错答：把 `Self` 从 `odoo.api` 改成 `typing_extensions.Self`——20.0 已删 `odoo.api.Self` 导出（§1.4），直接用 `typing.Self`（3.11+ 标准库）。

### 1.2 `odoo/osv/` 移除、`odoo/http.py` → 包 — CONFIRMED

| | 19.0 | 20.0 |
|---|---|---|
| `odoo/` 顶层 | …`odoo/models/`、`odoo/orm/`、**`odoo/osv/`**、`odoo/http.py` | …`odoo/models/`、`odoo/orm/`、**（无 `osv`）**、**`odoo/http/`** |

- `odoo/osv/` 整个目录在 20.0 不存在 → `from odoo.osv import expression` **ImportError**。
- `odoo/http.py` 变成 `odoo/http/` 包（13 个模块：`__init__ _facade dispatcher geoip requestlib response retrying router routing_map server server_log session stream`）。**公开导入路径不变**：`from odoo import http` 仍可用。
- 注意 `odoo/http/stream.py` 的存在 → `odoo.http.stream` 是新的流式响应入口（§6.2）。
- `from odoo import models, fields, api` 仍是规范写法（`odoo/models|fields|api` 在 19/20 都是 shim 包）。
- `odoo/orm/__init__.py` **两版逐字节相同** → 19→20 没有 ORM 包结构变更，别把 19.0 的重底座再算一遍。

### 1.3 `odoo.tools` 导出面 — CONFIRMED

`odoo/tools/__init__.py` 的实测 diff：

| 19.0 | 20.0 | 说明 |
|---|---|---|
| `from .cache import ormcache, ormcache_context` | **删除该行** | `ormcache` 走 `__getattr__` shim（warning）；`ormcache_context` 彻底没了 |
| `from .query import Query` | **删除** | → `from odoo.orm.query import Query`（`odoo/models/__init__.py` 也新导出了 `Query, TableSQL`） |
| `from .sql import *` | `from .sql import SQL, drop_view_if_exists` | 星号导入收窄：只有 `SQL` 与 `drop_view_if_exists` 是公开面 |
| `from .convert import convert_csv_import, convert_file, convert_sql_import, convert_xml_import` | `from .convert import convert_file` | 三个 `convert_*_import` 不再公开 |
| — | `from .binary import BinaryBytes, BinaryValue` | **新增公开**（19.0 需 `odoo.tools.binary`） |

20.0 新增的 `__getattr__`（`odoo/tools/__init__.py:22-28`）：

```python
def __getattr__(name):
    import warnings
    if name in ('cache', 'ormcache'):
        warnings.warn("Since 20.0 import ormcache from odoo.api", DeprecationWarning, stacklevel=2)
        from odoo.orm import cache
        return cache if name == 'cache' else cache.ormcache
    raise AttributeError(name=name)
```

→ `from odoo.tools import ormcache` 在 20.0 **仍然能跑**（只是 warning）；`@api.ormcache` 是正解。

### 1.4 `odoo.api` 导出面 — CONFIRMED

`odoo/api/__init__.py` 逐行 diff：

| 变化 | 内容 |
|---|---|
| **新增** | `from odoo.orm.cache import ormcache` → `@api.ormcache(...)` |
| **删除** | `deprecated`（原 `from odoo.orm.decorators import (…, deprecated, …)`） |
| **删除** | `Self`（原 `odoo.orm.types` 的导出）；改用 `typing.Self` |
| **新增** | `CommandValue`（20.0 `odoo/orm/types.py:17` 成为真别名 `tuple[Command, int, typing.Literal[0] \| ValuesType \| Collection[int]]`） |

`odoo.orm.decorators` 在 20.0 已无 `deprecated`（19.0 里它是 `warnings.deprecated` 的兼容垫片，见 19.0 `odoo/orm/decorators.py:15-50`）。→ `@api.deprecated("…")` 在 20.0 **ImportError**；改用标准库 `warnings.deprecated` 或自建装饰器。

### 1.5 `pytz` → `zoneinfo` / `datetime.UTC` — CONFIRMED

| | 19.0 | 20.0 |
|---|---|---|
| `import pytz`（addons 内文件数） | **76** | **0** |
| `odoo/_monkeypatches/pytz.py` | 存在 | 不存在 |

- 时区一律 `from zoneinfo import ZoneInfo`（20.0 `addons/hr_work_entry/models/hr_time_rule.py:8` 即 `from zoneinfo import ZoneInfo`）。
- `datetime.timezone.utc` → `from datetime import UTC`（`hr_time_rule.py:5`）。
- 旧写法 `pytz.timezone(tz).localize(dt)` 不能只改 import：`localize` 语义要换成 `dt.replace(tzinfo=ZoneInfo(tz))`（naive→aware）或 `dt.astimezone(ZoneInfo(tz))`（aware→aware）。**这是 19→20 最常见的静默错误源**——时间差一小时而不是报错。

---

## 第 2 章 · 安全模型重写：`ir.access`（头号断裂）

### 2.1 两个模型被删，合并成一个 — CONFIRMED

| 模型 | 19.0 | 20.0 |
|---|---|---|
| `ir.model.access` | 存在（`odoo/addons/base/models/ir_model.py`） | **不存在** |
| `ir.rule` | 存在 | **不存在** |
| `ir.access` | 不存在 | **新增**（`odoo/addons/base/models/ir_access.py:71`） |

`ir.access` 的字段（`ir_access.py:71-140`）：

| 字段 | 类型 | 语义 |
|---|---|---|
| `name` | Char, required | 描述 |
| `active` | Boolean | **只有 active 的条目参与鉴权** |
| `model_id` | m2o `ir.model`, required, ondelete cascade | 技术模型 |
| `group_id` | m2o `res.groups`, ondelete cascade | **空 = restriction（记录规则）；非空 = permission（授权）** |
| `operation` | Selection（15 个取值，见下） | 操作子集 |
| `domain` | Char | 域字符串，仅对该域内记录放行 |
| `kind` | Selection(`permission`/`restriction`)，计算 | `'permission' if group_id else 'restriction'`（`:130-131`） |

`operation` 的**完整合法取值**（`ir_access.py:17-34` 的 `CRUD_SELECTION`）：

```
crud cru crd cud rud cr cu cd ru rd ud c r u d
```

**没有 `s`，也没有 `perm_*` 列**。字符串顺序固定按 `c,r,u,d` 拼接（codemod `:396` 用 `"".join(op for op in MODES if op in access.operations)`，`MODES` 定义为 `c/r/u/d`）。

### 2.2 文件与列结构 — CONFIRMED

- 20.0 base 模块只剩两个安全相关文件：`security/base_groups.xml` 与 **`security/ir.access.csv`**。
  19.0 是三个：`base_groups.xml`、`base_security.xml`、`ir.model.access.csv`。
- **`base_security.xml` 消失** → 记录规则不再写 XML，全部搬进 CSV 的带 `domain` 行。
- 表头（`base/security/ir.access.csv` 第 1 行，与 codemod 生成的头一致）：

```csv
id,name,model_id,group_id/id,operation,domain
```

- 真实样例行（20.0 base 自带，142 行）：

```csv
access_decimal_precision_config,decimal.precision configuration,decimal.precision,base.group_system,ru,
ir_attachment_public_rule,read public attachments,ir.attachment,base.group_user,r,"[('public', '=', True)]"
ir_attachment_res_access_write,write res_model,ir.attachment,base.group_user,cud,"[('res_access_write', '=', True)]"
```

逐列对照 19.0（`id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink`）：

| 19.0 | 20.0 | 转换要点 |
|---|---|---|
| `model_id:id` = `model_my_lock` | `model_id` = `my.lock` | **技术模型名，不是 xml-id**（`ir.model._rec_names_search = ('name','model')`，`ir_model.py:230`） |
| `group_id:id` = `group_system`（同模块内） | `group_id/id` = `base.group_system` | **必须写全限定 xml-id**；跨模块引用不会自动补前缀 |
| `perm_read/write/create/unlink` 四列 0/1 | 单列 `operation` | 四列拼成 `c r u d` 的字符串 |
| 无 | `domain` | 旧 `ir.rule.domain_force` 落这里；恒真域写空 |

### 2.3 三条容易致命的映射规则 — CONFIRMED

**(a) 空 `group_id` 的 ACL 不是"全局"，是 `base.group_everyone`。**
codemod `19.4-00-ir-access.py:517-519`：

```python
if not group:
    _logger.info("INFO %s: ir.model.access without group, base.group_everyone instead: ...")
    group = 'base.group_everyone'
```

`base.group_everyone` 是 20.0 新组（`base_groups.xml:92`，"Role / Everyone"，`implied_by_ids` 指向 portal/public/user）。手工转换时**不要留空**——留空会变成 `restriction`（拒绝式规则），语义完全反了。

**(b) `ir.rule.groups`（m2m）→ `ir.access.group_id`（m2o），一条多组规则必须拆行。**
codemod `:590-606`：一个 `ir.rule` 带 N 个 `groups` 时，`yield` 出 N 条 `FAccess`。所以 20.0 的 `ir.access.csv` 行数**普遍多于** 19.0 的 `ir.model.access.csv` 行数（base：147 → 142 行，但含规则；单看 ACL 行其实是变少——因为 codemod 会做 subsumption 去重）。

**(c) 恒真域归一化为空，恒假域要单独处理。**
codemod `make_domain()`（`:728-730`）：

```python
def make_domain(domain=None):
    return "" if domain is None or TRUE_DOMAIN_RE.match(domain) else domain
```

`TRUE_DOMAIN_RE` = `\[\]|\[\(1,\s*["']=["'],\s*1\)\]`。所以 `[]` 与 `[(1,'=',1)]` 都变空串。**恒假域**（`[(0,'=',1)]`）不归一化，会原样保留并作为 restriction 生效——这是唯一正确的做法，但不能靠"删掉该行"来"修正"，那会把"永不可见"变成"全可见"。

### 2.4 域名必须落在**存储字段**上 — CONFIRMED（新的硬校验）

20.0 的 `ir.access._check_domain`（`ir_access.py:190-218`）会 `safe_eval` + `Domain(...).validate(model)`，失败抛 `ValidationError('Invalid domain …')`。而 `Domain.validate` 在字段无 SQL 表示时抛：

```
odoo/orm/domains.py:1022: Field has no SQL representation because it is not stored
```

这条报错在 **19.0 树内不存在**（`git grep "no SQL representation" 19.0` 无结果）→ 19→20 新增的校验。含义：**规则域里出现非存储字段（`compute` 无 `store=True`、`related` 无 store）会直接安装失败**，而 19.0 只是运行时可能出错。

修复方式：把域改写到存储字段，或给计算字段加 `store=True` / `precompute=True`。

### 2.5 手工转换清单（codemod 覆盖不到的部分）

`upgrade_code --script ir-access`（§8）能处理：`ir.model.access.csv` → `ir.access.csv`、`<record model="ir.model.access">` / `<record model="ir.rule">` 从 XML 抽出、真/假域归一化、互斥组（`EXCLUSIVE_GROUPS = {base.group_user, base.group_portal, base.group_public}`）归一、`manifest['data']` 自动改写。

**覆盖不到、必须人工**：

1. **自定义域的语义**。codemod 只做字符串搬运，不判断域的意图。尤其 `('company_id','in',company_ids+[False])` 这类写法在新引擎下的等价改写：
   `['|',('company_id','=',False),('company_id','in',company_ids)]`。
2. **`base.group_public` 的授权**。20.0 lint 明确禁止（`odoo/addons/test_lint/tests/test_security_files.py:14-37`：`ir.access.csv` 里出现 `group_public` 即 error），改 `base.group_everyone`。
3. **`active=False` 的 ACL/规则**。codemod 遇到 `<field name="active" eval="False">` 会 `ERROR: … skipping`（`:547-552`、`:579-584`）——这些记录**不会**被搬过去，必须人工决定是否保留。
4. **`modified_by`（被下游模块改写的记录）**。codemod 会 `WARNING: modified ir.model.access, skipping …`（`:505-507`）并保留原行，人工补齐。
5. **代码里的 `ir.rule` / `ir.model.access` 直接读写**。20.0 这两个模型没了，`self.env['ir.rule'].search(...)` 会 `KeyError`。改为 `self.env['ir.access'].search([('domain','!=',False), ...])`。
6. **`res.groups` 定义必须早于 `ir.access.csv` 加载**（manifest `data` 顺序）。

### 2.6 `res.groups` 本身在 20.0 未重构 — CONFIRMED（确认非回归）

`odoo/addons/base/models/res_groups.py` 两版对照：`_name`、`_rec_name='full_name'`、`_order='privilege_id, sequence, name, id'`、`full_name` 计算字段、`_name_uniq = models.Constraint("UNIQUE (privilege_id, name)")` **完全一致**。20.0 只多了一行 `_clear_cache_name = 'groups'`（`:20`）。

- 所以：**privilege 重构属 19.0**（§13 不谈），19→20 只换了访问文件格式。
- 但 20.0 的 `base_groups.xml` 新增了若干组：`group_user_regular`（`:35`）、`group_sanitize_override`（`:45`）、`group_allow_export`（`:64`）、`group_everyone`（`:92`）。引用这些组的插件在 19.0 上装不了。

---

## 第 3 章 · ORM 与模型 API

### 3.1 `read_group` 换了签名，且旧调用**不报错只出错** — CONFIRMED（静默失效 #1）

```python
# 19.0  odoo/orm/models.py:2755 （文档首行写着 "Deprecated - …"）
def read_group(self, domain, fields, groupby, offset=0, limit=None, orderby=False, lazy=True)

# 20.0  odoo/orm/models.py:1932
def read_group(self, domain, groupby=(), aggregates=(), having=(), offset=0, limit=None, order=None) -> list[tuple]
```

19→20 的位置参数含义**整体左移**：

| 位置 | 19.0 | 20.0 |
|---|---|---|
| 1 | `domain` | `domain` |
| 2 | `fields`（聚合规格） | **`groupby`** |
| 3 | `groupby` | **`aggregates`** |
| 4 | `offset` | `having` |
| 5 | `limit` | `offset` |
| 6 | `orderby` | `limit` |
| 7 | `lazy` | `order` |

后果：`self.read_group(domain, ['amount:sum'], ['partner_id'])` 在 20.0 被解释成"按 `amount:sum` 分组、聚合 `partner_id`"——**能跑，结果全错**。这是 19→20 **最危险的静默失效**，因为没有任何异常。

正确写法：

```python
self.read_group(domain, groupby=['partner_id'], aggregates=['amount:sum'])
# 或直接上 _read_group + _read_group 的 recordset 形态
```

> 自查命令：`git grep -n "read_group(" -- '*.py'` 后逐个人工看第 2/3 个位置参数是不是列表字面量。

### 3.2 访问控制 API 大删并 — CONFIRMED

| 19.0 | 20.0 | 说明 |
|---|---|---|
| `check_access_rights(op, raise_exception=True)` (`models.py:4168`) | **删除** | → `check_access(op)` 抛异常 / `has_access(op)` 返回 bool |
| `check_access_rule(op)` (`:4182`) | **删除** | → 并入 `check_access` / `has_access` |
| `_filter_access_rules(op)` (`:4192`) | **删除** | 内部 `_access_domain(op)` |
| `_filter_access_rules_python(op)` (`:4197`) | **删除** | 无公开替代 |
| `check_field_access_rights(op, field_names)` (`:3442`) | **删除** | → `check_field_access(field, op)` / `has_field_access(field, op)`（20.0 `:2737` / `:2703`） |

**`check_field_access_rights` 的替换不是改名，是换签名**：参数从"操作 + 字段名列表"变成"字段对象 + `Literal['read','write']`"，且一次只判一个字段。批量校验要自己循环：

```python
# 19.0
self.check_field_access_rights('write', ['name', 'vat'])
# 20.0
for fname in ('name', 'vat'):
    self.check_field_access(self._fields[fname], 'write')
```

`check_access` / `has_access` 两版都在（19.0 `:4106/:4123`，20.0 `:3443/:3464`），**不是 19→20 新增**。

### 3.3 被删的模型方法 — CONFIRMED

| 19.0 | 20.0 | 替代 |
|---|---|---|
| `toggle_active()` | **删除** | `action_archive()` / `action_unarchive()`（按钮/动作层） |
| `copy_translations(records)` | **删除** | 无公开替代；需要时用 `with_context(lang=…)` 逐语言 `copy()` |
| `_check_recursion()` / `_check_m2m_recursion(f)` | **删除** | `_has_cycle(field_name=None)`（19.0 已有，20.0 仍是 `:1` 处） |
| `write({'active': False})` | 仍可用 | 但 `toggle_active` 的调用点一律要改 |

`_check_recursion` → `_has_cycle` 的坑：名字像纯改名，实际签名不同（`_has_cycle` 接受可选字段名并返回 bool，旧的是抛 `UserError`）。已在 18→19 轮确认过一次，20.0 只是把旧名删干净。

### 3.4 被 lint 禁用的模型属性 — CONFIRMED

20.0 新增 `odoo/addons/test_lint/tests/test_model_attributes.py`（19.0 无此文件），内容是：

```python
DEPRECATED_MODEL_ATTRIBUTES = [
    ('view_init', ''),
    ('_needaction', ''),
    ('_sql', "check _table or _table_sql"),
    ('_table_query', "overwrite _table_sql"),
    ('_execute_sql', "use self.env.execute_query"),
    ('name_get', "overwrite `_compute_display_name`"),
]
```

同一文件还禁止公开方法使用 `ids` / `context` 作参数名（`:46-62`，`INVALID_NAMES = {'ids', 'context'}`）——因为 RPC 会撞名。

逐条含义：

- **`_table_query` → 覆写 `_table_sql`**：20.0 的 `_table_sql` 是 `@property`（`odoo/orm/models.py:531`），默认返回 `SQL.identifier(self._table)` 并挂上 `_depends` 的 flush 元数据。19.0 的 `_table_query` 是**类属性**（`SQL | str | None`，19.0 `models.py:427`），两者不是同一个东西。SQL 视图模型要改成：

```python
# 19.0
class FooReport(models.Model):
    _table_query = SQL("SELECT ...")

# 20.0
class FooReport(models.Model):
    @property
    def _table_sql(self):
        return SQL("(SELECT ...)")
```

- **`_depends` 是新机制**：声明本模型依赖哪些模型的哪些字段（用于 flush 时机），例如 `20.0 addons/stock/report/report_stock_quantity.py:12`、`addons/product_expiry/report/report_stock_quantity.py:10`。SQL 视图模型几乎都需要它。
- **`name_get` → `_compute_display_name`**：20.0 起 `name_get` 进 lint 黑名单。返回 `(id, name)` 元组列表的旧写法要改成写 `record.display_name`。
- **`_execute_sql` → `self.env.execute_query`**。

### 3.5 缓存：`ormcache` 搬家，`ormcache_context` 消失 — CONFIRMED

| | 19.0 | 20.0 |
|---|---|---|
| 定义 | `odoo/tools/cache.py`（该文件 20.0 **已删除**） | `odoo/orm/cache.py:59` `class ormcache` |
| 导入 | `from odoo.tools import ormcache, ormcache_context` | `@api.ormcache(...)`（`odoo/api/__init__.py:5`）；`from odoo.tools import ormcache` 仍可用但 warning |
| `ormcache_context` | 存在 | **不存在**（`git grep ormcache_context 20.0` = 0） |
| 存储位置 | 进程级 dict | `model.env.transaction.ormcaches__[cache_name]`（`:92`）——**随事务失效** |
| 失效 | `registry.clear_cache()` | `self.env.transaction.invalidate_ormcache()`（codemod `19.4-00-ormcache-on-transaction`） |
| 内省 | `odoo.tools.cache.*` | `odoo.orm.cache.get_cache_size` / `get_cache_key_counter` / `log_ormcache_stats`（`:297/:308/:153`） |

`ormcache_context` 的正确替代：把 context 值折进显式参数（`@api.ormcache('self.env.context.get("x")')` 反而会在跨 context 时产生缓存分叉，20.0 不再提供该工具）。

### 3.6 `Domain` 与裸 SQL 域叶 — CONFIRMED

- `from odoo import Domain` / `from odoo.fields import Domain` 两版都有（`odoo/fields/__init__.py:20`），**不是 19→20 变更**。
- 19→20 变的是**校验强度**：把裸 SQL 对象当域叶，19.0 只在某些路径告警，20.0 的 `Domain.validate` 直接抛（`odoo/orm/domains.py:1022`）。改写为 `Domain.custom(to_sql=lambda table: SQL(...))`。
- 视图修饰符 `in 'x'` / `not in 'x'`（字符串而非元组）→ `== 'x'` / `!= 'x'`；元组成员 `('a','b')` 仍合法。

### 3.7 `models.Constraint` 与 `_sql_constraints` 的真相 — CONFIRMED（非 19→20 变更）

`_sql_constraints` 在 **19.0 已经是 warn-only**（`odoo/orm/model_classes.py:162-165`），20.0 完全相同（`:175-176`），**只警告不建约束**。

```python
# 20.0 odoo/orm/model_classes.py:175-176
if hasattr(model_def, '_sql_constraints'):
    _logger.warning("Model attribute '_sql_constraints' is no longer supported, ...")
```

所以：这条**不是** 19→20 的新断裂，但它是**仍然存在的静默失效**——从 19.0 一路带过来的 `_sql_constraints` 在 20.0 依然不生效。正确写法（两版通用）：

```python
_unique_code = models.Constraint('unique(code, company_id)', 'Code must be unique per company.')
```

约束名 = 属性名（`_unique_code`），不再有 `('name', 'sql', 'msg')` 三元组。

---

## 第 4 章 · 搜索、域与测试

### 4.1 `_name_search` 已经是历史 — CONFIRMED（非 19→20）

两版 `def _name_search` 计数都是 0。19.0 已用 `_rec_names_search` + `_search_display_name`。**不要**把这条当 19→20 的活。

但 20.0 把 `_rec_names_search` 的类型规范得更死：元组（不是列表）。`ir.model` 的实例：`_rec_names_search = ('name', 'model')`（`ir_model.py:230`）。codemod `19.5-00-tuple-rec_names_search` 把 `['name']` 改成 `('name',)`。

### 4.2 `_read_group` 家族 — CONFIRMED

`_read_group` 计数 19.0 17 处 / 20.0 12 处（减少是测试模型合并，不是 API 删除）。核心签名未变：

```python
_read_group(domain, groupby=(), aggregates=(), having=(), offset=0, limit=None, order=None)
```

`_read_group_stage_ids(self, stages, domain)` 两版相同——**`order` 参数的删除属 18→19**。

### 4.3 测试工具 — CONFIRMED

| 19.0 | 20.0 |
|---|---|
| `registry_enter_test_mode()` / `registry_leave_test_mode()` | 两版都建议 `with self.registry_test_mode():`；20.0 保留旧函数（[verify]：本次未逐行核实删除与否，迁移时以 `git grep` 为准） |
| `assertQueriesContain` | 20.0 树内不存在 |
| `assertQueries` / `assertQueryCount` | 保留 |
| 匹配器 | `QueryLike` 及 `Like` / `WhitespaceInsensitive` / `Approx` |

`MockHTTPClient`（patch `requests.sessions.Session.send`、可嵌套）与 HttpCase 的 `update_session` / `csrf_token()` / `file_read(path) -> BinaryBytes` / `mock_datetime_and_now(dt)` 属 19.0 已有能力，本节不再重复（写在这里是为了避免被误当作 19→20 增量）。

---

## 第 5 章 · 视图、前端与 Owl 3

### 5.1 Owl 2.8.4 → Owl 3.0.0 — CONFIRMED（旧结论唯一的"版本归属反了"）

```
17.0  owl.js sha256 = 284adc93a9d044e338897b73e1e57250829f1dce4fb97842bb59b28b5c4d4b4e  (2.8.4)
18.0  owl.js sha256 = 284adc93a9d044e338897b73e1e57250829f1dce4fb97842bb59b28b5c4d4b4e  (2.8.4)
19.0  owl.js sha256 = 284adc93a9d044e338897b73e1e57250829f1dce4fb97842bb59b28b5c4d4b4e  (2.8.4)
20.0  owl.js sha256 = 7bda4f7bd4c71c91ce3219f6d4a063540f524feabc064ff725f36c46a1019eb4  (3.0.0)
```

复现：

```bash
cd /Volumes/ssd-1tb/_repos/odoo
for r in 17.0 18.0 19.0 20.0; do
  b=$(git rev-parse "${r}:addons/web/static/lib/owl/owl.js")
  echo -n "$r "; git cat-file blob "$b" | shasum -a 256
done
```

> 注意 `git show "$r:addons/..."` 在 zsh 里会踩 `$r:a` 变量修饰符，必须写 `"${r}:addons/..."`。

其它物证：20.0 新增 `addons/web/static/lib/owl/owl.d.ts`（TypeScript 声明），bundle 从 closure 风格（260 KB）变成 esbuild IIFE 风格（227 KB）。

Owl 3 的落地改动：

- **`t-call` / `t-snippet-call` 消费的 `t-set` 必须上提到调用之前**（codemod `19.1-00-t-call`）。这是 19→20 最典型的"模板静默失效"：`t-set` 放在 `t-call` 内部时，被调模板读到的变量是 `undefined`，不报错、只是空白。
- `DropdownItem` 只用 `attrs=`；`href=` / `dataset=` 是非法 props。
- 完整迁移助手需显式跑：`odoo-bin upgrade_code --script owl3-migration`（无版本前缀，`--from` 选不中）。

### 5.2 `card` 成为独立视图类型 — CONFIRMED（新增，非改名）

| | 19.0 | 20.0 |
|---|---|---|
| `ir.ui.view.type` 选择项 | `list form graph pivot calendar kanban search qweb` | 上述 + **`('card', "Card")`**（`odoo/addons/base/models/ir_ui_view.py:164`） |
| `<kanban>` 视图 | 存在（173 处） | **仍存在**（183 处）——kanban 没有被删 |
| `<card>` 根视图 | 无（`<card` 计数 0） | **8 个根视图**（`project`、`mrp`、`stock`、`maintenance` 等） |
| 卡片模板 | `<kanban><t t-name="card">…</t></kanban>` | `<card>` 作为**独立 arch 根**（`project_task_views.xml:678-681`：`id="view_task_card"`，arch 是 `<card>…</card>`） |
| 前端解析器 | `kanban_arch_parser.js` | **`addons/web/static/src/views/card/card_arch_parser.js`**，`CARD_ATTRIBUTE = "card"`（`:6`） |

`ir_ui_view.py:1742-1769` 说明两者共存：`view_type == 'card'` 时 arch 子树按普通节点处理；`kanban` 可通过 `card_id` 去取一个 `card` 视图（`_get_view(view_id=int(card_id), view_type='card')`）。

**迁移动作**：`<kanban>` 里的 `<t t-name="card">` 不动也能跑（kanban 仍支持内联卡片）；但社区/Core 的 xml-id 从 `*.view_*_kanban` 改成 `*.view_*_card`，**xpath 继承目标要跟着改**：

| 19.0 xml-id | 20.0 xml-id |
|---|---|
| `project.view_task_kanban` | `project.view_task_card` |
| `project.view_project_kanban` | `project.view_project_card` |
| kanban 上的 `card_ids="%(…view_task_card)d"` | 指向新的 card 视图 |

### 5.3 图标：Font Awesome / `oi-*` → Material Symbols + `data-icon` — CONFIRMED

20.0 新增 lint `odoo/addons/test_lint/tests/test_icons.py`（19.0 无），规则：

- **任何 `fa` / `fa-*` class 出现即 error**；提示 `See …icons.html#migration-from-font-awesome`。
- **`oi-<name>` 形式的旧图标 class 即 error**（除少量修饰类 `filled fw stack pulse spin rotate flip sm lg \d{1,2}x`）。
- 正确写法：`<i class="oi" data-icon="person"/>`、`<i class="oi" data-icon="oi_view-kanban"/>`。
- 新增 `addons/web/icons.py`（19.0 无此文件）：`ICONS` 是 `name → {has_fill, codepoint, tags}` 的 frozendict，含 `'check': {codepoint: 0xE5CA, …}` 等 Material Symbols 名。

`icon=` 属性同步改名（实测取样，`sale` + `stock` 视图）：

| 19.0 | 20.0 |
|---|---|
| `icon="fa-warning text-warning"` | `icon="warning"` |
| `icon="fa-undo"` | `icon="undo"` |
| `icon="fa-history"` | `icon="history"` |
| `icon="fa-area-chart"` | `icon="area_chart"` |
| `icon="fa-refresh"` | `icon="refresh"` |
| `icon="oi-arrow-right"` | **`icon="east"`**（不是 `arrow_right`！） |
| `icon="oi-arrow-up"` | **`icon="north"`** |

→ **没有机械映射表**。`oi-arrow-right` → `east` 这种必须按 `icons.py` 的 `tags` 搜同义词，或直接查 20.0 同位置视图。

### 5.4 ribbon 与表单 xpath — `[verify]`

旧文本列的 20 条表单 xpath（`oe_title` → `//h1`、`oe_subtotal_footer` → `//group[hasclass('oe_subtotal_footer')]`、`navspy` → `div#sale_order_sidebar_button` 等）**本次未逐条复核**，全部降级为 `[verify]`，列在附录 B。

已核实的 xpath 总则（跨版本稳定）：

- 视图标签自 19.0 起即 `<list>`（无 `<tree>`）。
- `[class='X']` 是**精确**匹配；class 串变了就要改继承或换 `hasclass(...)`。
- `string` / `title` **不是**合法继承选择器。
- xpath **不能进入** `t-call` 体——继承被调用的模板，或 xpath 那个 `t-call` 节点本身。

---

## 第 6 章 · HTTP、二进制、报表与工具

### 6.1 路由：`type='json'` 在 20.0 仍是别名 — CONFIRMED

两版同一句源码：

```
19.0 odoo/http.py:815            "Since 19.0, @route(type='json') is a deprecated alias to @route(type='jsonrpc')"
20.0 odoo/http/routing_map.py:191  同上
```

→ 19→20 **不是**硬断裂；改它是"清债"，不是"修崩"。codemod `18.1-02-route-jsonrpc` 在 20.0 树内仍在，`--from 19.0` 会选中。

外部集成仍是 JSON-2 `/json/2/<model>/<method>` 与 XML-RPC `/xmlrpc/2`，20.0 **都还在**——不要把外部客户端迁走。

### 6.2 二进制与报表 — CONFIRMED（部分）

| 项 | 19.0 | 20.0 |
|---|---|---|
| `ir.attachment.datas` | 存在（computed，`_compute_datas`，`ir_attachment.py:254-263`，值是 base64 str） | **删除**；只剩 `raw`（`BinaryValue`，`raw = BinaryBytes(attach.db_datas, filename=attach.name)`，`:384`） |
| `BinaryValue` / `BinaryBytes` 导入 | `from odoo.tools.binary import …`（私有） | `from odoo.tools import BinaryValue, BinaryBytes`（公开） |
| `_render_qweb_pdf(report_ref, …)` | `report_ref`（`ir_actions_report.py:1033`） | `report_ref`（`:675`）——**签名未变** |
| PDF 引擎模块 | — | 新增 `base_report_wkhtmltox`、`base_report_paper_muncher`（CE） |
| 流式响应 | — | `odoo/http/stream.py` |

`ir.attachment.datas` 删除的影响面：`attachment.datas` 在 19.0 是 base64 字符串，20.0 一律 `attachment.raw`（`BinaryValue`，可带 `.filename`）。写侧 `{'datas': base64...}` 在 20.0 会被 `_check_contents` 明确拒绝（`ir_attachment.py:496` 的 `assert … 'datas' not in values`）。

### 6.3 时间/资源 — CONFIRMED

| 19.0 | 20.0 |
|---|---|
| `resource.calendar.leaves.time_type` | **`count_as`**（`working_time` / `absence`，见 `hr_work_entry_type.py:41-44`） |
| `resource.calendar.tz` | 删除 |
| attendance 的 `name` / `day_period` | 删除 |
| `pytz` | `zoneinfo` / `datetime.UTC`（§1.5） |

### 6.4 `request.website` 删除 → `self.env.website` — CONFIRMED

| | 19.0 | 20.0 |
|---|---|---|
| 当前网站对象 | `request.website`（219 次） | **0 次**；改用 `self.env.website`（env 上的属性） |
| 例子 | `if not request.website.has_ecommerce_access():`（`addons/website_sale/controllers/cart.py:32`） | `if not self.env.website.has_ecommerce_access():`（同文件 `:29`） |

`self.env.website` 是 env 属性，模型方法里也能用；旧的 `request.website` 在模型层本来就会
`RuntimeError`（request 未绑定），这次是**连控制器层一起收掉**。

### 6.5 依赖面：`xlwt` 从 requirements 消失，`PyPDF2` 没动 — CONFIRMED

| 包 | 19.0 `requirements.txt` | 20.0 `requirements.txt` |
|---|---|---|
| `xlwt` | `xlwt==1.3.0` | **没有这一行** → `import xlwt` 在标准 20.0 环境 `ImportError` |
| `PyPDF2` | `2.12.1`（py<3.13）/ `PyPDF==5.4.0`（py≥3.13） | **原样保留** → `import PyPDF2` 仍然可用，**不是** 19→20 断裂 |
| `XlsxWriter` | `3.1.9` | `3.1.9`（未变，推荐用它替 `xlwt`） |

这条最容易写反：网上大量"PyPDF2 要换成 odoo.tools.pdf"的建议属于 15→16 时代的旧账，
20.0 的 requirements 还钉着 `PyPDF2`。只有 `xlwt` 是真的被移出依赖清单。

### 6.6 `odoo.http` 包内可选新入口 — `[verify]`

`odoo/http/` 包新增 `stream.py`；`content_disposition` → `odoo.http.stream` 的具体替换关系**本次未逐行核实**，见附录 B。

---

## 第 7 章 · 框架数据模型：base 与 mail

> 本章三条都落在 **`base` / `mail`** 上。它们住在 addons 目录里，却是**基础设施模块**：每个业务模型都继承 `res.partner` 与 `mail.thread`，改这里的字段等于改所有插件的底座，所以按 §0.3 的判据归 **Core**，不归 CE。

### 7.1 `res.partner` 字段 — CONFIRMED

| 19.0 | 20.0 |
|---|---|
| `company_registry` | **删除** → `additional_identifiers` (Json) + `routing_scheme` / `routing_identifier` / `routing_endpoint` |
| `company_type` (Selection) | **删除**（用 `is_company` 布尔判断） |
| `is_vat` (Boolean) | **`has_vat`**（computed，`compute_sql`，`res_partner.py:322`） |
| `peppol_eas` / `peppol_endpoint` | **删除** → `routing_scheme` (Selection) / `routing_identifier` (Char) / `routing_endpoint` (Char) + `available_routing_schemes` (Json) |
| `l10n_latam_identification_type_id` | **删除** → 各本地化的 `*_id_code` / `*_id_value` 对（`l10n_ar_afip_*`、`l10n_co_dian_*`、`l10n_pe_sunat_*`）+ `additional_identifiers` |
| `first_name` / `last_name` / `middle_name`（部分本地化） | → `l10n_ph_first_name` / `_last_name` / `_middle_name` 等 |
| — | `address` / `address_inline` (Char)、`incoterm_id` / `purchase_incoterm_id`、`pickup_delivery_method_id` |

> `company_registry` → `additional_identifiers` 不是"改个名字"：`additional_identifiers` 是 Json，按本地化 **scheme 键**存多个标识。读取侧要按 scheme 取，旧代码 `partner.company_registry` 一律静默 `None`。

### 7.2 `res.bank` 删除 → `res.partner.bank` 扁平化 — CONFIRMED（比旧结论更大）

| | 19.0 | 20.0 |
|---|---|---|
| 模型 `res.bank` | 存在（`odoo/addons/base/models/res_bank.py`） | **不存在**；该文件在 20.0 被 `res_partner_bank.py` 取代 |
| `res.partner.bank.acc_number` | 存在（`_rec_name='acc_number'`） | **`account_number`**（`_rec_name='account_number'`） |
| `res.partner.bank.acc_holder_name` | 存在 | **`holder_name`** |
| `res.partner.bank.acc_type` | 存在 | **`account_type`** |
| `res.partner.bank.sanitized_acc_number` | 存在 | **`sanitized_account_number`** |
| `res.partner.bank.bank_id` (m2o `res.bank`) | 存在 | **删除** |
| `res.partner.bank.bank_name` | `related='bank_id.name'` | **存储字段** `fields.Char()` |
| — | — | **平铺银行地址**：`street` / `street2` / `zip` / `city` / `state_id` / `country_id` / `bank_bic` / `clearing_label_id` / `clearing_number` |

20.0 `res.partner.bank` 的约束也换了名字语义：`_unique_number = models.Constraint('unique(sanitized_account_number, partner_id)', ...)`。

新增模型 `clearing.label`（`clearing_label_id` 的 comodel）。旧文本里"[待核] `acc_number`→`account_number`、`acc_holder_name`→`holder_name`"——**已坐实**，且比旧猜测多两项（`acc_type`、`sanitized_acc_number`）与一项删除（`bank_id`）。

### 7.3 `mail.thread.cc` 删除 — CONFIRMED

19.0 有 `mail.thread.cc`（及测试模型 `mail.test.cc`），20.0 两个都无。抄送能力并入标准 `mail.thread`。任何 `_inherit = ['mail.thread.cc']` → `['mail.thread']`。

`mail` 相关新增（20.0）：`mail.poll` / `mail.poll.option` / `mail.poll.vote`、`discuss.category`、`mail.call.artifact`、`mail.track.mixin`。`mail.tracking.value` 从核心 `mail` 移出 → 新增 CE 模块 **`mail_tracking`**（+ `mail_tracking_mass_mailing`、`mail_tracking_sms`）。


---

## 第 8 章 · `upgrade_code` codemod

### 8.1 真实契约 — CONFIRMED

```bash
odoo-bin upgrade_code --from 19.0 --addons-path /path/to/addons          # 区间 [19.0, 运行版本] 全部脚本
odoo-bin upgrade_code --script ir-access --addons-path /path/to/addons   # 单脚本（子串匹配）
odoo-bin upgrade_code --from 19.0 --glob '**/models/*.py' --dry-run      # 预览
```

`odoo/cli/upgrade_code.py` 的参数与行为（20.0 `:236-290`）：

| 参数 | 说明 |
|---|---|
| `--script` | 与 `--from` **互斥**，必须二选一（`add_mutually_exclusive_group(required=True)`） |
| `--from` | 起始版本，**含** |
| `--to` | 结束版本，**含**，默认 = 当前运行版本 |
| `--glob` | 默认 `**/*` |
| `--dry-run` | 只列出将改写的文件 |
| `--addons-path` | 逗号分隔；独立运行时必填 |

**没有 `-m` / `-u` 参数**。退出码：

```python
is_dirty = migrate(**vars(options))
sys.exit(int(is_dirty))          # 1 = 有文件被改写
```

→ CI 门禁可以直接用：非 0 表示还有 codemod 未应用（或需要 review）。

### 8.2 19→20 实际会跑的脚本（20.0 树内清单，共 19 个）— CONFIRMED

**关键事实**：`19.0` 树内只有 **9 个**脚本，**没有任何 `19.x-*`**。所有 `19.1` / `19.3` / `19.4` / `19.5` 脚本**只存在于 20.0**——它们就是"19→20 的 codemod"，版本前缀取的是升级服务侧的 `--from` 下界（`(19,0) ≤ (19,1) ≤ (20,0)` 为真，所以 `--from 19.0` 会选中）。

| 脚本 | 改写内容 | 归属 |
|---|---|---|
| `17.5-01-tree-to-list` | `view_mode` / arch 里 `tree`→`list` | legacy（17.5） |
| `18.1-00-sql-constraint` | `_sql_constraints` → `models.Constraint` | legacy（18.1） |
| `18.1-02-route-jsonrpc` | 路由 `type='json'` → `jsonrpc` | legacy（18.1，源码注释说 19.0） |
| `18.2-00-l10n-translate` | 本地化科目模板翻译 | legacy |
| `18.3-00-l10n-fiscal-position-taxes` | 财税位置税种映射 | legacy |
| `18.5-00-deprecated-properties` | `.(cr\|uid\|context)` → `.env.*` | legacy |
| `18.5-00-domain-dynamic-dates` | 域内联一元负号常量 | legacy |
| `18.5-00-no-tax-tag-invert` | 税种 `formula` 符号 | legacy |
| **`19.1-00-t-call`** | 把被 `t-call`/`t-snippet-call` 消费的 `t-set` 上提 | **19→20**（Owl 3） |
| **`19.3-00-account-groups`** | `account.group` CSV/数据 → `account.account` 层级 + `parent_id` | **19→20** |
| **`19.3-00-account-report-foldable`** | `foldable` XML 布尔归一 | **19→20** |
| **`19.3-00-base64-in-xml`** | 内联 `type="base64" … file=` 载荷 | **19→20** |
| **`19.4-00-ir-access`** | `ir.model.access.csv` + `ir.rule` XML → `security/ir.access.csv` | **19→20**（头号） |
| **`19.4-00-ormcache-on-transaction`** | `registry.clear_cache` → `transaction.invalidate_ormcache` | **19→20** |
| **`19.5-00-tuple-rec_names_search`** | `_rec_names_search = ['name']` → 元组 | **19→20** |
| `owl3-migration` | Owl 3 完整迁移助手（无版本前缀，`--from` 选不中，须 `--script`） | 工具 |
| `17.5-00-example` | 示例/模板 | 工具 |
| `tools_etree` / `tools_js_expressions` | 可导入的辅助库 | 工具 |

> **旧文本里的 `20.0-00-search-date-filters` 不存在**：20.0 树内没有 `20.0-*` 前缀脚本。任何"跑 `20.0-00-xxx`"的建议都是臆造。

### 8.3 `19.4-00-ir-access` 的真实行为 — CONFIRMED

从 `19.4-00-ir-access.py` 读出的契约：

1. **扫描范围**：`manifest['data']` 中文件名含 `security` 或 `access` 的条目（`:480-485`），只处理 `*ir.model.access.csv` 与 `.xml`。
2. **抽取**：CSV 按表头定位 `model_id*` / `group_id*` 列（`:494-495`）；XML 用 `//record[@model='ir.model.access']` 与 `//record[@model='ir.rule']`（`:541`、`:573`）。
3. **模型名解析**：`model_decimal_precision` 这类 xml-id 通过扫描所有 `.py` 里的 `_name`/`_inherit` 反查技术名（`:628-644`，正则见 `:737-746`）；查不到就原样保留（`[verify]` 需人工看）。
4. **无组 ACL** → `base.group_everyone`（`:517-519`）。
5. **规则的多组拆行**：一个 `ir.rule` 的 `groups` m2m 拆成 N 行（`:602-606`）。
6. **规则的 `operation` 收窄**：`ir.rule` 的 `perm_*` 缺省视为真（`:595-600` 的 `is None or literal_eval(...)`），因此规则默认覆盖 `crud`；随后在 `convert()` 里被"本模块及其依赖已有的 ACL 允许的操作"裁剪（文件头 `WELCOME_MESSAGE:286-288`）。
7. **去重**：`subsumes(acc1, acc2)`（`:341-356`）判冗余——同模型 + 组被包含 + 操作超集 + 域被蕴含 → 丢后者。
8. **输出**：`security/ir.access.csv`（若模块 manifest 里已有任何 `security/` 文件）否则放模块根的 `ir.access.csv`（`:401`）；同时自动往 manifest 的 `data` 插入该文件名（`:414-448`）。
9. **删除**：`ir.model.access.csv` 抽空则整文件 `content = None`（= 删文件）并从 manifest 摘除（`:524-534`）；XML 去节点后若无 `delete/function/menuitem/record/template` 则同样删文件（`:610-626`）。

**日志等级即行动清单**：`INFO` = 正常；`WARNING` = 部分处理需人工看（`modified by` 记录被跳过）；`ERROR` = **未处理**（`active` 字段、无 model 的记录被跳过）。

### 8.4 自写脚本

```python
def upgrade(file_manager):
    files = [f for f in file_manager if f.path.suffix == '.py']
    for fileno, file in enumerate(files, start=1):
        if 'old_api(' in file.content:
            file.content = file.content.replace('old_api(', 'new_api(')
            file_manager.print_progress(fileno, len(files))
```

- 文件对象：`path`（pathlib）、`addon`、惰性 `content`（赋值不改 = 无操作；赋 `None` = 保存时删除）。
- 管理器：迭代 / `len` / `get_modules()` / `get_file(module, name)` / `add_to_summary(msg)` / `print_progress(cur, total, file_name)`。
- 自定义脚本必须放进 `odoo/upgrade_code/`（`migrate()` 里 `script_path.relative_to(UPGRADE)` 做目录护栏，`:200`）。
- **模块名解析的护栏**：`migrate()` 的 `script` 支持子串匹配，但**唯一命中才生效**，多命中直接 `FileNotFoundError`（`:196-199`）。

---

# 第二部分 · CE 应用（Community addons）

> **本部分收录**：社区版**业务插件**的模型、字段与工作流断裂，按依赖顺序排列（`product`/`uom` → 库存制造 → 会计支付银行 → 人力 → 销售网站）。框架级 API 与 `base`/`web`/`mail` 不在此列，见第一部分。

---

## 第 9 章 · 库存、制造与单位

### 9.1 `stock.scrap` 模型删除 — CONFIRMED（合并，不是改名）

| | 19.0 | 20.0 |
|---|---|---|
| 模型 `stock.scrap` | 存在（`addons/stock/models/stock_scrap.py`） | **不存在** |
| `addons/stock/models/stock_scrap.py` | 存在 | **删除**；新增 `stock_scrap_reason_tag.py` |
| `addons/stock/views/stock_scrap_views.xml` | 存在 | **删除**；新增 `stock_scrap_reason_tag_views.xml` |
| 承载者 | 独立模型 | `stock.move`（`is_scrap = fields.Boolean(readonly=True)`，`stock_move.py:139`） |

20.0 新增的相关字段：

| 模型 | 字段 | 说明 |
|---|---|---|
| `stock.move` | `is_scrap` (Boolean, readonly) | 报废标记；`stock.move.line.is_scrap` 同名字段 |
| `stock.move` | `scrap_reason_tag_ids` (m2m) | 报废原因改为标签 |
| `stock.move` | `should_replenish_scrapped` (Boolean) | 是否补货 |
| `stock.move` | `product_value_ids` (o2m) | 与库存估值打通（§9.4） |
| `stock.lot` | `is_scrap` (Boolean, compute) | `stock_lot.py:64`，由 move line 反推 |
| 新模型 | `stock.scrap.reason.tag` | 原因标签 |

**迁移动作**：

- `stock.scrap` 的所有引用（`scrap_id` 外键在 20.0 `stock.move` 上**已删除**）→ 改为 `stock.move` + `is_scrap=True` 的域。
- 报废向导（`stock.scrap` 的 create/write 流程）→ `stock.move` 直接建记录，或用 `stock.zero.demand.confirmation` 等 20.0 新向导（`[verify]`，按业务路径核）。
- 报表 `report.stock.label_*` / `report.stock.report_reception` 在 20.0 被新模型取代（§9.5）。

### 9.2 `stock.return.picking` 向导删除 — CONFIRMED

| | 19.0 | 20.0 |
|---|---|---|
| 模型 `stock.return.picking` / `.line` | 存在（`addons/stock/wizard/stock_picking_return.py`） | **不存在** |
| 退货入口 | 向导 `_create_return()`（`stock_picking_return.py:161`） | 模型方法 `stock.picking._create_return()`（`stock_picking.py:976`） |
| 新增字段 | — | `stock.picking.return_reason_id` (m2o)、`allow_spontaneous_returns` (Boolean)、`show_return` (Boolean) |

调用点改写：`self.env['stock.return.picking'].with_context(active_id=...).create({...}).action_create_returns()` → 直接 `picking._create_return()`（并把退货原因走 `return_reason_id`）。

### 9.3 `uom.uom.rounding` 删除 — CONFIRMED

| | 19.0 | 20.0 |
|---|---|---|
| `rounding` 字段 | `fields.Float(compute="_compute_rounding")`（`addons/uom/models/uom_uom.py:39`） | **删除** |
| `_compute_rounding` | `:62-67`，docstring 原文："Set in a compute to ensure compatibility with previous calls to `uom.rounding`" | **删除** |
| 取整来源 | 单位自带 `rounding` | 统一走"Product Unit"小数精度：`round()` → `tools.float_round(value, precision_digits=digits, rounding_method=...)`（`:108-112`） |

影响：任何 `product_uom.rounding`、`uom.rounding`、`self.env.ref('uom.product_uom_unit').rounding` 都 `AttributeError`。

替代：`uom.round(value)`；需要**精度数值**本身时，就用被删掉的那个 compute 的原文——`10 ** -self.env['decimal.precision'].precision_get('Product Unit')`。

**连核心自己都忘了改**：20.0 里 `sale.order.line._get_rounding`（`addons/sale/models/sale_order_line.py:2293-2295`）与 `purchase.order.line._get_rounding`（`addons/purchase/models/purchase_order_line.py:929-931`）仍写着 `return self.product_uom_id.rounding` / `return self.uom_id.rounding`，而这两个 helper 全树**没有任何调用点**——是死代码。照抄它们就等于把一个必崩的写法搬进你的模块。

> 反例提醒：`res.currency.rounding`、`account.cash.rounding` 是**另外两个字段**，20.0 都还在。只有接收者是 uom 的 `.rounding` 才是 19→20 事项。

同批新增（可选）：`uom.uom.unece_code`、`is_unece_code_supported`（UN/ECE 计量单位代码，EDI 用）。

> 提醒：19.0 已经把 `uom.uom` 树化（`_parent_name='relative_uom_id'`、`relative_factor`），那是 **18→19**。19→20 只删了 `rounding`。

### 9.4 `stock.move` 字段改名与搬迁 — CONFIRMED

| 19.0 | 20.0 | 类型 |
|---|---|---|
| `product_uom` | **`uom_id`** | 改名（`stock.move`、`stock.move.line` 同批） |
| `location_final_id` | **`forecasted_location_id`** | 改名 |
| `scrap_id` | — | **删除**（报废合并，§9.1） |
| `manual_consumption` | — | 删除 |
| `order_finished_lot_ids` | — | 删除 |
| `show_operations` | — | 删除（`stock.picking` 同删） |
| — | `uom_id`、`quantity_product_uom`、`origin_company_id`、`order_partner_id`、`cogs_aml_ids`、`invoice_line_ids`、`product_value_ids` | 新增 |

> **`product_uom` → `uom_id` 是静默失效**：`record.product_uom` 在 20.0 返回 `False` 而不是抛异常（`fields` 未定义 → `AttributeError`；但如果是 `record.read(['product_uom'])` 或 `values.get('product_uom')` 就静默为 `None`）。库存数量、价格换算、报表全错。

### 9.5 标签与条码报表重构 — CONFIRMED

`report.*` 系列在 20.0 被 `*_label_layout` 取代：

| 19.0 | 20.0 |
|---|---|
| `report.product.report_producttemplatelabel2x7/4x7/4x12/4x12noprice/dymo` | `report.product.label.base`、`report.product.report_product_label_dymo/pdf/zpl` |
| `report.stock.label_lot_template_view`、`report.stock.label_product_product_view` | `stock.location.label.layout`、`stock.package.label.layout`、`stock.picking.type.label.layout`、`mrp.finished.product.label.layout` |
| `report.stock.report_reception` | `report.stock.label_*` 家族 + `stock.picking.type.label.layout` |
| `stock.quantity.history` | — |

`stock_picking_batch` **模块**并入 `stock`（模型名 `stock.picking.batch` 不变，只改 `depends`）；`delivery_stock_picking_batch` 同时删除。

### 9.6 单位与产品模型搬家 — CONFIRMED

| 19.0 | 20.0 |
|---|---|
| `website.base.unit`（在 `website_sale/models/website_base_unit.py`） | `product.base.unit`（在 `product/models/product_base_unit.py`） |

`product.template` 的其他 19→20 变化：

| 19.0 | 20.0 |
|---|---|
| `expense_policy` (Selection) | **`reinvoice_policy`**（+ `visible_reinvoice_policy`） |
| `service_to_purchase` (Boolean) | 删除 |
| `property_price_difference_account_id` | 删除 |
| — | `is_published`、`free_qty`、`minimum_quantity`、`store_by`、`suggest_accessory_products` / `suggest_alternative_products` / `suggest_optional_products`、`fixed_pricelist_rule_ids` |

`is_storable` **确实搬了**：19.0 在 `addons/stock/models/product.py` 里对 `product.template` 声明，20.0 落在核心 `addons/product/models/product_template.py:127`。字段名没变，所以没有迁移动作，但「不装 `stock` 也能看到 `is_storable`」是 20.0 的新事实。

`res.partner.company_type` **在 20.0 删除**（`res_partner.py` 里 11 处用法 → 0 处），由布尔 `is_company` 承担；同批 `company_registry` → `additional_identifiers`（Json，按本地化方案分键）。

### 9.7 制造：`mrp.production.show_produce_all` 删除 — CONFIRMED

| | 19.0 | 20.0 |
|---|---|---|
| 字段 | `show_produce_all = fields.Boolean(compute='_compute_show_produce', help='Technical field to check if produce all button can be shown')`（`addons/mrp/models/mrp_production.py:291`） | **不存在**（全树 0 次） |
| "全部生产"按钮的可见性 | 由该技术字段统一控制 | 改为视图里**逐按钮**写 `invisible`（`addons/mrp/views/mrp_production_views.xml:277-284` 四个 `button_mark_done` 变体） |

用量对比：`show_produce_all` 19.0 **135** 次 → 20.0 **0** 次。继承 `mrp.production` 表单并
`xpath` 到"Produce"按钮的模块，必须改判据（`state` + 数量），不要再去读这个字段。

---

## 第 10 章 · 会计、支付与银行

### 10.1 `account.group` 删除 → `account.account` 自层级 — CONFIRMED

| | 19.0 | 20.0 |
|---|---|---|
| 模型 `account.group` | 存在 | **不存在** |
| 科目分组 | `account.account.group_id` → `account.group`（19.0 `account_account.py:113`） | `account.account.parent_id` → `account.account`（`account_account.py:133`）+ 计算 `parent_ids` (m2m, `:142`) |

`parent_ids` 由 `parent_path` 反推（`:406-408`）：

```python
account.parent_ids = self.browse(int(pid) for pid in account.parent_path.split('/') if pid)
```

`code` / `name` 的计算都 `depends=['code','parent_ids']` / `['name','parent_ids']`（`:52`、`:60`）——即"科目编码随父级级联"的逻辑从 `account.group` 搬到了科目自身。

迁移动作：

- `account.group` 的 CSV/XML 数据 → `account.account` 记录 + `parent_id`。codemod `19.3-00-account-groups` 会做这件事。
- `account.group` 上的 `foldable` XML 布尔归一 → codemod `19.3-00-account-report-foldable`。
- 任何 `env['account.group']` → `env['account.account']`；`group_id` → `parent_id`。

### 10.2 `account.move.checked` → `review_state` — CONFIRMED（语义反转）

| | 19.0 | 20.0 |
|---|---|---|
| 字段 | `checked = fields.Boolean(...)`（`account_move.py:317`），`_compute_checked`（`:2432`） | **删除** |
| 替代 | — | `review_state = fields.Selection(...)`（`account_move.py:320`），取值含 `todo` / `anomaly` / … |
| 索引 | — | `_checked_idx = models.Index("(journal_id) WHERE (review_state IN ('todo','anomaly'))")`（`:823`） |
| 权限 | — | `_get_review_state_access_groups()` / `_check_review_state_access()`（`:3896/:3902`） |

**不是布尔改名**：`checked=False` 在 20.0 对应 `review_state` 的多个取值（`todo`/`anomaly`/…），反向也不唯一。任何 `if move.checked:` / `move.checked = True` 都必须按业务重写，不能机械替换。

### 10.3 `account.move` 的 JSON 化 — CONFIRMED（类型变更，静默）

| 字段 | 19.0 | 20.0 |
|---|---|---|
| `tax_totals` | Binary | **Json** |
| `needed_terms` | Binary | **Json** |
| `payment_term_details` | Binary | **Json** |
| `invoice_payments_widget` | Binary | **Json** |
| `invoice_outstanding_credits_debits_widget` | Binary | **Json** |

含义：19.0 里这些字段存的是 base64 编码的 JSON 字符串，读出来要 `json.loads(base64.b64decode(...))`；20.0 直接是 dict/list。**读侧不报错但拿到的是 str 而非 dict**，`widget['content']` 会 `TypeError` 或静默取空。写侧 `json.dumps` 后赋给 Json 字段会双重编码。

### 10.4 `payment.provider` 保留，`state` 删除 — CONFIRMED（纠正旧结论）

| | 19.0 | 20.0 |
|---|---|---|
| 模型 `payment.provider` | 存在 | **仍然存在**（`addons/payment/models/payment_provider.py:20`） |
| `state` (Selection: `disabled`/`test`/`enabled`) | 存在（`payment_provider.py:41`） | **删除** |
| — | — | `is_live` (Boolean)、`is_published` (Boolean)（`:41-56`） |
| `_order` | `module_state, state desc, sequence, name` | `module_state desc, is_published desc, sequence, name` |

所以正确说法是"**一个三值状态拆成两个布尔**"，不是"模型移除"，也不是"字段改名"：

| 19.0 `state` | 20.0 |
|---|---|
| `disabled` | `active=False` |
| `test` | `active=True, is_live=False` |
| `enabled` | `active=True, is_live=True`（+ `is_published` 控制网站可见） |

`is_published` 的语义来自 19.0 的 `_onchange_state_switch_is_published`（`self.is_published = self.state == 'enabled'`）。


---

## 第 11 章 · 人力（本节是 19→20 的第二大断裂区）

### 11.1 `hr.leave.type` 删除 → `hr.work.entry.type` — CONFIRMED（旧结论写反了）

| | 19.0 | 20.0 |
|---|---|---|
| `hr.leave.type` | 存在（`addons/hr_holidays/models/hr_leave_type.py:34`） | **不存在**；`hr_leave_type.py` 从 `hr_holidays/models/` 删除 |
| `hr.work.entry.type` | 存在（`addons/hr_work_entry/models/hr_work_entry_type.py`） | **存在且成为唯一"时间类型"**（`_description = 'Time Type'`） |
| `hr_holidays/models/hr_work_entry_type.py` | 无 | **新增**（请假侧对 `hr.work.entry.type` 的扩展） |

**`hr.work.entry.type` 就是改名目标**（旧文本"S 不是改名目标"是错的）。字段用量计数可以直接定案（口径：`addons/hr_holidays/*` + `addons/hr/*`）：

```
holiday_status_id      723 (19.0) →     0 (20.0)
leave_type_id            2 (19.0) →     0 (20.0)
work_entry_type_id       0 (19.0) →  1368 (20.0)
```

`hr.leave` 的字段级对应：

| 19.0 | 20.0 |
|---|---|
| `holiday_status_id` (m2o `hr.leave.type`) | **`work_entry_type_id`** (m2o `hr.work.entry.type`) |
| `holiday_status_requires_allocation` | **`work_entry_type_requires_allocation`** |
| `leave_type_request_unit` | **`work_entry_type_request_unit`** |
| `leave_type_support_document` | **`work_entry_type_support_document`** |
| `leave_type_increases_duration` | **`work_entry_type_increases_duration`** |
| `request_unit_half` / `request_unit_hours` (Boolean 对) | **`request_duration`** (Selection) + `request_date_hour_from` / `_to` (Datetime) |
| `employee_overtime` / `overtime_deductible` | **删除**（加班规则模型整组删除） |
| — | `count_as` (Selection: `working_time` / `absence`)、`time_rule_id`、`allowed_work_entry_type_ids`、`is_time_rule_trimmed` |

同一个 `count_as` 也替换了 `resource.calendar.leaves.time_type`（§6.3）。

### 11.2 `hr.work.entry` 删除 → `hr.time.rule` — CONFIRMED（架构级）

| | 19.0 | 20.0 |
|---|---|---|
| `hr.work.entry` 模型 | 存在（`addons/hr_work_entry/models/hr_work_entry.py`） | **不存在**；该文件删除 |
| — | — | `hr.time.rule`（`addons/hr_work_entry/models/hr_time_rule.py`）+ `hr.time.rule.source.mixin` |
| 产出方式 | 物化每条工作区间记录 | **按规则在内存中切分区间**（`_Iv` NamedTuple + `resolve_intervals_by_sequence`） |
| `hr_holidays` | — | 新增 `hr_time_rule.py`、`hr_time_rule_allocation_log.py` |

20.0 `hr_time_rule.py` 的区间管道（`:20-30`）用 `_Iv(start, end, wet, source, rule, acc, pp)` 表示一段区间，`resolve_intervals_by_sequence` 按 `sequence` 在重叠区间里裁决归属。这意味着：

- **定制 `hr.work.entry` 的写入逻辑（很多考勤/薪酬插件都做）在 20.0 无处可挂**，必须改写为 `hr.time.rule` 的规则声明或覆写区间解析。
- `hr.work.entry` 的报表/导出（EE 的 `hr.work.entry.export.mixin`、`hr.work.entry.report` 都在 20.0 EE 删除）→ 由 `hr.export.work.entries` 取代（CE 20.0 新模型）。

### 11.3 加班规则模型整组删除 — CONFIRMED

19.0 → 20.0 删除：`hr.attendance.overtime.line`、`hr.attendance.overtime.rule`、`hr.attendance.overtime.ruleset`（CE）以及 EE 的 `hr.attendance.overtime.*` 同族。替代走 `hr.time.rule` 的 `pp`（premium pay）累加器。

### 11.4 其他 HR 模型增删 — CONFIRMED

| 19.0 | 20.0 |
|---|---|
| `hr.version.wizard` | 删除 |
| `hr.contract.type` | 删除 |
| `hr.departure.wizard` | → `hr.employee.departure`（+ `load.public.holiday.wizard`） |
| `hr.employee.certification.report` | 删除 |
| `hr.expense.post.wizard` | 删除 |
| `hr_holidays_homeworking` / `hr_homeworking` / `hr_homeworking_calendar` / `hr_hourly_cost` / `hr_org_chart` | 模块删除（`hr_address_extended` 新增） |
| — | `hr.employee.type`、`hr.job.tag`、`hr.leave.employee.report`、`hr.export.work.entries` |

---

## 第 12 章 · 销售、网站与业务杂项

### 12.1 站点销售插件合并 — CONFIRMED

| 19.0 模块 | 20.0 |
|---|---|
| `website_sale_wishlist` | 并入 **`website_sale`** |
| `website_sale_comparison` | 并入 **`website_sale`** |
| `website_sale_stock_wishlist` / `website_sale_comparison_wishlist` / `website_sale_collect_wishlist` | 删除 |
| `website_sale_autocomplete` | 删除（→ `website_address_autocomplete`） |

XML-id 与新模板（`[verify]` 具体名称按 20.0 `website_sale` 树核）：`website_sale.product_wishlist`、`website_sale.product_compare`、`website_sale.model_product_wishlist`；加购按钮从 `a[@id='add_to_cart']` 变 `button[@name='add_to_cart']`。

### 12.2 模块级增删（CE）— CONFIRMED

| 删除（节选重要项） | 新增（节选重要项） |
|---|---|
| `base_iban`、`base_vat`（并入 `base`，见下） | `base_report_wkhtmltox`、`base_report_paper_muncher` |
| `hr_work_entry_holidays`、`hr_homeworking*`、`hr_org_chart`、`hr_hourly_cost` | `hr_address_extended`、`hr_calendar_google` |
| `l10n_latam_base`（模型 `l10n_latam.identification.type` 删除） | `l10n_eu_account_vies`、`l10n_pk_edi`、`l10n_ph_invoice` |
| `l10n_dk_nemhandel*`、`l10n_dk_oioubl`、`l10n_tr_nilvera*`（CE 侧） | `l10n_tr_nilvera*`（迁到 EE）、`l10n_gr_edi_delivery_note` |
| `stock_picking_batch`（并入 `stock`）、`delivery_stock_picking_batch` | `pos_stock`、`printer`、`mrp_delivery`、`purchase_alternative*` |
| `purchase_requisition_sale` | `crm_sale_project`、`sale_project_margin`、`website_sale_project` |
| `iot_base`、`iot_box_image` | `iot_webserial` |
| `account_peppol_advanced_fields`、`account_peppol_response` | `account_payment_custom`、`mail_tracking*`、`portal_discuss`、`populate` |
| `test_*` 十余个（`test_orm`、`test_convert`、`test_converter`、`test_access_rights`、`test_inherits`、`test_read_group`、`test_rpc`、`test_search_panel`、`test_translation_import`、`test_action_bindings`、`test_auth_custom`、`test_mimetypes`、`test_testing_utilities`） | `test_base`、`test_l10n`、`test_populate`、`test_tests`、`test_translation`、`test_translation_mode`、`test_utm`、`test_web` |

> **`base_iban` / `base_vat` 的处置**：两个模块在 20.0 CE 消失，功能并入 `base`。插件 `depends: ['base_vat']` 在 20.0 装不上——删掉即可（校验已内置）。`[verify]` 具体合并位置本次未逐行核。

### 12.3 `sale.order` — CONFIRMED（小改）

`SALE_ORDER_STATE` 两版都是 `draft/sent/sale/cancel`（19.0 `sale_order.py:27-31`）。20.0 新增：

- `locked = fields.Boolean(...)`（`sale_order.py:98`）——"锁定"从状态变成布尔标记。
- `state` 上加 `group_expand=True`（`:93`）。

任何按 `state == 'done'` 写的代码在 19.0 就已经不成立，改成 `locked` 才是 20.0 的正确迁移。

### 12.4 `utm.source.mixin` 删除 — CONFIRMED

19.0 有 `utm.source.mixin`、`utm.test.source.mixin`、`utm.test.source.mixin.other`；20.0 三个都无。`utm.mixin` 仍在。改用 `utm.mixin` 的 `source_id`。

---

# 第三部分 · EE 应用（Enterprise modules）

> **本部分收录**：只在企业版仓库中发布的模块族。CE 侧不受影响；EE 在**同名 CE 模型**上加字段这类改动，所有权仍按定义处算（记在第二部分），第三部分只留跨区指针。

---

## 第 13 章 · Enterprise（EE）

> 全部标 `[EE-verify]` 的条目已对照 EE 20.0 树做过模型集与 manifest 核对；字段级细节仍需按项目复核。

### 13.1 FSM 整族迁移：`industry_fsm*` → `planning_field_service*` — CONFIRMED

这是 EE 侧最大的一次产品线迁移。

| | 19.0 | 20.0 |
|---|---|---|
| 应用模块 | `industry_fsm`（name="Field Service"，`summary="Schedule and track onsite operations, time and material"`） | `planning_field_service`（name="Field Service"，`summary="Plan intervention in planning"`） |
| `depends` | `['project_enterprise', 'timesheet_grid', 'base_geolocalize']` | **`['planning', 'web_map', 'base_geolocalize', 'portal_rating']`** |
| 承载模型 | `project.task`（FSM 是对 project 的扩展） | **`planning.slot`**（FSM 变成 planning 的应用） |
| 伴生模块 | `industry_fsm_sale` / `_sale_report` / `_report` / `_stock` / `_sms` / `_repair` / `_subscription`、`helpdesk_fsm*`、`documents_fsm`、`l10n_din5008_industry_fsm` | `planning_field_service_sale*` / `_stock` / `_sms` / `_worksheet` / `_repair`、`helpdesk_planning_field_service*`、`l10n_din5008_planning_field_service` |
| 跟踪模型 | `fsm.stock.tracking` / `fsm.stock.tracking.line` | **`field.service.stock.tracking`** / `field.service.stock.tracking.line` |
| 报表 | `report.industry_fsm.worksheet_custom`、`report.project.task.user.fsm`、`worksheet.template.load.wizard` | 删除 |

**结论**：不是"`industry_fsm` 并入 `project`"，而是"**Field Service 从 Project 应用迁到 Planning 应用**"。任何基于 `project.task` 写死的 FSM 定制，在 20.0 要重做到 `planning.slot` 上。

### 13.2 AI 家族重组 — CONFIRMED（模块级）

| 19.0 | 20.0 |
|---|---|
| `ai_app` | 删除 |
| — | 新增约 40 个：`ai_agentic`、`ai_agentic_documents`、`ai_agentic_knowledge`、`ai_mcp`、`ai_product`、`ai_sale`、`ai_stock`、`ai_project`、`ai_purchase`、`ai_documents_fleet`、`ai_hr_recruitment_integration_website_livechat`、`ai_marketing_automation*`、`ai_website_*`、`ai_calendar`、`ai_cloud_storage`、`ai_esg`、`ai_helpdesk`、`ai_timesheet_grid`、`ai_html_builder`、`ai_social`、`ai_mass_mailing` |
| `esg_csrd` / `esg_csrd_ai` / `esg_csrd_hr` / `esg_csrd_hr_fleet` / `esg_project` | **并入 `ai_esg`** |

模型级：新增 `ai.session`、`ai.session.event`、`ai.skill`、`ai.tool`、`ai.mcp.request.dispatcher`、`ai.embedding.mixin`、`ai.web.page`、`ai.website.service`、`ai.automation.trigger`、`ai.preview.card.mixin`、`ai.add.knowledge.articles`、`ai.attachment.vacuum`、`ai.web.scraper.batch`；`ai.topic` 删除。

### 13.3 固定资产 — CONFIRMED

| 19.0 | 20.0 |
|---|---|
| `account.asset`（`state='model'` 复用同一模型表达"模型"） | **`account.depreciation.model`**（独立模型）+ `account.asset.variant` + `depreciation.ledger.wizard` + `certificate.wizard` |

### 13.4 薪酬 — CONFIRMED

| 19.0 | 20.0 |
|---|---|
| `hr.payslip.input.type` | **删除**，并入 `hr.salary.rule` |
| `hr.payroll.dashboard.warning`、`hr.payroll.index`、`hr.payroll.note`、`hr.payroll.edit.payslip.*` | 删除 |
| `l10n_be_hr_payroll_{acerta,dimona,partena,prisma,sd_worx,ucm}`（6 个导出模块 + 6 个员工模型） | 删除 |
| `l10n_fr_hr_payroll` / `_account`、`l10n_us_hr_payroll_adp`、`l10n_hk_hr_payroll_empf`、`l10n_it_hr_payroll_sd_worx` | 删除 |
| — | `l10n_{iq,kw,om,ph}_hr_payroll` + `_account`、`l10n_sa_hr_payroll_attendance`、`l10n_sa_hr_payroll_gosi`、`l10n_hk_autopay` / `l10n_hk_payment_autopay` |

`hr.payslip.input` 改挂 `salary_rule_id`；`code` / `name` / `input_suffix` / `user_instructions` 转 related。**`input_usage_payslip` 是 `hr.salary.rule` 上既有布尔，不是替代模型**（旧文本这条纠正是对的，保留）。

### 13.5 其他 EE 模块级 — CONFIRMED

| 19.0 | 20.0 |
|---|---|
| `pos_blackbox_be`（+ 7 个伴生） | 删除 |
| `pos_iot_ingenico`、`pos_restaurant_urban_piper`、`pos_urban_piper_*`（3 个） | 删除；新增 `pos_self_order_urban_piper` |
| `mrp_workorder_iot`、`mrp_workorder_expiry`、`quality_mrp_workorder_iot` | 删除；新增 `mrp_iot`、`quality_control_iot_webserial`、`obox*` 家族（7 个） |
| `voip_onsip`、`whatsapp_oauth` | 删除；新增 `voip_cloud_storage_google`、`voip_project`、`voip_sale`、`spreadsheet_dashboard_voip` |
| `account_winbooks_import`、`documents_fsm` | 删除 |
| `l10n_es_reports_2024` / `_2025`、`l10n_mx_reports_closing`、`l10n_mx_xml_polizas`、`l10n_nl_returns`、`l10n_se_returns`、`l10n_pk_reports`、`l10n_pl_reports_*`（3 个） | 删除 |
| — | `account_reports_spreadsheet`、`spreadsheet_edition_account`、`account_direct_debit`、`account_loans_extract`、`data_merge_product`、`stock_pricer`、`timesheet_grid_calendar` |

---

# 跨区域 · 迁移作业

> 清单不按区域拆：一次真实迁移必然同时穿过 Core、CE、EE 三段。读完三部分再来执行这一章。

---

## 第 14 章 · 迁移实战清单

### 14.1 六步执行顺序

1. **底座**：Python 3.12（≤3.14）、PostgreSQL 16、拉 20.0 源码与插件树，建干净分支。
2. **扫描**：`python3 odoo-migration/odoo-19-to-20-migration/scripts/scan_addon.py /path/to/addons`（exit 1 = 有发现）。先看 `depends` 类命中的**已删模块**，那是装不上的硬伤。
3. **codemod 先跑**：`--dry-run` → 真跑 → `git diff` 逐文件 review。**重点看 `19.4-00-ir-access` 的输出**，并回读日志里所有 `WARNING` / `ERROR` 行。
4. **人工映射**（scanner 标 `manual` 的项 + codemod 日志标 `WARNING`/`ERROR` 的项）：
   - 安全文件：残留自定义域、`active=False` 记录、跨模块 `modified_by`、代码里的 `env['ir.rule']`（§2）；
   - HR：`hr.leave.type` → `hr.work.entry.type`、`hr.work.entry` → `hr.time.rule`（§11）；
   - 库存：`stock.scrap` → `stock.move.is_scrap`、`product_uom` → `uom_id`、`uom.rounding`（§9）；
   - 会计：`account.group` → `account.account.parent_id`、`checked` → `review_state`、`tax_totals` Json（§10）；
   - 支付/银行：`payment.provider.state` → `is_live`/`is_published`、`res.partner.bank` 字段全改（§10）；
   - 视图：`card` 视图 xml-id、图标全量替换（§5）；
   - 残留旧 API：`pytz`、`check_access_rights`、`toggle_active`、`_table_query`、`name_get`、`_check_recursion`、`ormcache_context`、`odoo.tools.Query`、`odoo.api.deprecated`、`group_operator`（§1/§3）。
5. **校验**：重扫期望 0；`odoo-bin -u <module> --test-tags /<module>`。修错顺序：
   `ImportError`（`odoo.osv`/`Query`/`ormcache_context`/`odoo.api.deprecated`）→ `KeyError`/`ValueError`（`ir.rule`、`hr.leave.type`、`stock.scrap`、`account.group`、`res.bank`）→ `ValidationError`（`ir.access` 域非存储字段、`Invalid domain`）→ 视图 RNG 校验 → 静默错（`read_group` 位置参数、`product_uom`、`rounding`、`tax_totals` Json）。
6. **报告**：逐插件汇总 codemod 改动、人工编辑（附 references 锚点）、剩余 `[EE-verify]` 项、测试状态。

### 14.2 静默失效清单（10 项，本次复盘新增/确认）

这些**不会报错**，只会出错。上线前必须逐项人工验证：

| # | 项 | 现象 | 章 |
|---|---|---|---|
| 1 | `read_group(domain, fields, groupby)` 旧三参调用 | 位置参数整体左移，分组字段/聚合字段互换，结果全错 | §3.1 |
| 2 | `_sql_constraints` 仍在用 | 只 warning，**约束根本没建**，脏数据照写 | §3.7 |
| 3 | `product_uom` → `uom_id` 未改 | `values.get('product_uom')` 得 `None`；数量换算错 | §9.4 |
| 4 | `uom.rounding` 删除 | `AttributeError`；但 `getattr(uom,'rounding',0)` 之类写法静默变 0 → 全部取整失效 | §9.3 |
| 5 | `account.move.tax_totals` 变 Json | 读侧拿到 str 而非 dict，`['content']` 取空 | §10.3 |
| 6 | `checked` → `review_state` 机械替换 | 布尔与多值 Selection 不可互换，审阅队列永久空 | §10.2 |
| 7 | `ir.access` 行 `group_id` 留空 | 空 = `restriction`（拒绝式），预期"全员可读"变成"全员不可读" | §2.3 |
| 8 | `<t t-set>` 在 `t-call` 内未上提 | 被调模板读到 `undefined`，页面空白 | §5.1 |
| 9 | `pytz.localize` → `zoneinfo` 只换 import | 时区偏移，时间差 1 小时 | §1.5 |
| 10 | `res.partner.company_registry` → `additional_identifiers` 直接赋值 | Json 字段被存成字符串，按 scheme 读取永远为空 | §7.1 |

---

## 附录 A · 溯源索引

| 主题 | 19.0 取证 | 20.0 取证 |
|---|---|---|
| Python / PG 下限 | `odoo/release.py` 末三行 | 同文件：`(3,12)` / `16` |
| `odoo/osv` 移除 | `odoo/osv/__init__.py` 存在 | `git ls-tree 20.0 odoo/` 无 `osv` |
| `odoo/http` 包化 | `odoo/http.py`（单文件） | `odoo/http/`（13 模块） |
| `ir.access` | `ir.model.access` + `ir.rule` 两模型 | `odoo/addons/base/models/ir_access.py:71` |
| 安全 CSV | `base/security/ir.model.access.csv`（147 行） | `base/security/ir.access.csv`（142 行），表头 `id,name,model_id,group_id/id,operation,domain` |
| `CRUD_SELECTION` | — | `ir_access.py:17-34`（15 个取值） |
| `kind` 推导 | — | `ir_access.py:130-131` |
| 安全文件 lint | 无 | `test_lint/tests/test_security_files.py` |
| 模型属性 lint | 无 | `test_lint/tests/test_model_attributes.py:5-12` |
| 图标 lint | 无 | `test_lint/tests/test_icons.py` |
| `read_group` | `odoo/orm/models.py:2755`（7 参，标记 Deprecated） | `odoo/orm/models.py:1932`（7 参，语义不同） |
| `check_access_rights` 等 | `odoo/orm/models.py:4168/4182/4192/4197` | 全部不存在 |
| `check_field_access` | `:3442`（`check_field_access_rights`） | `:2737` / `:2703` |
| `_table_query` | `odoo/orm/models.py:427`（类属性） | 不存在；`_table_sql` 是 `@property`（`:531`） |
| `ormcache` | `odoo/tools/cache.py`；`odoo/tools/__init__.py:7` | `odoo/orm/cache.py:59`；`odoo/api/__init__.py:5` |
| `odoo.tools` 导出面 | `from .query import Query`、`from .sql import *` | `from .sql import SQL, drop_view_if_exists`、`__getattr__` shim |
| `odoo.api` 导出面 | 含 `deprecated`、`Self` | 含 `ormcache`、`CommandValue`；无 `deprecated`/`Self` |
| `pytz` | 76 个 addons 文件 + `_monkeypatches/pytz.py` | 0 |
| `card` 视图类型 | 无 | `ir_ui_view.py:164`；`views/card/card_arch_parser.js:6` |
| Owl | `owl.js` 2.8.4（sha256 `284adc…`） | `owl.js` 3.0.0（sha256 `7bda4f…`）+ `owl.d.ts` |
| `web/icons.py` | 无 | 存在（`ICONS` frozendict，`'check'` 在 `:97`） |
| `stock.scrap` | `addons/stock/models/stock_scrap.py` | 文件删除；`stock_move.py:139 is_scrap` |
| `uom.rounding` | `uom_uom.py:62 _compute_rounding` | 无；`round():108` 用 Product Unit 精度 |
| `account.group` | `account_account.py:113 group_id` | 无；`parent_id:133` / `parent_ids:142` |
| `account.move.checked` | `account_move.py:317` | 无；`review_state:320` |
| `payment.provider` | `state` at `:41` | 模型在（`:20`）；`is_live`/`is_published` `:41-56` |
| `res.partner.bank` | `acc_number`/`acc_holder_name`/`bank_id` | `account_number`/`holder_name`；`bank_name` 存储；`bank_id` 无 |
| `hr.leave` | `holiday_status_id` | `work_entry_type_id` |
| `hr.time.rule` | `hr_work_entry.py`（`hr.work.entry`） | `hr_time_rule.py`（`_Iv` 管道） |
| FSM | `industry_fsm`（depends `project_enterprise`） | `planning_field_service`（depends `planning`） |
| codemod CLI | `odoo/cli/upgrade_code.py` | 同文件 `:236-290`；`sys.exit(int(is_dirty))` |
| codemod 清单 | 9 个脚本，无 `19.x` | 19 个脚本，含 `19.1`/`19.3`/`19.4`/`19.5` |

## 附录 B · 待核清单（V1–V9）

| 编号 | 说法 | 状态 |
|---|---|---|
| V1 | 20.0 表单 xpath 的 20 条对照（`oe_title`→`//h1`、`oe_subtotal_footer`→`//group[hasclass(...)]`、`navspy`→`div#sale_order_sidebar_button` 等） | 未逐条核实，全部 `[verify]` |
| V2 | `base_iban` / `base_vat` 并入 `base` 的具体落点 | 模块消失已确认，合并位置未核 |
| V3 | `content_disposition` → `odoo.http.stream` 的替换关系 | `odoo/http/stream.py` 存在已确认，替换表未核 |
| V4 | `registry_enter_test_mode()` 在 20.0 是否仍存在 | 未核（本次只核了 `_name_search` / `_read_group_stage_ids` / `_render_qweb_pdf` 三条 19→20 误判） |
| V5 | EE `hr.payslip.input` → `salary_rule_id` 的字段级映射 | `hr.payslip.input.type` 删除已确认，字段映射未铺开 |
| V6 | `pos.order.receipt` 与 Owl `ReceiptHeader` 的关系 | 新模型存在已确认，模板级替换未核 |
| V7 | 网站侧 Font Awesome 片段的具体映射（`fa fa-…` → Material Symbols 连字） | 方向已确认（lint 明令），逐条映射未核 |
| V8 | `account.payment.state` 取值 `in_process`/`paid` → `paid`/`reconciled` | 二手来源，未核 |
| V9 | `crm.lead.currency_id` → `company_currency` | 二手来源，未核 |

## 附录 C · 11 份参考表索引（`odoo-migration/odoo-19-to-20-migration/references/`）

按本书的三区域排列；`区域` 列与各文件头部的 `> Zone:` 声明一致。

| 文件 | 区域 | 覆盖内容 | 对应本书章节 |
|---|---|---|---|
| `runtime-and-orm.md` | CORE | Python/PG 底座、包结构、`odoo.tools`/`odoo.api` 导出面、`pytz`、缓存、`read_group` | §1、§3 |
| `security-groups.md` | CORE | `ir.access` 模型、CSV 列结构、三条映射规则、域校验、`res.groups` | §2 |
| `constraints-and-fields.md` | CORE | `_sql_constraints`/`models.Constraint`、字段参数、`precompute`、lint 禁用属性 | §3.4、§3.7 |
| `views-frontend.md` | CORE | Owl 3、`t-call`/`t-set`、`card` 视图类型、图标、xpath 总则 | §5 |
| `http-auth-binary.md` | CORE | 路由类型、JSON-2/XML-RPC、`ir.attachment.datas`、`BinaryValue`、报表、stream | §6 |
| `upgrade-code.md` | CORE | CLI 契约、19 个脚本清单、`19.4-00-ir-access` 内部机制、自写脚本 | §8 |
| `inventory-uom.md` | CE | `stock.scrap`、`stock.return.picking`、`uom.rounding`、`product_uom`、标签报表 | §9 |
| `account-banking.md` | CE | `account.group`、`checked`→`review_state`、JSON 字段、`payment.provider`（`res.bank` 两行属 Core，见 §7.2） | §10 |
| `hr-and-payroll.md` | CE+EE | `hr.leave.type`→`hr.work.entry.type`、`hr.work.entry`→`hr.time.rule`、加班、薪酬 | §11、§13.4 |
| `business-models.md` | CE+EE | CE/EE 模型与模块增删全量索引、症状→修复速查 | §9–§12、§13 |
| `modules-mapping.md` | CE+EE | 模块级映射（CE 63 删 / 58 增，EE 91 删 / 166 增）、29 行症状索引 | §12.2、§13 |

---

**本轮结构变更**：全书按三区域重排——第一部分 Core（第 1–8 章，含 `base`/`web`/`mail` 基础设施模块）、第二部分 CE（第 9–12 章）、第三部分 EE（第 13 章），迁移清单独立为跨区域第 14 章。`base`/`mail` 的两条（`res.partner` 字段、`res.bank`→`res.partner.bank`、`mail.thread.cc`）原挂在 CE 章节下，现归入 Core 第 7 章：它们改的是所有插件的公共底座，不是某个应用。

**本卷与前几轮的差异（可对照 `work/19to20/VERIFY_TRACKER.md` D 表）**：推翻 11 条旧结论（`Owl 3` 版本归属 1 条、`read_group`/`_render_qweb_pdf`/`_read_group_stage_ids`/`_name_search` 版本归属 4 条、`payment.provider` 移除 1 条、`hr.work.entry.type` 非改名目标 1 条、`industry_fsm`→`project` 方向错 1 条、`sale.order.state='done'` 3 条合并为 1 条），新增 6 条旧文本完全没有的断裂（PG 16、`card` 视图类型、`uom.rounding`、`account.move` JSON 化、`hr.time.rule`、`odoo.api.deprecated`/`Self`），删除 1 条臆造内容（`20.0-00-search-date-filters` codemod）。
