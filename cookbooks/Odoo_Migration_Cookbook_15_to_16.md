# Odoo 16.0 迁移烹饪书（15.0 → 16.0）

> **适用范围**：Odoo **15.0 → 16.0** 自定义插件（CE 与 EE）升级。
> **体例说明**：本烹饪书为原创，无对应外部 PDF 底本。**事实基准是本地源码仓库**——Odoo CE
> （`/Volumes/ssd-1tb/_repos/odoo`，分支 `15.0` / `16.0`）与 EE（`/Volumes/ssd-1tb/_repos/odoo-enterprise`，
> 同名分支）——所有结论均由 `git grep` / `git show` 直接比对两个分支得出，行号即取证位置。
> 社区来源（OCA `maintainer-tools` 16.0 清单、OCU 结构差异统计、oejia《Odoo 16 关键变化》、
> DeployMonkey）仅作旁证；**凡与源码冲突处一律以源码为准，并在第 13.3 节列出被推翻的流传说法**。
> 本书与同目录 `odoo-migration/odoo-15-to-16-migration/` 的机器可读映射表（Skill）保持事实一致。
> **可信度标记**：`CONFIRMED` = 已在 15.0/16.0 双分支源码坐实（附文件行号）；
> `[verify]` = 单一社区来源或来源间有分歧、待实机复核；`[EE-verify]` = 需对照 EE 16.0 树复核。
>
> **配套技能**：`odoo-migration/odoo-15-to-16-migration/`——`references/` 下 8 份映射表
> （`models-mapping.md`、`account-analytic-reports.md`、`payment-loyalty.md`、
> `ee-sales-service.md`、`orm-api.md`、`views-qweb.md`、`security.md`、`upgrade-code.md`）
> 与 `scripts/scan_addon.py` 扫描器。本书为可读叙事，技能可被 agent 直接调用，两者事实一致。

---

## 第 0 章 · 导言

### 0.1 三区域读法：Core / CE / EE

全书按**改动归属**分三个区域，一条变更**只出现一次**，记在它所属的区域里：

| 区域 | 章节区间 | 章数 | 变更条目 | 先读理由 |
|---|---|---|---|---|
| 一 · Core（技术框架） | 1–6 | 6 | 22 | 装不上/跑不起来的问题先在这里（含 `mail`/`ir.translation` 等框架层） |
| 二 · CE 应用 | 7–11 | 5 | 17 | 业务模型改名与合并（库存/会计/分析/支付/忠诚度） |
| 三 · EE 应用 | 12–12 | 1 | 3 | 订阅与预约体系整体重组 |

判据（按顺序，命中即止）：

1. **符号种类**——改的是包/导入/导出、运行环境下限、ORM·安全·视图·HTTP 引擎 API（方法、属性、装饰器、**字段参数**、视图类型、资产包）、`ir.*` 模型，还是 CLI/codemod？→ **Core**。
2. **基础设施模块**——改动落在 **`base` / `web`（含 `web_*`）/ `mail`** 上？→ **Core**。这三个是所有插件的公共底座，住在 addons 目录里，但**不是应用**。
3. **仓库**——否则它就是业务模型或模块。16.0 里只有企业版仓库发布它？→ **EE**；否则 → **CE**。
4. **兜底**——仍拿不准 → **CE**。Core 是**受控名单**，不是「低层/重要」的同义词。

`变更条目` 的口径 = 该区域带编号的小节数（一小节一个主题）。`mail` 相关改动（`mail.channel`、"
"`template.reset.mixin`、`fetchmail` 合并）与 `ir.translation` JSONB 化都属框架层，记在 Core；"
"`tax_totals` 字段虽是 Binary 形态变化，但所有权属于 `account.move`/`sale.order` 业务模型，记在 CE。

### 0.2 为什么是 15→16

先给规模数字（源码实测，CE+EE 合并去重）：

| 维度 | 15.0 | 16.0 | 差异 |
|---|---|---|---|
| 模型数（`_name` 去重） | 1479 | 1647 | **−134 / +305** |
| CE 模块数 | 465 | 517 | −57 / +109 |
| EE 模块数 | 379 | 466 | −24 / +111 |

与 17→18（"移除主导"）、16→17（"视图语法革命"）相比，**15→16 是一次"引擎换血 + 模型族重命名"主导的迁移**，
真正会阻塞自定义模块的是以下五件事：

1. **会计报告引擎整体重写（影响面最大）**：15.0 EE 的 `account.financial.html.report` 体系（外加
   `account.aged.partner`、`account.general.ledger`、`account.partner.ledger`、`account.coa.report`
   等一堆独立报表模型）在 16.0 **全部移除**，换成 CE 里的 `account.report` + `account.report.line` +
   `account.report.expression` 引擎，各国报表改写成 `*.report.handler` 类。**任何用 XML 定义财务报表、
   或继承 `account.financial.html.report` 的代码，在 16.0 无对应物可改，只能重写**（第 8 章）。
2. **分析会计去标签化**：`account.analytic.tag` 模型移除，`analytic_tag_ids`（m2m）整个退场，改为
   `account.move.line.analytic_distribution`（**`fields.Json`**，形如 `{"<account_id>": 40, "<id>": 60}`）
   + `account.analytic.plan` + `account.analytic.distribution.model`。这是**数据形态级**变更，
   自定义成本/利润分摊逻辑必改（第 9 章）。
3. **支付与忠诚度改名**：`payment.acquirer`→`payment.provider`（含 4 组字段 + 2 个连接器方法）、
   `coupon.*`→`loyalty.*`（含 `gift.card`→`loyalty.card`）。改名本身机械，但**字段在模型间搬了家**
   （`discount_type`/`discount_percentage` 从 program 移到 reward），只改前缀会漏（第 4、5 章）。
4. **EE 订阅体系推倒重写**：`sale.subscription` 整族（11 个模型）移除，16.0 用 **CE 的 `sale.order` +
   `sale.order.template`** 承载订阅，新增 `sale.order.stage/.log/.alert/.close.reason`、
   `sale.temporal.recurrence`。EE 客户的自定义订阅代码是"重写"而不是"改名"（第 12 章）。
5. **翻译存储从表改为字段列**：`ir.translation` 表移除，翻译值写进各模型的 JSONB 列；同时
   `BaseModel` 新增 `get_field_translations` / `update_field_translations` 作为官方读写口（第 6 章）。

外加一批**小而致命的 API 改名**（`tax_totals_json`→`tax_totals`、`get_access_action`→`_get_access_action`、
`fields_view_get`→`get_view`），它们的共同点是**静默失效**——不报 ImportError，而是报表空白或按钮跳错页（第 2 章）。

### 0.3 版本作用域纪律（最重要的一条）

> **变更归属于它首次出现的版本。** 不要把 16→17 / 17→18 / 18→19 的变更误带进 15→16，也不要漏掉真正的 15→16 变更。

下列变更**不属于** 15→16（源码已逐一核实，附取证位置）：

| 变更 | 真实归属版本 | 源码证据（本地仓库） |
|---|---|---|
| `@api.multi` 移除 | **12→13（13.0）** | `odoo/api.py`：11.0:332 / 12.0:336 有 `def multi`，**13.0 起全库无定义**；15.0、16.0 同样没有。15 代码根本不可能还有 `@api.multi` |
| `track_visibility` 移除 | **18→19（19.0）** | `addons/mail/models/mail_thread.py` 用 `getattr(field, 'track_visibility', None)` 作**回退**：15.0:558 / 16.0:565 / 17.0:584 / 18.0 仍在，**19.0 归零**。补充：新属性 `tracking` 是 **13.0 引入**的（13.0:549 起两者并存），所以"改用 `tracking`"属 12→13 的**建议迁移项**，"`track_visibility` 失效"才属 18→19 |
| `t-raw` 移除 | **从未移除**（15.0 起弃用） | 15.0 `qweb.py:1087` 与 16.0 `ir_qweb.py:1948` 均以 `t-out` 为首选，`t-esc`/`t-raw` 走弃用分支并打 warning；19.0 仍在 |
| Selection `group_expand` 新增 | **14→15（15.0）** | 15.0 `odoo/fields.py:2403` 已有 `group_expand is True` → `_default_group_expand`（:2526）；16.0 计数相同（6 处） |
| `attrs` / `states` 硬拒、`<tree>`→`<list>` | **16→17 / 17→18** | 16.0 `ir_ui_view.py:82` 仍 `attrs = node.attrib.pop('attrs', None)`；`:237` 仍有 `('tree','Tree')` |
| `name_get` / `_name_search` / `check_access_rights` / `user_has_groups` / `get_resource_path` 移除 | **17→18 / 16→17** | 16.0 `models.py` 与 `modules/module.py` 仍在 |
| `res.groups.privilege_id`、`ir.access.csv` | **18→19 / 19→20** | 16.0 仍是 `category_id` + `security/ir.model.access.csv` |
| `web_editor` → `html_editor`、Owl 3 | **19.0** | 15/16 同为 Owl 2 |
| `crossovered.budget` → `budget.analytic`（EE） | **17→18** | 16.0 EE 仍有 `crossovered.budget` 族 |

