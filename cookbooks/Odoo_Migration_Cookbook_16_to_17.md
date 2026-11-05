# Odoo 17.0 迁移烹饪书（16.0 → 17.0）

> **适用范围**：Odoo **16.0 → 17.0** 自定义插件（CE 与 EE）升级。
> **体例**：本烹饪书为原创，无外部 PDF 底本。全部结论以本地仓库源码为准：CE `/Volumes/ssd-1tb/_repos/odoo`（分支 `16.0` / `17.0`）、EE `/Volumes/ssd-1tb/_repos/odoo-enterprise`（同分支），取证方法与行号见附录 A。OCA `maintainer-tools` 的框架清单（PR #104741、#106425、#122085、#135607、b4a7996、daf05d48）作为线索来源，**凡与源码冲突处以源码为准**（第 0.4节列出 12 条被本轮推翻的说法）。
> **可信度标记**：`CONFIRMED` = 本地源码直接核实（附 `文件:行号`）；`[verify]` = 单一社区来源或来源分歧、源码无法定论，需实机复核；`[EE-verify]` = Enterprise 专属，需对照 EE 17.0 树复核。
>
> **配套技能**：同目录 `odoo-migration/odoo-16-to-17-migration/`（`SKILL.md` + 9 份 `references/` + `scripts/scan_addon.py`）。本书是叙事与判断，技能是机器可读映射表，两者事实一致（由 `work/16to17/check_cookbook_consistency.py` 校验）。

---

## 第 0 章 · 导言

### 0.1 三区域账本（Zone ledger）

| 区域 | 章节区间 | 章数 | 变更条目 | 先读理由 |
|---|---|---|---|---|
| 一 · Core（技术框架） | 1–4 | 4 | 24 | 运行时/视图/ORM/邮件底座，任何模块必命中 |
| 二 · CE 应用（Community 业务域） | 5–8 | 4 | 21 | 会计/支付/业务模型/模块映射，业务定制必看 |
| 三 · EE 应用（Enterprise 专属） | 9–9 | 1 | 1 | EE 报表 handler 化等专属断裂 |

> 判据（四步，命中即止）：① 符号种类——包/导入/导出、运行环境下限、ORM·安全·视图·HTTP 引擎 API、字段参数、视图类型、`ir.*` 模型、CLI/codemod → Core；② 基础设施模块 `base`/`web*`/`mail` → Core（虽在 addons 目录）；③ 仓库——目标树 EE-only → EE，否则 CE；④ 兜底 CE。跨区章节收尾三区域都要用到的作业与索引。

### 0.2 一句话概括 16→17

与 17→18（"移除主导"：`name_get`/`check_access_rights`/`user_has_groups`/`inselect` 被删、`tree`→`list`）和 18→19（"重底座"：ORM 包拆分 + 安全模型重构）不同，**16→17 是"声明语法革命 + 四个业务域整族重写"**：

1. **视图声明语法革命**：`attrs` / `states` 两个沿用十余年的 XML 属性在 17.0 被**硬拒**（校验期抛 `ValidationError`），必须改写成内联 Python 表达式。这是唯一"每个装了自定义视图的模块都会命中"的断裂。
2. **讨论 / 支付 / 科目表 / 维修 四族重写**：`mail.channel`→`discuss.channel`、`payment.icon`→`payment.method`、`account.*.template` 全族移除、`repair.fee|line` 并入销售单与库存移动。这四处的共同点是**数据结构变了**，不是改名。
3. **两个应用消失**：`note`（Notes）整模块移除、`hr.plan` 族移除（由 17.0 新增的 `mail.activity.plan` 顶替）。
4. **零 codemod**：16.0 与 17.0 均无 `odoo/upgrade_code/`，18.0 才有（源码核实）。16→17 全部手工。

> **最常见的误判**：把 16→17 当成"只要改 `attrs`"。实际统计（第 0.3节）显示 CE 侧移除 55 个模型、新增 136 个，其中至少 5 族是"整族换血"。只改视图的迁移会在会计本地化、支付渠道、维修、短信、笔记这五处第二次翻车。

### 0.3 实测规模（CE + EE，源码模型集 diff）— CONFIRMED

| 指标 | 16.0 | 17.0 | 变动 |
|---|---|---|---|
| CE 模型（`_name` 去重） | 1135 | 1216 | **−55 / +136** |
| EE 模型 | 612 | 815 | **−44 / +247** |
| CE + EE 去重模型 | 1677 | 1951 | +274 |
| CE 模块 | 517 | 611 | **−33 / +127** |
| EE 模块 | 466 | 603 | **−41 / +178** |

> 口径：模型 = `git grep -oE "_name *= *([a-zA-Z_]+ *= *)*['\"][a-z][a-z0-9_]*(\.[a-z0-9_]+)+['\"]"` 后取引号内标识符去重（必须允许 `_name = _description = '...'` 写法，否则漏 `res.users.apikeys` 一类）；模块 = `git ls-tree -r --name-only <ref> | grep __manifest__.py` 取目录名。
>
> **注意 EE 的 ± 有水分**：EE 里大量 `_name = 'x'` 是"扩展模块里重声明同一个模型"（如 `hr.expense`），这类会同时出现在"移除"和"新增"里。所以**判定真实移除必须回到 CE 侧或看该模型是否只在 EE 出现**。第 8 章的表已按此过滤。

### 0.4 版本作用域纪律与 12 条反例 — CONFIRMED

> **规则**：变更归属于它**首次出现**的版本。X→Y 文档只能收 `≥X.0 且 ≤Y.0` 首次出现的变更。

**属更晚版本、不得写进 16→17 的**（由对应技能处理）：

| 变更 | 真实归属 | 判据 |
|---|---|---|
| `<tree>` → `<list>`（`tree` 视图类型移除） | 18.0 | 17.0 `ir_ui_view.py:163` 的 `type` 选单仍含 `('tree','Tree')`；18.0 全树无 `'tree'` |
| `name_get` / `check_access_rights` / `user_has_groups` / `check_recursion` / `_name_search` / `inselect` **移除** | 18.0 | 17.0 `models.py` 仍有 `name_get`（仅告警）、`osv/expression.py` 仍有 `inselect` |
| `kanban-box` → `card` | 18.0 | 17.0 全树 0 处 `t-name="card"`，`kanban-box` 仍大量使用 |
| 字段 `group_operator` → `aggregator` | 晚于 17.0 | 17.0 `fields.py` 仍是 `group_operator`（11 处），`aggregator` 不在字段层 |
| `@http.route(type='json')` → `jsonrpc` | 晚于 17.0 | 17.0 `http.py` 仍是 `type='json'` |
| `res.groups.category_id`→`privilege_id`、`ir.model.access.csv`→`ir.access.csv` | 19.0 / 20.0 | 17.0 安全文件与 `res.groups` 不变 |
| `web_editor` → `html_editor` | 19.0 | 17.0 仍是 `web_editor` |
| SCSS 编译移除 | 晚于 17.0 | 17.0 `requirements.txt` 仍含 `libsass` |
| Owl 3 / `setup()` 强制化 | 19.0 | 16/17 均为 Owl 2 |

**本轮推翻的 12 条流传说法**（含本仓库旧文档中的错误，均已改正）：

| # | 流传说法 | 源码事实 |
|---|---|---|
| 1 | `mail.channel`→`discuss.channel` 属 18.0 | **属 17.0**：17.0 `mail/models/discuss/discuss_channel.py:32` 为 `_name = 'discuss.channel'`，16.0 全树无 `discuss.channel` |
| 2 | 列表字段必须把 `invisible="1"` 改成 `column_invisible="1"`（17.0 变更） | **不是 17.0 变更**：16.0 核心视图已在用 `column_invisible`（如 `account/views/account_move_views.xml`），语义两版一致 |
| 3 | Python 字段定义的 `states` 在 17 被拒 | **仅告警**：17.0 `fields.py:539-540` 发 `UserWarning`（"property ...states is no longer supported"），不抛异常；但**语义已失效**（不再生成 readonly/required 修饰） |
| 4 | `name_get` 自 16.4 起弃用 | 16.0 `models.py` 无任何弃用告警；17.0 `models.py:1694-1712` 才首次 `warnings.warn(..., DeprecationWarning)` |
| 5 | `active_id`/`active_model` 是"视图 context"问题 | 实为**视图表达式求值**的内置变量被弃用：17.0 `ir_ui_view.py:2940-2941` 在表达式校验时告警 |
| 6 | `SQL()` 包装器"16→17 不变" | **17.0 新增**：`odoo/tools/sql.py` 仅存在于 17.0（16.0 无该文件） |
| 7 | `note.note`→`project.task` 纯属虚构，17+ 都不存在 `note.note` | `note.note` **在 16.0 存在**（`addons/note/models/note.py`），**17.0 随 `note` 模块整体移除**，顶替者是新增模块 `project_todo`（把笔记做成 `project.task`） |
| 8 | 16→17 只有框架变更，没有模型断裂 | CE 侧真实移除 55 个模型，含科目表模板族 10 个、支付 1 个、维修 2 个、短信 1 个、笔记 3 个 |
| 9 | `hr.plan` 的替代模型一直存在 | `mail.activity.plan` / `.template` / `mail.activity.schedule` 均为 **17.0 新增**（16.0 无） |
| 10 | `account.invoice.send` 只是改名成 `account.move.send` | 是**架构替换**：新向导 `account.move.send`（`addons/account/wizard/account_move_send.py:10`）支持单/多发票、下载、打印、附件，与旧 `account.invoice.send` 字段不兼容 |
| 11 | `sale_quotation_builder` 在 17.0 仍存在 | **改名为 `sale_pdf_quote_builder`**（16.0 有前者无后者，17.0 反之） |
| 12 | `l10n_generic_coa` / `l10n_multilang` 是必备依赖 | **两模块在 17.0 均不存在**；通用科目表由 `account` 的模板映射提供（`chart_template.py:118` 仍认 `generic_coa` 这个 template code） |

