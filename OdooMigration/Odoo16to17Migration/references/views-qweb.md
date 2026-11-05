# Views, QWeb and settings (16.0 → 17.0)

> Zone: CORE

Source-verified against the `16.0` / `17.0` branches of `odoo/odoo`.

## 1. `attrs` and `states` are rejected — the only hard view break

```python
# 17.0: odoo/addons/base/models/ir_ui_view.py:394
if combined_arch.xpath('//*[@attrs]') or combined_arch.xpath('//*[@states]'):
    raise ValidationError(_('Since 17.0, the "attrs" and "states" attributes are no longer used. ...'))
```

16.0 accepted both (`transfer_node_to_modifiers`, `ir_ui_view.py:82-95`): `attrs` was
`ast.literal_eval`-ed into `modifiers`, and `states="a,b"` became
`('state', 'not in', ['a','b'])` appended to `invisible`.

### Rewrite table

| 16.0 | 17.0 |
|---|---|
| `attrs="{'invisible': [('state','=','done')]}"` | `invisible="state == 'done'"` |
| `attrs="{'readonly': [('state','=','done')]}"` | `readonly="state == 'done'"` |
| `attrs="{'required': [('type','=','x')]}"` | `required="type == 'x'"` |
| `attrs="{'invisible': ['\|', ('a','=',1), ('b','=',2)]}"` | `invisible="a == 1 or b == 2"` |
| `states="draft,open"` | `invisible="state not in ('draft', 'open')"` |
| `attrs="{'invisible': [('x','!=',False)], 'readonly': [('y','=',1)]}"` | `invisible="x" readonly="y == 1"` |

Rules that bite:

- A **domain list** is not a valid expression. `invisible="[('state','=','done')]"` is a
  non-empty list, so it is always true, and it does **not** raise. Silent wrong behaviour.
- `states` meant "visible only in these states", i.e. `state not in [...]` → invisible.
  Do not translate it to `readonly`.
- Multiple conditions inside one `attrs` were an implicit AND; join them with `and`.
- Names used in expressions must exist on the view's model, otherwise install-time
  `Field ... used in ... must be present in view but is missing`.

## 2. `active_id` / `active_ids` / `active_model` in expressions

```python
# 17.0: ir_ui_view.py:2940-2941
if name in ['active_id', 'active_ids', 'active_model']:
    _logger.warning("Using active_id, active_ids and active_model in expressions is deprecated, found %s", name)
```

- **Expressions** (`invisible=`, `readonly=`, `required=`, `domain=`): these three
  built-ins are deprecated in 17.0. Use `id` (form view current record) or
  `context.get('active_id')`.
- **Action/button `context="{...}"`**: unchanged. `active_id` is still injected by the
  client; do not rewrite it to `id` (it has no value outside a form view).

## 3. `column_invisible` is NOT a 17.0 change

`column_invisible` existed in 16.0 and is used by core views there
(`addons/account/views/account_move_views.xml`). 17.0 lists it in
`VIEW_MODIFIERS = ('column_invisible', 'invisible', 'readonly', 'required')`
(`ir_ui_view.py:37`) next to `invisible`, so both are accepted.

- Keep `column_invisible="1"` where you already use it.
- Do **not** bulk-rewrite `invisible="1"` → `column_invisible="1"` as a "17.0 fix"; that
  idiom predates 16.0 and blind rewrites change the scope (cell vs column).

## 4. `res.config.settings`: `<setting>`

17.0 adds `addons/web/static/src/views/form/setting/setting.{js,xml,scss}` (absent in
16.0) and rewrites almost every core settings page (`base_setup` alone uses `<setting>`
23 times).

```xml
<!-- 16 -->
<block title="General">
  <div class="o_setting_left_pane"><field name="x_enabled"/></div>
  <div class="o_setting_right_pane">
    <label for="x_enabled" string="Enabled"/>
  </div>
</block>

<!-- 17 -->
<block title="General">
  <setting title="Enabled" help="Turn the feature on.">
    <field name="x_enabled"/>
  </setting>
</block>
```

Not a hard rejection: 17.0 still has 5 core views using `o_setting_right_pane`, so old
markup installs — it renders misaligned. Migrate to `<setting>` in one pass.

## 5. Red lines (still valid in 17.0 — do not "fix" them)

| Item | Evidence |
|---|---|
| `<tree>` view type | `ir_ui_view.py:163` selection contains `('tree','Tree')`; 18.0 has none |
| `t-name="kanban-box"` | 17.0 has 0 occurrences of `t-name="card"`; `kanban-box` used everywhere |
| `t-raw` | never removed (deprecated since 15.0, still handled in 17.0/19.0) |
| `t-attf-` | deprecated since Owl 2 (16.0); no 17.0 change |
| `invisible` on `<field>` inside tree | unchanged semantics (cell level) |

## 6. Owl / frontend

- 16.0 and 17.0 are both Owl 2. Internal component API drift exists but is not a 16→17
  hard break.
- `owl="1"` (Owl 1 legacy marker): 673 files in 16.0, only 7 in 17.0. The legacy layer is
  effectively gone — check custom components still using `define([...])` /
  `Component.extend` before upgrading. `[verify]` against a running instance.
- Bootstrap 4→5 class renames and jQuery removal are **not** confirmed 16→17 changes in
  this review. Keep `[verify]`; inspect the actual `web.assets_frontend` bundle first.
  If confirmed, the standard map is `ml-*`→`ms-*`, `mr-*`→`me-*`, `pl-*`→`ps-*`,
  `pr-*`→`pe-*`, `text-left`→`text-start`, `text-right`→`text-end`, `float-*`→
  `float-*`+`start|end`, `form-group`→`mb-3`, `custom-select`→`form-select`,
  `close`→`btn-close`, `badge-*`→`bg-*`, `font-weight-bold`→`fw-bold`,
  `sr-only`→`visually-hidden`, `no-gutters`→`g-0`, `data-toggle`→`data-bs-toggle`,
  `data-target`→`data-bs-target`, `data-dismiss`→`data-bs-dismiss`.

## 7. Symptom → cause

| Symptom | Cause |
|---|---|
| `ValidationError: Since 17.0, the "attrs" and "states" attributes are no longer used` | leftover `attrs`/`states` |
| field always visible / always editable, no error | expression written as a domain list |
| `Using active_id, ... in expressions is deprecated` in logs | expression built-in |
| settings page misaligned | legacy `o_setting_*_pane` / `app_setting_block` |
