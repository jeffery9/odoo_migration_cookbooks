# Reference: Security & res.groups (15 → 16)

> Zone: CORE

Scope: **15.0 → 16.0 only.**

## Conclusion: security model is UNCHANGED in 15→16

- `security/ir.model.access.csv` column format **unchanged** (`perm_read/perm_write/perm_create/perm_unlink`).
- `res.groups` fields `category_id` / `groups_id` / `users` **unchanged**.
- Do NOT apply 19→20 changes here (`category_id`→`privilege_id` refactor, `ir.model.access.csv`→
  `ir.access.csv`) — those are 18→19+ concerns and would be wrong on 16.

## Security-adjacent additions in 16.0

| 16.0 addition | What it gives you |
|---|---|
| `@api.private` (`odoo/api.py:384`) | declare a record method **not callable through RPC** — the declarative counterpart of "prefix with `_`" |
| `mail.gateway.allowed` | inbound mail gateway allow-list |
| `privacy.log` / `privacy.lookup.wizard` (+`.line`) | GDPR data lookup and audit log |
| `res.users.deletion` | account deletion workflow |
| `data_recycle.model` / `.record` | controlled archive/delete framework |

None of these is a breaking change; they are the 16.0 way to do things custom modules often
hand-rolled in 15.0 (e.g. custom "who read my data" logs).

## `[verify]` record-rule `global` attribute behavior

DeployMonkey claims that in 16.0 the `global` attribute on `ir.rule` "now means the rule
applies to all users, including superuser in some contexts". **No source-level evidence for
a semantic change was found** in the 16.0 tree — treat it as unverified. Practical guidance:
if a custom `ir.rule` uses `global`, do one explicit read-only check on a 16.0 instance
(open a record as a restricted user) instead of pre-emptively rewriting the rule.

## `[EE-verify]`

Enterprise-specific security/permission tweaks in 15→16 — verify against the EE 16.0 tree.
CE surface has no change. Note in particular the new `privacy.*` models and the
`account.report.custom.handler` access model (report-level permissions are enforced through
`account.report` groups now, not through separate report models).