### 0.5 推荐工作流

1. **扫描（triage）** → `python3 odoo-migration/odoo-16-to-17-migration/scripts/scan_addon.py <addons>`。
2. **先修硬拒**（不修就装不上）：视图 `attrs`/`states`。
3. **再修整族重写**（不修能装上、但运行错）：讨论、支付、科目表、维修、笔记、短信。
4. **补数据迁移**：模块内 `migrations/17.0/`（`pre-` / `post-` / `end-`）。
5. **校验**：重扫期望 0；`odoo-bin -u <module> --test-tags /<module>`；`--dev=all` 清掉每个 `DeprecationWarning`。

> 16→17 只有这五步，**没有 `upgrade_code` 这一步**。数据/模型改名不由 OpenUpgrade 自动完成的部分，全部落在第 4 步。

### 0.6 按爆炸半径排序的断裂清单

| 排序 | 断裂 | 影响面 | 症状 | 章节 |
|---|---|---|---|---|
| 1 | `attrs` / `states` 硬拒 | 任何自定义视图 | 安装即 `ValidationError` | 2.1 |
| 2 | `mail.channel` → `discuss.channel` | 所有讨论/聊天/直播客服定制 | `KeyError` / 关系字段指向不存在模型 | 6.1 |
| 3 | `account.*.template` 族移除 | 所有自建科目表、`l10n_*` 本地化 | 科目表为空 / `KeyError: 'account.tax.template'` | 4.1 |
| 4 | `payment.icon` → `payment.method` | 所有支付渠道模块 | 支付方式不显示 / 字段不存在 | 5.1 |
| 5 | `repair.fee` / `repair.line` 移除 | 维修定制 | 费用行、工序行丢失 | 7.4 |
| 6 | `note` 应用移除 | 笔记定制与数据 | 菜单消失、`note.note` 不存在 | 7.6 |
| 7 | `sms.api` 移除 | 自建短信网关（国内常见） | `KeyError: 'sms.api'` | 7.7 |
| 8 | 钩子 `(cr, registry)` → `env` | 有 init/uninstall 钩子的模块 | 安装时 `TypeError` | 3.2 |
| 9 | `message_post(body=...)` 语义 | 发消息的代码 | 消息里出现原始 HTML 标签 | 6.3 |
| 10 | `name_get` 弃用 | 覆写了 `name_get` 的模型 | 日志刷 `DeprecationWarning`（18.0 才失效） | 3.1 |

---

# 第一部分 · 内核与技术框架（Core）

> **本部分收录**：运行环境下限（Python 3.10+）、视图声明语法革命（`attrs`/`states` 硬拒）、ORM 与 Python API（钩子 `(cr, registry)` → `env`、`get_resource_path` → `file_path`、`name_get` 弃用、Python 字段 `states` 失效）、邮件底座（`mail.channel` → `discuss.channel`、`message_post` 语义、`mail.alias.domain`）。这些是**任何 16→17 模块都会命中**的框架级断裂，先于业务域处理。

---

## 第 1 章 · 框架与运行时

### 1.1 Python 3.10+ 是地板 — CONFIRMED

16.0 支持 Python 3.8 / 3.9 / 3.10；17.0 要求 **3.10+**。升版本前先把运行时抬到 3.10（或 3.11/3.12），否则 17.0 起不来。`requirements.txt` 同时按 Python 小版本分别锁了 `Werkzeug`（2.0.2 / 2.2.2 / 3.0.1）与 `libsass`（0.20.1 / 0.22.0）——**换 Python 小版本会换依赖集**，别只升 Python 不重装依赖。

### 1.2 SCSS 在 17.0 仍被编译（纠正常见误传）— CONFIRMED

17.0 的 `requirements.txt` 仍含 `libsass`。"Odoo 17 移除 SCSS 编译"的说法**不成立**。16→17 **不要**把 `.scss` 重写成 `.css`；该变更属更晚版本。

> 仍建议顺手清理：`/` 除法、全局 `@import` 变量污染、`@extend` 跨文件依赖——这些在后续 dart-sass 化时才会爆，提前清是低成本投资。

### 1.3 16→17 没有 `upgrade_code` — CONFIRMED

`odoo/upgrade_code/` 目录在 **16.0 与 17.0 都不存在**，18.0 才有：

```bash
git ls-tree -d --name-only 16.0 odoo/ | grep -c upgrade_code   # 0
git ls-tree -d --name-only 17.0 odoo/ | grep -c upgrade_code   # 0
git ls-tree -d --name-only 18.0 odoo/ | grep -c upgrade_code   # 1
```

所以：不存在 `odoo-bin upgrade_code --from 16.0`；本书第 2–8 章的全部映射都是手工；数据迁移写在模块 `migrations/17.0/`（第 10 章）。

### 1.4 `SQL()` 包装器是 17.0 新增 — CONFIRMED

`odoo/tools/sql.py` 只在 17.0 存在，提供 `SQL(...)` 组合式 SQL 对象。这不是"断裂"，而是**17.0 起应当采用的新写法**：

```python
# 16（字符串拼接，注入风险）
cr.execute("SELECT id FROM res_partner WHERE email = '%s'" % email)

# 17（SQL 对象，自动转义）
from odoo.tools import SQL
cr.execute(SQL("SELECT id FROM res_partner WHERE email = %s", email))
```

> 旧写法在 17.0 仍能跑，属"技术债"，不是破坏性变更。**但**如果你在 16→17 同时重构 SQL，请确认第三方模块没有假设 `cr.execute` 只接受 `str`（`SQL` 是 `str` 子类，一般兼容）。

### 1.5 `ir.model.inherit`：`_inherits` 元数据模型化 — CONFIRMED

17.0 新增模型 `ir.model.inherit`（`odoo/addons/base/models/ir_model.py:1369`），把 `_inherits` 关系落库。任何**直接读 `ir.model` 表结构推算继承关系**的代码（元数据导出、模型分析工具、自定义 ORM 检查器）需要改读 `ir_model_inherit`；只读 `_inherits` Python 属性的业务代码不受影响。

---

## 第 2 章 · `attrs`/`states` 硬拒（头号断裂）

### 2.1 `attrs` / `states` 被主动拒绝 — CONFIRMED

17.0 在校验组合后的 arch 时**主动抛异常**：

```python
# odoo/addons/base/models/ir_ui_view.py:392-399（17.0）
if combined_arch.xpath('//*[@attrs]') or combined_arch.xpath('//*[@states]'):
    view_name = f'{view.name} ({view.xml_id})' if view.xml_id else view.name
    err = ValidationError(_('Since 17.0, the "attrs" and "states" attributes are no longer used.\nView: %(name)s in %(file)s',
        name=view_name, file=view.arch_fs
    ))
```

16.0 的同一位置是**接受**它们的（`transfer_node_to_modifiers`：`node.attrib.pop('attrs')` / `pop('states')`，`ir_ui_view.py:82-95`）。两相对照，这是 16→17 唯一"装上就报错"的视图变更。

**改写规则**：把字典式 `attrs` 翻译成对应属性的内联 Python 表达式。

```xml
<!-- 16 -->
<field name="vat" attrs="{'invisible': [('country_id', '=', False)]}"/>
<field name="credit_limit" attrs="{'readonly': [('state', '=', 'done')]}"/>
<field name="note" attrs="{'required': [('type', '=', 'contact')]}"/>
<button name="confirm" states="draft,open"/>

<!-- 17 -->
<field name="vat" invisible="not country_id"/>
<field name="credit_limit" readonly="state == 'done'"/>
<field name="note" required="type == 'contact'"/>
<button name="confirm" invisible="state not in ('draft', 'open')"/>
```

**`states` 的语义要当心**：旧 `states="draft,open"` 在 16.0 的实现是"`state` 不在列表里就 invisible"（`('state','not in',states)`）。所以 17.0 的等价写法是 `invisible="state not in ('draft','open')"`——**不是** `readonly`。若原视图同时有 `attrs` 的 invisible，两条件在 16.0 是隐式 AND，改写后要用 `and` 连接。

### 2.2 表达式求值规则 — CONFIRMED

- 属性值是**一段 Python 表达式**（布尔上下文）：可直接引用字段名、做比较、`and`/`or`/`not`、`in`、算术、`len()`；`record` 不可用，`context` / `uid` 需显式取。
- **不能再用 domain 语法**：`[('state','=','done')]` 是旧 `attrs` 的语法，写进新属性会被当 Python 列表比较，永远是 `False`（静默错误，不报错）。
- 引用不存在的字段会在**安装期**报 `Field ... used in ... must be present in view but is missing`；`active_id` / `active_ids` / `active_model` 三个名字例外——只告警（见 2.3）。

### 2.3 `active_id` / `active_ids` / `active_model` 在表达式里弃用 — CONFIRMED

17.0 的表达式校验器对这三个名字**放行但告警**：

