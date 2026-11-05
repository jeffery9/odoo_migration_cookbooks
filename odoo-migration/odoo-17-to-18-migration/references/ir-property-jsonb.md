# `ir.property` removed → company-dependent fields become jsonb (17 → 18)

> Zone: CORE

## 1. The model is gone — CONFIRMED

```
17.0  odoo/addons/base/models/ir_property.py:38   _name = 'ir.property'
18.0  zero occurrences of `ir.property` in the whole tree
```

17.0 had 77 references across 35 files. This is a deletion, not a rename.

## 2. New storage: a jsonb column on the model's own table — CONFIRMED

```
18.0  odoo/fields.py:178-183
      :param bool company_dependent: whether the field value is dependent of the current company;
      The value is stored on the model table as jsonb dict with the company id as the key.
      The field's default values stored in model ir.default are used as fallbacks for
      unspecified values in the jsonb dict.

18.0  odoo/fields.py:774
      return ('jsonb', 'jsonb') if self.company_dependent or self.translate else self._column_type
```

Field setup enforces the following (`18.0 odoo/fields.py:461-471`):

| Constraint | Behaviour |
|---|---|
| `required=True` | warning, dropped |
| `translate=True` | warning, dropped |
| type outside `COMPANY_DEPENDENT_FIELDS` | warning |
| `copy` | forced `False` |
| `index` | default `'btree_not_null'` |
| `prefetch` | default `'company_dependent'` |
| `_depends_context` | `('company',)` appended |

Default fallback goes through `ir.default` (which still exists):

```
18.0  odoo/fields.py:785-792
      def get_company_dependent_fallback(self, records):
          fallback = records.env['ir.default'].with_user(SUPERUSER_ID) \
              .with_company(records.env.company) \
              ._get_model_defaults(records._name).get(self.name)
          fallback = self.convert_to_cache(fallback, records, validate=False)
          return self.convert_to_record(fallback, records)
```

## 3. Code side

Most modules need no change — the storage swap is transparent:

| 17.0 | 18.0 |
|---|---|
| `fields.Char(company_dependent=True)` | unchanged, now jsonb |
| `env['ir.property'].get(name, model)` | read the field; use `field.get_company_dependent_fallback(records)` for the default |
| `env['ir.property'].search([…])` | read the model field, filtering is company-aware |
| `company_dependent=True, required=True` | pick one: drop `required`, or use a plain field + business check |
| custom reports over `ir.property` | read model fields instead |
| `env.ref('base.field_…')` pointing at ir.property ACL/views | will raise `ValueError` — those records no longer exist |

## 4. Data side (mandatory)

`ir_property` rows must be folded into each model table's jsonb column, keyed by
company id. This is not something a module upgrade script does for you.

```python
# migrations/18.0/pre-migrate_property_to_jsonb.py  (sketch)
def migrate(cr, version):
    cr.execute("CREATE TABLE IF NOT EXISTS ir_property_backup AS SELECT * FROM ir_property")
    # for each (model, field): pivot rows into one jsonb per res_id
    cr.execute("""
        SELECT res_id, name, company_id, value_text, value_integer,
               value_float, value_reference, value_datetime
          FROM ir_property
         WHERE res_id IS NOT NULL AND company_id IS NOT NULL
    """)
    rows = cr.fetchall()
    # group by (model, field, res_id) -> {company_id: value}
    # then, per field:
    #   UPDATE <table> SET <field> = COALESCE(<field>, '{}'::jsonb)
    #                         || jsonb_build_object(%s, %s)
    #    WHERE id = %s
    # verify counts, then: DROP TABLE ir_property
```

Order matters: back up `ir_property` **before** the upgrade, otherwise a failed
run leaves nothing to roll back to.

Gotchas:

- `value_reference` holds `'model,id'` strings for many2one/reference fields —
  convert to the integer id before writing into jsonb.
- Records with `res_id IS NULL` are *defaults* by definition; they belong in
  `ir.default`, not in a jsonb column.
- Multi-company records written by hand in SQL must be reconciled per company.

## 5. What did NOT change

- `ir.default` survives and is still the fallback source.
- The `company_dependent=True` API on `fields.*` is unchanged.
- Reading/writing such a field from ORM code needs no `with_company()` beyond
  what 17.0 already required.