**范围约定**：本书把"目标大版本 16"理解为 **16.0**；16.x Online 小版本改动不纳入。

### 0.4 推荐工作流（详见第 13 章）

1. **数据库迁移**（OpenUpgrade 或官方升级服务）→ 2. **扫描（triage）** → 3. **人工映射**（会计报表重写 / 分析会计改 JSON / 支付与忠诚度改名 / EE 订阅重写）→ 4. **校验**（`-u` + 测试 + 清 `DeprecationWarning`）→ 5. **出报告**。

> 15→16 是"数据库结构迁移 + 代码重写"双线：数据库侧靠 OpenUpgrade（自动重命名模型/字段/模块、
> 迁移 `ir_translation`），代码侧靠本书映射 + 扫描器识别。**但报表和订阅两块没有自动路径**。

---

# 第一部分 · 内核与技术框架（Core）

> **本部分收录**：`odoo/` 内核与框架级 API，以及 **`base`/`web`/`mail` 三个基础设施模块**——运行时与包结构、ORM 引擎、安全引擎、视图/QWeb 前端引擎、`ir.*` 模型（翻译存储）、消息底座 `mail`。一句话判据：**改了它，任何插件都可能写不出能跑的代码**。分区判据见 §0.1。

---

## 第 1 章 · 框架与运行时

### 1.1 Python 地板未变：仍是 3.7 — CONFIRMED

`odoo/__init__.py` 的硬断言：

| 版本 | `MIN_PY_VERSION` | 实际含义 |
|---|---|---|
| 14.0 | （无该断言） | — |
| **15.0** | `(3, 7)`，`__init__.py:19` | 运行时要求 ≥3.8（`assert sys.version_info > (3,7)`） |
| **16.0** | `(3, 7)`，`__init__.py:19` | **与 15.0 相同，无变化** |
| **17.0** | `(3, 10)`，`__init__.py:19` | 17→18 才抬地板 |

- 结论：**15→16 不需要换 Python 运行时**（官方 16.0 文档推荐 3.10，但硬校验仍是 >3.7）。
  真正的 Python 地板跳变在 **16→17**（≥3.10）。
- `requirements.txt` 里 Python 版本标记（`python_version < '3.12'` 等）是后期为新一轮 LTS 环境回填的，
  不是 16.0 首次发布时的状态——不要据此推断"16.0 需要 3.12"。

### 1.2 数据库与依赖

- **PostgreSQL 12+**（`[verify]`：`odoo/sql_db.py` 不含版本断言，下限来自官方文档与打包脚本；升级前确认
  生产库版本，避免 `GENERATED`/分区语法差异）。
- **Werkzeug 2.x**：与 15 同代，无跨代迁移。
- **`lxml` / `libsass` / `gevent`** 的版本分档由 `requirements.txt` 按 Python 版本选择，跟随目标运行时即可。

### 1.3 没有 `upgrade_code` codemod — CONFIRMED

`odoo/upgrade_code/` 目录**首次出现于 18.0**：

```
git ls-tree -d --name-only <ref> odoo/upgrade_code
15.0 → (空)   16.0 → (空)   17.0 → (空)   18.0 → odoo/upgrade_code
```

因此 15→16（以及 16→17、17→18）**全部是人工改写**；`odoo-bin upgrade_code --from 15.0` 这种命令
在 16.0 不存在。数据库侧重命名由 OpenUpgrade 的 16.0 脚本完成；数据/结构补丁放各模块
`migrations/16.0/`（`pre-` / `post-` / `end-` 钩子），见第 13 章。

---

## 第 2 章 · ORM 与 Python API

> 本章绝大部分是**旧版烹饪书写错或写漏**的地方。请以本节为准。

### 2.1 `get_access_action` → `_get_access_action` — CONFIRMED

| 15.0 | 16.0 |
|---|---|
| `get_access_action(self, access_uid=None)`（`addons/portal/models/portal_mixin.py:87`） | `_get_access_action(self, access_uid=None, force_website=False)`（`:67`） |

- 方法**私有化 + 加参数**：自定义门户模型重写 `get_access_action` 的，16.0 里重写不生效
  （父类只调 `_get_access_action`），表现为"门户按钮跳错页/跳首页"。
- 15.0 全库 7 处定义（`portal_mixin`、`sale_order`、`website_blog`、`website_forum`、
  `website_crm_partner_assign` 等）在 16.0 全部改为 `_get_access_action`。

### 2.2 `fields_view_get` → `get_view` / `_get_view` — CONFIRMED

16.0 视图机制整体从 `odoo/models.py` 搬到 `odoo/addons/base/models/ir_ui_view.py`，并改名：

| 15.0 | 16.0 | 状态 |
|---|---|---|
| `Model.fields_view_get(view_id, view_type, toolbar, submenu)` | `Model.get_view(view_id, view_type, **options)` / `Model._get_view(...)` | 新 API |
| `Model.load_views(views, options)`（`models.py:1626`） | `get_views(views, options)`（`ir_ui_view.py:2500`） | `load_views` 保留为**弃用别名**（`:2754`，发 `DeprecationWarning`） |
| `Model._fields_view_get(...)` | `Model._get_view(...)` | `_fields_view_get` 保留为弃用别名，`warnings.warn` |

**动作**：重写 `fields_view_get` 的自定义模型改成重写 `_get_view`（返回 `(arch, view_record)`，
不再是 dict）；只在外部**调用** `fields_view_get` 的，改调 `get_view`。`load_views` 可不动但会有警告。

### 2.3 缓存 API：细粒度方法 16.0 就有了 — CONFIRMED（纠正旧版说法）

旧版烹饪书写"`invalidate_recordset` / `flush_recordset` 是 17.0 推荐、15→16 无变化"——**错**。
16.0 `odoo/models.py` 已新增：

| 16.0 方法 | 行号 |
|---|---|
| `flush_model(fnames=None)` | `:5684` |
| `flush_recordset(fnames=None)` | 同区 |
| `invalidate_model(fnames=None, flush=True)` | `:6091` |
| `invalidate_recordset(fnames=None, flush=True)` | 同区 |

`invalidate_cache` 仍保留（`:6072`），**不是破坏性变更**，但 16.0 起官方推荐 `recordset` 版本。

### 2.4 新的字段类型与装饰器 — CONFIRMED（新增）

| 16.0 新增 | 位置 | 说明 |
|---|---|---|
| `fields.Json` | `odoo/fields.py:3205` | 15.0 **没有**该类；`analytic_distribution` 就用它 |
| `fields.Properties` | `fields.py:3237` | "伪字段"容器，按记录自定义属性（`project.task` 等在用） |
| `fields.PropertiesDefinition` | `fields.py:3792` | 属性定义 |
| `@api.private` | `odoo/api.py:384` | 标记方法**不可经 RPC 调用**（安全加固，非破坏） |
| `precompute=True` | `fields.py`（15.0 零命中，16.0 20 处） | 指定字段在 `create` 前预计算，替代部分 `default` |
| `get_xml_id()` | `models.py` | 取记录外部 ID（替代手写 `ir.model.data` 查询） |

```python
# 16：字段级权限从"靠命名约定"变成"声明式"
@api.private
def _recompute_secret(self): ...

# 16：JSON 字段（替代 Text + json.loads）
payload = fields.Json(default=dict)
```

### 2.5 `company_dependent` 改为 compute 驱动 — CONFIRMED

16.0 `odoo/fields.py:464`–`:474`：

```python
if attrs.get('company_dependent'):
    ...
    attrs['compute'] = self._compute_company_dependent
    attrs['inverse'] = self._inverse_company_dependent
    attrs['search'] = self._search_company_dependent
```

15.0 同段只有 `default`，没有 `compute`/`inverse`/`search`（`fields.py:412`–`:418`）。
**影响**：公司相关字段（`ir.property` 承载）在 16.0 变成"按公司 compute + jsonb 存储"。
`sanitize` 层面无感，但**自定义 `company_dependent` 字段若自己写 `_inverse`/`search`，会与内建实现冲突**，
需改为调用 `super()` 或去掉自写实现。`ir.property` 模型本身仍存在（`ir_property.py:36`）。

### 2.6 `view_init` 移除 — CONFIRMED（低影响）

15.0 `odoo/models.py:544` 有 `def view_init(self, fields_list)`（向导钩子），16.0 `models.py` 已无该方法。
自定义 transient wizard 若重写 `view_init` 做字段预处理，16.0 改成在 `default_get` 或 `onchange` 里做。

### 2.7 15→16 **仍然存在**的 API（红线，勿动）