```python
# odoo/addons/base/models/ir_ui_view.py:2940-2941（17.0）
if name in ['active_id', 'active_ids', 'active_model']:
    _logger.warning("Using active_id, active_ids and active_model in expressions is deprecated, found %s", name)
```

**这是"表达式里的内置变量"，不是"按钮 context 里的键"**。两件事要分开：

| 场景 | 16 | 17 | 说明 |
|---|---|---|---|
| 视图表达式 `invisible="active_id == ..."` | 可用 | **告警**，仍能求值 | 改用 `id`（表单里当前记录）或 `context.get('active_id')` |
| 按钮/动作 `context="{'default_x': active_id}"` | 可用 | **语义不变** | 这是 context 求值，`active_id` 仍由客户端注入，不在弃用范围 |

> 本条是本轮纠正的重点：把按钮 context 当成"必须改写"会白改一遍，且改错（`id` 在非表单视图里没有值）。

### 2.4 `res.config.settings` 的 `<setting>` 结构 — CONFIRMED

17.0 在 `addons/web/static/src/views/form/setting/` 引入 `<setting>` 组件（16.0 无该目录），并重写了几乎所有核心设置页（`base_setup` 单文件 23 处 `<setting>`）。

```xml
<!-- 16：双 pane div -->
<block title="General">
  <div class="o_setting_left_pane"><field name="x_enabled"/></div>
  <div class="o_setting_right_pane">
    <label for="x_enabled" string="Enabled"/>
    <div class="text-muted">...</div>
  </div>
</block>

<!-- 17：<setting> 承载标题与帮助文本 -->
<block title="General">
  <setting title="Enabled" help="Turn the feature on.">
    <field name="x_enabled"/>
  </setting>
</block>
```

**性质判定**：这是**渲染层重排，不是硬拒**。17.0 里 `o_setting_right_pane` 仍残留 5 处核心视图，说明旧结构不会被校验器拒绝；但旧 `o_setting_left_pane`/`right_pane` 的 CSS/JS 支撑已大幅缩减，结果是**布局错位**而非报错。`[verify]` 具体错位程度以你的 17.0 实机为准。

> 迁移建议：新的 `<setting>` 写法同时兼容 17 与后续版本，成本不高，建议一次改到位，避免"能装但难看"。

### 2.5 `<tree>` 与 `kanban-box` 在 17.0 仍合法（红线）— CONFIRMED

- `<tree>`：17.0 `ir_ui_view.py:163` 的 `type` 选单仍含 `('tree','Tree')`；18.0 全树无 `'tree'`。**16→17 不要改 `<list>`**。
- `kanban-box`：17.0 全树 0 处 `t-name="card"`，`kanban-box` 仍被核心模块广泛使用。**16→17 不要改 `card`**。

### 2.6 Owl 与前端：本步只做"体检" — `[verify]`

16.0 与 17.0 都是 Owl 2。17.0 的差异集中在组件内部 API（`useModel`→`useState` 之类的写法演进、`registry.category` 的新条目），**属"能跑但会告警/写法过时"**，不是 16→17 的硬断裂。

- 若你的 16 代码里还有 `owl="1"`（Owl 1 遗留标记）：16.0 有 673 个文件用它，17.0 只剩 7 个——说明 Owl 1 兼容层在 17.0 基本撤除。**从 16 直升 17 的项目应先确认自定义组件不是 Owl 1 写法**（`define([...])`、`Component.extend`）。`[verify]` 以实机运行为准。
- Bootstrap 5 类名替换（`ml-*`→`ms-*`、`data-toggle`→`data-bs-toggle`）与 jQuery 移除：**仍不列为 16→17 确证变更**。16/17 的 `web.assets_frontend` 差异未在本轮取证范围内，标 `[verify]`。若你确认目标版本已切 BS5，再套标准映射表；否则不要盲改。

### 2.7 `t-attf-` 与 `t-raw` — 不属于 16→17

- `t-attf-` 在 Owl 2（16.0）即被 `t-att="f'...'"` 取代；16→17 无新增限制。
- `t-raw` **从未被任何版本移除**（15.0 起弃用告警，19.0 仍在）。16.0→17.0 的 `ir_qweb.py` 都保留 `t-raw` 分支。别把它当 16→17 项。

---

## 第 3 章 · ORM 与 Python API

### 3.1 `name_get` 在 17.0 才被打上弃用 — CONFIRMED

```python
# odoo/models.py:1694-1712（17.0）
def name_get(self):
    """..."""
    warnings.warn("Since 17.0, deprecated method, read display_name instead", DeprecationWarning, 2)
    return [(record.id, record.display_name) for record in self]
```

16.0 的 `models.py:1574` 没有这条告警。**"16.4 起弃用"的说法在 16.0 分支上无法验证**（16.4 是 Online 小版本，本地无该分支），本轮以源码为准记为 **17.0 弃用、18.0 移除**。

**正确迁移姿势**（覆写计算函数，不要重定义 `display_name` 字段）：

```python
# 16
def name_get(self):
    return [(rec.id, f"{rec.code} - {rec.name}") for rec in self]

# 17（推荐）
@api.depends('code', 'name')
def _compute_display_name(self):
    for rec in self:
        rec.display_name = f"{rec.code} - {rec.name}"
```

`display_name` 是 `_compute_display_name` 的计算字段（16.0/17.0 都有这个基类实现），**覆写计算函数即可**；把 `display_name` 重新声明成 `fields.Char(store=True)` 是错误配方——会与基类字段冲突，且让 `name_search` 走另一条路径。

### 3.2 模块钩子签名 `(cr, registry)` → `env` — CONFIRMED

```python
# odoo/modules/loading.py:251（16.0）
getattr(py_module, post_init)(cr, registry)
# odoo/modules/loading.py:247（17.0）
getattr(py_module, post_init)(env)
```

```python
# 16
def post_init_hook(cr, registry):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['payment.provider']._setup('alipay')
def uninstall_hook(cr, registry): ...

# 17
def post_init_hook(env):
    env['payment.provider']._setup('alipay')
def uninstall_hook(env): ...
```

`pre_init_hook` / `post_init_hook` / `uninstall_hook` 三个都改。需要游标用 `env.cr`，需要 registry 用 `env.registry`。旧签名在 17.0 会 `TypeError: post_init_hook() takes 2 positional arguments but 1 was given`。

### 3.3 `get_resource_path` 移除 → `file_path` — CONFIRMED

- 16.0：`odoo/tools/misc.py` 有 `get_resource_path`（`tools/translate.py` 也 5 处引用）。
- 17.0：`get_resource_path` **零命中**；`file_path(file_path, filter_ext=('',), env=None)` 成为唯一入口。

```python
# 16
from odoo.tools import get_resource_path
path = get_resource_path('my_module', 'data', 'template.xml')

# 17
from odoo.tools import file_path
path = file_path('my_module/data/template.xml')
```

注意参数形态变了：**单条以 `/` 连接的相对路径字符串**，不再是多个位置参数。`file_path` 在 16.0 就已存在（`tools/misc.py` 10 处），所以这不是"新 API"而是"旧 API 被删"。

### 3.4 Python 字段 `states` 属性：只告警，语义失效 — CONFIRMED

```python
# odoo/fields.py:539-540（17.0）
if self.states:
    warnings.warn(f'Since Odoo 17, property {self}.states is no longer supported.')
```

16.0 的 `fields.py:640` 会把 `states` 继承下来并参与 `readonly`/`required` 推导（`fields.py:894`）。17.0 只在 `setup` 时告警，**不再产生任何视图修饰**。

结论：字段上写 `states={'done': [('readonly', True)]}` 的代码在 17.0 **不报错、但行为丢失**（该只读的地方变可写）。这是典型"静默失效"，务必按第 10.7 节清单逐项搜。

### 3.5 16→17 **未移除**的 ORM API（红线）— CONFIRMED

以下 API 在 17.0 仍存在，**不要在 16→17 改**（它们的移除归 18.0）：

| API | 17.0 状态 | 判据 |
|---|---|---|
| `check_access_rights` / `check_access_rule` / `user_has_groups` / `check_recursion` | 仍在 | `models.py` 有定义 |
| `_name_search` / `name_search` | 仍在 | `models.py` 有定义 |
| `inselect` 域运算符 | 仍在 | `odoo/osv/expression.py` 6 处 |
| 字段 `group_operator` | 仍在 | `fields.py` 11 处 |
| `@http.route(type='json')` | 仍在 | `http.py` |
| `mail.channel`（模型名） | **不在**（见 4.1） | 这是 17.0 的真实断裂，不是红线 |

### 3.6 缓存 / 域 / 约束：本步无硬变更

- `_sql_constraints` 在 17.0 完全正常（声明式 `models.Constraint` 属 18.1）。
- `invalidate_recordset` / `flush_recordset`（15→16 引入）在 17.0 仍是推荐写法；`invalidate_cache` 已弃用但可用。
- 非存储 related 字段的搜索行为 17.0 与 16.0 一致（18.0 才改为抛异常）。

---

## 第 4 章 · 讨论与邮件：`mail.channel` → `discuss.channel`

### 4.1 头号误判纠正：这是 17.0 的变更 — CONFIRMED

```python
# addons/mail/models/discuss/discuss_channel.py:32（17.0）
_name = 'discuss.channel'
```

- 16.0：全树**没有** `discuss.channel`，讨论频道模型是 `mail.channel`（`addons/mail/models/mail_channel.py`）。
- 17.0：全树**没有** `mail.channel` 的 `_name` 定义；`discuss.channel` 出现在 `mail` 与 `im_livechat`（`im_livechat/models/discuss_channel.py:17`）。

