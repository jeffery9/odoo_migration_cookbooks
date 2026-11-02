# HR, time off, and payroll (19.0 → 20.0)

> Zone: CE+EE


Second-largest breaking area of this version pair. Sources:
`addons/hr_holidays/models/*.py`, `addons/hr_work_entry/models/*.py`,
`addons/hr_work_entry/models/hr_work_entry_type.py`.

## 1. `hr.leave.type` removed → `hr.work.entry.type` IS the rename target

| | 19.0 | 20.0 |
|---|---|---|
| `hr.leave.type` | `addons/hr_holidays/models/hr_leave_type.py:34` | **absent**; the file is gone from `hr_holidays/models/` |
| `hr.work.entry.type` | `addons/hr_work_entry/models/hr_work_entry_type.py` | **present and now the single "time type"** (`_description = 'Time Type'`) |
| `hr_holidays/models/hr_work_entry_type.py` | — | **new** (time-off extensions on `hr.work.entry.type`) |

The widely repeated claim "`hr.work.entry.type` is *not* the rename target" is **false**.
Field-usage counts settle it (`addons/hr_holidays/*` + `addons/hr/*`):

```
holiday_status_id    723 (19.0)  ->     0 (20.0)
leave_type_id          2 (19.0)  ->     0 (20.0)
work_entry_type_id     0 (19.0)  ->  1368 (20.0)
```

`hr.leave` field mapping:

| 19.0 | 20.0 |
|---|---|
| `holiday_status_id` (m2o `hr.leave.type`) | **`work_entry_type_id`** (m2o `hr.work.entry.type`) |
| `holiday_status_requires_allocation` | **`work_entry_type_requires_allocation`** |
| `leave_type_request_unit` | **`work_entry_type_request_unit`** |
| `leave_type_support_document` | **`work_entry_type_support_document`** |
| `leave_type_increases_duration` | **`work_entry_type_increases_duration`** |
| `request_unit_half` + `request_unit_hours` (two Booleans) | **`request_duration`** (Selection) + `request_date_hour_from` / `request_date_hour_to` (Datetime) |
| `employee_overtime`, `overtime_deductible` | **removed** |
| — | `count_as`, `time_rule_id`, `allowed_work_entry_type_ids`, `is_time_rule_trimmed`, `output_leave_ids`, `source_leave_id` |

`hr.work.entry.type` core fields (`hr_work_entry_type.py:10-45`): `name`,
`display_code` (size 3), `code` ("Payroll Code"), `external_code`, `color`,
`sequence`, `active`, `country_id`, `count_as` (`working_time` / `absence`),
`amount_rate`. It now inherits `mail.thread` + `mail.activity.mixin`.

## 2. `hr.work.entry` removed → `hr.time.rule` (architectural)

| | 19.0 | 20.0 |
|---|---|---|
| `hr.work.entry` model | `addons/hr_work_entry/models/hr_work_entry.py` | **absent**; file deleted |
| mechanism | one materialised record per worked interval | **rules that slice intervals in memory**: `hr.time.rule` + `hr.time.rule.source.mixin` |
| `hr_holidays` | — | adds `hr_time_rule.py`, `hr_time_rule_allocation_log.py` |

20.0 interval pipeline (`hr_time_rule.py:20-30`):

```python
class _Iv(NamedTuple):
    start: object      # local naive datetime
    end: object
    wet: object        # current work entry type, updated as rules reclassify
    source: object = None   # originating record (hr.leave or hr.attendance)
    rule: object = None     # rule that last classified this interval
    acc: frozenset = frozenset()   # accumulator of displaced overlapping rules
    pp: frozenset = frozenset()    # premium pay category ids
```

`resolve_intervals_by_sequence(intervals)` (`:32-52`) splits overlapping intervals at
every boundary and picks the payload with the lowest `sequence`.

Consequences:

- Any addon that **wrote** `hr.work.entry` records has nowhere to hook in 20.0; it must
  become an `hr.time.rule` declaration or an override of the interval resolver.
