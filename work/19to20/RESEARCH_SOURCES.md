# 19→20 研究来源查证地图（中间产物 · 修订时复用）

> 本文件是 19→20 迁移 **Cookbook（`../../cookbooks/Odoo_Migration_Cookbook_19_to_20.md`）** 与 **Skill（`odoo-migration/odoo-19-to-20-migration/`）** 的"查证地图"。将来修订（关闭待核项、补内容、渲染 PDF）时按图复核，不必从零检索。
>
> 原则：**结论只认本地源码**。社区文章一律降级为"待验证线索"，写进 B 表逐条裁定，不进入结论。

## A. 一手来源

### A.1 本地仓库与分支

| 仓库 | 路径 | 分支 | 用途 |
|---|---|---|---|
| CE | `/Volumes/ssd-1tb/_repos/odoo` | `19.0`、`20.0`（另有 `17.0`、`18.0` 用于划界） | 框架、CE 业务模块、`odoo-bin upgrade_code` |
| EE | `/Volumes/ssd-1tb/_repos/odoo-enterprise` | `19.0`、`20.0` | EE 模块与模型集 |

取证一律用 `git show "${ref}:${path}"` / `git grep -n <pattern> <ref> -- <glob>`，不改工作区。
需要**真实跑一遍扫描器**时用 `git archive` 落地到 `/tmp`（见 A.4）。

### A.2 规模基线（严格口径，可复现）

模型集用 `_name` 提取，正则**必须**带非标识符前导边界，否则 `comodel_name='account.account'` 会被误计（虚增约 30）：

```
(^|[^A-Za-z0-9_])_name *= *([A-Za-z_]+ *= *)*['"][a-z][a-z0-9_]*(\.[a-z0-9_]+)+['"]
```

模块数以 `__manifest__.py` 计。

| 分支 | CE 模型 | CE 模块 | EE 模型 | EE 模块 | CE+EE 去重模型 |
|---|---|---|---|---|---|
| 19.0 | 1350 | 665 | 1059 | 787 | 2345 |
| 20.0 | 1491 | 660 | 1266 | 862 | 2687 |

19→20 delta：CE 模型 −80/+221、CE 模块 −63/+58、EE 模型 −125/+332、EE 模块 −91/+166、去重模型 −191/+533。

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

### A.3 关键取证位置

| 主题 | 19.0 | 20.0 |
|---|---|---|
| 安全模型 | `ir.model.access` / `ir.rule` 两张表两份 CSV | `ir.access` 单表：`odoo/addons/base/models/ir_access.py:17-34`（列）、`:71`（CSV 列头）、`:130-131`（kind）、`:190-218`（域校验） |
| `read_group` | `odoo/orm/models.py:2755`（`domain, fields, groupby, offset, limit, orderby`） | `:1932`（`domain, groupby=, aggregates=, having=, offset, limit, order`） |
| 访问 API | `check_access_rights:4168`、`check_access_rule`、`_filter_access_rules` | 全删；`check_access` / `has_access` / `_access_domain` |
| `_table_query` | `odoo/orm/models.py:427` | `_table_sql` `@property` `:531` |
| 包结构 | `odoo/osv/expression.py`、`odoo/http.py` 单体 | `odoo/osv/` 删除；`odoo/http/` 包（含 `routing_map.py`、`stream.py`） |
| `Query` | `odoo/tools/query.py` + `odoo/tools/__init__.py:15` | `odoo/orm/query.py`（`odoo/tools/query.py` 删除） |
| `odoo.api` 导出面 | 含 `deprecated`、`Self` | 两者删除；`odoo/orm/types.py:17` 新增 `CommandValue` |
| `uom.uom.rounding` | `addons/uom/models/uom_uom.py:39` + `_compute_rounding:62-67` | 删除；`round():108-112` |
| 视图类型 | 无 `card` | `ir_ui_view.py:164`（`('card', "Card")`）、`:1766-1770`（`card_id` 内联）、`:2184` |
| `request.website` | `website_sale/controllers/cart.py:32` 等 219 处 | 0 处；改 `self.env.website` |
| `mrp.production.show_produce_all` | `mrp/models/mrp_production.py:291` | 0 处；`mrp_production_views.xml:277-284` 逐按钮 `invisible` |
| 依赖清单 | `requirements.txt` 含 `xlwt==1.3.0` | 无 `xlwt`；`PyPDF2` 仍在 |
| `release.py` | 末三行版本三元组 | 同结构，值不同 |

