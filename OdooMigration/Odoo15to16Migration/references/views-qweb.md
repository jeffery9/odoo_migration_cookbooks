# Reference: Views & QWeb (15 → 16)

> Zone: CORE

Scope: **15.0 → 16.0 only.** Unlike 16→17 (attrs/states hard-rejected), the **view XML
syntax is unchanged in 15→16**, and so are the QWeb directives. This file exists mainly to
stop people from "fixing" things that are not broken yet.

## 1. What is UNCHANGED in 16 (verified in 16.0 source)

| Thing | 16.0 evidence | Do NOT do this in 15→16 |
|---|---|---|
| `attrs="{'invisible':[...]}"` / `readonly` / `required` | `ir_ui_view.py:82` — `attrs = node.attrib.pop('attrs', None)`, still converted to modifiers | rewrite to inline `invisible="expr"` (that is 16→17) |
| `states="draft,open"` | same code path (`ir_ui_view.py:82`–`:123`) | remove `states` (16→17) |
| `<tree>` view type | `ir_ui_view.py:237` still lists `('tree', 'Tree')` | rename to `<list>` (17→18) |
| List column `invisible="1"` | unchanged | replace with `column_invisible` (16→17) |
| `t-out` directive | `ir_qweb.py:1938` primary branch | — |
| `t-field` | unchanged | — |

## 2. QWeb: `t-esc` / `t-raw` are already deprecated — in **15.0**

Comparing 15.0 `odoo/addons/base/models/qweb.py` with 16.0
`odoo/addons/base/models/ir_qweb.py`:

| Directive | 15.0 | 16.0 | Status |
|---|---|---|---|
| `t-out` | primary branch (`qweb.py:1087`) | primary branch (`ir_qweb.py:1938`) | introduced in **15.0**, not 19.0 |
| `t-esc` | deprecated, warns in dev mode (`:1141`) | deprecated, warns in dev mode (`:2055`) | "Replace by @t-out" |
| `t-raw` | deprecated, warns **always** (`:1153`) | deprecated, warns **always** (`:2060`) | "Replace by @t-out, and explicitly wrap content in `Markup`" |

16.0 warning text (`ir_qweb.py:2065`):

```
Found deprecated directive @t-raw=%r in template %r. Replace by @t-out, and
explicitely wrap content in `Markup` if necessary (which likely is not the case)
```

**Consequences for the 15→16 pass**:

- `t-raw` is **not removed** in 16.0 — nothing breaks. Converting it is an optional
  cleanup, and the correct target is `t-out` (wrap the value in `Markup` only if you
  really need raw HTML), **not** `t-esc`.
- `t-esc` likewise: still works, warns in dev mode.
- The whole `t-raw`/`t-esc` → `t-out` conversion belongs to **14→15**; if a 15.0 module
  still has `t-raw`, it arrived from an older codebase.

## 3. `fields.Html` sanitization — `[verify]`

16.0 `fields.Html` exposes finer switches (`sanitize_tags`, `sanitize_attributes`,
`sanitize_style`, `sanitize_formatted`) alongside `sanitize=True/False`, with sanitizing
still on by default. The exact version in which each flag appeared was **not** verified
line-by-line. If a custom `html` field depends on raw markup, start with
`sanitize=False` and only then narrow it down.

## 4. Owl

15 and 16 are both **Owl 2**. No component rewrite for 15→16. Legacy widget registry
still works (deprecated); new components extend `@odoo/owl`'s `Component` and use service
injection instead of `require()`. This is a gradual refactor, not a hard break.

## 5. Front-end resources

`__manifest__.py` `assets` bundles are unchanged in 15→16 (`web.assets_backend`,
`web.assets_frontend`, …). The asset *records* (`ir.asset`) still exist and are the
recommended way to add single files (already true in 15.0).

## 6. Red line

Do NOT perform attrs/states → inline-expression rewrites, `tree`→`list`, or
`column_invisible` here. Those are 16→17 (see that skill's `views-qweb.md`).
