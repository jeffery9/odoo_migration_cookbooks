# 16→17 Security & res.groups (UNCHANGED)

> Zone: CORE

**Conclusion: 16→17 does not change the security file format or the `res.groups`
model.** This reference exists only to mark the red line so 16→17 migrations do
not accidentally apply later-version security refactors.

- `security/ir.model.access.csv` column format is **unchanged**
  (`perm_read/perm_write/perm_create/perm_unlink`).
- `res.groups.category_id` / `groups_id` / `users` fields are **unchanged**.
- The only security-relevant code change in the 16→17 window is the
  `name_get` deprecation (see `orm-api.md`) — it affects display names, not the
  security model.

## The one thing that does change: ACL rows for renamed models

`ir.model.access.csv` keeps its format, but the `model_id:id` column references a model
name. When a model is renamed in 17.0, every ACL row pointing at the old name must be
updated in your own module:

| 16.0 model | 17.0 model | ACL id to fix |
|---|---|---|
| `mail.channel` | `discuss.channel` | `model_mail_channel` → `model_discuss_channel` |
| `mail.channel.member` | `discuss.channel.member` | `model_mail_channel_member` → `model_discuss_channel_member` |
| `mail.channel.rtc.session` | `discuss.channel.rtc.session` | same pattern |
| `payment.icon` | `payment.method` | custom ACLs on `payment.icon` must be dropped |
| `note.note` / `note.stage` / `note.tag` | (removed) | delete the rows |

A stale `model_id:id` fails at install/upgrade with a message about a missing external id,
which does not mention the rename.

## What is NOT in 16→17 (later-version red lines)

| Change | Real version | Source note |
|---|---|---|
| `res.groups.category_id` → `privilege_id` | later than 17.0 (`[verify]`: 19.x) | 17.0 `res.groups` unchanged; do not apply here |
| `ir.model.access.csv` → `ir.access.csv` (+ `operation` col) | 19→20 | do NOT apply here |
| `check_access_rights`/`user_has_groups` removal | 18.0 | still valid in 17.0; removal handled by 17→18 |
| `@api.private` / `mail.gateway.allowed` semantics | unchanged in 16→17 | no action |

## [EE-verify]

Enterprise-only permission behavior tweaks in 16→17, if any, must be re-checked
against the EE 17.0 tree before deployment. CE-level security is unchanged.
