# Runtime & ORM (19.0 → 20.0)

> Zone: CORE


Source-verified against `odoo/odoo` branches `19.0` / `20.0`. Every claim cites
`path:line` on the **20.0** branch (or both, when comparing).

## 1. Platform floor

```
19.0  odoo/release.py:  MIN_PY_VERSION = (3, 10)   MAX_PY_VERSION = (3, 14)   MIN_PG_VERSION = 13
20.0  odoo/release.py:  MIN_PY_VERSION = (3, 12)   MAX_PY_VERSION = (3, 14)   MIN_PG_VERSION = 16
```

- Python **3.12 .. 3.14**; PostgreSQL **≥ 16**.
- PG 13→16 is the most-missed breaking change in secondary sources: it is a
  deployment blocker, not a code blocker.

## 2. Package layout

| | 19.0 | 20.0 |
|---|---|---|
| `odoo/osv/` | present | **removed** |
| `odoo/http` | `http.py` (single file) | `http/` package (13 modules: `__init__ _facade dispatcher geoip requestlib response retrying router routing_map server server_log session stream`) |
| `odoo/orm/__init__.py` | — | **byte-identical to 19.0** — no ORM package restructuring in 19→20 |

Consequences:

- `from odoo.osv import expression` → **ImportError**. Use `from odoo import Domain`
  (available in both versions, `odoo/fields/__init__.py:20`).
- `from odoo import http` still works; only the module became a package.

## 3. `odoo.tools` export surface

Diff of `odoo/tools/__init__.py` (19.0 → 20.0):

| 19.0 | 20.0 |
|---|---|
| `from .cache import ormcache, ormcache_context` | line removed |
| `from .query import Query` (so `from odoo.tools import Query` worked) | **`odoo/tools/query.py` deleted** → `from odoo.orm.query import Query` |
| `odoo.tools.Query` / `odoo/tools/query.py` | **gone**; the module now lives at `odoo/orm/query.py` |
| `from .sql import *` | `from .sql import SQL, drop_view_if_exists` |
| `from .convert import convert_csv_import, convert_file, convert_sql_import, convert_xml_import` | `from .convert import convert_file` |
| — | `from .binary import BinaryBytes, BinaryValue` (new public) |

20.0 adds a lazy shim (`odoo/tools/__init__.py:22-28`):

```python
def __getattr__(name):
    import warnings
    if name in ('cache', 'ormcache'):
        warnings.warn("Since 20.0 import ormcache from odoo.api", DeprecationWarning, stacklevel=2)
        from odoo.orm import cache
        return cache if name == 'cache' else cache.ormcache
    raise AttributeError(name=name)
```

So `from odoo.tools import ormcache` **still works** (with a warning);
`from odoo.tools import ormcache_context` **fails hard**.

## 4. `odoo.api` export surface

`odoo/api/__init__.py` full diff:

```
+ from odoo.orm.cache import ormcache
-     deprecated,                              # removed from the decorators import block
- from odoo.orm.types import ContextType, DomainType, IdType, Self, ValuesType
+ from odoo.orm.types import CommandValue, ContextType, DomainType, IdType, ValuesType
```

| Change | Replacement |
|---|---|
| `@api.deprecated(msg)` gone | stdlib `warnings.deprecated` or your own decorator |
| `odoo.api.Self` gone | `typing.Self` (3.11+) |
| `@api.ormcache(...)` new | replaces `from odoo.tools import ormcache` |
| `odoo.api.CommandValue` new | real alias, `odoo/orm/types.py:17` |

## 5. `pytz` → `zoneinfo` / `datetime.UTC`

| | 19.0 | 20.0 |
|---|---|---|
| `import pytz` in addons | 76 files | **0** |
| `odoo/_monkeypatches/pytz.py` | present | absent |

Reference 20.0 usage: `addons/hr_work_entry/models/hr_time_rule.py:5,8`

```python
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo
```

**Mechanical import swap is not enough** — `pytz.timezone(tz).localize(dt)` has no
`zoneinfo` equivalent:

```python
# 19.0
aware = pytz.timezone(tz).localize(naive_dt)
# 20.0
aware = naive_dt.replace(tzinfo=ZoneInfo(tz))          # naive -> aware
aware = other_aware.astimezone(ZoneInfo(tz))           # aware -> aware
```

Getting this wrong shifts times by an hour **without raising** (silent failure).

`datetime.timezone.utc` → `datetime.UTC`.

## 6. `read_group` signature change (silent, positional)

```python
# 19.0  odoo/orm/models.py:2755  (docstring line 2756 starts with "Deprecated -")
def read_group(self, domain, fields, groupby, offset=0, limit=None, orderby=False, lazy=True)

# 20.0  odoo/orm/models.py:1932
def read_group(self, domain, groupby=(), aggregates=(), having=(), offset=0, limit=None, order=None) -> list[tuple]
```

| Position | 19.0 | 20.0 |
|---|---|---|
| 1 | `domain` | `domain` |
| 2 | `fields` | **`groupby`** |
| 3 | `groupby` | **`aggregates`** |
| 4 | `offset` | `having` |
| 5 | `limit` | `offset` |
| 6 | `orderby` | `limit` |
| 7 | `lazy` | `order` |

Old positional calls run **without error** and return wrong data. Always use
keywords after `domain`.

`_read_group` keeps its signature; `_read_group_stage_ids(self, stages, domain)`
is identical in both versions (the `order` parameter was dropped in 18→19).

## 7. Cache: `ormcache` moved, `ormcache_context` gone

| | 19.0 | 20.0 |
|---|---|---|
| Definition | `odoo/tools/cache.py` (file **deleted** in 20.0) | `odoo/orm/cache.py:59` `class ormcache` |
| Import | `from odoo.tools import ormcache, ormcache_context` | `@api.ormcache(...)` |
| Storage | process-level dict | `model.env.transaction.ormcaches__[cache_name]` (`:92`) |
| Invalidation | `registry.clear_cache()` | `self.env.transaction.invalidate_ormcache()` |
| Introspection | `odoo.tools.cache.*` | `odoo.orm.cache.get_cache_size` (`:308`) / `get_cache_key_counter` (`:297`) / `log_ormcache_stats` (`:153`) |

`ormcache_context` has **no replacement**: fold the context value into an explicit
argument.

Codemod: `19.4-00-ormcache-on-transaction`.

## 8. Methods removed in 20.0

| 19.0 | 20.0 replacement |
|---|---|
| `check_access_rights(op, raise_exception=True)` (`models.py:4168`) | `check_access(op)` (raises) / `has_access(op)` (bool) |
| `check_access_rule(op)` (`:4182`) | merged into `check_access` / `has_access` |
| `_filter_access_rules(op)` (`:4192`) | internal `_access_domain(op)` |
| `_filter_access_rules_python(op)` (`:4197`) | none |
| `check_field_access_rights(op, field_names)` (`:3442`) | `check_field_access(field, op)` (`:2737`) / `has_field_access(field, op)` (`:2703`) |
| `toggle_active()` | `action_archive()` / `action_unarchive()` |
| `copy_translations(records)` | none |
| `_check_recursion()` / `_check_m2m_recursion(f)` | `_has_cycle(field_name=None)` |

`check_field_access` is **not** a rename: the signature changed from
(op, list-of-names) to (Field object, `Literal['read','write']`), one field per call.

```python
# 19.0
self.check_field_access_rights('write', ['name', 'vat'])
# 20.0
for fname in ('name', 'vat'):
    self.check_field_access(self._fields[fname], 'write')
```

`check_access` / `has_access` exist in **both** versions (`19.0:4106/4123`,
`20.0:3443/3464`) — not a 19→20 addition.

## 9. Fields

- `group_operator=` → **hard failure** in 20.0. 19.0 had a compat alias
  (`odoo/orm/fields.py:485-487`, warning text "Since Odoo 18"); 20.0 has zero
  occurrences. Use `aggregator=`.
- `_sql_constraints` is still **warn-only** in 20.0 (`odoo/orm/model_classes.py:175-176`),
  exactly like 19.0 (`:162-163`). Not a new break, but still a silent no-op.
- `uom.uom.rounding` **removed** — see `inventory-uom.md`.