同批改名：

| 16.0 | 17.0 |
|---|---|
| `mail.channel` | `discuss.channel` |
| `mail.channel.member` | `discuss.channel.member` |
| `mail.channel.rtc.session` | `discuss.channel.rtc.session` |

**影响面**（比想象大）：

- `_inherit = 'mail.channel'` 的模块：改 `discuss.channel`，否则继承静默失效（Odoo 对 `_inherit` 指向不存在模型会报错，属显性；但 `_inherits` 与 `comodel_name` 字符串不会立即报错）。
- `fields.Many2one('mail.channel')` / `env['mail.channel']` / `env.ref('mail.channel_...')`：全部要改。
- `mail.message` 上的讨论消息通过 `model='mail.channel'` 关联（`res_id`），**存量数据**需要在 `migrations/17.0/` 里把 `mail_message.model` 从 `mail.channel` 改为 `discuss.channel`（否则历史消息在新频道里看不到）。
- 直播客服（`im_livechat`）同时继承两者，升级顺序上以 `mail` 为准。

### 4.2 `message_post` 的 `body` 语义 — CONFIRMED

```python
# addons/mail/models/mail_thread.py:2104（17.0）
def message_post(self, *, body='', subject=None, ..., attachments=None, attachment_ids=None,
                 body_is_html=False, ...):
```

- 16.0：`message_post` **没有** `body_is_html` 参数，`body` 里的 `<p>` 按 HTML 渲染。
- 17.0：`body` 默认按**纯文本 / Markdown**处理；要发 HTML 有两个选择：

```python
# 推荐：Markup 对象（内部用户走这条路，不告警）
from markupsafe import Markup, escape
self.message_post(body=Markup("<p>Invoice %s confirmed</p>") % escape(inv.name))

# 兼容：显式声明
self.message_post(body="<p>...</p>", body_is_html=True)
```

> 17.0 对内部用户用 `body_is_html=True` 会额外打一条 warning："Posting HTML message using body_is_html=True, use a Markup object instead"（`mail_thread.py:2211-2212`）。所以 `body_is_html` 主要用于**迁移期兜底**，长期应改成 `Markup`。

**症状**：消息正文里出现字面 `<p>` 标签、链接不解析、换行丢失。

### 4.3 `mail.alias.domain`：别名域名独立成模型 — CONFIRMED

17.0 新增 `mail.alias.domain`（`addons/mail/models/mail_alias_domain.py:15`）。16.0 的别名域名是 `mail.alias` 上的字符串/公司配置，17.0 改为独立记录，`mail.alias` 通过 `alias_domain_id` 关联。

**影响**：任何直接写 `mail.alias.alias_domain`（Char）或按公司域名拼别名的代码要改；多域名/多公司场景在 17.0 才有正确抽象。新增的 `mail.alias.mixin.optional` 是"可选别名"混入，自定义模型若实现了 `_inherit = ['mail.alias.mixin']` 且不强制要别名，应改用它。

### 4.4 `mail.message.translation`：消息翻译独立成模型 — CONFIRMED

17.0 新增 `mail.message.translation`（`addons/mail/models/mail_message_translation.py:9`），配合 `google_translate` 控制器按语言缓存消息译文。16.0 没有这一层。

**影响**：自定义"消息正文多语言"实现（自己存 JSON 译文）在 17.0 与框架能力重复，建议改用官方模型；反之，读 `mail.message.body` 直接展示的代码不受影响。

### 4.5 其它邮件模型新增（可选采用）

| 17.0 新增 | 作用 | 何时需要关心 |
|---|---|---|
| `mail.thread.main.attachment` | 主附件机制（一封邮件一个主附件） | 自定义附件面板/附件计数 |
| `mail.partner.device` / `mail.notification.web.push` | Web Push 设备与通知 | 自定义通知渠道 |
| `mail.tracking.duration.mixin` | 跟踪字段"停留时长" | 自定义看板阶段时长统计 |
| `mail.activity.plan` / `.template` / `mail.activity.schedule` | 活动计划（取代 `hr.plan`） | 见 7.5 |

### 4.6 不变项（别乱改）

- `mail.template` 的 `${object.x}` 语法、`mail.compose.message` 向导、`mail.thread` 的关注/子类型机制在 16→17 **不变**。
- `mail.gateway.allowed`、`mail.blacklist`、`mail.message.reaction` 不变。
- `res.users.settings.volumes` 仍在（用于通知偏好音量）。

---

---

# 第二部分 · CE 应用（Community 业务域）

> **本部分收录**：会计（科目表模板族整体移除）、支付（`payment.icon` → `payment.method`）、业务模型整族重写（`product.document`/`sale.order.discount`/`stock`/`mrp`/`repair`/`hr`/`note`/`sms`/POS）、以及 CE 模块与模型映射总表。这些是**业务定制必看**的 CE 仓库变更。

---

## 第 5 章 · 会计：科目表模板族整体移除

### 5.1 模板族被删除，科目表改由 CSV 模板数据驱动 — CONFIRMED

16.0 用一组 `*.template` 模型描述科目表，17.0 **全部删除**（CE 侧模型集 diff）：

| 16.0 模型 | 17.0 | 备注 |
|---|---|---|
| `account.account.template` | 移除 | 科目改为 `data/template/account.account-<code>.csv` |
| `account.tax.template` | 移除 | 同上，`account.tax-<code>.csv` |
| `account.tax.repartition.line.template` | 移除 | 税分摊并入税 CSV |
| `account.fiscal.position.template` | 移除 | `account.fiscal.position-<code>.csv` |
| `account.fiscal.position.tax.template` | 移除 | 同上 |
| `account.fiscal.position.account.template` | 移除 | 同上 |
| `account.group.template` | 移除 | 科目组改 `account.group` 数据 |
| `account.reconcile.model.template` | 移除 | 对账模型模板改普通数据 |
| `account.reconcile.model.line.template` | 移除 | 同上 |
| `account.chart.template` | **保留**，语义重写 | 从"建模板记录"改为"装载 CSV" |

**17.0 的实际入口**（`addons/account/models/chart_template.py`）：

```python
def _get_chart_template_mapping(self, get_all=False):   # :89  模板清单（code → name/country/module/parent）
def _load(self, template_code, company, install_demo):  # :157 装载
def _get_chart_template_data(self, template_code):      # :695 读 data/template/*.csv → defaultdict
```

对照 16.0：`_load(self, company)` 只有两个参数（`:518`），模板内容来自 `account.chart.template` 记录；17.0 的 `_load` 多一个 `template_code`，内容来自 CSV。

**官方样板**（照抄最快）：`l10n_de` 在 17.0 把原 `l10n_de_skr03` / `l10n_de_skr04` 两模块合并进来，结构是

```
addons/l10n_de/data/template/account.account-de_skr03.csv
addons/l10n_de/data/template/account.tax-de_skr03.csv
addons/l10n_de/data/template/account.fiscal.position-de_skr03.csv
addons/l10n_de/models/template_de_skr03.py     # _get_l10n_de_skr03_template_data()
```

对应 16.0 的 `addons/l10n_de_skr03/data/account.account.template.csv` + `account_chart_template_data.xml`。

**迁移动作**：

1. 删掉 `_name = 'account.*.template'` 的模型文件与 `*.template` 数据记录。
2. 把模板数据改写成 `data/template/<model>-<template_code>.csv`（列名 = 目标模型字段，`id` 用外部 ID 语法）。
3. 在模块的 `chart_template.py` 里实现 `<code>_template_data()`，注册进 `_get_chart_template_mapping()`。
4. 若只依赖标准科目表，**不要**在 `depends` 里保留 `l10n_generic_coa` / `l10n_multilang`（17.0 已无这两个模块，见 5.2）。

### 5.2 连带消失的会计相关模块 — CONFIRMED

| 模块 | 16.0 | 17.0 | 处置 |
|---|---|---|---|
| `l10n_generic_coa` | 有 | **无** | 通用科目表由 `account` 的模板映射提供（`chart_template.py:118` 仍认 `generic_coa` code） |
| `l10n_multilang` | 有 | **无** | 多语言科目表能力并入 `account`；`depends` 里删掉 |
| `account_sequence` | 有 | **无** | 序号能力并入 `account` |
| `l10n_de_skr03` / `l10n_de_skr04` | 有 | **无** | 并入 `l10n_de` |
| `l10n_ae_pos` / `l10n_hr_euro` / `l10n_it_edi_pa` / `l10n_latam_account_sequence` / `l10n_lu_peppol_id` / `l10n_pl_jpk` / `l10n_in_upi` / `l10n_in_tcs_tds` | 有 | 无 | 本地化重组，逐个查 17.0 对应模块 |

> 红线：`depends` 里出现这 5 个已删模块，17.0 安装会直接报 "module not found"，且报错信息只会说缺依赖，不会提示"该模块已被合并"。

### 5.3 `account.invoice.send` → `account.move.send`：架构替换，不是改名 — CONFIRMED

16.0 的 `account.invoice.send`（发票发送向导）在 17.0 完全消失，替换为 `account.move.send`（`addons/account/wizard/account_move_send.py:10`），且**能力模型不同**：

