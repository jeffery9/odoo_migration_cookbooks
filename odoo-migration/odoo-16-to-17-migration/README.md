# Odoo 16 → 17 Migration Skill

The **16→17** member of the multi-version migration workspace (see the root
`README.md`). The 17→18 member lives in `../odoo-17-to-18-migration/`, the 18→19 member in
`../odoo-18-to-19-migration/`.

## What actually changed between 16.0 and 17.0

16→17 is a **view-declaration-syntax upgrade plus four business-domain rewrites**, and it
uniquely has **zero `upgrade_code` codemods** (16.0 and 17.0 both lack the module; it
ships in 18.0). Ranked by blast radius:

1. **Views**: `attrs` / `states` are **hard-rejected** (`ValidationError: Since 17.0, the
   "attrs" and "states" attributes are no longer used.`) → inline
   `invisible` / `readonly` / `required` Python expressions.
2. **Discussion**: `mail.channel` → `discuss.channel` (with `.member`, `.rtc.session`).
   This is a 17.0 rename, not 18.0.
3. **Accounting**: the `account.*.template` family is removed; chart templates become
   `data/template/*.csv` driven by `_get_chart_template_data()`. `l10n_generic_coa` and
   `l10n_multilang` no longer exist.
4. **Payment**: `payment.icon` → `payment.method`; `payment_icon_ids` →
   `payment_method_ids`; provider `fees_*` and `payment.transaction.fees` removed.
5. **Removed families**: `note` (→ `project_todo`), `hr.plan` (→ `mail.activity.plan`),
   `repair.fee` / `repair.line`, `sms.api` (→ `SmsApi` class),
   `stock.immediate.transfer`, `mrp.immediate.production`, `ir.server.object.lines`,
   `account.invoice.send` (→ `account.move.send`).

Framework side: hooks `(cr, registry)` → `env`, `get_resource_path` → `file_path`,
`name_get` deprecation, `message_post` body defaults to text/Markdown, Python 3.10+.

**Not 16→17** (red lines): `tree`→`list`, `kanban-box`→`card`, `name_get` *removal*,
`check_access_rights`/`user_has_groups`/`check_recursion`/`inselect` removal,
`group_operator`→`aggregator`, `type='json'`→`jsonrpc`, `column_invisible` (existed in
16.0), SCSS removal, `res.groups` / `ir.model.access.csv` (19→20).

See `SKILL.md` for workflow and hard rules, and `../../cookbooks/Odoo_Migration_Cookbook_16_to_17.md`
(repository root) for the human-readable, source-cited narrative.

## Layout

```
odoo-16-to-17-migration/
├── SKILL.md                 # frontmatter + workflow + hard rules
├── README.md                # this file
├── references/              # source-verified mapping tables (9 files)
│   ├── views-qweb.md        # attrs/states, expressions, <setting>, red lines
│   ├── orm-api.md           # name_get, hooks env, file_path, field states, SQL()
│   ├── account-chart.md     # template family removal, invoice sending, update_path
│   ├── payment-methods.md   # payment.icon->payment.method, provider/tx field diffs
│   ├── http-rpc-mail.md     # mail.channel->discuss.channel, message_post, alias/translation
│   ├── business-models.md   # product.document, sale discount, stock/mrp, repair, hr, note, sms
│   ├── modules-mapping.md   # module renames/removals, model families, EE removals
│   ├── security.md          # unchanged format; ACL rows for renamed models
│   └── upgrade-code.md      # no codemod; migrations/17.0/ recipes
└── scripts/
    ├── scan_addon.py        # 16→17 tailored scanner (stdlib only, 28 rules)
    ├── check_markdown.py    # markdown lint gate (must exit 0)
    └── normalize_markdown.py
```

## Zones (Core / CE / EE)

The cookbook `../../cookbooks/Odoo_Migration_Cookbook_16_to_17.md` is partitioned into three zones
(see its §0.1 ledger). Every `references/*.md` carries a `> Zone:` header declaring
which zone(s) it supports:

| Zone | Cookbook chapters | Tagged references |
|---|---|---|
| **Core**（技术框架） | 第 1–4 章（框架/视图QWeb/`attrs`·`states`/ORM/讨论与邮件） | `views-qweb.md` · `orm-api.md` · `http-rpc-mail.md` · `security.md` · `upgrade-code.md` |
| **CE**（Community 业务域） | 第 5–8 章（会计/支付/业务模型/模块映射） | `account-chart.md` · `payment-methods.md` · `business-models.md` · `modules-mapping.md` |
| **EE**（Enterprise 专属） | 第 9 章（EE 模型变更） | `modules-mapping.md` §5（Enterprise-side removals） |
| **跨区**（Cross-zone） | 第 10 章（迁移作业/扫描清单/症状索引） | `upgrade-code.md` · `modules-mapping.md` §6 |

> `modules-mapping.md` spans CE + EE (its `> Zone: CE+EE` header reflects that it covers
> both Community module removals and Enterprise-only model removals). `upgrade-code.md`
> is framework tooling (`> Zone: CORE`) even though the cookbook cites it from the
> cross-zone 第 10 章.

## Quick start

```bash
# 1. scan
python3 odoo-migration/odoo-16-to-17-migration/scripts/scan_addon.py /path/to/addons --addon my_module
# 2. fix view attrs/states first — nothing else is testable until views install
# 3. work through the family rewrites (discuss / accounting / payment / business models)
# 4. write data migrations in my_module/migrations/17.0/
# 5. validate
odoo-bin -u my_module --test-tags /my_module
# 6. clear every DeprecationWarning with --dev=all
```

## Scanner contract

- 28 rules, every finding marked `manual` (no codemod exists for this pair).
- Each finding prints the 17.0 replacement and a `references/*.md` anchor.
- Exit code 1 when findings exist, 0 when clean — usable as a CI gate.
- Deliberately silent on later-version items (`tree`, `kanban-box`, `aggregator`,
  `jsonrpc`) and on 16.0-era idioms that stay valid (`column_invisible`, `t-attf-`).