| API | 16.0 证据 | 真实移除版本 |
|---|---|---|
| `name_get` / `_name_search` | `models.py` 仍在 | 17→18 |
| `check_access_rights` / `check_access_rule` / `user_has_groups` / `check_recursion` | `models.py` 仍在 | 17→18 |
| `get_resource_path` | `modules/module.py:280` | 16→17 |
| `attrs` / `states` | `ir_ui_view.py:82` 仍转 modifiers | 16→17 |
| `<tree>` 视图类型 | `ir_ui_view.py:237` `('tree','Tree')` | 17→18 |
| `track_visibility` | `mail_thread.py:565` 仍有 `getattr` 回退 | 18→19 |
| `invalidate_cache` | `models.py:6072` | 仍可用（推荐换 recordset 版） |
| `t-esc` / `t-raw` | `ir_qweb.py:1948` 起仍有分支（弃用告警） | 从未移除（19.0 仍在） |

---

## 第 3 章 · 安全（15→16 不变）

### 3.1 安全 API 在 15→16 无变化（确认项）

> **结论**：安全文件格式与 `res.groups` 模型都不变。不要套用 19→20 的 `ir.access.csv` / `privilege_id`。

- `security/ir.model.access.csv` 列格式不变（`perm_read/perm_write/perm_create/perm_unlink`）。
- `res.groups.category_id` / `groups_id` / `users` 不变。
- 16.0 的安全相关新增：`@api.private`（10.5）、`mail.gateway.allowed`（8.3）、
  `privacy.log` / `privacy.lookup.wizard`（数据隐私查询与审计，新增）、`res.users.deletion`（账号删除）。
- `[verify]` 记录规则 `global` 属性语义：DeployMonkey 称 16.0 中 `global` 规则"对所有用户生效（含超管）"。
  **未在源码中找到该语义变更的证据**，按现行语义使用即可；若自定义 `ir.rule` 依赖 `global`，实机复核一次。

---

## 第 4 章 · 视图与 QWeb

### 4.1 视图 XML：15→16 **零变化** — CONFIRMED

- `attrs` / `states` 在 16.0 仍被处理（`ir_ui_view.py:82` `attrs = node.attrib.pop('attrs', None)`），
  **不要**改写成内联 `invisible=` 表达式——那是 16→17。
- `<tree>` 仍是合法视图类型（`ir_ui_view.py:237`），**不要**改 `<list>`——那是 17→18。
- 列表列级 `invisible="1"` → `column_invisible="1"` 属 **16→17**。

### 4.2 QWeb 指令：15→16 也没有变化（纠正旧版）— CONFIRMED

对 15.0 `odoo/addons/base/models/qweb.py` 与 16.0 `odoo/addons/base/models/ir_qweb.py` 逐段比对：

| 指令 | 15.0 | 16.0 | 说明 |
|---|---|---|---|
| `t-out` | 首选分支（`qweb.py:1087`） | 首选分支（`ir_qweb.py:1938`） | **15.0 就已引入**，不是 19.0 |
| `t-esc` | 弃用，dev 模式告警（`:1141`） | 弃用，dev 模式告警（`:2055`） | "Replace by @t-out" |
| `t-raw` | 弃用，**始终**告警（`:1153`） | 弃用，**始终**告警（`:2060`） | "Replace by @t-out, and explicitly wrap content in `Markup`" |
| `t-field` | 保留 | 保留 | — |

16.0 告警原文（`ir_qweb.py:2065`）：

```
Found deprecated directive @t-raw=%r in template %r. Replace by @t-out, and
explicitely wrap content in `Markup` if necessary (which likely is not the case)
```

**结论**：`t-raw` / `t-esc` → `t-out` 的改写是 **14→15** 的工作，15→16 只是继承状态。
15→16 顺手清理是可选项，**不是硬断裂**，且 `t-raw` 没有"移除"，只是持续告警。

### 4.3 `fields.Html` 净化参数 — `[verify]`

16.0 `fields.Html` 提供 `sanitize_tags` / `sanitize_attributes` / `sanitize_style` /
`sanitize_formatted` 等细化开关（默认仍净化）。**未逐行核实这些参数首次出现的版本**，
若自定义 `html` 字段依赖未净化原始 HTML，先试 `sanitize=False`，再按需细化。

### 4.4 Owl：无版本切换

15 / 16 同为 **Owl 2**。16.0 继续把遗留 widget 迁到 Owl 组件，但遗留 registry 仍可用，
15→16 **不需要重写前端组件**。

---

## 第 5 章 · 邮件、SMS 与通知（mail 基础设施）

### 5.1 `mail.channel.partner` → `mail.channel.member` — CONFIRMED

15.0 `mail.channel.partner` 移除，16.0 为 `mail.channel.member`。凡是 `channel.channel_partner_ids`
之类的关联都要改（字段名在 16.0 为 `channel_member_ids`，`[verify]`：逐字段对照 `mail_channel.py`）。

### 5.2 `template.reset.mixin` 取代三个 cancel 模型 — CONFIRMED

| 15.0 模型 | 16.0 |
|---|---|
| `mail.resend.cancel` | 移除 → `template.reset.mixin`（`addons/mail/models/template_reset_mixin.py:18`） |
| `sms.cancel` | 移除 → 同上（`sms.template` 继承 `template.reset.mixin`，`sms_template.py:10`） |
| `snailmail.letter.cancel` | 移除 → 同上 |

`mail.template` 与 `sms.template` 在 16.0 都 `_inherit = ['mail.render.mixin', 'template.reset.mixin']`
（`mail_template.py:17`）。自定义"重发/撤回"逻辑改走 mixin 的 reset 方法。

### 5.3 新增的邮件能力 — CONFIRMED（新增，非破坏）

| 16.0 新增模型 | 作用 |
|---|---|
| `mail.message.schedule` | **定时发送**消息 |
| `mail.gateway.allowed` | 邮件网关白名单（入站安全） |
| `mail.link.preview` | 链接预览卡片 |
| `mail.template.reset` | 模板重置记录 |
| `mailing.filter` / `mailing.contact.import` | 群发筛选、联系人导入 |

### 5.4 模块合并：`fetchmail*` → `mail` — CONFIRMED

`fetchmail` / `fetchmail_gmail` / `fetchmail_outlook` 三个模块在 16.0 CE 消失，收件服务器逻辑并入
`mail`，Gmail/Outlook 抓取改为 `google_gmail` / `microsoft_outlook`。manifest `depends` 必须改。

---

## 第 6 章 · 翻译存储重构（ir_translation → JSONB）

### 6.1 `ir.translation` 表移除 — CONFIRMED

| 15.0 | 16.0 |
|---|---|
| `ir.translation` 模型（`odoo/addons/base/models/ir_translation.py:151`） | **移除** |
| `base.update.translations`（翻译更新向导） | **移除** |
| 翻译值存独立的 `ir_translation` 表 | 翻译值存各模型字段自身的 **JSONB 列** |

16.0 `odoo/tools/translate.py` 自带数据迁移查询（`migrate_queries`，`:1618`–`:1722`），
把 `_ir_translation` 的行搬进对应字段的 jsonb：

```sql
-- translate.py:1632 / :1679 的真实查询片段
SELECT ... FROM _ir_translation it WHERE ...
DELETE FROM _ir_translation WHERE type = 'model' AND state = 'translated' AND name = %s
```

即：**表不会立刻消失，但不再被 ORM 读取**；升级服务/OpenUpgrade 跑完迁移后即可弃用。

### 6.2 官方读写口：新增两个 `BaseModel` 方法 — CONFIRMED

16.0 `odoo/models.py` 新增：

| 方法 | 用途 |
|---|---|
| `get_field_translations(field_name, langs=None)` | 取某字段的全部翻译（返回 `[(lang, value, source)]` 结构） |
| `update_field_translations(field_name, translations)` | 写入/合并翻译 |

自定义翻译导入导出、对接外部 TM 的脚本，**改为调这两个方法**，不再 `INSERT/UPDATE ir_translation`：

```python
# 15（16.0 会因表/模型不存在而失败）
self.env.cr.execute("UPDATE ir_translation SET value=%s WHERE ...", (val,))

# 16
self.update_field_translations('name', {'zh_CN': '新名称', 'en_US': 'New name'})
current = self.get_field_translations('name')
```

### 6.3 新增 Transifex 集成 — CONFIRMED（新增）

16.0 新增 `transifex.translation` / `transifex.code.translation` 模型（`.tx` 配置配套）。
自建翻译同步流水线的项目可评估直接迁移到官方集成。

---

---

# 第二部分 · CE 应用（Community addons）