| 16.0 `account.invoice.send` | 17.0 `account.move.send` |
|---|---|
| 单张发票 | `move_ids`（多选）+ `mode` = `invoice_single` / `invoice_multi` |
| 勾选"发送邮件" | `enable_download` / `checkbox_download` / 打印与附件开关 |
| 邮件模板在向导上选 | 模板与附件规则由 `account.move.send` 的方法族决定（`_get_mail_template` 等） |

**影响**：任何继承 `account.invoice.send` 加字段/改流程的模块（发票批量发送、电子发票附件、邮件模板定制）都必须重写为继承 `account.move.send`。视图侧引用 `%(action_invoice_send)d` 的地方要换成 17.0 的 action。

**建议**：业务代码别硬编码向导模型名，统一走 `account.move` 的发送动作（`action_invoice_sent` 一类），把耦合降到 action 层。

### 5.4 `ir.server.object.lines` 移除 → `update_path` — CONFIRMED

16.0 的"更新记录"服务器动作把子行存在 `ir.server.object.lines`（`ir_actions.py` 2 处引用）；17.0 该模型不存在，改为在 `ir.actions.server` 上用：

```
update_field_id      # :536
update_path          # :537  'partner_id.name' 这样的路径
update_field_type    # :539
update_boolean_value # :546
```

**影响面**：读取/创建子行的自定义代码（数据导入、动作生成器、审计工具）需要改成写 `update_path`；纯 UI 配置不受影响（升级时由框架/OpenUpgrade 转换存量数据）。

### 5.5 会计报表引擎：16→17 无第二次重写

15→16 已把 `account.financial.html.report` 族换成 `account.report`。**17.0 没有再改这一层**——`account.report` / `.line` / `.column` / `.expression` / `.external.value` 在 16.0 与 17.0 同名同形。EE 侧的变化在"handler 化"（见 9.1），不在 CE 报表引擎。

---

## 第 6 章 · 支付：`payment.icon` → `payment.method`

### 6.1 模型级重构 — CONFIRMED

16.0 用 `payment.icon`（一张图 = 一个支付方式图标）描述"渠道支持哪些支付方式"；17.0 换成真正的数据模型 `payment.method`：

```python
# addons/payment/models/payment_method.py:10（17.0）
_name = 'payment.method'
# 关键字段：code / name / sequence / primary_payment_method_id / brand_ids
#           provider_ids / is_primary / image / image_payment_form
#           support_tokenization / support_express_checkout / support_refund
#           supported_country_ids / supported_currency_ids
```

`code` 是技术标识（如 `card`、`visa`），`primary_payment_method_id` 表达"品牌 → 主方式"（VISA 的主方式是 Card），`provider_ids` 是反向 m2m。

### 6.2 `payment.provider` 字段改造 — CONFIRMED

| 16.0 | 17.0 | 说明 |
|---|---|---|
| `payment_icon_ids`（m2m `payment.icon`） | **`payment_method_ids`**（m2m `payment.method`） | 字段名与 comodel 同时变 |
| `show_payment_icon_ids` | 移除 | 视图控制字段 |
| `support_fees` / `fees_active` / `fees_dom_fixed` / `fees_dom_var` / `fees_int_fixed` / `fees_int_var` | **全部移除** | 手续费从"渠道级"下沉到支付方式/交易层 |
| — | `available_currency_ids` / `require_currency` | 新增：按币种限制渠道 |
| `color` / `state` / `is_published` / `capture_manually` / `support_*`（tokenization/refund/manual_capture/express_checkout） | 保留 | 语义不变 |

### 6.3 `payment.transaction` 字段变化 — CONFIRMED

| 16.0 | 17.0 |
|---|---|
| `fees` | **移除** |
| — | **`payment_method_id`** + `payment_method_code`（新增） |
| `provider_id` / `provider_code` / `provider_reference` / `token_id` / `state` | 不变 |

**静默失效风险**：读 `tx.fees` 的报表/对账代码在 17.0 会 `AttributeError`（这是显性失败，好抓）；但**按 `payment_icon_ids` 过滤渠道**的代码在 17.0 会拿到空集（隐性失败，难抓）。

### 6.4 迁移配方（渠道模块改写顺序）

1. `payment_icon` 数据记录 → `payment.method` 记录（`code` 用渠道内部约定，`image` 搬图）。
2. `payment.provider` 的 `_get_supported_...` / 视图里 `payment_icon_ids` → `payment_method_ids`。
3. 渠道声明"支持哪些 code"：从 `payment.icon` 的 m2m 改为在 provider 上实现 17.0 的 payment-method 选择方法（以 `payment_stripe` / `payment_adyen` 为样板）。
4. 手续费：若原渠道靠 `fees_*` 计费，17.0 需自己在交易/发票层实现（框架不再提供字段）。
5. `payment.capture.wizard`（17.0 新增）用于"部分捕获"，自定义捕获流程要确认是否被它取代。

> 国内渠道（支付宝/微信）常见做法是继承 `payment.provider` + 自带 `payment.icon` 数据。这类模块在 17.0 **必须改**，否则支付方式在收银台不显示。

---

## 第 7 章 · 业务模型：应用消失与整族重写

### 7.1 `product.document`：产品附件搬家 — CONFIRMED

17.0 新增 `product.document`（`addons/product/models/product_document.py:8`），通过 `_inherits = {'ir.attachment': 'ir_attachment_id'}` 扩展附件，并挂到 `product.template` / `product.product` 的 `product_document_ids`。

**影响**：16.0 里"产品附件"就是 `ir.attachment`（`res_model='product.template'`）。17.0 的自定义代码若按 `ir.attachment` + `res_model` 查产品附件，仍能查到历史数据，但**新上传的附件走 `product.document`**，读写会分叉。

**迁移动作**：产品资料/图片/说明书相关的自定义模块改用 `product.document`；数据迁移把历史 `ir.attachment` 记录转成 `product.document`（OpenUpgrade 有对应脚本，但自定义 `res_model` 的要自己补）。

### 7.2 `sale.order.discount`：订单级折扣向导（新增能力） — CONFIRMED

17.0 新增 `sale.order.discount`（`addons/sale/wizard/sale_order_discount.py:11`），提供"整单百分比/固定额/免费赠品"折扣，落成订单行。16.0 只有行级 `discount` 百分比。

**影响**：自定义"整单折扣"实现（常见做法：加一条负数行或改 `discount`）与 17.0 原生能力重叠。不是断裂，但**若你的模块定义了同名字段/模型会冲突**；建议改用官方向导，避免两套折扣口径并存。

### 7.3 `stock` / `mrp`："立即转运""立即生产"向导移除 — CONFIRMED

| 16.0 | 17.0 |
|---|---|
| `stock.immediate.transfer` + `.line` | 移除 |
| `mrp.immediate.production` + `.line` | 移除 |
| `stock.picking.immediate_transfer`（Boolean） | 移除 |
| `stock.picking.show_validate` / `show_mark_as_todo`（Boolean） | 移除 |
| `stock.picking.signature`（Image） | **仍在**（勿误删） |

**迁移动作**：调用 `stock.immediate.transfer` 的 `process()` 改为直接 `picking.button_validate()`；引用 `%(action_stock_immediate_transfer)d` 的按钮/服务端动作删掉；读 `show_validate` / `show_mark_as_todo` 控制按钮可见性的自定义视图改用 `state` 判断。

> 常见症状：`AttributeError: 'stock.picking' object has no attribute 'immediate_transfer'`，或"验证"按钮不再弹出二次确认（17.0 简化为一步过账）。

### 7.4 `repair` 重写：费用行 → 销售单，工序 → 库存移动 — CONFIRMED

16.0 的 `repair.order` 自带三条子模型：`repair.line`（工序）、`repair.fee`（费用）、以及 `account.move` 直连开票。17.0 只剩 `repair.order`：

| 16.0 | 17.0 |
|---|---|
| `repair.fee` / `fees_lines` | 移除 → 走 `sale_order_id` / `sale_order_line_id`（销售单行） |
| `repair.line` / `operations` | 移除 → 走 `move_ids`（`stock.move` / `stock.move.line`） |
| `invoice_method` / `invoice_id` / `invoice_state` / `invoiced` | 移除 → 销售单开票 |
| `pricelist_id` / `currency_id` / `amount_untaxed` / `amount_tax` / `amount_total` | 移除 → 销售单金额 |
| `guarantee_limit` / `quotation_notes` / `address_id` / `default_address_id` | 移除 |
| — | 新增 `picking_type_id` / `parts_location_id` / `recycle_location_id` / `repair_request` / `picking_product_ids` |

**影响**：维修费用表、维修报价单、维修开票、维修工序记录四类定制全部要重写。这是 16→17 除科目表外**改动最深的业务模型重写**，容易被"repair 是小模块"的直觉低估。

### 7.5 `hr.plan` → `mail.activity.plan` — CONFIRMED

| 16.0 | 17.0 |
|---|---|
| `hr.plan` / `hr.plan.activity.type` / `hr.plan.wizard` | 全部移除 |
| — | `mail.activity.plan` / `mail.activity.plan.template` / `mail.activity.schedule`（**17.0 新增**） |

**迁移动作**：入职/离职/活动计划的模板记录改为 `mail.activity.plan.template`；调用 `hr.plan.wizard` 的地方改 `mail.activity.schedule`；`hr.plan.activity.type` 上的配置并入 `mail.activity.type` + 计划模板。历史数据需导出重建（OpenUpgrade 覆盖标准表，自定义扩展表要自己写）。

