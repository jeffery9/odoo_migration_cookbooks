# ORM and Python API (16.0 → 17.0)

> Zone: CORE

Source-verified against the `16.0` / `17.0` branches.

## 1. Module hooks: `(cr, registry)` → `env`

```python
# 16.0: odoo/modules/loading.py:251
getattr(py_module, post_init)(cr, registry)
# 17.0: odoo/modules/loading.py:247
getattr(py_module, post_init)(env)
```

Applies to `pre_init_hook`, `post_init_hook`, `uninstall_hook`.

```python
# 16
def post_init_hook(cr, registry):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['x.model']._setup()

def uninstall_hook(cr, registry):
    ...

# 17
def post_init_hook(env):
    env['x.model']._setup()

def uninstall_hook(env):
    ...
```

Use `env.cr` for the cursor and `env.registry` for the registry. Wrong signature raises
`TypeError: post_init_hook() takes 2 positional arguments but 1 was given`.

## 2. `get_resource_path` removed → `file_path`

- 16.0: defined in `odoo/tools/misc.py` (also used 5x in `tools/translate.py`).
- 17.0: zero hits; replacement is `file_path(file_path, filter_ext=('',), env=None)`.

```python
# 16
from odoo.tools import get_resource_path
p = get_resource_path('my_module', 'data', 'template.xml')

# 17
from odoo.tools import file_path
p = file_path('my_module/data/template.xml')
```

One slash-joined relative path string, not positional arguments.

## 3. `name_get` deprecated in 17.0

```python
# 17.0: odoo/models.py:1694-1712
def name_get(self):
    warnings.warn("Since 17.0, deprecated method, read display_name instead", DeprecationWarning, 2)
    return [(record.id, record.display_name) for record in self]
```

16.0 `models.py:1574` has no warning. Removal is 18.0 (17→18 skill).

Correct replacement — override the compute, do not redeclare the field:

```python
@api.depends('code', 'name')
def _compute_display_name(self):
    for rec in self:
        rec.display_name = f"{rec.code} - {rec.name}"
```

Redeclaring `display_name = fields.Char(compute=..., store=True)` conflicts with the base
field and changes `name_search` behaviour — do not do it.

## 4. Field-level `states` is a no-op

```python
# 17.0: odoo/fields.py:539-540
if self.states:
    warnings.warn(f'Since Odoo 17, property {self}.states is no longer supported.')
```

16.0 derived `readonly`/`required` from `states` (`fields.py:640`, `:894`). 17.0 only
warns: no exception, no modifier. Fields that were conditionally read-only become
editable. Move the condition into the view (`readonly="state == 'done'"`).

## 5. `SQL()` wrapper is new in 17.0

`odoo/tools/sql.py` exists in 17.0 only. Not a break — the recommended way to compose SQL.

```python
from odoo.tools import SQL
self.env.cr.execute(SQL("SELECT id FROM res_partner WHERE email = %s", email))
```

`SQL` is a `str` subclass, so third-party code passing plain strings keeps working.

## 6. Still present in 17.0 — do NOT migrate in 16→17

| API | 17.0 evidence | Owner |
|---|---|---|
| `check_access_rights` / `check_access_rule` | defined in `models.py` | 18.0 |
| `user_has_groups` | defined in `models.py` | 18.0 |
| `check_recursion` | defined in `models.py` | 18.0 |
| `_name_search` / `name_search` | defined in `models.py` | 18.0 |
| `inselect` operator | `odoo/osv/expression.py` (6 hits) | 18.0 |
| field `group_operator` | `fields.py` (11 hits) | later than 17.0 |
| `@http.route(type='json')` | `http.py` | later than 17.0 |
| `_sql_constraints` | unchanged | 18.1 (declarative form) |
| `invalidate_recordset` / `flush_recordset` | present since 16.0 | done |

## 7. `_inherits` becomes metadata: `ir.model.inherit`

17.0 adds `ir.model.inherit` (`odoo/addons/base/models/ir_model.py:1369`). Tools that
walk `ir.model` to reconstruct inheritance must read `ir_model_inherit`; business code
reading the `_inherits` class attribute is unaffected.

## 8. Cache / domain / constraints

- `invalidate_cache` is deprecated but functional; `invalidate_recordset` /
  `flush_recordset` remain the recommended API.
- Non-stored related field search behaves as in 16.0 (18.0 raises).
- `Domain` API and declarative `models.Constraint` are **not** in 17.0.

## 9. Runtime floor

- **Python 3.10+** is required by 17.0 (16.0 accepted 3.8/3.9). Raise the interpreter
  before the code.
- `requirements.txt` pins per-Python-version sets: `Werkzeug` 2.0.2 / 2.2.2 / 3.0.1 and
  `libsass` 0.20.1 / 0.22.0. Changing the Python minor version changes the resolved
  dependency set — reinstall, do not just bump Python.
- `libsass` still being in `requirements.txt` means **SCSS is still compiled in 17.0**.
  Do not convert `.scss` to `.css` during 16→17.