> **本部分收录**：社区版**业务插件**的模型、字段与工作流断裂，按依赖顺序排列（`stock`/`mrp` → 会计 → 分析会计 → 支付 → 忠诚度）。框架级 API 与 `base`/`web`/`mail` 不在此列，见第一部分；`tax_totals` 这类业务字段虽经由 ORM 字段类型变化，所有权仍属会计模型，记在这里（§8.4）。

---

## 第 7 章 · 库存、制造与标签

### 7.1 `stock.location.route` → `stock.route` — CONFIRMED

| 15.0 | 16.0 |
|---|---|
| `stock.location.route`（`addons/stock/models/stock_location.py:421`） | `stock.route`（同文件 `:459`，`class StockRoute`） |

`stock.move.route_ids` 字段名**未变**（15.0 `stock_move.py:151` / 16.0 `:155`）。所以这条改名
只影响 `env['stock.location.route']`、`_inherit`、XML `ref`、domain 里的**模型名**，不影响字段。

### 7.2 `stock.production.lot` → `stock.lot` — CONFIRMED

序列号/批次模型改名（`stock.production.lot` 消失，`stock.lot` 新增）。连带：

- `stock.production.lot` 的 XML id（`stock.stock_production_lot_*`）改前缀 `stock.lot_*`
  （`[verify]`：具体 xmlid 逐条对照 16.0 data 文件）。
- `stock_barcode.lot` / `stock_barcode.lot.line`（EE）并入 `stock.lot` + 条码视图。

### 7.3 标签打印新体系 — CONFIRMED（新增，非破坏）

| 16.0 新增模型 | 作用 |
|---|---|
| `picking.label.type` | 拣货单标签类型（可配置布局） |
| `lot.label.layout` | 批次/序列号标签布局选择 |
| `stock.replenishment.option` | 补货选项（替代散落在 `product` 上的补货字段） |

旧代码若在 `stock.move.line`/`product.product` 上硬编码标签布局，16.0 可迁到 `picking.label.type`；
**不迁也能跑**，属改进项。

### 7.4 制造：生产单拆分 — CONFIRMED（新增）

`mrp.production.split` / `.split.line` / `.split.multi` 为 16.0 新增（生产单拆分向导），
`mrp.workcenter.capacity` 新增（工作中心产能按时间窗）。

---

## 第 8 章 · 会计：报告引擎重写 + 税额汇总

> 这一章在旧版烹饪书里只有一行"`account.tax.report`→`account.report`"，严重低估。
> 实测 16.0 移除了 **30+ 个报表模型**，新增 **一个引擎 + 一批 handler**。

### 8.1 引擎迁到 CE：`account.report` — CONFIRMED

16.0 把财务报表引擎放进 **CE 的 `account` 模块**：

| 模型 | 16.0 位置 |
|---|---|
| `account.report` | `addons/account/models/account_report.py:24` |
| `account.report.line` | 同文件 `:243` |
| `account.report.column` / `.expression` / `.external.value` | 同模块（16.0 新增） |

EE 侧在此之上增加扩展点：`account.report.custom.handler`、`account.report.horizontal.group`、
`account.report.horizontal.group.rule`。

### 8.2 被移除的报表模型族 — CONFIRMED（EE 为主，CE 少数）

15.0 → 16.0 消失的报表/向导模型（模型集 diff，EE 树）：

| 15.0 模型 | 16.0 归宿 |
|---|---|
| `account.financial.html.report` / `.line` | 引擎废除 → `account.report` / `account.report.line` |
| `account.aged.partner` / `account.aged.payable` / `account.aged.receivable` | → `*.report.handler`（如 `account.aged.partner.balance.report.handler`） |
| `account.general.ledger` / `account.partner.ledger` / `account.coa.report` / `account.cash.flow.report` / `account.sales.report` / `account.generic.tax.report` / `account.intrastat.report` / `account.assets.report` / `account.analytic.report` / `account.bank.reconciliation.report` / `account.disallowed.expenses.report` / `account.multicurrency.revaluation` / `account.accounting.report` / `account.consolidation.trial_balance_report` | 各自对应的 `*.report.handler` 类 |
| `account.tax.report` / `account.tax.report.line` | → `account.report` / `account.report.line` |
| `account.common.report` / `account.common.journal.report` / `account.print.journal` | → `account.report` 的 journal 变体 |
| 各国报表模型（`l10n_es_reports.mod303.wizard`、`l10n_mx.trial.report`、`l10n_in.*.report`、`l10n_co_reports.certification_report.*`、`l10n_be_reports.281_50_wizard` 等 **20+ 个**） | → `l10n_xx.*.report.handler`（如 `l10n_es.mod303.tax.report.handler`） |

**迁移动作**（对自定义模块）：

- 继承 `account.financial.html.report` 的模型**没有等价父类**，必须改成"`account.report` 记录 + handler
  方法"的形态；旧代码里的 `_get_report_values`、`<template>` 版财务报表模板基本作废。
- 自定义**纳税申报表**若挂在 `account.tax.report.line`，改为在 `account.report.line` 上建
  `expression_ids`（`engine='tax_tags'` / `'aggregation'` / `'external'`）。
- 只是**引用**报表模型名（domain、菜单 action、mail template）的，按上表改名即可。
- `[EE-verify]`：EE 16.0 的 `account_reports` 模块仍存在但内容换成 handler 体系，自定义扩展点
  需按 EE 树重写。

### 8.3 顺带移除的会计周边 — CONFIRMED

- **现金匣（cashbox）整族退场**：`account.bank.statement.cashbox`、`account.bank.statement.closebalance`、
  `account.cashbox.line`、`cash.box.out` 全部移除。自定义收银/日结逻辑需改走
  `account.bank.statement.line` 的 `cashbox_*` 已删字段，或改用 16.0 的
  `account.bank.statement.line` + `pos.session` 流程。
- **税结转与调账向导**：`account.tax.carryover.line`、`tax.adjustments.wizard` 移除。
- **`account.account.type` 模型移除**（见 C.1 的表）：科目类型变成 `account.account.account_type`
  的 selection，`account_account.py:44`。

### 8.4 `tax_totals_json` → `tax_totals`（Char → Binary）— CONFIRMED

15.0 用 `Char` 存 JSON 字符串，16.0 改成 **`fields.Binary`**（内容仍是 JSON，但读法变了）：

| 模型 | 15.0 | 16.0 |
|---|---|---|
| `account.move` | `tax_totals_json = fields.Char(compute='_compute_tax_totals_json')`（`account_move.py:252`） | `tax_totals = fields.Binary(compute='_compute_tax_totals', inverse='_inverse_tax_totals')`（`:445`） |
| `sale.order` | `tax_totals_json = fields.Char(...)`（`sale_order.py:243`） | `tax_totals = fields.Binary(compute='_compute_tax_totals', exportable=False)`（`:278`） |

计算方法也跟着搬：

| 15.0 | 16.0 |
|---|---|
| `account.move._get_tax_totals(partner, tax_lines_data, amount_total, amount_untaxed, currency)`（`account_move.py:1874`） | `account.tax._prepare_tax_totals(base_lines, currency, tax_lines=None)`（`account_tax.py:1188`） |

**影响**：所有 QWeb 发票/报价模板里写 `o.tax_totals_json` 的，16.0 会静默渲染成空（字段不存在，
QWeb 对缺失属性默认静默）。这是"报表看不见税额"类工单的头号原因。

---

## 第 9 章 · 分析会计：去标签化 → analytic_distribution

> 这是 15→16 **数据形态变**更最剧烈的一处，旧版烹饪书完全没写。

### 9.1 `account.analytic.tag` 移除 — CONFIRMED

| 15.0 | 16.0 |
|---|---|
| `account.analytic.tag` 模型（`addons/analytic/models/analytic_account.py`） | **移除** |
| `analytic_tag_ids`（m2m，挂在 `account.move.line` 等） | **移除** |
| `account.analytic.account.active_analytic_distribution`（Boolean，`analytic_account.py:31`） | 由 `analytic.mixin` 的 `analytic_distribution` 取代 |
| — | `analytic.mixin`（16.0 新增，`addons/analytic/models/analytic_mixin.py:11`） |
| — | `account.move.line.analytic_distribution = fields.Json(...)`（`account_move_line.py:364`） |

### 9.2 新的分布结构：`fields.Json`

16.0 的成本分摊写成"账户 id → 百分比"的 JSON：

```python
# 15：多对多标签 + 逐账户分摊
line.analytic_tag_ids = [(6, 0, tag_ids)]
line.analytic_distribution = {str(account_a.id): 60.0, str(account_b.id): 40.0}

# 16：只剩 JSON（标签概念不存在）
line.analytic_distribution = {str(account_a.id): 60.0, str(account_b.id): 40.0}
```

