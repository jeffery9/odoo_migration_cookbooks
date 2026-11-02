# `odoo-bin upgrade_code` (19.0 → 20.0)

> Zone: CORE


Scripts live in `odoo/upgrade_code/`, named `{version}-{seq}-{name}.py`, each exposing
an `upgrade(file_manager)` entry point (or a class named `upgrade` whose `__init__`
does the work — `19.4-00-ir-access.py:295`). Rewrites addon sources in place
(`.py .js .css .scss .xml .csv .po .pot`).

## 1. CLI contract (verified in `odoo/cli/upgrade_code.py`)

```bash
odoo-bin upgrade_code --from 19.0 --addons-path /path/to/addons
odoo-bin upgrade_code --script ir-access --addons-path /path/to/addons
odoo-bin upgrade_code --from 19.0 --glob '**/models/*.py' --dry-run
```

| Flag | Notes |
|---|---|
| `--script` | mutually exclusive with `--from` (one is required) |
| `--from` | inclusive lower bound |
| `--to` | inclusive upper bound, defaults to the running release |
| `--glob` | default `**/*` |
| `--dry-run` | list files that would be rewritten, rewrite nothing |
| `--addons-path` | comma separated; required when run standalone |

**There is no `-m` / `-u` flag.** Exit code (`:287-288`):

```python
is_dirty = migrate(**vars(options))
sys.exit(int(is_dirty))     # 1 = at least one file was rewritten
```

`migrate()` (`:189-233`):

- `--script` resolves by exact path first, then by **substring** match; the substring
  must match exactly one file or it raises `FileNotFoundError` (`:196-199`).
- A `Path.relative_to(UPGRADE)` guard (`:200`) refuses any script outside
  `odoo/upgrade_code/`.
- Per-file output is `updated: <path>` or `deleted: <path>`; `--dry-run` prints but
  does not save.

## 2. Script inventory

**19.0 tree: 9 scripts, none with a `19.x` prefix.**

```
17.5-00-example.py              17.5-01-tree-to-list.py
18.1-00-sql-constraint.py       18.1-02-route-jsonrpc.py
18.2-00-l10n-translate.py       18.3-00-l10n-fiscal-position-taxes.py
18.5-00-deprecated-properties.py 18.5-00-domain-dynamic-dates.py
18.5-00-no-tax-tag-invert.py
```

**20.0 tree: 19 scripts** — the 9 above plus:

| Script | What it rewrites |
|---|---|
| **`19.1-00-t-call.py`** | hoist `t-set` consumed by `t-call` / `t-snippet-call` above the call (Owl 3) |
| **`19.3-00-account-groups.py`** | `account.group` CSV/data → `account.account` hierarchy + `parent_id` |
| **`19.3-00-account-report-foldable.py`** | normalise `foldable` XML values to booleans |
| **`19.3-00-base64-in-xml.py`** | inline `type="base64" … file=` payloads |
| **`19.4-00-ir-access.py`** | `ir.model.access.csv` + `ir.rule` XML → `security/ir.access.csv` |
| **`19.4-00-ormcache-on-transaction.py`** | `registry.clear_cache` → `transaction.invalidate_ormcache` |
| **`19.5-00-tuple-rec_names_search.py`** | `_rec_names_search = ['name']` → tuple |
| `owl3-migration.py` | full Owl 3 helper; no version prefix, so `--from` never selects it — run with `--script owl3-migration` |
| `tools_etree.py`, `tools_js_expressions.py` | helper libraries (`odoo.upgrade_code.tools_etree`, …) |

**There is no `20.0-*` script.** Any advice to run `--script 20.0-00-search-date-filters`
is fabricated; that file does not exist in the 20.0 tree.

Why `--from 19.0` still picks the `19.x` scripts: `get_upgrade_code_scripts` compares
`parse_version(prefix)` against `(19,0) <= v <= (20,0)` (`:178-187`), and
`(19,1) ≤ (20,0)` holds. The prefix is the upgrade-service lower bound, not the CE
release in which the change lands.

## 3. `19.4-00-ir-access.py` internals

1. **Which files**: entries of `manifest['data']` whose name contains `security` or
   `access` (`:480-485`); only `*ir.model.access.csv` and `.xml` are parsed.
2. **CSV parse**: locate columns by prefix — `field.startswith('model_id')` and
   `field.startswith('group_id')` (`:494-495`), so both `model_id:id` and `model_id`
   work.
3. **XML parse**: `//record[@model='ir.model.access']` (`:541`) and
   `//record[@model='ir.rule']` (`:573`).
4. **Model name resolution**: `model_decimal_precision` → `decimal.precision` by scanning
   every `.py` for `_name` / `_inherit` (`:628-644`, regex `:737-746`). Unknown stays
   as-is and must be checked by hand.
5. **No group on an ACL** → `base.group_everyone` (`:517-519`).
6. **Multi-group rule** → one row per group (`:602-606`).
7. **Rule operations default to all of `crud`** unless a `perm_*` node is explicitly
   falsy (`:595-600`), then get narrowed in `convert()` to what the module's ACLs allow
   (module docstring `:286-288`).
8. **Dedup**: `subsumes(acc1, acc2)` (`:341-356`) drops a row when another row covers the
   same model, a superset of groups, a superset of operations and an implied domain.
9. **Output**: `security/ir.access.csv` if the manifest already lists any `security/`
   file, else `ir.access.csv` at the module root (`:401`); the file is appended to
   `manifest['data']` automatically (`:414-448`).
10. **Deletion**: emptied `ir.model.access.csv` → `content = None` (file deleted) and
    removed from the manifest (`:524-534`); an XML file stripped of all
    `delete/function/menuitem/record/template` nodes is deleted too (`:610-626`).

Log levels are the action list: `INFO` normal, `WARNING` partially handled
(records modified by a downstream module are skipped), `ERROR` **not handled**
(`active` field present, missing model).

## 4. Writing your own script

```python
def upgrade(file_manager):
    files = [f for f in file_manager if f.path.suffix == '.py']
    for fileno, file in enumerate(files, start=1):
        if 'old_api(' in file.content:
            file.content = file.content.replace('old_api(', 'new_api(')
            file_manager.print_progress(fileno, len(files))
```

- File object: `path` (pathlib), `addon`, lazy `content` (assigning the same value means
  "no change"; assigning `None` deletes the file on save).
- Manager: iterable, `len()`, `get_modules()`, `get_file(module, name)`,
  `add_to_summary(msg)`, `print_progress(cur, total, file_name)`.
- Scripts must live inside `odoo/upgrade_code/`; alternatively call
  `odoo.cli.upgrade_code.migrate(...)` directly from Python.
- Codemods rewrite **source only**; data migrations still belong in the module's
  `migrations/<version>/pre-*.py` / `post-*.py`.

## 5. Practical ordering for 19→20

1. `--dry-run` first, read the file list.
2. Real run, then `git diff` file by file. Never commit unreviewed.
3. Read the `19.4-00-ir-access` log lines; every `WARNING` / `ERROR` is a manual task.
4. Re-run the scanner: `python3 scripts/scan_addon.py <addons>` must reach 0 findings.
5. Only then start `-u` upgrades.
