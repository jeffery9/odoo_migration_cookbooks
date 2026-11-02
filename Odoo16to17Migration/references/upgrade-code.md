# 16→17: no codemod, and where the manual work goes

> Zone: CORE

## 1. Reality: 16.0 and 17.0 have no `upgrade_code`

```bash
git ls-tree -d --name-only 16.0 odoo/ | grep -c upgrade_code   # 0
git ls-tree -d --name-only 17.0 odoo/ | grep -c upgrade_code   # 0
git ls-tree -d --name-only 18.0 odoo/ | grep -c upgrade_code   # 1
```

The tool (and its bundled `*.1-00-*` scripts) ships in 18.0. Therefore:

- no `odoo-bin upgrade_code --from 16.0` step;
- every scanner finding is `manual` — there is no auto mode;
- 16→17 is the lowest-automation pair in this workspace (17→18 has 1 codemod, 18→19 many).

## 2. What to do instead

1. **Triage** with `scripts/scan_addon.py` — it reports file:line, the 17.0 replacement
   and the reference anchor for every finding.
2. **Manual mappings** from the reference files: `views-qweb.md`, `orm-api.md`,
   `account-chart.md`, `payment-methods.md`, `http-rpc-mail.md`, `business-models.md`,
   `modules-mapping.md`, `security.md`.
3. **Data / structure migrations** in each module's `migrations/17.0/`
   (`pre-17.0.py`, `post-17.0.py`, `end-17.0.py`).
4. **Validate**: re-run the scanner (expect 0), then
   `odoo-bin -u MY_MODULE --test-tags /MY_MODULE`, and start with `--dev=all` to clear
   every `DeprecationWarning` (`name_get`, `active_*` in expressions, field `states`).

## 3. The five migrations you will almost certainly write

| Scenario | What the script does |
|---|---|
| `mail.channel` → `discuss.channel` | rewrite `mail_message.model`, `mail_followers.res_model`, `mail_activity.res_model`, and `ir_model_data.res_model` from `mail.channel*` to `discuss.channel*` |
| chart templates | not SQL: rewrite `*.template` records as `data/template/*.csv` and register the template code |
| `payment.icon` → `payment.method` | create `payment.method` rows from icons, rebuild `payment_provider_payment_method_rel` |
| `note` → `project_todo` | convert `note_note` rows into `project_task` (custom note extensions need their own mapping) |
| `repair` | `repair_fee` rows → `sale_order_line`; `repair_line` rows → `stock_move` |

## 4. Writing the scripts

```python
# <module>/migrations/17.0/post-17.0.py
def migrate(cr, version):
    if not version:
        return
    cr.execute("""
        UPDATE mail_message SET model = 'discuss.channel'
         WHERE model = 'mail.channel'
    """)
```

Rules:

- idempotent (safe to re-run);
- one purpose per script;
- check the target model exists in 17.0 before rewriting references to it;
- for `ir_model_data` renames, keep `res_model` in sync or XML-id resolution breaks;
- batch large tables (`cr.commit()` every ~1000 rows) to avoid long locks.

## 5. Record keeping

Commit each migration with the `references/*.md` anchor it implements, and note the
residual `[verify]` / `[EE-verify]` items in the per-module report.