- 键是 `account.analytic.account` 的 **id 字符串**，值是**百分比浮点**（合计 100）。
- 需要精度控制时用 `analytic.mixin.analytic_precision`。
- **`fields.Json` 本身也是 16.0 新增**（`odoo/fields.py:3205`；15.0 `fields.py` 无 `Json` 类）——
  15 代码里若用 `fields.Text` + 手写 `json.loads` 模拟 JSON 字段，16.0 可直接换 `fields.Json`。

### 9.3 计划体系：`group` → `plan`

| 15.0 | 16.0 | 说明 |
|---|---|---|
| `account.analytic.group`（模型） | `account.analytic.plan` | **模型改名** |
| `account.analytic.account.group_id` | `plan_id` | **字段改名** |
| `account.analytic.default` / `account.analytic.distribution` | `account.analytic.distribution.model` | 两模型合并为一个"分摊模板"模型 |
| — | `account.analytic.applicability` | 新增：计划适用范围（公司/科目等） |

> **常见误判**：`group_id`→`plan_id` 常被贴到 19→20。实测 15.0 是 `group_id`、16.0 是 `plan_id`，
> 属 **15→16**。同时注意"模型改名（`account.analytic.group`→`.plan`）"与"字段改名
> （`group_id`→`plan_id`）是两件事，两处都要改。`account.analytic.line` 上的 `group_id` 引用一并核。

---

## 第 10 章 · 支付系统重构

### 10.1 `payment.acquirer` → `payment.provider` — CONFIRMED（双分支源码）

| 15.0 | 16.0 | 取证 |
|---|---|---|
| `payment.acquirer`（模型） | `payment.provider` | `payment_provider.py:15` `_name = 'payment.provider'` |
| `payment.transaction.acquirer_id` | `provider_id` | 15.0 `payment_transaction.py:32` → 16.0 同行 |
| `payment.transaction.acquirer_reference` | `provider_reference` | 15.0 `:40` → 16.0 同行 |
| `payment.token.acquirer_ref` | `provider_ref` | 15.0 `payment_token.py:24` → 16.0 `:22` |
| `payment.acquirer.provider`（值如 `'stripe'`） | `code`（**Selection**） | 16.0 `payment_provider.py:25` |
| `account.payment.method.line.payment_acquirer_id` | `payment_provider_id` | 15.0 在 `payment/models/account_payment_method.py:12`；16.0 移到 `account_payment/models/account_payment_method_line.py:12` |
| `_handle_feedback_data` | `_handle_notification_data` | 连接器方法 |
| `_process_feedback_data` | `_process_notification_data` | 连接器方法 |
| xmlid `payment.payment_acquirer_*` | `payment.payment_provider_*` | 外部标识 |

```python
# 15
provider = self.env['payment.acquirer'].browse(acquirer_id)
tx = self.env['payment.transaction'].search([('acquirer_id', '=', acq_id)])
if provider.provider == 'stripe': ...

# 16
provider = self.env['payment.provider'].browse(provider_id)
tx = self.env['payment.transaction'].search([('provider_id', '=', prov_id)])
if provider.code == 'stripe': ...
```

> **注意 `provider` 的双重身份**：15.0 里 `payment.acquirer.provider` 是**字段**（存 `'stripe'`）；
> 16.0 里 `provider` 已经不存在，字段改叫 `code`，而"provider"这个词成了**模型名**
> （`payment.provider`）。搜索替换 `provider`→`code` 前先分清是字段还是模型。

### 10.2 支付模块重命名 — CONFIRMED（模块集 diff）

| 15.0 模块 | 16.0 模块 | 说明 |
|---|---|---|
| `payment_test` | **`payment_demo`** | 测试用支付提供商，改名 |
| `payment_transfer` | **`payment_custom`** | 银行转账/自定义支付，改名 |
| `website_payment_authorize` / `website_payment_paypal` | 并入各自 provider 模块 | 网站侧合并 |
| — | `payment_aps` / `payment_asiapay` / `payment_flutterwave` / `payment_mercado_pago` / `payment_razorpay` / `payment_worldline` / `payment_stripe`(迁入) | 新增/迁入的官方连接器 |

**自定义模块若 `depends: ['payment_test']` 或 `['payment_transfer']`，manifest 必须改**，
否则模块在 16.0 直接不可安装（`Module not found`）。这条比模型改名更容易漏，因为它不在代码里。

### 10.3 `account_payment` 不是新模块，但内容搬了家 — CONFIRMED

`addons/account_payment` 在 15.0 与 16.0 都存在；16.0 的 manifest 为 `'auto_install': ['account']`，
承接了支付方式行（`account.payment.method.line`）与门户支付模板。15→16 的实际变化是
**`payment_acquirer_id` → `payment_provider_id` 且模型文件从 `payment` 模块迁到 `account_payment`**。

> **不要**再把 16.0 的支付方式行字段写成 `payment_acquirer_id`；也不要在 manifest 里加
> `depends: ['account_payment']` 就以为字段还在 `payment` 模块。

---

## 第 11 章 · 优惠券 → 忠诚度（含礼品卡并入）

### 11.1 模型与模块改名 — CONFIRMED

| 15.0 | 16.0 |
|---|---|
| `coupon.coupon` | `loyalty.card`（`loyalty_card.py:12`） |
| `coupon.program` | `loyalty.program`（`loyalty_program.py`） |
| `coupon.reward` | `loyalty.reward`（`loyalty_reward.py`） |
| `coupon.rule` | `loyalty.rule` |
| `coupon.generate.wizard` | `loyalty.generate.wizard` |
| **`gift.card`**（15.0 `addons/gift_card/models/gift_card.py:9`） | **`loyalty.card`**（礼品卡并入忠诚度） |

模块层（CE 模块集 diff，**12 个模块消失、8 个新增**）：

| 15.0 模块 | 16.0 模块 |
|---|---|
| `coupon` / `sale_coupon` / `sale_coupon_delivery` | `loyalty` / `sale_loyalty` / `sale_loyalty_delivery` |
| `website_sale_coupon` / `website_sale_coupon_delivery` | `website_sale_loyalty` / `website_sale_loyalty_delivery` |
| `pos_coupon` / `pos_sale_gift_card` | `pos_loyalty` / `pos_sale_loyalty` |
| `gift_card` / `sale_gift_card` / `website_sale_gift_card` / `website_sale_delivery_giftcard` / `pos_gift_card` | 并入 `loyalty` 族（模块消失） |
| — | `loyalty_delivery`（新增） |

### 11.2 字段不是简单改名，而是**跨模型搬家** — CONFIRMED

旧版烹饪书把 `discount_percentage`→`discount`、`discount_type`→`discount_mode` 写成 program 上的改名，
**这是错的**：16.0 把折扣相关字段从 program 移到了 **reward**。

| 15.0 位置 | 15.0 字段 | 16.0 位置 | 16.0 字段 |
|---|---|---|---|
| `coupon.program` | `maximum_use_number`（`coupon_program.py:26`） | `loyalty.program` | `max_usage`（`loyalty_program.py:55`） |
| `coupon.program` | `promo_applicability`（`:44`） | `loyalty.program` | `applies_on`（`:60`） |
| `coupon.program` | `discount_type` | **`loyalty.reward`** | `discount_mode`（`loyalty_reward.py:63`） |
| `coupon.program` | `discount_percentage` | **`loyalty.reward`** | `discount`（`:62`，Float，默认 10） |
| `coupon.program` | `reward_type` | **`loyalty.reward`** | `reward_type`（`:54`） |
| `coupon.program` | `discount_line_product_id` | **`loyalty.reward`** | `discount_line_product_id` |

> 只做前缀替换（`coupon.program`→`loyalty.program`）的代码，会在 `program.discount_percentage`
> 上抛 `AttributeError`，或者更糟——在视图里静默不显示。**必须逐个字段查 16.0 的宿主模型。**

### 11.3 新增 `product.tag`（奖励限定商品标签）— CONFIRMED

16.0 新增 `product.tag` 模型（`addons/product/models/product_tag.py:9`），`loyalty.reward` 用
`reward_product_tag_id` 限定可兑换商品。15.0 无此模型。若自定义促销逻辑按"商品分类"白名单，
16.0 可改用标签，但不是强制迁移项。

---

---

# 第三部分 · EE 应用（Enterprise modules）

> **本部分收录**：只在企业版仓库中发布的模块族。CE 侧不受影响；EE 在**同名 CE 模型**上加字段这类改动，所有权仍按定义处算（记在第二部分），第三部分只留跨区指针。

---

## 第 12 章 · EE 订阅与预约体系重写

> 本章为 **Enterprise 专属**。CE 用户可跳过。这一块旧版烹饪书完全没有，是 EE 迁移最大的坑。

### 12.1 `sale.subscription` 整族移除 — CONFIRMED（EE 模型集 diff）

15.0 EE 的 11 个订阅模型在 16.0 全部消失：

```
sale.subscription           sale.subscription.line        sale.subscription.stage
sale.subscription.alert     sale.subscription.log         sale.subscription.template
sale.subscription.close.reason
sale.subscription.renew.wizard (+ .keep_option / .replace_option)
sale.subscription.wizard (+ .option)
```

