# Views: `tree` → `list` (17 → 18)

> Zone: CORE

## 1. The view type enum lost `tree` — CONFIRMED

```
17.0  odoo/addons/base/models/ir_ui_view.py:163   type = fields.Selection([('tree', 'Tree'), ...])
18.0  odoo/addons/base/models/ir_ui_view.py:153-161
      type = fields.Selection([('list', 'List'), ('form', 'Form'), ('graph', 'Graph'), ...])
```

The type is **derived from the arch root tag**, not passed explicitly:

```
18.0  ir_ui_view.py:506
      values['type'] = etree.fromstring(values.get('arch') or values.get('arch_base')).tag
```

So `<tree>…</tree>` yields `type='tree'`, which is no longer a valid selection value:

```
ValueError: Wrong value for ir.ui.view.type: 'tree'
```

18.0 tree has **zero** `<tree` occurrences in XML.

## 2. Five places to change together

| Where | 17.0 | 18.0 | If missed |
|---|---|---|---|
| arch root | `<tree>` | `<list>` | hard `ValueError` at install |
| `view_mode` (XML field value / Python dict) | `tree,form` | `list,form` | **silent**: falls back to default list view |
| `ir.actions.act_window.view_mode` default | `'tree,form'` (`17.0 ir_actions.py:280`) | `'list,form'` (`18.0 :312`) | same |
| XPath | `//tree/field` | `//list/field` | inheritance silently stops applying |
| view ref | `tree_view_ref` | `list_view_ref` | default view used instead |
| `<field mode="tree">` | `mode="tree"` | `mode="list"` | embedded list rendered by default |

`_check_view_mode` (`18.0 ir_actions.py:294-300`) only rejects duplicates and
spaces — it does **not** validate values, so `tree` in `view_mode` never raises.

## 3. codemod coverage — `17.5-01-tree-to-list`

`18.0 odoo/upgrade_code/` contains exactly two files:

```
17.5-00-example.py        template example, not a real codemod
17.5-01-tree-to-list.py   the only codemod relevant to 17 → 18
```

It rewrites: arch tags (`<tree>`, `</tree>`, `/`), `<field name="view_mode">`,
`binding_view_types`, `<xpath expr="//tree/…">`, `tree_view_ref`, `mode="tree"`,
XML/JS `view_mode` strings, `'views': {'tree': …}`, `'tree view'` / `'Tree View'`
copy, and `env.ref('…_tree')`.

Gaps — must be done by hand:

| Gap | Example | Why |
|---|---|---|
| Python `type` dict | `create({'type': 'tree', …})` | only `views` key and `mode=` are matched |
| existing DB views | Studio-edited rows with `type='tree'` | codemod touches source files only |
| raw SQL / reports | `SELECT … WHERE type='tree'` | same |
| XML IDs containing `tree` | — | deliberately skipped by the script |

Existing DB rows are a data migration: `migrations/18.0/pre-*.py`, or the
OpenUpgrade script — but always re-check Studio views by hand.

## 4. Two misleading leftovers

- `odoo/tests/form.py` still uses the internal dict key `'tree'` (`:130` comment,
  `:262` return value). `Form`'s `f._view['tree']` is **not** a view type.
- `hr_timesheet/models/project_task.py:170` still tests
  `view[1] not in ['tree', 'kanban', 'form']` — an upstream dead condition
  (always true). It does not mean `tree` is still valid.

## 5. `kanban-box` → `card` (deprecated, not removed) — CONFIRMED

```
18.0  ir_ui_view.py:1516-1517
      if node.xpath("//t[@t-name='kanban-box']"):
          _logger.warning("'kanban-box' is deprecated, define a 'card' template instead")
```

Still works, logs a warning. Upstream went from 174 occurrences to 2 (the check
itself). Rename `<t t-name="kanban-box">` to `<t t-name="card">`; not blocking.

## 6. Things that are NOT 17 → 18 changes

| Claim | Reality |
|---|---|
| `colors` attr removed → `decoration-*` | `colors=` in both versions only appears on `<progressbar colors='{json}'>`; list row colouring has been `decoration-*` for many versions (520 hits in 17.0) |
| `fields_view_get()` → `get_views()` | 18.0 `odoo/models.py` has no `def fields_view_get`; it was gone before 17.0. Both trees only mention it in test function names |
| `column_invisible` is new | `VIEW_MODIFIERS = ('column_invisible', 'invisible', 'readonly', 'required')` exists at `ir_ui_view.py:37` in 17.0 and `:34` in 18.0 |
| `attrs` / `states` rejected since 18 | rejected since 17.0 — same check at `18.0 ir_ui_view.py:385-387` |

## 7. Frontend: what did and did not change

| Item | 17.0 → 18.0 |
|---|---|
| OWL runtime | **identical** — `addons/web/static/lib/owl/owl.js` has the same sha256 in both branches |
| jQuery | still bundled (10992 identical lines), but split into its own `web.assets_jquery` bundle |
| asset bundles | 18.0 adds `web.assets_jquery`, `web.assets_backend_lazy`, `web.assets_backend_lazy_dark` |
| rich text editor | new `html_editor` addon (`depends ['base','bus','web']`, `auto_install`); `web_editor` now depends on it (`web_editor/__manifest__.py:12`) |