> 顺带移除的 HR 模型：`hr.attendance.report`、`hr.leave.stress.day`（EE 侧 `hr.leave.mandatory.day` 取代后者）、`hr.employee.location` 新增。

### 7.6 `note` 应用整体移除 → `project_todo` — CONFIRMED

16.0 有 `addons/note`（`note.note` / `note.stage` / `note.tag`，manifest 里 `application: True`）。17.0 **该模块不存在**，取而代之的是新增模块 `project_todo`，把"待办/笔记"做成 `project.task` 的一种用法（无 `project_id` 的任务 = 待办）：

```python
# addons/project_todo/models/project_task.py（17.0）
class Task(models.Model):
    _inherit = 'project.task'
    # create(): 无 name 时用描述首行生成标题，否则 'Untitled to-do'
    # action_convert_to_task(): 把待办转成正式任务
```

**影响**：任何 `env['note.note']`、`note.note` 的 XML ID、或 `depends: ['note']` 的模块在 17.0 直接失败。笔记数据（富文本 + 标签 + 阶段）没有一对一的新模型，OpenUpgrade 的处理是转成 `project.task`；自建笔记扩展表要自己写映射。

### 7.7 `sms.api` → `SmsApi` 类：短信网关插件化 — CONFIRMED

16.0 的短信发送走模型 `sms.api`（`_send_sms` / `_send_sms_batch` / `_contact_iap`）。17.0 **该模型不存在**，改为"类 + 公司级解析"：

```python
# addons/sms/models/res_company.py:9-11（17.0）
def _get_sms_api_class(self):
    self.ensure_one()
    return SmsApi                      # from odoo.addons.sms.tools.sms_api

# addons/sms_twilio/models/res_company.py（17.0）
def _get_sms_api_class(self):
    ...
    return SmsApiTwilio                # from odoo.addons.sms_twilio.tools.sms_api

# 发送链路：sms.sms._send() → _split_by_api() → sms_api._send_sms_batch(...)
```

**影响**：国内常见的"阿里云/腾讯云短信"模块基本都是继承 `sms.api` 实现的，在 17.0 必须改成：

1. 新建模块（如 `sms_aliyun`），实现 `tools/sms_api.py` 里的 `SmsApi` 子类；
2. 覆写 `res.company._get_sms_api_class()` 返回你的类；
3. 配置项从 `sms.api` 的 settings 字段搬到 `res.company` / `res.config.settings`。

同时 17.0 新增 `sms.tracker`（短信投递轨迹），旧的 `sms.sms.state` 轮询逻辑可简化。

### 7.8 POS 与报表小项

| 16.0 | 17.0 | 处置 |
|---|---|---|
| `pos.cache`（模块 `pos_cache`） | 模块与模型均无 | 依赖删掉；缓存改 ORM 缓存（`@tools.ormcache`） |
| `restaurant.printer` | `pos.printer` | 模型改名 |
| `pos.session.check_product_wizard` | 移除 | 会话对账流程重写 |
| `report.product.report_producttemplatelabel` | 拆成 `...label2x7` / `...label4x12` / `...label4x12noprice` / `...label4x7` | 自定义标签报表按纸张尺寸选新模型 |
| `report.stock.report_product_{product,template}_replenishment` | `stock.forecasted_product_{product,template}` | 补货报表模型改名 |
| `mailing.contact.subscription` | `mailing.subscription` | 模型改名 |
| `snailmail.confirm` / `.invoice` | 移除 | 纸质信函确认流程并入 `account.move.send` / `mailing` |

### 7.9 其它 CE 模型断裂速查（16.0 有、17.0 无）

`account.reconcile.model.template`、`account.tax.repartition.line.template`、`hr.attendance.report`、`hr.leave.stress.day`、`ir.server.object.lines`、`note.*`、`payment.icon`、`pos.cache`、`repair.*`、`sms.api`、`stock.immediate.transfer*`、`mrp.immediate.production*`、`mailing.contact.subscription`、`project.project_sharing_project_task_action`、`account.invoice.send`、`mail.channel*`、`l10n_eg.eta.account.tax.mixin`、`l10n_es.sii.account.tax.mixin`。

---

## 第 8 章 · 模块与模型映射总表（CE）

### 8.1 模块改名 / 合并（CE）— CONFIRMED

| 16.0 | 17.0 | 类型 |
|---|---|---|
| `sale_quotation_builder` | `sale_pdf_quote_builder` | 改名 |
| `l10n_de_skr03` / `l10n_de_skr04` | `l10n_de` | 合并进主模块 |
| `l10n_generic_coa` | （无）→ `account` 的 `generic_coa` 模板 | 并入 |
| `l10n_multilang` | （无）→ `account` | 并入 |
| `account_sequence` | （无）→ `account` | 并入 |
| `pos_cache` | （无）→ `point_of_sale` | 并入 |
| `purchase_price_diff` | （无）→ `purchase` | 并入 |
| `association` | （无）→ `website` 相关 | 并入 |
| `website_payment_paypal` | （无）→ `payment_paypal` + `website_sale` | 并入 |
| `pos_epson_printer_restaurant` | （无）→ `pos_epson_printer` + `pos_restaurant` | 并入 |
| `spreadsheet_dashboard_sale_expense` | （无） | 移除 |
| `web_kanban_gauge` | （无） | 移除（仪表盘组件并入 `web`） |

> 判定方法：16.0 有、17.0 无，且 17.0 有语义对应模块。**未在本表列出的移除模块**见 8.2，它们多数是本地化重组，不做一一映射。

### 8.2 模块移除（CE，33 个）— CONFIRMED

```
account_payment_invoice_online_payment_patch  account_sequence  association
l10n_ae_pos  l10n_de_skr03  l10n_de_skr04  l10n_generic_coa  l10n_hr_euro
l10n_in_tcs_tds  l10n_in_upi  l10n_it_edi_pa  l10n_latam_account_sequence
l10n_lu_peppol_id  l10n_multilang  l10n_pl_jpk  l10n_pl_sale_stock
loyalty_delivery  note  pos_cache  pos_daily_sales_reports
pos_epson_printer_restaurant  purchase_price_diff  sale_quotation_builder
spreadsheet_dashboard_sale_expense  web_kanban_gauge  website_event_crm_questions
website_event_questions  website_payment_paypal  website_sale_delivery
website_sale_delivery_mondialrelay  website_sale_digital
website_sale_loyalty_delivery  website_sale_stock_product_configurator
```

**新增 127 个**（择要）：`project_todo`、`stock_delivery`、`sms_twilio`、`sale_pdf_quote_builder`、`account_audit_trail`、`account_debit_note_sequence`、`account_payment_term`、`hr_homeworking`、`pos_self_order`（族）、`sale_service`、`project_account`、`purchase_requisition_sale`、`spreadsheet_dashboard_website_sale`、`test_html_field_history`、`l10n_*` 大批（含 `l10n_fr_pdp`、`l10n_es_edi_verifactu`、`l10n_my_edi`、`l10n_ro_efactura` 等）。

> 判读技巧：`depends` 报"模块不存在"时，先看它是被**改名**（8.1）、被**合并进主模块**（8.1）、还是**整块移除**（8.2）。三类在报错信息里长得一样。

### 8.3 CE 模型族移除（按族归纳）— CONFIRMED

| 族 | 16.0 模型 | 17.0 |
|---|---|---|
| 科目表模板 | `account.account.template`、`account.tax.template`、`account.tax.repartition.line.template`、`account.fiscal.position{,.account,.tax}.template`、`account.group.template`、`account.reconcile.model{,.line}.template` | 全移除（4.1） |
| 讨论 | `mail.channel`、`.member`、`.rtc.session` | `discuss.channel*`（6.1） |
| 支付 | `payment.icon` | `payment.method`（5.1） |
| 笔记 | `note.note`、`note.stage`、`note.tag` | 无（`project_todo`，7.6） |
| 人事计划 | `hr.plan`、`hr.plan.activity.type`、`hr.plan.wizard` | `mail.activity.plan*`（7.5） |
| 维修 | `repair.fee`、`repair.line` | 无（并入销售单/库存移动，7.4） |
| 库存向导 | `stock.immediate.transfer`、`.line` | 无（7.3） |
| 制造向导 | `mrp.immediate.production`、`.line` | 无（7.3） |
| 发票发送 | `account.invoice.send` | `account.move.send`（4.3） |
| 服务器动作子行 | `ir.server.object.lines` | `update_path`（4.4） |
| 短信 | `sms.api` | `SmsApi` 类（7.7） |
| 邮件订阅 | `mailing.contact.subscription` | `mailing.subscription` |

---

---

# 第三部分 · EE 应用（Enterprise 专属）

> **本部分收录**：仅 Enterprise 仓库存在的 16→17 破坏性变更（EE 模型移除、财务报表 `*.report.handler` 化）。CE 用户可跳过；EE 定制者必看。

---

## 第 9 章 · EE 模型变更（16→17）

### 9.1 EE 模型（16.0 有、17.0 无，去掉"仅扩展"后）— `[EE-verify]`