16.0 改为"**订阅 = 带周期性的销售订单**"，复用 CE 模型，EE 只做扩展：

| 16.0 模型 | 作用 | 出处 |
|---|---|---|
| `sale.order`（EE 扩展 `sale_subscription`） | 订阅单本身 | `sale_subscription/models/sale_order.py:22` |
| `sale.order.template` / `.line` / `.option` | 订阅模板（**沿用 CE 报价模板模型**） | `sale_order_template.py:9 / :66 / :82` |
| `sale.order.stage` / `.log` / `.alert` / `.close.reason` | 订阅阶段、日志、预警、关闭原因 | 对应文件 |
| `sale.temporal.recurrence` | 周期性规则 | 新增 |

> **关键点**：`sale.order.template` 在 **CE 15.0 就有**（`addons/sale_management/models/sale_order_template.py:9`，
> 报价模板）。16.0 让 EE 订阅复用它，所以"订阅模板"不再是独立模型。自定义代码若 `_inherit`
> `sale.subscription.template`，16.0 应改为 `_inherit = 'sale.order.template'` 并注意与报价模板共用。

### 12.2 `calendar.appointment.*` → `appointment.*` — CONFIRMED（EE）

| 15.0 | 16.0 |
|---|---|
| `calendar.appointment.type` | `appointment.type` |
| `calendar.appointment.slot` | `appointment.slot` |
| `calendar.appointment.question` / `.answer` | `appointment.question` / `appointment.answer` |
| `calendar.appointment.share`（向导） | `appointment.invite` |
| — | `appointment.answer.input`（新增） |

模块层新增 `appointment_hr` / `appointment_sms` / `website_appointment_crm`。

### 12.3 其他 EE 改名 — CONFIRMED

| 15.0 | 16.0 | 说明 |
|---|---|---|
| `rental.pricing`（`sale_renting/models/rental_pricing.py:19`） | `product.pricing`（`sale_temporal`） | 租赁定价迁到 `sale_temporal` 模块，与订阅共用周期定价 |
| `web_dashboard`（模块） | `spreadsheet_dashboard` | 仪表盘全面电子表格化 |
| `account.asset.pause` / `account.asset.sell` | 并入 `account.asset` | 资产暂停/出售向导取消 |
| `stock_barcode.lot` / `.line` | 并入 `stock.lot` + 条码视图 | — |
| `pos_loyalty`（EE） | **迁入 CE** | 15.0 EE 有 `loyalty.program/reward/rule`，16.0 统一到 CE `loyalty` |

> **EE 15.0 的 `loyalty.*` 模型也被移除了**（EE 树 diff 里 `loyalty.program`/`loyalty.reward`/`loyalty.rule`
> 都在 removed 列表）。原因不是"功能删除"，而是 15.0 EE 独立实现的忠诚度在 16.0 被 **CE 版**统一取代。
> 结论：**EE 客户同时受 coupon→loyalty 与 EE-loyalty→CE-loyalty 两次冲击**，字段结构以 CE 16.0 为准。

---

---

# 跨区域 · 迁移作业

> 清单不按区域拆：一次真实迁移必然同时穿过 Core、CE、EE 三段。读完三部分再来执行这一章（含症状→修复索引、无 codemod 的处置、端到端工作流）。

---

## 第 13 章 · 迁移实战清单（症状索引 + 无 codemod 处置 + 端到端）

### 13.1 报错 → 章节

| 16.0 症状 | 可能原因 | 修复锚点 |
|---|---|---|
| `Model 'payment.acquirer' is not available` | 支付模型改名 | 10.1 |
| domain 报 `acquirer_id` 不存在 | 字段改名 | 10.1 |
| `Module not found: payment_test / payment_transfer` | 支付模块改名 | 10.2 |
| 支付回调 404 / 方法不存在 | `_handle_feedback_data`→`_handle_notification_data` | 10.1 |
| `Model 'coupon.program' is not available` | 优惠券→忠诚度 | 11.1 |
| `AttributeError: 'loyalty.program' has no field 'discount_percentage'` | 字段搬到 reward | 11.2 |
| 发票/报价 QWeb 里税额区空白（无报错） | `tax_totals_json`→`tax_totals`(Binary) | 8.4 |
| 门户/网站"查看"按钮跳到首页 | `get_access_action`→`_get_access_action` | 2.1 |
| 自定义视图改造不生效 | `fields_view_get`→`_get_view` | 2.2 |
| 财务报表菜单 404 / `account.financial.html.report` 不存在 | 报表引擎重写 | 8.1 / 8.2 |
| 分析分摊字段为空 / `analytic_tag_ids` 不存在 | 去标签化 | 9.1 |
| `Model 'stock.production.lot' is not available` | 序列号模型改名 | 7.2 |
| `Model 'stock.location.route' is not available` | 路线模型改名 | 7.1 |
| 订阅模块升级报 `sale.subscription` 不存在（EE） | 订阅体系重写 | 12.1 |
| 预约页面 500（EE） | `calendar.appointment.*`→`appointment.*` | 12.2 |
| 翻译丢失 / 自定义翻译脚本报错 | `ir.translation` 移除 | 6.1 |
| 公司相关字段写入报错/重复 | `company_dependent` 改 compute | 2.5 |
| 向导 `view_init` 不执行 | 方法移除 | 2.6 |

### 13.2 静默失效（不报错，最危险）

16.0 有 4 处改名**不会抛异常**，只会"看起来不对"，需靠 grep + 视觉检查发现：

| 现象 | 根因 | 检查方式 |
|---|---|---|
| 报表税额空白 | QWeb 取 `o.tax_totals_json`，字段已不存在 | grep `tax_totals_json` |
| 门户按钮跳错 | 重写了 `get_access_action`，父类只调 `_get_access_action` | grep `def get_access_action` |
| 视图改造不生效 | 重写了 `fields_view_get` | grep `def fields_view_get` |
| 分析分摊丢失 | 还在写 `analytic_tag_ids` | grep `analytic_tag_ids` |

### 13.3 被推翻的流传说法（反例表）

| 流传说法 | 实测结论 | 证据 |
|---|---|---|
| "`@api.multi` 在 16.0 被移除，要删装饰器" | **12→13 就移除了**。15 代码不可能还有它；16.0 报 ImportError 无从谈起 | `api.py` 11.0:332 / 12.0:336 有定义；13.0 起全库无 `def multi` |
| "`track_visibility` 在 16.0 被移除，改 `tracking`" | **18→19 才移除**。16.0 仍 `getattr` 回退兼容 | `mail_thread.py` 15.0:558 / 16.0:565 / 17.0:584 / 18.0 在、19.0 归零 |
| "`t-raw` 在 16.0 被移除，改 `t-esc`" | **从未移除**。`t-out` 15.0 就是首选，`t-esc`/`t-raw` 均弃用告警 | 15.0 `qweb.py:1087/1141/1153`；16.0 `ir_qweb.py:1948/2055/2060` |
| "16.0 新增 Selection `group_expand`" | **15.0 已有**（甚至支持 `group_expand=True` 自动展开） | 15.0 `fields.py:2403` / `:2526` |
| "`invalidate_recordset`/`flush_recordset` 是 17.0 推荐" | **16.0 新增** | `models.py:5684`（flush_model）/`:6091`（invalidate_model） |
| "`discount_percentage`/`discount_type` 在 loyalty.program 上改名" | **搬到 `loyalty.reward`**，不是同模型改名 | 16.0 `loyalty_reward.py:62/63` |
| "`account_payment` 是 16.0 新模块，自动安装接管支付" | 15.0 就有 `account_payment`；16.0 只是接手字段并改 `payment_provider_id` | 两分支均有 `addons/account_payment/__manifest__.py` |
| "模块 `account_analytic.group` → `account_analytic.plan`" | **不存在名为 `account_analytic` 的模块**。改名的是**模型** `account.analytic.group`→`account.analytic.plan`，两者都在 `analytic` 模块内，模块名不变 | CE/EE 15.0、16.0 的 `addons/` 均无 `account_analytic`；15.0 `analytic/models/analytic_account.py:36` / 16.0 `analytic/models/analytic_plan.py:9` |
| "`res.users.apikeys` 是 16.0 新增" | **15.0 已有**（写作 `_name = _description = 'res.users.apikeys'`，容易被正则漏掉） | 15.0 `res_users.py:1758` |
| "15→16 有 14 个模型改名、23 个模块合并"（OCU 统计） | 实测 **−134 模型 / +305 模型**、CE 模块 −57/+109、EE −24/+111 | 模型集与模块集 diff，见 0.1 / 13.3 |

### 13.4 现实：16.0 无 `upgrade_code`

