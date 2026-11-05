# ORM & model API (17 → 18)

> Zone: CORE

## 1. `name_get()` removed — CONFIRMED

```
17.0  odoo/models.py:1694   def name_get(self):
18.0  odoo/models.py        no `def name_get` anywhere; whole tree keeps only tests + one comment
```

Move to a computed `display_name`:

```python
# 17
def name_get(self):
    return [(r.id, f"{r.code} - {r.name}") for r in self]

# 18
@api.depends('code', 'name')
def _compute_display_name(self):
    for rec in self:
        rec.display_name = f"{rec.code} - {rec.name}"
```

### 1.1 A deprecation test enforces it — CONFIRMED

```
18.0  odoo/addons/base/tests/test_deprecation.py:31-37
      def test_name_get(self):
          for model_name, Model in self.registry.items():
              if not hasattr(Model, 'name_get'):
                  continue
              module = inspect.getmodule(Model.name_get)
              self.fail(f"Deprecated name_get method found on {model_name} in {module.__name__}, "
                        f"you should override `_compute_display_name` instead")
```

Any model in the registry still carrying `name_get` turns
`--test-tags /base:TestModelDeprecations` red. Removal here is enforced, not silent.

The same module also fails on four removed attributes
(`test_deprecation.py:7-12`):

```
DEPRECATED_MODEL_ATTRIBUTES = ['view_init', '_needaction', '_sql', '_execute_sql']
```

## 2. `_name_search` → `_search_display_name` — CONFIRMED

```
17.0  odoo/models.py:1773   def _name_search(self, name, domain=None, operator='ilike', limit=None, order=None)
18.0  odoo/models.py:1823   def _search_display_name(self, operator, value)
18.0  odoo/models.py:1885   def name_search(self, name='', args=None, operator='ilike', limit=100)
```

18.0 `name_search` no longer falls back to `_name_search`; it queries
`display_name` directly:

```
18.0  odoo/models.py:1911-1913
      domain = expression.AND([[('display_name', operator, name)], args or []])
      records = self.search_fetch(domain, ['display_name'], limit=limit)
      return [(record.id, record.display_name) for record in records.sudo()]
```

**Silent failure**: a leftover `def _name_search` neither raises nor logs — the
customisation is simply never called.

```python
# 17
def _name_search(self, name, domain=None, operator='ilike', limit=None, order=None):
    domain = (domain or []) + ([('code', operator, name)] if name else [])
    return self._search(domain, limit=limit, order=order)

# 18
def _search_display_name(self, operator, value):
    return [('code', operator, value)]
```

To change what `name_search` returns wholesale, override `name_search` itself.

## 3. Access APIs: merged, with one real removal — CONFIRMED

```
18.0  odoo/models.py:4442   def check_access(self, operation: str) -> None
18.0  odoo/models.py:4459   def has_access(self, operation: str) -> bool
18.0  odoo/models.py:4503   def check_access_rights(self, operation, raise_exception=True)   # deprecated
18.0  odoo/models.py:4520   def check_access_rule(self, operation)                            # still present
```

| 17.0 | 18.0 | status |
|---|---|---|
| `check_access_rights(op)` | `check_access(op)` | **deprecated, still callable** — warns and delegates (`:4503-4521`) |
| `check_access_rule(op)` | `check_access(op)` | still present (`:4520`); rules are folded into `check_access` |
| `_filter_access_rules(op, domain)` | `_filtered_access(op, domain)` | renamed |
| `_filter_access_rules_python(...)` | `_filtered_access(...)` | renamed |
| — | `has_access(op) -> bool` | new convenience |
| `user_has_groups('x')` | `env.user.has_group('x')` / `has_groups(spec)` | **removed** (`17.0 models.py:1559` → 18.0 none; new API at `res_users.py:1159,1191`) |

Semantic note on `check_access_rights`: its body became
`self.browse().check_access(operation)`, i.e. it now runs the *record-level*
path on an empty recordset. Equivalent for the common case, but code that relied
on it checking `ir.model.access` only, without touching record rules, behaves
differently.

Deprecation warning text (verbatim):

```
18.0  odoo/models.py:4513-4516
      "check_access_rights() is deprecated since 18.0; use check_access() instead."
```

## 4. `_check_recursion` → `_has_cycle` — CONFIRMED (signature *and* semantics changed)

```
17.0  odoo/models.py:5657   def _check_recursion(self, parent=None)
18.0  odoo/models.py:6012   def _has_cycle(self, field_name=None) -> bool
```

- parameter renamed `parent` → `field_name` (same meaning: the many2one field)
- **return value inverted**: 17.0 returned `True` when there was *no* cycle (usable
  inside `@api.constrains`), 18.0 returns `True` when there *is* a cycle.

Do not just rename the call — flip or drop the boolean logic.

## 5. `group_operator` → `aggregator` — CONFIRMED (deprecated, auto-mapped)

```
18.0  odoo/fields.py:326   aggregator = None   # operator for aggregating values
18.0  odoo/fields.py:480-482
      if 'group_operator' in attrs:
          warnings.warn("Since Odoo 18, 'group_operator' is deprecated, use 'aggregator' instead",
                        DeprecationWarning, 2)
          attrs['aggregator'] = attrs.pop('group_operator')
```

```python
allocated = fields.Float("Allocated %", group_operator='avg')   # 17 — warns on 18
allocated = fields.Float("Allocated %", aggregator='avg')        # 18
```

Still functional, but every occurrence shows up under `--dev=all`.

## 6. `inselect` operator removed — CONFIRMED

```
17.0: 30 occurrences   18.0: 0
```

Domains using `('field', 'inselect', query)` / `'not inselect'` are gone; use
`'in'` with a `Query` or `SQL(...)` object.

## 7. `env._()` added — CONFIRMED

```
18.0  odoo/api.py:788   def _(self, source: str | LazyGettext, *args, **kwargs) -> str
17.0  no such method
```

Additive: module-level `_()` still works. `self.env._()` is the runtime-translation
form (resolves against the current user's language), recommended in new code.

## 8. `copy()` / `copy_data()` on multi-records — `[verify]`

Both are usable on a recordset in 18.0 and `copy_data` returns one dict per
record. Verify against your own overrides before assuming single-record `self`.

## 9. Search on non-stored related fields — `[verify]`

Behaviour tightened (warning → error) during the 17.x/18.0 cycle; override
`search_fetch` rather than `search`. Confirm empirically with `--dev=all`.

## 10. Optional modern APIs — NOT in 18.0

| API | Available in |
|---|---|
| `from odoo import Domain` | 18.1+ (absent from `odoo/__init__.py` in 18.0) |
| `models.Constraint` / `models.Index` | 18.1+ (0 hits in both 17.0 and 18.0 trees) |
| `SQL(...)` wrapper | since 17.0, unchanged — keep using it |

`_sql_constraints` works fine in 17→18; the codemod that rewrites it
(`18.1-00-sql-constraint`) lives in the **19.0** tree, not here.

## 11. Python floor — CONFIRMED

```
18.0  odoo/__init__.py:19-20
      MIN_PY_VERSION = (3, 10)
      MAX_PY_VERSION = (3, 14)
```

Same floor as 17.0 (3.10). 18.0 also starts annotating model fields
(`child_ids: Partner = fields.One2many(...)`) — style only, nothing to migrate.
