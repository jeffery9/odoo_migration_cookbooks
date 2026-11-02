# Reference: upgrade_code codemods (15 → 16)

> Zone: CORE

## Reality: 16.0 has ZERO codemods — CONFIRMED (source)

`odoo/upgrade_code/` does not exist in the 16.0 branch. Directory probe across refs:

```
git ls-tree -d --name-only <ref> odoo/upgrade_code
15.0 → (empty)    16.0 → (empty)    17.0 → (empty)    18.0 → odoo/upgrade_code
```

So the codemod engine first appears in **18.0** (carrying the 17.5 `tree-to-list` script).
Therefore:

- There is **no `odoo-bin upgrade_code --from 15.0`** that rewrites 15→16 code.
- All code-level changes are **manual**: payment/coupon renames, model/module renames,
  the accounting report rewrite, the EE subscription rewrite, `ir_translation` rewrite,
  `tax_totals_json`→`tax_totals`, `get_access_action`→`_get_access_action`,
  `fields_view_get`→`_get_view`. Guided by the other reference files and the bundled
  scanner `scripts/scan_addon.py`.
- The **database-level** renames (model/field/module names, `ir_translation`→jsonb, module
  merges, new constraints) are applied by **OpenUpgrade** (community) or the **official
  upgrade service** (Enterprise) 16.0 migration scripts — not by `upgrade_code`.

> Scope correction: earlier 15→16 material listed `track_visibility`→`tracking` and
> `api.multi` removal as manual 15→16 work. **They are not 15→16 items at all** —
> `api.multi` was removed in **13.0**, `track_visibility` in **19.0**. See
> `orm-api.md` §6 "Disproved folklore".

## What OpenUpgrade can and cannot do

| Change | OpenUpgrade 16.0 | Still manual |
|---|---|---|
| Model/table + field/column renames (payment, loyalty, stock.lot, stock.route, analytic plan) | yes | code refs (`env[]`, `_inherit`, xmlid, domains) |
| Module merges (`fetchmail*`, `pad*`, `coupon*`, `gift_card*`, EDI submodules) | yes | `__manifest__.py` `depends` |
| `ir_translation` → jsonb | yes (`odoo/tools/translate.py` migrate_queries) | code that reads the table |
| `analytic_tag_ids` → `analytic_distribution` | **no** (data shape changes to JSON) | write a converter |
| Accounting report models → `account.report` + handlers | **no** | rewrite reports |
| `sale.subscription` → `sale.order` (EE) | partial (tables) | business field mapping |
| `tax_totals_json` → `tax_totals` | **no** (computed field) | fix QWeb templates |
| `get_access_action` / `fields_view_get` overrides | **no** | rename the override |

## Workflow

1. Run OpenUpgrade / official DB migration on a copy of the v15 database.
2. Scan custom addons: `python3 scripts/scan_addon.py /path/to/addons` (exit 1 = findings).
3. Fix in this order: the four silent breakers (`tax_totals_json`, `get_access_action`,
   `fields_view_get`, `analytic_tag_ids`) → payment/loyalty/model renames → report and
   subscription rewrites.
4. Write custom data migrations under each module's `migrations/16.0/`
   (`pre-` / `post-` / `end-`).
5. Validate: re-run scanner (expect 0), `odoo-bin -u <module> --test-tags /<module>`,
   start with `--dev=all` and clear every `DeprecationWarning` (`load_views`,
   `_fields_view_get`), plus `ImportError` / `Model not available` / `Module not found`.