| 16.0 | 17.0 | 说明 |
|---|---|---|
| `voip.phonecall` / `.log.wizard` / `.report` | `voip.call`（`voip/models/voip_call.py`） | VoIP 重写 |
| `account.reconciliation.widget` | 无（对账 UI 全客户端化 + `account.reconcile.model`） | 银行对账定制要重写 |
| `account.report.manager` | 无 | 报表创建辅助类移除 |
| `hr.contract.salary.advantage{,.type,.value}` | `hr.contract.salary.benefit{,.type,.value}` | 薪酬项目改名 |
| `spreadsheet.collaborative.mixin` | `spreadsheet.mixin`（CE，17.0 新增） | 协作 mixin 合并到 CE |
| `pos.order_pro_forma` / `pos.order_line_pro_forma`（含 `_be`） | 无 | 形式发票流程移除 |
| `project.task.confirm.schedule{,.line}.wizard` | 无 | 排期确认向导移除 |
| `sale.order.stage` | 无 | 销售阶段模型移除 |
| `rental.wizard` | 无 | 租赁向导移除 |
| `account.avatax` / `l10n_br.account.avatax` | `account.external.tax.mixin`（+ 各国 avatax 模块） | 外部税务抽象化 |
| `hr.expense.extract.words` | 无 | OCR 关键词表移除 |
| `documents.folder.deletion.wizard` | 无 | 文档删除流程重写 |
| `slot.planning.select.send` | 无 | 排班发送流程重写 |
| `l10n_be.281_10.line` / `281_45.line` / `individual.account.line` 等 | 报表 handler 化（`account.*.report.handler`） | EE 17.0 把财务报表逻辑改成 handler 模型 |

> EE 侧 17.0 新增 247 个模型中，绝大多数是 `*.report.handler`（各国税务/财报）与 `l10n_*` 新模块。**若你定制了 EE 财务报表行（`account.report.line` 的 custom handler），16→17 要按 handler 新架构重写**——这是 EE 侧最大的迁移工作量，CE 用户不受影响。

---

---

# 跨区域 · 迁移作业

> **本部分收录**：跨三区域的迁移作业——零 `upgrade_code` codemod 的现实与 `migrations/17.0/` 数据迁移、端到端实战清单、全局症状→修复索引。

---

## 第 10 章 · 迁移作业：手动迁移、扫描清单与症状索引

### 10.1 现实

- 16.0 / 17.0 均无 `odoo/upgrade_code/`（1.3）。没有 `--from 16.0` 可跑。
- 纯代码改动（`attrs`→表达式、钩子、`file_path`、`message_post`）由开发者改源码，`git diff` 复核。
- 数据/结构改动放模块内 `migrations/17.0/`：
  - `pre-17.0.py`：升级前预处理（改列、备份表）。
  - `post-17.0.py`：装后数据迁移（模型改名后的存量数据）。
  - `end-17.0.py`：收尾（清临时表、校验计数）。

### 10.2 必须写数据迁移的四处

| 场景 | 迁移内容 |
|---|---|
| `mail.channel`→`discuss.channel` | `mail_message.model` 由 `mail.channel` 改 `discuss.channel`；`mail_followers`/`mail_activity` 的 `res_model` 同步 |
| 科目表模板族 | 自建 `*.template` 记录 → `data/template/*.csv`（不是 SQL 迁移，是数据重写） |
| `note` → `project_todo` | 笔记数据转 `project.task`（自定义笔记扩展表要自己写） |
| `payment.icon` → `payment.method` | 图标记录转支付方式；`provider` 的 m2m 关系重建 |
| `repair` 重写 | `repair.fee` → `sale.order.line`；`repair.line` → `stock.move` |

### 10.3 Scanner 契约

```bash
python3 odoo-migration/odoo-16-to-17-migration/scripts/scan_addon.py /path/to/addons --addon my_module --json
# 退出码 1 = 有发现项
```

每条发现带四要素：`id`（规则名）、`file:line`、17.0 替换建议、`references/*.md` 锚点。**全部标记 `manual`**——16→17 没有 codemod，扫描器不做自动改写。

### 10.4 写 `migrations/17.0/` 的纪律

- 一个脚本一个目的，幂等（重复执行不炸）。
- 改模型名前先确认目标模型在 17.0 存在（`env.registry` 里查得到）。
- 涉及 `ir_model_data` 的改名（如 `mail.channel_*` → `discuss.channel_*`）要同步 `res_model` 字段，否则 XML ID 解析失败。
- 大表迁移分批提交（`cr.commit()` 每 1000 条），避免长事务锁表。

### 10.5 Grep 速查（pattern → 动作 → 锚点）

```
attrs="                       → 内联 invisible/readonly/required 表达式（2.1）
states="  （视图）             → invisible="state not in (...)"（2.1）
states=   （Python 字段）      → 删除，改视图条件（3.4，静默失效！）
o_setting_left_pane            → <setting>（2.4）
o_setting_right_pane           → <setting>（2.4）
app_setting_block              → <block>（2.4）
message_post(body="<           → Markup / body_is_html=True（6.2）
def post_init_hook(cr          → def post_init_hook(env)（3.2）
def uninstall_hook(cr          → def uninstall_hook(env)（3.2）
get_resource_path(             → file_path('a/b/c')（3.3）
def name_get(                  → _compute_display_name（3.1）
active_id / active_ids / active_model  （在 invisible= 等表达式里） → id / context.get(...)（2.3）
mail.channel                   → discuss.channel（6.1）
payment.icon / payment_icon_ids → payment.method / payment_method_ids（5.1）
account.*.template             → data/template/*.csv（4.1）
account.invoice.send           → account.move.send（4.3）
ir.server.object.lines         → update_path（4.4）
product.document / product_document_ids → 产品附件新归属（7.1）
stock.immediate.transfer       → button_validate()（7.3）
mrp.immediate.production       → mrp.production 的 action（7.3）
repair.fee / repair.line       → sale.order.line / stock.move（7.4）
hr.plan                        → mail.activity.plan（7.5）
note.note                      → project_todo / project.task（7.6）
sms.api                        → SmsApi 子类 + _get_sms_api_class()（7.7）
sale_quotation_builder         → sale_pdf_quote_builder（8.1）
depends: ['l10n_generic_coa'|'l10n_multilang'|'account_sequence'|'pos_cache'] → 删除依赖（8.1）
```

**以下【不要】在 16→17 改**（红线，见 0.3 / 3.5）：

```
<tree  /  kanban-box      → 17.0 仍合法，勿改 <list / card（2.5）
name_get 移除             → 17.0 仅弃用，移除归 18.0（3.1）
check_access_rights( / user_has_groups( / check_recursion( / inselect → 17.0 仍可用（3.5）
group_operator=           → 17.0 仍是它，勿改 aggregator（0.3）
type='json' 路由          → 17.0 仍是 type='json'（0.3）
ir.model.access.csv       → 17.0 格式不变（0.3）
```

### 10.6 端到端工作流

1. **Triage**：跑 scanner，按文件分组看发现项。
2. **硬拒优先**：先把所有视图的 `attrs`/`states` 改完（不然装不上，看不到后面任何错误）。
3. **整族重写**：按 0.5 的顺序处理讨论 → 科目表 → 支付 → 维修 → 笔记 → 短信。
4. **数据迁移**：写 `migrations/17.0/`（9.2 五类）。
5. **校验**：
   - 重跑 scanner，期望 0 发现。
   - `odoo-bin -u <module> --test-tags /<module>`。
   - `--dev=all` 启动，清掉每个 `DeprecationWarning`（`name_get`、`active_*` 表达式、字段 `states` 三类是主要来源）。
   - 手工点一遍：设置页布局、支付收银台、发票发送、维修报价、笔记菜单。
6. **报告**：逐模块列出人工修改（附章节锚点）、剩余 `[verify]`/`[EE-verify]`、测试状态。

### 10.7 静默失效清单（不报错，但行为变了）

| 项 | 16 行为 | 17 行为 | 检测手法 |
|---|---|---|---|
| Python 字段 `states` | 生成 readonly/required | **完全失效**（仅告警） | grep `states=` in `.py` |
| 视图表达式写成 domain 列表 | 旧 `attrs` 语义 | 永远 False（条件恒不成立） | grep `invisible="\[` |
| 按钮 context 里的 `active_id` | 由客户端注入 | 不变（**不要**误改） | 只在表达式里改 |
| `payment_icon_ids` 过滤 | 返回渠道 | 返回空集 | grep `payment_icon_ids` |
| `message_post(body="<p>")` | HTML 渲染 | 纯文本/Markdown | grep `message_post(body="<` |
| `mail.message.model='mail.channel'` | 正确关联 | 孤儿数据（历史消息消失） | SQL 查 `mail_message.model` |
| `note.note` 数据 | 笔记应用 | 无（需迁移） | 查 `note_note` 表存在性 |
| 自定义 `l10n_*` 科目表 | 模板记录 | 空科目表 | 升级后查 `account_account` 行数 |

### 10.8 症状 → 修复索引

