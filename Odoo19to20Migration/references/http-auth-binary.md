# HTTP, auth, binary, reports (19.0 → 20.0)

> Zone: CORE


## 1. Routes: `type='json'` is still an alias in 20.0

Both branches carry the same sentence:

```
19.0  odoo/http.py:815            "Since 19.0, @route(type='json') is a deprecated alias to @route(type='jsonrpc')"
20.0  odoo/http/routing_map.py:191  identical
```

So this is a **19.0 deprecation that persists into 20.0** — cleaning it up is debt
repayment, not a fix for a crash. Codemod `18.1-02-route-jsonrpc` ships in the 20.0 tree
and `--from 19.0` selects it (its `18.1` prefix does not match the source comment).

External integrations: JSON-2 `/json/2/<model>/<method>` and XML-RPC `/xmlrpc/2` are
both still present in 20.0. Do not migrate external clients away.

## 2. `odoo.http` became a package

`odoo/http.py` → `odoo/http/` with 13 modules:

```
__init__ _facade dispatcher geoip requestlib response retrying router
routing_map server server_log session stream
```

`from odoo import http` is unchanged. New: `odoo/http/stream.py`.
The `content_disposition` → `odoo.http.stream` replacement table is `[verify]`.

## 3. `ir.attachment.datas` removed

| | 19.0 | 20.0 |
|---|---|---|
| `datas` | computed, base64 **str** (`ir_attachment.py:254-263`) | **removed** |
| `raw` | `BinaryValue` | `BinaryValue` (`:384` `BinaryBytes(attach.db_datas, filename=attach.name)`) |
| writing `{'datas': …}` | accepted | rejected — `:496` asserts `'datas' not in values` |
| import | `from odoo.tools.binary import BinaryValue` | `from odoo.tools import BinaryValue, BinaryBytes` (public) |

`raw` has coexisted since 17.0: this is a removal, not a rename.

## 4. Reports

| | 19.0 | 20.0 |
|---|---|---|
| `_render_qweb_pdf` signature | `(self, report_ref, res_ids=None, data=None)` (`ir_actions_report.py:1033`) | identical (`:675`) |
| `_render_qweb_html` | `(report_ref, docids, data=None)` (`:1113`) | identical (`:755`) |
| PDF engines | — | new CE modules `base_report_wkhtmltox`, `base_report_paper_muncher` |

The "`_render_qweb_pdf(template_xmlid)` → `(action_xmlid)`" story is **not** a 19→20
change: the parameter is already named `report_ref` in both versions. It belongs to
18→19 or earlier.

Report xpath/asset rules: see `views-frontend.md`.

## 5. Mail

| 19.0 | 20.0 |
|---|---|
| `mail.thread.cc` (mixin) + `mail.test.cc` | **removed**; CC folded into `mail.thread` |
| `mail.tracking.value` inside core `mail` | moved out → new CE module **`mail_tracking`** (+ `mail_tracking_mass_mailing`, `mail_tracking_sms`) |
| `mailing.list.merge` | removed |
| — | `mail.poll` / `mail.poll.option` / `mail.poll.vote`, `discuss.category`, `mail.call.artifact`, `mail.track.mixin`, `mail.thread.subject.suggested` |

Server actions:

| 19.0 | 20.0 |
|---|---|
| `state="mail_post"` + `template_id` + `mail_post_autofollow` | `mail_post_method` |
| EE AI fields | `use_in_ai`, `ai_tool_name` must match `[a-zA-Z0-9_]{1,64}` `[EE-verify]` |

## 6. Time / timezone

| 19.0 | 20.0 |
|---|---|
| `pytz` (76 addon files) | **0** — `zoneinfo` + `datetime.UTC` |
| `resource.calendar.leaves.time_type` | `count_as` |
| `resource.calendar.tz` | removed |
| attendance `name`, `day_period` | removed |

`pytz.timezone(tz).localize(dt)` has no drop-in equivalent:

```python
naive_dt.replace(tzinfo=ZoneInfo(tz))     # naive -> aware
aware_dt.astimezone(ZoneInfo(tz))         # aware -> aware
```

## 7. Excel / PDF libraries

| 19.0 | 20.0 |
|---|---|
| `xlwt` | `xlsxwriter` into `io.BytesIO`, `{'in_memory': True}`, assign a `BinaryBytes` |
| `xlrd.open_workbook` on `.xlsx` | `openpyxl` (xlrd only for OLE `.xls`) |
| `import PyPDF2` | `from odoo.tools.pdf import PdfFileWriter, PdfFileReader` |

`[verify]`: the exact 20.0 module paths for the PDF helpers were not re-checked this
round — confirm with `git grep "PdfFileWriter" 20.0`.

## 8. Request binding in models / reports

`request` is not bound inside model methods or report parsers — `request.env` raises
`RuntimeError: request not bound`. Use the `env` passed in, or
`self.env.website` (from `context['website_id']`) instead of `request.website`.
