# HTTP / RPC, mail and discuss (16.0 → 17.0)

> Zone: CORE

## 1. `mail.channel` → `discuss.channel` — the biggest missed break

```python
# addons/mail/models/discuss/discuss_channel.py:32 (17.0)
_name = 'discuss.channel'
# addons/im_livechat/models/discuss_channel.py:17 (17.0), same _name
```

- 16.0: no `discuss.channel` anywhere; channels are `mail.channel`.
- 17.0: no `_name = 'mail.channel'` anywhere.

| 16.0 | 17.0 |
|---|---|
| `mail.channel` | `discuss.channel` |
| `mail.channel.member` | `discuss.channel.member` |
| `mail.channel.rtc.session` | `discuss.channel.rtc.session` |

What breaks:

- `_inherit = 'mail.channel'` → must become `discuss.channel`.
- `fields.Many2one('mail.channel')`, `env['mail.channel']`, `env.ref('mail.channel_...')`.
- Stored `mail.message.model = 'mail.channel'` rows: discussion messages become orphans
  (invisible in the new channels). Fix in `migrations/17.0/` by rewriting `model` to
  `discuss.channel` (and the same for `mail_followers` / `mail_activity` `res_model`).
- `im_livechat` inherits the same model; upgrade `mail` first.

Verified in 17.0: only 4 Python files still mention `mail.channel` (a data-migration
helper, one comment, and tests) — the model itself is gone.

## 2. `message_post` body semantics — CONFIRMED

```python
# addons/mail/models/mail_thread.py:2104 (17.0)
def message_post(self, *, body='', subject=None, ..., attachments=None,
                 attachment_ids=None, body_is_html=False, ...)
```

16.0 has no `body_is_html` parameter and treats `body` as HTML. In 17.0 `body` is
plain text / Markdown by default.

```python
# 16
self.message_post(body="<p>Invoice %s confirmed</p>" % inv.name)

# 17 — preferred: Markup (no warning for internal users)
from markupsafe import Markup, escape
self.message_post(body=Markup("<p>Invoice %s confirmed</p>") % escape(inv.name))

# 17 — migration fallback
self.message_post(body="<p>...</p>", body_is_html=True)
```

17.0 logs a warning when an internal user posts with `body_is_html=True`
(`mail_thread.py:2211-2212`: "use a Markup object instead"), so treat it as a temporary
bridge.

Symptom: literal `<p>` tags in chatter, links not parsed, line breaks lost.

## 3. `mail.alias.domain` — new model

17.0 adds `mail.alias.domain` (`addons/mail/models/mail_alias_domain.py:15`); aliases
point at it via `alias_domain_id`. Code writing `mail.alias.alias_domain` (Char) or
reconstructing alias addresses per company must adapt. `mail.alias.mixin.optional` (new)
is for models where the alias is optional.

## 4. `mail.message.translation` — new model

17.0 adds `mail.message.translation`
(`addons/mail/models/mail_message_translation.py:9`), used by the `google_translate`
controller to cache message bodies per language. Custom "translate the chatter" modules
should reuse it instead of storing their own JSON.

## 5. Other mail additions worth knowing

| 17.0 model | Purpose | Who cares |
|---|---|---|
| `mail.thread.main.attachment` | one main attachment per thread | custom attachment panels/counters |
| `mail.partner.device`, `mail.notification.web.push` | web push | custom notification channels |
| `mail.tracking.duration.mixin` | time spent in a stage | kanban duration analytics |
| `mail.activity.plan`, `.template`, `mail.activity.schedule` | activity plans (replaces `hr.plan`) | see `business-models.md` |

## 6. Unchanged in 16→17

- `mail.template` (`${object.x}` syntax), `mail.compose.message`, followers/subtypes,
  `mail.gateway.allowed`, `mail.blacklist`, `mail.message.reaction`,
  `res.users.settings.volumes`.
- `@http.route(type='json')` is still `type='json'` in 17.0 (rename is later).
- `fields.Binary`, `xlsxwriter`, `PyPDF2` (still in 17.0 requirements) — no break.

## 7. Werkzeug — `[verify]`

17.0 pins `Werkzeug==2.0.2` (py3.10) / `2.2.2` (3.11) / `3.0.1` (3.12). If 16-era code
relied on Werkzeug 1.x APIs (`werkzeug.contrib`, old `Response`/`BaseRequest` behaviour,
`werkzeug.urls` relocation), controllers may break. Confirm against the Werkzeug version
actually resolved in your environment; the attribution of "which side changed" is not
provable from the Odoo tree alone.