| 17.0 症状 | 可能原因 | 锚点 |
|---|---|---|
| `ValidationError: Since 17.0, the "attrs" and "states" attributes are no longer used` | 视图残留 `attrs`/`states` | 2.1 |
| 表单字段永远可见 / 永远可编辑（不报错） | `attrs` 改成表达式时写成了 domain 列表 | 2.2 |
| 日志刷 `Using active_id, ... in expressions is deprecated` | 表达式里用了 `active_id` | 2.3 |
| 设置页布局错位 | 旧 `o_setting_left_pane`/`right_pane` | 2.4 |
| `TypeError: post_init_hook() takes 2 positional arguments but 1 was given` | 钩子签名未改 `env` | 3.2 |
| `ImportError: cannot import name 'get_resource_path'` | 改用 `file_path` | 3.3 |
| 该只读的字段可编辑（无报错） | Python 字段 `states` 失效 | 3.4 |
| `KeyError: 'mail.channel'` / 历史消息看不到 | 频道模型改名 | 6.1 |
| 消息正文显示字面 `<p>` | `message_post(body=html)` | 6.2 |
| `KeyError: 'account.tax.template'` / 科目表为空 | 模板族移除 | 4.1 |
| 安装报 module not found（`l10n_generic_coa` 等） | 依赖模块已并入/移除 | 4.2 / 8.1 |
| 发票发送向导字段不存在 | `account.invoice.send`→`account.move.send` | 4.3 |
| 支付方式在收银台不显示 | `payment_icon_ids` 未改 `payment_method_ids` | 5.2 |
| `AttributeError: 'payment.transaction' has no attribute 'fees'` | `fees` 移除 | 5.3 |
| 产品附件新上传的查不到 | `product.document` 分流 | 7.1 |
| `AttributeError: stock.picking.immediate_transfer` | 向导移除 | 7.3 |
| 维修费用/工序丢失 | `repair` 重写 | 7.4 |
| 入职计划菜单消失、`hr.plan` 报错 | `hr.plan` 族移除 | 7.5 |
| 笔记菜单消失 | `note` 模块移除 | 7.6 |
| `KeyError: 'sms.api'` | 短信网关插件化 | 7.7 |
| 服务起不来（`SyntaxError`/`ModuleNotFound`） | Python < 3.10 | 1.1 |

---

## 附录 A · 溯源（Provenance）

**一手来源（本地源码，核查日期 2026-11-01）**

| 结论 | 取证位置 |
|---|---|
| `attrs`/`states` 硬拒 | `17.0:odoo/addons/base/models/ir_ui_view.py:394` |
| 16.0 接受 `attrs`/`states` | `16.0:odoo/addons/base/models/ir_ui_view.py:82-95` |
| `active_*` 表达式弃用 | `17.0:odoo/addons/base/models/ir_ui_view.py:2940-2941` |
| 字段 `states` 告警 | `17.0:odoo/fields.py:539-540`；16.0 生效实现 `fields.py:640/894` |
| `name_get` 弃用 | `17.0:odoo/models.py:1694-1712` |
| 钩子签名 | `16.0:odoo/modules/loading.py:251` vs `17.0:...:247` |
| `get_resource_path` 移除 | 16.0 `odoo/tools/misc.py` 有；17.0 零命中 |
| `SQL()` 新增 | `17.0:odoo/tools/sql.py`（16.0 无此文件） |
| `ir.model.inherit` | `17.0:odoo/addons/base/models/ir_model.py:1369` |
| `<setting>` 组件 | `17.0:addons/web/static/src/views/form/setting/setting.js`（16.0 无该目录） |
| `tree` 仍合法 | `17.0:.../ir_ui_view.py:163`；18.0 无 `'tree'` |
| 科目表入口 | `17.0:addons/account/models/chart_template.py:89/157/695`；16.0 `:518` |
| 科目表 CSV 样板 | `17.0:addons/l10n_de/data/template/account.account-de_skr03.csv` |
| `account.move.send` | `17.0:addons/account/wizard/account_move_send.py:10` |
| `ir.server.object.lines` 替代 | `17.0:.../base/models/ir_actions.py:536-546` |
| `payment.method` | `17.0:addons/payment/models/payment_method.py:10` |
| provider 字段 | 16.0/17.0 `addons/payment/models/payment_provider.py` 字段集对照 |
| `discuss.channel` | `17.0:addons/mail/models/discuss/discuss_channel.py:32`；`im_livechat/models/discuss_channel.py:17` |
| `body_is_html` | `17.0:addons/mail/models/mail_thread.py:2104`、告警 `:2211-2212` |
| `mail.alias.domain` | `17.0:addons/mail/models/mail_alias_domain.py:15` |
| `mail.message.translation` | `17.0:addons/mail/models/mail_message_translation.py:9` |
| `product.document` | `17.0:addons/product/models/product_document.py:8` |
| `sale.order.discount` | `17.0:addons/sale/wizard/sale_order_discount.py:11` |
| `spreadsheet.mixin` | `17.0:addons/spreadsheet/models/spreadsheet_mixin.py:12` |
| `sms` 插件化 | `17.0:addons/sms/models/res_company.py:9`；`sms/models/sms_sms.py` `_split_by_api`/`_send_with_api` |
| `repair` 重写 | 模型集 diff + 16/17 `addons/repair/models/repair.py` 字段对照 |
| `note` 移除 | 16.0 `addons/note/__manifest__.py`（`application: True`）vs 17.0 无该目录 |
| `upgrade_code` | 16.0/17.0 `odoo/` 无该目录；18.0 有 |
| 规模统计 | 模型/模块集 diff（见 0.2 口径） |

**二手来源（仅作线索，冲突处以源码为准）**

| 来源 | 内容 | 本轮裁定 |
|---|---|---|
| OCA `maintainer-tools`《Migration to version 17.0》 | `attrs`/`states`、`<setting>`、钩子 `env`、`get_resource_path`、`name_get`、Python 3.10 | 方向全部正确；未覆盖业务模型断裂（第 4–7 章） |
| odoohub《第二章 odoo 版本差异》 | `message_post` body、`states` 取消、Python 3.10 | `mail.channel` 归属**判错**（列 18.0，实为 17.0），已在 0.3 推翻 |
| Medium《Odoo Migration Decoded》 | `message_post`/Markup、`t-raw`/`t-esc`、SCSS→dart-sass | SCSS 说法与 `requirements.txt` 冲突，以源码为准 |
| LobeHub frontend skill | Bootstrap 4→5 类名映射 | 版本归属不明，保持 `[verify]` |
| oec.sh 需求页 | Python 3.10+、PostgreSQL 12+ | Python 与源码一致；PG 下限 `[verify]` |

## 附录 B · 待核清单

| 编号 | 事项 | 现状 |
|---|---|---|
| V1 | PostgreSQL 17.0 的具体下限（12 还是 13/14） | `[verify]`：以你部署环境的 `sql_db.py` 校验为准 |
| V2 | Bootstrap 5 / jQuery 在 17.0 的实际状态 | `[verify]`：检查 `web.assets_frontend` 实际依赖，未取证 |
| V3 | `<setting>` 旧结构的错位程度（是否所有旧写法都可用） | `[verify]`：17.0 仍残留 5 处 `o_setting_right_pane`，需实机确认 |
| V4 | `mail.channel` 的 XML ID 是否同步改名（`mail.channel_*`） | `[verify]`：`env.ref('mail.channel_...')` 需在 17.0 实例上逐个验证 |
| V5 | EE 财务报表 handler 的迁移细节（`*.report.handler`） | `[EE-verify]`：需按你的自定义报表行逐个对照 |
| V6 | `payment.method` 在各国渠道模块中的 code 约定 | `[verify]`：以 17.0 `payment_stripe`/`payment_adyen` 为样板 |
| V7 | `repair` 重写后的开票链路细节 | `[verify]`：`sale_order_id` → 销售单 → 发票，需实机验证 |
| V8 | `note` → `project_todo` 的官方数据迁移路径 | `[verify]`：查 OpenUpgrade 17.0 是否有 `note` 脚本 |
| V9 | Owl 1 遗留（`owl="1"`）在 17.0 是否仍被接受 | `[verify]`：17.0 仍有 7 个文件使用，语义待确认 |

## 附录 C · 配套参考表索引

机器可读映射在 `odoo-migration/odoo-16-to-17-migration/references/`，共 9 份，与本书逐章对应：

| 参考表 | 覆盖章节 | 内容 |
|---|---|---|
| `references/views-qweb.md` | 第 2 章 | `attrs`/`states` 改写表、表达式规则、`column_invisible` 纠错、`<setting>`、红线 |
| `references/orm-api.md` | 第 1、3 章 | 钩子 `env`、`file_path`、`name_get`、字段 `states`、`SQL()`、运行时地板 |
| `references/account-chart.md` | 第 5 章 | 模板族移除、CSV 样板、`account.move.send`、`update_path` |
| `references/payment-methods.md` | 第 6 章 | `payment.method`、provider/transaction 字段 diff、迁移配方 |
| `references/http-rpc-mail.md` | 第 4 章 | `discuss.channel`、`message_post`、`mail.alias.domain`、消息翻译 |
| `references/business-models.md` | 第 7 章 | `product.document`、`sale.order.discount`、stock/mrp、repair、hr、note、sms |
| `references/modules-mapping.md` | 第 8 章 | 模块改名/移除、模型族、EE 移除、症状锚点 |
| `references/security.md` | 第 4、8 章 | 安全文件格式不变；改模型名后的 ACL 行 |
| `references/upgrade-code.md` | 第 10 章 | 无 codemod 的证据、五类必写数据迁移 |

一致性由 `work/16to17/check_cookbook_consistency.py` 双向校验（55 个核心 token + 9 份参考表引用）。

---

*本书覆盖 16.0 → 17.0 的视图声明语法革命（`attrs`/`states` 硬拒、表达式求值、`<setting>`）、框架底座（Python 3.10、钩子 `env`、`file_path`、`name_get` 弃用）、四个业务域整族重写（讨论频道、支付方式、科目表模板、维修）、两个应用消失（`note`、`hr.plan`）、以及"零 codemod、全手工"的迁移现实。下一跳 17→18（`tree`→`list`、`name_get` 移除等）由 `odoo-migration/odoo-17-to-18-migration/` 处理。*
