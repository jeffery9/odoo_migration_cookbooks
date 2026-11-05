# Security: `ir.access` (19.0 → 20.0)

> Zone: CORE


The #1 breaking change of this version pair. Source: `odoo/addons/base/models/ir_access.py`,
`odoo/addons/base/security/ir.access.csv`, `odoo/upgrade_code/19.4-00-ir-access.py`.

## 1. Two models merged into one

| Model | 19.0 | 20.0 |
|---|---|---|
| `ir.model.access` | present | **absent** |
| `ir.rule` | present | **absent** |
| `ir.access` | absent | **`ir_access.py:71`** |

`ir.access` fields (`:71-140`):

| Field | Type | Meaning |
|---|---|---|
| `name` | Char required | label |
| `active` | Boolean | **only active rows are enforced** |
| `model_id` | m2o `ir.model`, required, ondelete cascade | target model |
| `group_id` | m2o `res.groups` | **empty ⇒ restriction (record rule); set ⇒ permission (grant)** |
| `operation` | Selection, 15 values | operation subset |
| `domain` | Char | domain string; the grant applies only inside it |
| `kind` | Selection (`permission`/`restriction`), computed | `'permission' if group_id else 'restriction'` (`:130-131`) |

## 2. Legal `operation` values

`CRUD_SELECTION`, `ir_access.py:17-34`:

```
crud  cru  crd  cud  rud  cr  cu  cd  ru  rd  ud  c  r  u  d
```

There is **no `s`**, no `perm_*` columns. Order is normalised to `c,r,u,d`
(codemod `:396` joins in `MODES` order).

## 3. File and columns

20.0 `odoo/addons/base/security/` contains only `base_groups.xml` and
`ir.access.csv`. 19.0 had `base_groups.xml`, `base_security.xml`,
`ir.model.access.csv`.

- **`base_security.xml` is gone** — record rules moved into CSV rows carrying `domain`.
- Header (`ir.access.csv:1`, identical to the codemod writer at `:389`):

```csv
id,name,model_id,group_id/id,operation,domain
```

Real rows from 20.0 base:

```csv
access_decimal_precision_config,decimal.precision configuration,decimal.precision,base.group_system,ru,
ir_attachment_public_rule,read public attachments,ir.attachment,base.group_user,r,"[('public', '=', True)]"
ir_attachment_res_access_write,write res_model,ir.attachment,base.group_user,cud,"[('res_access_write', '=', True)]"
```

Column mapping from 19.0 (`id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink`):

| 19.0 | 20.0 | Rule |
|---|---|---|
| `model_id:id` = `model_my_lock` | `model_id` = `my.lock` | **technical model name**, not an xml-id (`ir.model._rec_names_search = ('name','model')`, `ir_model.py:230`) |
| `group_id:id` = `group_system` | `group_id/id` = `base.group_system` | **fully-qualified xml-id required** |
| four `perm_*` columns | one `operation` string | concatenate in `c,r,u,d` order |
| — | `domain` | former `ir.rule.domain_force`; always-true domain → empty |

## 4. Three fatal mapping rules

### (a) Empty `group_id` on an ACL is `base.group_everyone`, not "global"

Codemod `19.4-00-ir-access.py:517-519`:

```python
if not group:
    _logger.info("INFO %s: ir.model.access without group, base.group_everyone instead: ...")
    group = 'base.group_everyone'
```

`base.group_everyone` exists in 20.0 (`base_groups.xml:92`, "Role / Everyone",
implied_by portal/public/user). Leaving the column **empty turns the grant into a
restriction** — i.e. "everyone may read" silently becomes "everyone may not read".

### (b) `ir.rule.groups` (m2m) → `ir.access.group_id` (m2o): one row per group

Codemod `:590-606` yields one `FAccess` per group of a rule. Duplicate ids are
uniquified with a `_1`, `_2` suffix (`uniquify`, `:377-384`).

### (c) True domains normalise to empty; false domains must survive

```python
# :728-730
def make_domain(domain=None):
    return "" if domain is None or TRUE_DOMAIN_RE.match(domain) else domain
```

`TRUE_DOMAIN_RE = \[\]|\[\(1,\s*["']=["'],\s*1\)\]` — both `[]` and `[(1,'=',1)]`
become empty. `[(0,'=',1)]` (always false) is **kept as-is**; deleting such a row
turns "never visible" into "always visible".

## 5. Domains must hit STORED fields (new hard validation)

`_check_domain` (`ir_access.py:190-218`) does `safe_eval` + `Domain(...).validate(model)`
and raises `ValidationError('Invalid domain …')`. When a field has no SQL
representation:

```
odoo/orm/domains.py:1022  Field has no SQL representation because it is not stored
```

That message does **not** exist in the 19.0 tree (`git grep "no SQL representation" 19.0`
returns nothing) — it is new in 20.0. Fix by adding `store=True` / `precompute=True`
or by rewriting the domain onto stored fields.

Also: `_check_model_name` (`:178-182`) forbids `domain` rows on `ir.access` itself
("Accesses with domain can not be applied on model Access itself").

## 6. Manual work the codemod does not do

`upgrade_code --script ir-access` handles: CSV → CSV, `<record model="ir.model.access">`
and `<record model="ir.rule">` extraction out of XML, true-domain normalisation,
exclusive-group normalisation (`EXCLUSIVE_GROUPS = {base.group_user, base.group_portal,
base.group_public}`, `:28`), `manifest['data']` rewriting.

It does **not**:

1. Understand your domains. `('company_id','in',company_ids+[False])` still needs the
   `['|',('company_id','=',False),('company_id','in',company_ids)]` rewrite.
2. Handle `base.group_public`. 20.0 lint forbids it in `ir.access.csv`
   (`test_lint/tests/test_security_files.py:14-37`) — use `base.group_everyone`.
3. Migrate `active=False` records: codemod logs `ERROR … with field 'active', skipping`
   (`:547-552`, `:579-584`).
4. Migrate records **modified by a downstream module**: `WARNING … modified ir.model.access,
   skipping` (`:505-507`) — the original row is kept verbatim.
5. Fix code that touches the models directly: `env['ir.rule']` / `env['ir.model.access']`
   raise KeyError. Use `env['ir.access']`.

Log levels are the action list: `INFO` normal, `WARNING` partially handled,
`ERROR` **not handled**.

## 7. `res.groups` itself is unchanged in 20.0

`odoo/addons/base/models/res_groups.py`: `_name`, `_rec_name='full_name'`,
`_order='privilege_id, sequence, name, id'`, `full_name`, and
`_name_uniq = models.Constraint("UNIQUE (privilege_id, name)")` are identical in both
branches. 20.0 only adds `_clear_cache_name = 'groups'` (`:20`).

The privileges refactor is **19.0**. 19→20 only changes the access-file format.

New groups in 20.0 `base_groups.xml` (referencing them breaks a 19.0 install):
`group_user_regular` (`:35`), `group_sanitize_override` (`:45`),
`group_allow_export` (`:64`), `group_everyone` (`:92`).

## 8. `ir.access` vs `ir.ui.view.group_ids`

`ir.ui.view.group_ids` is still a **m2m** to `res.groups` in 20.0
(`ir_ui_view.py:184`) — untouched by the `ir.rule` merge. Do not "convert" it.