### A.4 本轮新增的实测（都需要真跑，不能只 grep）

**(1) 视图标签计数**（`addons/*/views/*.xml`，1927 → 2007 个文件）：

```bash
cd /Volumes/ssd-1tb/_repos/odoo
python3 - <<'PY'
import subprocess, re, collections
for ref in ('19.0', '20.0'):
    files = [f for f in subprocess.run(['git','ls-tree','-r','--name-only',ref],
             capture_output=True, text=True).stdout.split('\n')
             if re.match(r'addons/[^/]+/views/.*\.xml$', f)]
    c = collections.Counter()
    for f in files:
        b = subprocess.run(['git','show',f'{ref}:{f}'], capture_output=True, text=True).stdout
        for t in ('tree','list','kanban','card'):
            c[t] += len(re.findall(rf'<{t}[ >]', b))
        c['kanban-box'] += b.count('kanban-box')
    print(ref, dict(c), len(files))
PY
```

结果：19.0 `{tree 0, list 588, kanban 167, card 0, kanban-box 0}`；20.0 `{tree 0, list 617, kanban 175, card 6, kanban-box 0}`。
**结论**：`<kanban>` 不降反升，`card` 是新增类型，任何"kanban 改名 card"的规则都是误报源。

**(2) 字段用量计数**（判 `hr.leave.type` 改名目标、`request.website`、`show_produce_all`）：

```bash
for p in holiday_status_id leave_type_id work_entry_type_id; do
  for r in 19.0 20.0; do
    echo -n "$p $r: "
    git grep -c "\b$p\b" "$r" -- 'addons/hr_holidays/*' 'addons/hr/*' | awk -F: '{s+=$NF} END{print s+0}'
  done
done
```

结果：`holiday_status_id 723→0`、`leave_type_id 2→0`、`work_entry_type_id 0→1368`；
`request.website 219→0`；`show_produce_all 135→0`。

**(3) 扫描器标定**（唯一能证明"规则没写错"的办法）：

```bash
cd /Volumes/ssd-1tb/_repos/odoo
rm -rf /tmp/smoke19 /tmp/smoke20 && mkdir -p /tmp/smoke19 /tmp/smoke20
git archive 19.0 addons/sale addons/account addons/stock addons/hr addons/hr_holidays \
  addons/payment addons/website_sale addons/mail | tar -x -C /tmp/smoke19
git archive 20.0 addons/sale addons/account addons/stock addons/hr addons/hr_holidays \
  addons/payment addons/website_sale addons/mail | tar -x -C /tmp/smoke20
cd /Users/jeffery/_project/odoo_19_to_20_migration/odoo-migration/odoo-19-to-20-migration/scripts
python3 scan_addon.py /tmp/smoke19 --json > /tmp/fp19.json   # 3152 findings / 36 条规则
python3 scan_addon.py /tmp/smoke20 --json > /tmp/fp20.json   # 3 findings
```

20.0 那 3 条全部是真遗留：`sale/models/sale_order_line.py:2295` 仍读已删的
`uom.rounding`（死代码），`account/static/src/interactions/portal_additional_identifiers.js:149,175` 还有 `fa-` 类。

## B. 二手来源裁定

降级使用：只作"待验证线索"，逐条裁定，不进入结论。

> 说明：本轮**没有**逐家署名核对文章原文，而是把上一版 Cookbook（37 KB，二手资料汇编）里的说法集中裁定。
> 因此下表按"说法"归类，不写"某家说"——避免把自己的记忆当成别人的原文。