`odoo/upgrade_code/` 首次出现于 **18.0**（1.3 节）。因此：

- **数据库结构迁移靠 OpenUpgrade（社区）或官方升级服务（EE）**：16.0 脚本负责模型/字段/模块改名、
  `ir_translation`→jsonb、模块合并、约束应用。
- **代码级映射靠本书 + 扫描器**：会计报表与 EE 订阅这两块**没有自动路径**，只能重写。
- 自定义数据迁移放各模块 **`migrations/16.0/`**：`pre-16.0.py` / `post-16.0.py` / `end-16.0.py`。

### 13.5 必须手工的清单

| 改动 | OpenUpgrade 能做吗 | 处理 |
|---|---|---|
| 支付/忠诚度模型与字段改名 | 能（表/列重命名） | 代码侧仍要改 `env[]`/`_inherit`/xmlid |
| 分析标签 → `analytic_distribution` | **不能**（数据形态变了） | 需自写迁移脚本把 tag 关系转成 JSON |
| 财务报表引擎 | **不能** | 重写为 `account.report` + handler |
| EE 订阅 → `sale.order` | 部分（表改名） | 业务字段映射需自写脚本 |
| `ir.translation` → jsonb | 能（`translate.py` 内建迁移） | 自定义直读表的代码要改写 |
| `tax_totals_json` → `tax_totals` | 不能（计算字段） | 改 QWeb 模板 |
| `get_access_action` / `fields_view_get` | 不能 | 改重写点 |

### 13.6 Scanner 契约

```bash
python3 odoo-migration/odoo-15-to-16-migration/scripts/scan_addon.py /path/to/addons --addon my_module --json
# 退出码 1 = 有发现项；所有项均为 manual（16.0 无 codemod）
```

扫描器覆盖 20 类模式：支付 5 条、忠诚度 2 条、模型改名 5 条、会计 4 条
（`tax_totals_json` / `analytic_tag_ids` / `account.account.type` / `financial.html.report`）、
EE 2 条（`sale.subscription` / `calendar.appointment`）、模块 `depends` 4 条、翻译 1 条、API 2 条。
**已删除** `api.multi` 与 `track_visibility` 规则——见 13.3，它们在 15 代码里出现属历史遗留死代码，
不是 15→16 断点，留着只会产生系统性误报。

### 13.7 写 `migrations/16.0/` 脚本

```python
# migrations/16.0/post-migrate.py —— 分析标签 → analytic_distribution 示例骨架
def migrate(cr, version):
    if not version:
        return
    cr.execute("""
        SELECT rel.column1, rel.column2 ...   -- 旧 analytic_tag_ids 关系表
    """)
    # 组装 {account_id: percent} 后 UPDATE account_move_line.analytic_distribution
```

要点：单一职责、幂等、失败可重入；`post-` 阶段用 ORM 前先确认 jsonb 列已建好。

### 13.8 Grep 速查（pattern → 动作 → 章节）

```
payment.acquirer / payment.payment_acquirer_  → payment.provider / payment_provider_   （第 10 章）
acquirer_id / acquirer_reference / acquirer_ref → provider_*                            （第 10 章）
_handle_feedback_data / _process_feedback_data → *_notification_data                    （第 10 章）
depends: ['payment_test'|'payment_transfer']   → payment_demo / payment_custom           （2.1）
coupon.program|coupon.reward|coupon.rule|coupon.coupon → loyalty.*                       （第 11 章）
gift.card                                     → loyalty.card                            （11.1）
analytic_tag_ids                              → analytic_distribution (Json)             （第 9 章）
account.analytic.group / group_id             → account.analytic.plan / plan_id          （9.3）
account.account.type / user_type_id           → account_type (selection)                 （C.1）
account.financial.html.report / account.tax.report → account.report 引擎（重写）        （第 8 章）
tax_totals_json                               → tax_totals (Binary)                      （8.4）
def get_access_action                         → def _get_access_action(...)               （2.1）
def fields_view_get / load_views              → _get_view / get_views                     （2.2）
ir_translation / ir.translation               → get_field_translations 等                 （第 6 章）
stock.production.lot                          → stock.lot                                （7.2）
stock.location.route                          → stock.route                              （7.1）
mail.channel.partner                          → mail.channel.member                      （8.1）
sale.subscription*（EE）                       → sale.order + sale.order.template          （6.1）
calendar.appointment.*（EE）                   → appointment.*                            （6.2）
rental.pricing（EE）                           → product.pricing                          （6.3）
track_visibility                              → 【15→16 不用改】18→19 才移除             （13.3）
@api.multi                                    → 【15→16 不用改】12→13 已移除             （13.3）
t-raw / t-esc                                 → 【15→16 不用改】15.0 起已是弃用状态       （11.2）
attrs= / states= / <tree>                     → 【15→16 不用改】属 16→17 / 17→18         （11.1）
name_get / get_resource_path                  → 【15→16 不用改】属 17→18 / 16→17         （10.8）
```

### 13.9 端到端工作流

1. **数据库迁移**：OpenUpgrade 或官方升级服务跑 16.0 脚本（模型/字段/模块改名、翻译迁移、约束）。
2. **Triage**：跑 `scan_addon.py`，按文件分组拿到发现项、行号、替换建议。
3. **先修"静默失效"四件套**（13.2）——它们不报错，最容易漏到生产：
   `tax_totals_json`、`get_access_action`、`fields_view_get`、`analytic_tag_ids`。
4. **再修硬断裂**：支付（第 10 章）、忠诚度（第 11 章）、模型改名（第 7/8 章）、翻译（第 6 章）。
5. **重写无自动路径的两块**：会计报表（第 8 章）、EE 订阅（6.1）。这两块要给足排期。
6. **校验**：重跑 scanner（期望 0）；`odoo-bin -u <module> --test-tags /<module>`；
   `--dev=all` 启动清掉 `DeprecationWarning`（尤其 `load_views` / `_fields_view_get`）。
7. **报告**：逐模块汇总人工编辑（附章节锚点）、剩余 `[verify]`/`[EE-verify]`、测试状态。

---

## 附录 A · 溯源（Provenance）

**一手来源（源码，行号即证据）**：

- CE `/Volumes/ssd-1tb/_repos/odoo`，分支 `15.0` / `16.0`；EE `/Volumes/ssd-1tb/_repos/odoo-enterprise`，同名分支。
- 模型集 / 模块集 diff：`_name` 提取（含 `_name = _description = '...'` 写法）+ `__manifest__.py` 目录提取，`comm` 求差；
  CE+EE 合并去重后 15.0 = 1479 模型 / 16.0 = 1647 模型。
- 关键取证位置：`payment_provider.py:15/25`、`payment_transaction.py:32/40`、`payment_token.py:22`、
  `loyalty_program.py:55/60`、`loyalty_reward.py:54/62/63`、`loyalty_card.py:12`、
  `stock_location.py:421/459`、`account_account.py:8/44`、`account_move_line.py:364`、`analytic_mixin.py:11`、
  `account_report.py:24/243`、`account_move.py:252/445/1874`、`account_tax.py:1188`、`sale_order.py:243/278`、
  `ir_translation.py:151`、`tools/translate.py:1618-1722`、`portal_mixin.py:67/87`、`ir_ui_view.py:82/237/2500/2754`、
  `models.py:544/5684/6072/6091/1626`、`fields.py:3205/3237/3792/464-474/2403/2526`、`api.py:384`、
  `mail_thread.py:558/565`、`qweb.py:1087/1141/1153`、`ir_qweb.py:1948/2055/2060/2065`、
  `__init__.py:19`（`MIN_PY_VERSION`）、`res_users.py:1758`、`ir_binary.py:18`、`template_reset_mixin.py:18`。

**二手来源（仅作旁证，与源码冲突处以源码为准）**：

- OCA `maintainer-tools`《Migration to version 16.0》框架清单。
- OCU（Odoo Community Upgrade）15→16 结构差异统计——其"14 模型改名 / 23 模块合并"数字**明显低估**（见 13.3）。
- oejia《Odoo 16 关键变化》（支付字段/方法改名明细，GitHub docs PR #1981）。
- DeployMonkey《Migrate Odoo 15 to 16》——`track_visibility`、`group_expand` 两条经源码核实**不成立**（见 13.3）。

**核查日期**：2026-11-01。

## 附录 B · 待核清单

