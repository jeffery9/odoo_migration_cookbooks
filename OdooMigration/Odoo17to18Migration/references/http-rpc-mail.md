# HTTP, RPC, mail, devices (17 → 18)

> Zone: CORE

## 1. Routes: `type='json'` is still the value in 18.0 — NOT a 17→18 change

```
18.0  odoo/http.py:702
      :param str type: The type of request, either ``'json'`` or
18.0  odoo/http.py:2221
      'POST' if routing['type'] == 'json'
```

`jsonrpc` as a route type arrives in **18.1+**, not 18.0. For a 17→18 migration
leave `@http.route(..., type='json')` alone. The `18.1-02-route-jsonrpc` codemod
ships in the **19.0** tree, so there is nothing to run here.

The wire protocol is unchanged either way; if you are also targeting 18.1+ SaaS,
the rename is Python-side only and the old alias still works with a deprecation
warning.

## 2. Mail: this pair DID change (the old "stable" claim was wrong)

### 2.1 `mail.partner.device` → `res.device` (mail → base)

```
17.0  addons/mail/models/partner_devices.py:17   _name = 'mail.partner.device'
18.0  odoo/addons/base/models/res_device.py:16   _name = "res.device.log"
18.0  odoo/addons/base/models/res_device.py:176  _name = "res.device"
18.0  odoo/addons/base/models/res_users.py:388   device_ids = fields.One2many('res.device', 'user_id', ...)
```

Push devices moved from `mail` to `base` and gained a log model. Custom push
modules must rename the model **and** switch the dependency from `mail` to `base`
(`base` is always installed, so the `depends` entry usually just disappears).

### 2.2 `mail.notification.web.push` → `mail.push`

```
17.0  addons/mail/models/web_push.py:14    _name = 'mail.notification.web.push'
18.0  addons/mail/models/mail_push.py:15   _name = 'mail.push'
```

### 2.3 `mail.shortcode` removed entirely

```
17.0: 4 occurrences   18.0: 0 (both .py and .xml)
```

No replacement model. SMS/marketing shortcut placeholders disappear.

### 2.4 `mail.message.description` removed

17.0 had a `description` Char field on `mail.message`; 18.0 does not. Low traffic
field, but any export/report referencing it breaks.

### 2.5 What is genuinely stable

`mail.thread` message/activity APIs, `message_post` basics, `mail.activity.mixin`,
and `mail.template` rendering are unchanged in 17→18. `mail.thread.cc` removal and
the `mail_post` server-action rework belong to 19→20.

## 3. Binary / Excel / PDF / time — stable

`fields.Binary`, `xlsxwriter`/`io.BytesIO` reports, PyTZ/`zoneinfo`, and the
server-side time helpers are unchanged across 17→18.

Note: `fields.Json` and the `SQL(...)` wrapper keep their 17.0 semantics.

## 4. Real-time bus — informational

Bus/live-chat push still rides WebSocket channels; custom business code generally
needs no change, but deployments must keep the websocket endpoint reachable.

## 5. Multi-record `copy()` — `[verify]`

`copy()` on a recordset is supported in 18.0 and `copy_data` returns a list of
dicts. Confirm against your own overrides; this note is not line-verified.

## 6. Server actions

`ir.actions.server` states (`code`, `object_create`, …) are unchanged. The
`ir.server.object.lines` → `update_path` change belongs to **16→17**, not here.