| # | 说法（上一版或被广泛转载） | 裁定 | 依据 |
|---|---|---|---|
| B1 | Owl 3 在 19.0 引入 | **错**，20.0 才换 | 四版 `owl.js` sha256（`references/views-frontend.md` §1） |
| B2 | `hr.work.entry.type` 不是 `hr.leave.type` 的改名目标 | **反了**，就是 | 字段用量 723→0 / 0→1368 |
| B3 | `payment.provider` 模型被移除 | **错**，只删 `state` | `payment_provider.py:20` 仍存在 |
| B4 | `industry_fsm` 迁到 `project` | **错**，迁到 `planning_field_service` | EE 20.0 manifest `depends = ['planning', …]` |
| B5 | `read_group` 签名属 18→19 | **错**，属 19→20，且静默 | `models.py` 19.0:2755 / 20.0:1932 |
| B6 | `_render_qweb_pdf` 参数在 19→20 改名 | **错**，两版都是 `report_ref` | `ir_actions_report.py` 两版 |
| B7 | `_read_group_stage_ids` 去 `order` 属 19→20 | **错**，属 18→19 | `crm` 两版 diff |
| B8 | `_name_search` 在 19→20 有变化 | **错**，两版都是 0 处 | `git grep -c` |
| B9 | `sale.order.state = 'done'` 是 20.0 删除项 | **错**，19.0 就没有 | 19.0 `sale_order.py` Selection |
| B10 | `type='json'` 在 20.0 被移除 | **错**，仍是可用别名 | `odoo/http/routing_map.py:191` |
| B11 | codemod `20.0-00-search-date-filters` 存在 | **臆造**，20.0 无 `20.0-*` 脚本 | `upgrade_code` 脚本清单 |
| B12 | `<kanban>` → `<card>`，`view_*_kanban` 改名 | **错**，card 是新增类型 | A.4(1) |
| B13 | `PyPDF2` 必须换成 `odoo.tools.pdf` | **越界**，属 15→16 旧账；20.0 仍钉 `PyPDF2` | 两版 `requirements.txt` |
| B14 | `_sql_constraints` 在 20.0 变硬失败 | **错**，仍是 warn-only | `model_classes.py` 两版 |
| B15 | `uom.rounding` 仍可用（"只是弃用"） | **错**，字段已删 | 19.0 `uom_uom.py:39`／20.0 全文件无 `rounding` 字段 |

**采纳但降级为线索的**：`ir.access` 文件列结构、`19.4-00-ir-access` 的 WARNING 语义、
`t-set` 上提、图标 `data-icon` 迁移——这些都能在源码里找到落点，已在 B 表外的
`references/` 中逐条给出 `路径:行号`。

## C. 踩坑清单（本轮实际踩到的，下次直接用）

| # | 坑 | 现象 | 解法 |
|---|---|---|---|
| C1 | zsh 把 `$r:path` 当变量修饰符 | `git show "$r:addons/web/…"` 返回空，`git rev-parse` 也空 | 一律写 `"${r}:path"` |
| C2 | `git rev-parse "${r}:path" \| shasum` 拿不到哈希 | 输出为空 | 两段式：`b=$(git rev-parse "${r}:path"); git cat-file blob "$b" \| shasum -a 256` |
| C3 | zsh 不自动分词 | `git archive 20.0 $SUBS` 报 `pathspec … did not match` | 路径直接写全，或用数组 |
| C4 | `awk '{s+=$NF}'` 在 zsh 报 `bad math expression` | 数字统计失败 | 改用已缓存的 `/tmp/v20/*.txt` + `grep -qx`，或整段交给 `python3 -` |
| C5 | `git grep -c … \| wc -l` 数的是**文件数**不是次数 | 视图计数偏低 | 要次数就 `git grep -o … \| wc -l`，或 `python3` 正则计数 |
| C6 | `head -N` 截断 grep 结果 | `uom_uom.py` 的 `rounding` 只看到 108 行之后的匹配，误判"字段不存在于 19.0" | 先看 `grep -c` 总数，再决定是否 `head` |
| C7 | 文件级颗粒度 `grep -n "^## "` 静默返回空 | 误以为文档没写某章节 | 用 Grep 工具或 `python3` 直接读，别只信一次 shell grep |
| C8 | 规则在目标版本大面积命中 | 20.0 树 415 条"发现" | 误报冒烟是**必做门禁**：20.0 上应当接近 0 |
| C9 | 裸字符串匹配模型名 | `next_by_code('stock.scrap')`、`<field name="stock.scrap.move.form"/>` 被当成模型引用 | 需要"模型引用上下文"守卫（`env[` / `model=` / `_name` / `comodel_name` / m2o·m2m·o2m），且 `(`、`<`、`>` 之后视为新表达式 |
| C10 | `.rounding` 一刀切 | `res.currency.rounding` 误报 57 处 | 只在接收者是 uom 时命中 |
| C11 | 把 `<tree>`、`kanban-box`、`type='json'` 当 19→20 项 | 写进规则就是版本作用域违规 | 先量两个版本：两版都是 0 或都仍在 → 不是本版本对的事 |