| 项 | 标记 | 需确认内容 |
|---|---|---|
| PostgreSQL 下限 | `[verify]` | `sql_db.py` 无断言，需按官方文档/打包脚本确认 12 vs 13 |
| `fields.Html` 细化 sanctize 参数 | `[verify]` | 各参数首次出现版本未逐行核实 |
| `mail.channel.member` 关联字段名 | `[verify]` | `channel_member_ids` 需逐字段对照 `mail_channel.py` |
| `stock.production.lot` → `stock.lot` 的 xmlid 前缀 | `[verify]` | 逐条对照 16.0 data 文件 |
| 记录规则 `global` 语义 | `[verify]` | 源码未找到语义变更证据，实机复核 |
| 支付/忠诚度 EE 连接器扩展点 | `[EE-verify]` | 对照 EE 16.0 `payment_*`、`loyalty` 树 |
| 会计报表 handler 扩展点 | `[EE-verify]` | 对照 EE 16.0 `account_reports` 树 |
| EE 订阅迁移的字段映射 | `[EE-verify]` | `sale.subscription` 字段 → `sale.order` 字段逐项核对 |

---

*本烹饪书覆盖 15.0 → 16.0 的会计报告引擎重写（`account.report` + handler，EE `financial.html.report` 族移除）、
分析会计去标签化（`analytic_distribution` Json）、支付重构（`payment.acquirer`→`provider` + 模块改名）、
优惠券→忠诚度（含礼品卡并入、字段跨模型搬家）、EE 订阅与预约重写（`sale.subscription`→`sale.order` 族、
`calendar.appointment`→`appointment`）、翻译存储重构（`ir.translation`→jsonb）、
以及 `tax_totals_json`/`get_access_action`/`fields_view_get` 三处静默失效的 API 改名。
机器可读映射表与扫描器见同目录 `odoo-migration/odoo-15-to-16-migration/`。下一跳 16→17（`attrs`/`states` 硬拒、
`get_resource_path` 移除、Python ≥3.10）由对应技能处理。*

## 附录 C · 模块/模型/字段映射总表（15→16）


> 下表为**源码实测**，不是二手统计。完整机器可读版见
> `odoo-migration/odoo-15-to-16-migration/references/models-mapping.md`。

### C.1 模型改名 / 移除 / 新增（业务相关）

| 15.0 | 16.0 | 类型 |
|---|---|---|
| `payment.acquirer` | `payment.provider` | RENAME |
| `coupon.coupon` | `loyalty.card` | RENAME |
| `coupon.program` / `.reward` / `.rule` | `loyalty.program` / `.reward` / `.rule` | RENAME |
| `gift.card` | `loyalty.card` | MERGE |
| `stock.production.lot` | `stock.lot` | RENAME |
| `stock.location.route` | `stock.route` | RENAME |
| `mail.channel.partner` | `mail.channel.member` | RENAME |
| `account.analytic.group` | `account.analytic.plan` | RENAME |
| `account.analytic.default` / `.distribution` | `account.analytic.distribution.model` | MERGE |
| `account.tax.report` / `.line` | `account.report` / `.line` | RENAME |
| `account.financial.html.report` / `.line` | **移除** → `account.report` 引擎 | REMOVE |
| `account.account.type` | **移除** → `account.account.account_type`（selection） | REMOVE |
| `account.analytic.tag` | **移除** → `analytic_distribution`（Json） | REMOVE |
| `account.common.report` / `account.print.journal` 等 20+ 报表 | **移除** → `*.report.handler` | REMOVE |
| `account.bank.statement.cashbox` 族 / `cash.box.out` | **移除** | REMOVE |
| `ir.translation` | **移除** → 字段 jsonb | REMOVE |
| `base.update.translations` | **移除** | REMOVE |
| `mail.resend.cancel` / `sms.cancel` / `snailmail.letter.cancel` | **移除** → `template.reset.mixin` | REMOVE |
| `pad.common` | **移除**（pad 并入 `web_editor`） | REMOVE |
| `google.drive.config` | **移除**（`google_drive` 模块退场） | REMOVE |
| `sale.product.configurator` | **移除**（配置器改由模板属性行承载） | REMOVE |
| `pos.open.statement` / `project.delete.wizard` / `project.profitability.report` / `slide.slide.link` | **移除** | REMOVE |
| — | `account.report` / `.line` / `.column` / `.expression` / `.external.value` | ADD |
| — | `analytic.mixin` / `account.analytic.applicability` | ADD |
| — | `product.tag` | ADD |
| — | `picking.label.type` / `lot.label.layout` / `stock.replenishment.option` | ADD |
| — | `mail.message.schedule` / `mail.gateway.allowed` / `mail.link.preview` | ADD |
| — | `template.reset.mixin` | ADD |
| — | `onboarding.onboarding`(+`.step`) / `onboarding.progress`(+`.step`) | ADD |
| — | `data_recycle.model` / `.record` | ADD |
| — | `privacy.log` / `privacy.lookup.wizard`(+`.line`) / `res.users.deletion` | ADD |
| — | `ir.binary` / `ir.websocket` | ADD |
| — | `hr.expense.split`(+`.wizard`) / `hr.leave.stress.day` / `hr.applicant.skill` / `hr.employee.skill.log` | ADD |
| — | `mrp.production.split`(+`.line`/`.multi`) / `mrp.workcenter.capacity` | ADD |
| — | `purchase.order.group` / `purchase.requisition.create.alternative` | ADD |
| — | `chatbot.script` / `.step` / `.answer` / `.message` | ADD |
| — | `spreadsheet.dashboard`(+`.group`) / `timesheets.analysis.report` | ADD |
| — | `transifex.translation` / `transifex.code.translation` | ADD |

### C.2 字段改名 / 形态变化

| 15.0 | 16.0 | 备注 |
|---|---|---|
| `acquirer_id` / `acquirer_reference` / `acquirer_ref` | `provider_id` / `provider_reference` / `provider_ref` | — |
| `payment.acquirer.provider`（值） | `payment.provider.code`（Selection） | 字段名与类型都变 |
| `account.payment.method.line.payment_acquirer_id` | `payment_provider_id` | 且模型迁到 `account_payment` |
| `coupon.program.maximum_use_number` | `loyalty.program.max_usage` | — |
| `coupon.program.promo_applicability` | `loyalty.program.applies_on` | — |
| `coupon.program.discount_type` / `discount_percentage` | **`loyalty.reward`** 的 `discount_mode` / `discount` | **跨模型搬家** |
| `analytic_tag_ids`（m2m） | `analytic_distribution`（Json） | 数据形态变更 |
| `account.analytic.account.group_id` | `plan_id` | — |
| `account.account.user_type_id` | `account_type` | 模型 `account.account.type` 亦移除 |
| `account.move.tax_totals_json`（Char） | `tax_totals`（Binary） | 报表模板必改 |
| `sale.order.tax_totals_json`（Char） | `tax_totals`（Binary） | 同上 |

### C.3 模块集合变化（CE 实测：−57 / +109；EE：−24 / +111）

**CE 移除的模块**（57 个，摘录关键项）：

```
account_edi_facturx account_edi_ubl account_edi_ubl_bis3  → account_edi_ubl_cii 族
account_sale_timesheet base_address_city l10n_be_edi l10n_de_purchase l10n_de_repair
l10n_de_sale l10n_de_stock l10n_it_edi_sdicoop l10n_nl_edi l10n_no_edi l10n_sa_invoice
  → l10n_din5008* / account_edi_ubl_cii / 各国新 EDI 模块
coupon sale_coupon sale_coupon_delivery website_sale_coupon website_sale_coupon_delivery
pos_coupon gift_card sale_gift_card website_sale_gift_card website_sale_delivery_giftcard
pos_gift_card pos_sale_gift_card            → loyalty 族
fetchmail fetchmail_gmail fetchmail_outlook → mail / google_gmail / microsoft_outlook
pad pad_project note_pad                     → web_editor / project / note
google_drive google_spreadsheet               → spreadsheet 族
payment_test → payment_demo                  payment_transfer → payment_custom
project_account sale_project_account          → project / sale_project
purchase_requisition_stock_dropshipping hw_l10n_eg_eta
```

**CE 新增的模块**（109 个，摘录关键项）：

```
loyalty sale_loyalty pos_loyalty website_sale_loyalty loyalty_delivery
sale_loyalty_delivery website_sale_loyalty_delivery
spreadsheet spreadsheet_dashboard (+ account/event/sale/stock/... 十余个子模块)
payment_demo payment_custom payment_aps payment_asiapay payment_flutterwave
payment_mercado_pago payment_razorpay payment_worldline
onboarding data_recycle privacy_lookup account_peppol account_edi_ubl_cii_tax_extension
pos_daily_sales_reports pos_stripe delivery_stock_picking_batch hr_recruitment_skills
l10n_din5008 (+_purchase/_repair/_sale/_stock) l10n_ee l10n_mz l10n_lv l10n_pl_jpk
```

**EE 变化**（摘录）：移除 `web_dashboard`、`pos_loyalty`（迁 CE）、`mass_mailing_themes`（迁 CE）、
`sale_subscription_timesheet` 等 24 个；新增 `knowledge`、`sale_temporal`、`appointment_*`、
`spreadsheet_*` 系列、`l10n_*_reports` 系列（报表 handler 化）等 111 个。