- EE work-entry exports (`hr.work.entry.export.mixin`, `hr.work.entry.report`) are gone;
  CE `hr.export.work.entries` (+ `.employee`) replaces them.

## 3. Overtime rule family removed

Deleted in 20.0 (CE and EE):

```
hr.attendance.overtime.line
hr.attendance.overtime.rule
hr.attendance.overtime.ruleset
```

Premium pay is now accumulated per interval in the `pp` frozenset of `_Iv`.

## 4. Other HR model churn (CE)

| 19.0 | 20.0 |
|---|---|
| `hr.version.wizard` | removed |
| `hr.contract.type` | removed |
| `hr.departure.wizard` | → `hr.employee.departure` |
| `hr.employee.certification.report` | removed |
| `hr.expense.post.wizard` | removed |
| `hr.work.entry.regeneration.wizard` | removed |
| — | `hr.employee.type`, `hr.job.tag`, `hr.leave.employee.report`, `hr.export.work.entries`, `hr.export.work.entries.employee`, `load.public.holiday.wizard`, `hr.time.rule.allocation.log` |

Modules removed (CE): `hr_work_entry_holidays`, `hr_homeworking`, `hr_homeworking_calendar`,
`hr_holidays_homeworking`, `hr_hourly_cost`, `hr_org_chart`,
`l10n_fr_hr_work_entry_holidays`.
Modules added (CE): `hr_address_extended`, `hr_calendar_google`.

## 5. `resource.calendar` / attendance

| 19.0 | 20.0 |
|---|---|
| `resource.calendar.leaves.time_type` | **`count_as`** (`working_time` / `absence`, see `hr_work_entry_type.py:41-44`) |
| `resource.calendar.tz` | removed |
| attendance `name`, `day_period` | removed |

## 6. Payroll (EE)

| 19.0 | 20.0 |
|---|---|
| `hr.payslip.input.type` | **removed**, folded into `hr.salary.rule` |
| `hr.payroll.dashboard.warning`, `hr.payroll.index`, `hr.payroll.note`, `hr.payroll.edit.payslip.*` | removed |
| `l10n_be_hr_payroll_{acerta,dimona,dimona_auto,partena,prisma,sd_worx,ucm,fix,fleet,group_s}` (+ per-export employee models) | removed |
| `l10n_fr_hr_payroll`, `l10n_fr_hr_payroll_account`, `l10n_us_hr_payroll_adp`, `l10n_hk_hr_payroll_empf`, `l10n_it_hr_payroll_sd_worx` | removed |
| `hr_payroll_holidays`, `hr_payroll_planning`, `hr_payroll_sale_commission`, `hr_contract_salary_holidays`, `hr_contract_salary_payroll` | removed |
| — | `l10n_{iq,kw,om,ph}_hr_payroll` + `_account`, `l10n_sa_hr_payroll_attendance`, `l10n_sa_hr_payroll_gosi`, `l10n_hk_autopay`, `l10n_hk_payment_autopay`, `l10n_ae/eg/in/sa_hr_contract_salary` |

`hr.payslip.input` now hangs off `salary_rule_id`; `code` / `name` / `input_suffix` /
`user_instructions` become related. `input_usage_payslip` is a pre-existing boolean on
`hr.salary.rule` — **not** a replacement model.

## 7. EE work-entry module family removed

```
hr_work_entry_attendance, hr_work_entry_enterprise, hr_work_entry_holidays_enterprise,
hr_work_entry_planning, hr_work_entry_planning_attendance
```

Their functionality is folded into the CE `hr_work_entry` module's `hr.time.rule`
mechanism plus `planning`.

## 8. `hr.leave` XML-ids (verify before use)

The 20.0 tree renames several leave-type xml-ids. Treat as `[verify]` until checked
against the target deployment:

- `hr_work_entry.work_entry_type_attendance` → `hr_work_entry.generic_work_entry_type_attendance`
- legal-leave default → `hr_work_entry.generic_work_entry_type_legal_leave`
- time-off type form → `hr_holidays.hr_work_entry_type_view_form`
- payslip run kanban → `hr_payroll.hr_payrun_payslip_kanban_card` (`[EE-verify]`)
