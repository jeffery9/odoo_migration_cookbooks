# Security & `res.groups` (17 → 18)

> Zone: CORE (EE rows: documents.access)

> 17→18 does **not** change the security file format or the `res.groups` data
> model. The `privilege_id` refactor and `ir.access.csv` conversion belong to
> 19.0 / 20.0 — do not apply them here.

## 1. `security/ir.model.access.csv` is unchanged — CONFIRMED

Both 17.0 and 18.0 use the same columns:

```csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_my_lock,my.lock,model_my_lock,base.group_user,1,1,1,0
```

The `19.4-00-ir-access` codemod (operation-based `ir.access.csv`) is a 20.0
concern and does not exist in the 18.0 tree.

## 2. `res.groups` model is unchanged — CONFIRMED

In 18.0 the model is declared inside `odoo/addons/base/models/res_users.py`
(it is no longer its own file, which is why `res_groups.py` is absent — the file
moved, the model did not change).

`category_id` still exists:

```
18.0  odoo/addons/base/models/res_users.py:191
      category_id = fields.Many2one('ir.module.category', string='Application', index=True)
```

No `privilege_id` refactor in this step. `groups_id`, `users`,
`res.users.groups_id`, and `implied_ids` keep their 17.0 names and semantics.

## 3. The real security-relevant API change: access-check merge

```
18.0  odoo/models.py:4442   def check_access(self, operation: str) -> None
18.0  odoo/models.py:4459   def has_access(self, operation: str) -> bool
18.0  odoo/models.py:4503   def check_access_rights(...)   # deprecated, warns, still works
18.0  odoo/models.py:4520   def check_access_rule(...)     # still present
```

| 17.0 | 18.0 |
|---|---|
| `check_access_rights(op)` | `check_access(op)` (old one warns) |
| `check_access_rule(op)` | `check_access(op)` |
| `_filter_access_rules(op, domain)` | `_filtered_access(op, domain)` |
| `user_has_groups('x')` | `env.user.has_group('x')` / `has_groups(spec)` — **removed** |

See `orm-api.md §3`. This changes call sites only; no ACL/model/field structure
changes.

## 4. ACL rows for models that were renamed or merged

If your module defined ACLs on a model that moved, the `model_id:id` must be
repointed (or the row dropped when the model no longer exists).

| 17.0 model | 18.0 | ACL action |
|---|---|---|
| `mail.partner.device` | `res.device` (in `base`) | repoint to `base.model_res_device`; drop your own ACL if `base` provides one |
| `mail.notification.web.push` | `mail.push` | repoint to `mail.model_mail_push` |
| `pos.combo` / `pos.combo.line` | `product.combo` / `product.combo.item` | repoint to `product.model_product_combo*` |
| `mrp.document` | `product.document` (+ `attached_on_mrp`) | repoint to `product.model_product_document` |
| `crossovered.budget`, `crossovered.budget.lines`, `account.budget.post` | `budget.analytic`, `budget.line` (EE) | redesign, not repoint |
| `documents.folder` | `documents.document` with `type='folder'` (EE) | merge ACL rows into the `documents.document` row set |
| `documents.share` | `documents.access` (EE) | repoint to `documents.model_documents_access` |
| `account.lock.exception` | same model, now in `account` | repoint `model_id:id` module prefix if you referenced `account_lock.model_account_lock_exception` |
| `ir.property` | **gone** | delete the ACL row and any record rules on it |

Common failure signature: `ValueError: No model model_xxx in the registry` or
`External ID not found` during module install/upgrade.

## 5. Record rules

`ir.rule` mechanics are unchanged. Two practical notes:

- With `ir.property` gone (§4), record rules that filtered on property records
  must be deleted.
- `company_dependent` fields are now filtered by company at the field level
  (`_depends_context = ('company',)`), so rules that existed only to isolate
  company-dependent values can usually be dropped.
