# upgrade_code codemods and data migrations (17 → 18)

> Zone: CORE

## 1. Running the codemod

`odoo-bin upgrade_code` is Odoo's bundled source-rewrite tool. For 17→18 it is run
**from an 18.0 installation** against 17.0 source:

```bash
# dry-run first, on a clean git branch
odoo-bin upgrade_code --from 17.0 \
  --addons-path /path/to/addons --dry-run

# then the real run
odoo-bin upgrade_code --from 17.0 \
  --addons-path /path/to/addons

# scope to one module / run a single script
odoo-bin upgrade_code --from 17.0 --addons-path /path/to/addons -m my_module
odoo-bin --addons-path=${YOUR_PROJECT} upgrade_code --script 17.5-01-tree-to-list.py
```

- Codemods rewrite **Python/XML/JS source only**; data migrations belong in
  `migrations/18.0/`.
- Review `git diff` file by file: community reports `editable` / `create` /
  `default_order` attributes occasionally landing outside the tag, producing
  malformed XML.
- The script lives at `odoo/upgrade_code/17.5-01-tree-to-list.py` (no
  Online-prefixed folder).

## 2. Which scripts actually run for 17→18

```
18.0  odoo/upgrade_code/17.5-00-example.py        template, NOT a real codemod
18.0  odoo/upgrade_code/17.5-01-tree-to-list.py   the only real one
```

| Script | Rewrites | runs for 17→18? |
|---|---|---|
| `17.5-00-example.py` | template example | no |
| `17.5-01-tree-to-list.py` | `<tree>`→`<list>` in XML/Python/JS (skips tree-named XML IDs) | **yes (only one)** |

> **Scope guard:** `18.1-00-sql-constraint`, `18.1-02-route-jsonrpc`, `18.5-*` are
> **not** in the 18.0 tree — they ship with 19.0 for the 18→19 step. So 17→18 has
> **no codemod** for `name_get`, `_name_search`, access APIs, `aggregator`,
> `models.Constraint`, or `type='json'`→`jsonrpc`.

## 3. What the codemod will not fix (manual list)

- `name_get` → `_compute_display_name` (`orm-api.md` §1)
- `_name_search` → `_search_display_name` (`orm-api.md` §2)
- access APIs + `user_has_groups` (`orm-api.md` §3)
- `_check_recursion` → `_has_cycle` (inverted return) (`orm-api.md` §4)
- `group_operator` → `aggregator` (`orm-api.md` §5)
- `inselect` domains (`orm-api.md` §6)
- Python `{'type': 'tree'}` dicts — the codemod covers XML/JS `view_mode`, `mode=`
  and `xpath`, but **not** a bare `type` key (`views-list.md` §3)
- `product.detailed_type` / `product.priority` (`business-models.md` §1)
- `to_check` → `checked` (inverted) (`business-models.md` §7)
- `kanban-box` → `card` (deprecated, optional) (`views-list.md` §5)

## 4. The five data migrations you will almost certainly write

Codemods do not touch data. Each of these has a database-side counterpart:

| # | Migration | Why | Anchor |
|---|---|---|---|
| 1 | `ir_property` → jsonb columns | model deleted; values must move into each table's `jsonb` column keyed by company id | `ir-property-jsonb.md` §4 |
| 2 | `ir_ui_view.type='tree'` → `'list'` | existing rows (incl. Studio) are invalid selection values | `views-list.md` §3 |
| 3 | `ir_cron.numbercall/doall` → `remaining/done` | columns dropped | `business-models.md` §6 |
| 4 | `pos_combo`/`pos_combo_line` → `product_combo`/`product_combo_item` | tables renamed + model moved to `product` | `business-models.md` §2 |
| 5 | `mail_partner_device` → `res_device` | table + module move | `http-rpc-mail.md` §2.1 |

EE-only additions: `crossovered_budget*` → `budget_analytic`/`budget_line`
(redesign, not a copy) and `documents_folder` → `documents_document(type='folder')`.

### Skeleton

```python
# migrations/18.0/pre-migrate_x.py
from odoo.tools.sql import column_exists, table_exists, create_column

def migrate(cr, version):
    if not version:
        return
    # 1) snapshot before touching anything
    if table_exists(cr, 'ir_property'):
        cr.execute("CREATE TABLE IF NOT EXISTS ir_property_backup AS SELECT * FROM ir_property")
    # 2) move / rename
    if table_exists(cr, 'pos_combo'):
        cr.execute("ALTER TABLE pos_combo RENAME TO product_combo")
    # 3) backfill new columns, then 4) verify counts, then 5) drop
```

Rules that keep these safe:

- **Snapshot first**, always (`CREATE TABLE … AS SELECT *`), especially for
  `ir_property` — there is no other rollback path.
- Make each script **idempotent**: guard with `table_exists` / `column_exists` /
  `create_column`.
- Verify row counts before dropping a source table; log the numbers.
- Never mix DDL and data logic in one unguarded block — a failure halfway leaves a
  half-migrated schema.

## 5. Scanner contract

The bundled `scripts/scan_addon.py` flags 17-only patterns, prints the 18.0
replacement, and says whether a codemod covers it:

```bash
python3 scripts/scan_addon.py /path/to/addons --addon my_module --json
# exit code 1 = findings present
```

Expected smoke test: a 16/17-era sample addon produces findings; an already-migrated
18.0 addon produces **0**.

## 6. Writing your own script

Drop a custom rewrite under the 18.0 `odoo/upgrade_code/` layout (or a local
`migrations/18.0/` pre/init data script) and re-run. Keep each script
single-purpose and idempotent; commit the `git diff` with the anchor from the
relevant `references/*.md` file.
