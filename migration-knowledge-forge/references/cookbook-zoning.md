# Cookbook zoning — Core / CE / EE (mandatory structure)

A cookbook is read by **three different teams**, and each one needs a different
entry point. Zoning turns one flat chapter list into three labelled parts so a
reader can answer "what breaks *for me*" without reading 40 pages of someone
else's module.

| Zone | Part heading | Reader | Typical question |
|---|---|---|---|
| **Core** | `第一部分 · 内核与技术框架（Core）` | platform / framework owner, DevOps | "does my ORM/security/view/HTTP code still run?" |
| **CE** | `第二部分 · CE 应用（Community addons）` | community app maintainer | "which of my business models and fields moved?" |
| **EE** | `第三部分 · EE 应用（Enterprise modules）` | enterprise implementation partner | "which enterprise module family was reorganised?" |

Topic-ordered books fail in a specific, repeatable way: the framework owner reads
stock chapters to find `read_group`, and the app owner reads ORM chapters to find
`stock.scrap`. Zoning is not cosmetic — it is the difference between a 20-minute
triage and a two-day one.

## 1. The three zones

**Core（技术框架）** — the framework surface. A change belongs here when it alters
what *any* addon is allowed to call, import, declare or subclass:

- runtime floor and package layout (`release.py`, `odoo/osv` → `odoo/orm`,
  `odoo/http.py` → `odoo/http/`), packaging, Python/PostgreSQL minimums;
- ORM engine: `models.Model` API, `fields.*` **parameters**, cache decorators,
  registry, domain evaluation;
- security engine: `ir.access`, `ir.model.access`, `ir.rule`, `res.groups`
  mechanics, field-level access, the security CSV format;
- view & frontend engine: `ir.ui.view`, view types, QWeb, Owl, assets, `bus`,
  `web*` client modules;
- HTTP / binary / report engine: routing, `ir.binary`, `ir.actions.report`
  internals, `tomap`/`content_disposition`/`odoo.http.stream`;
- **the three infrastructure modules `base`, `web`, `mail`** — `base` is the
  framework's own data layer (`ir.*`, `res.partner`, `res.bank`,
  `res.partner.bank`, `res.currency`), `web` the client framework, `mail` the
  messaging/threading substrate every business model inherits from. They are
  dependencies of everything, not applications;
- tooling: `odoo-bin`, module loader, `upgrade_code` and its codemod scripts.

The `base` / `web` / `mail` carve-out is the one place where directory does not
decide: they live in `addons/` (or `odoo/addons/`) yet are Core. Everything else
in a community tree is an application.

**CE 应用（Community addons）** — everything a community database installs that is
not framework: business models and their fields, business workflows, wizards,
reports, and the CE module set itself (`product`, `uom`, `stock`, `mrp`,
`purchase`, `sale`, `account`, `payment`, `hr*`, `website*`, …).


**EE 应用（Enterprise modules）** — anything shipped only by the enterprise
repository: module families, their models, their field additions on CE models,
their wizards and reports.

## 2. Classification procedure (apply in order, stop at the first hit)

1. **Symbol-kind test.** Is the changed symbol one of: a package/import/export, a
   runtime floor, an ORM/security/view/HTTP engine API (method, attribute,
   decorator, **field parameter**, view type, asset bundle), an `ir.*` model, or a
   CLI/codemod? → **Core**.
2. **Infrastructure-module test.** Is the owning module `base`, `web` (and `web_*`)
   or `mail`? → **Core**. These three are the substrate every business model
   inherits from; their data model is framework, not application.
3. **Repository test.** Otherwise it is a data/business model or module. Which
   repository ships it in the **target** tree? Enterprise-only → **EE**; otherwise
   → **CE**.
4. **Move test.** If the owning module/repository changed between X and Y, classify
   by the **target** owner and tag the entry `[zone-moved CE→Core]` (or the
   reverse). A move is itself a breaking change and must be stated as such.
5. **Default.** Still ambiguous → **CE**. Core is a *curated* surface, not a
   synonym for "low level" or "important". Never widen Core by intuition; every
   widening dilutes the framework part until nobody reads it.


The tests are deliberately mechanical: two authors classifying the same change
must land in the same zone without a discussion.

## 3. Hard cases (resolved — reuse these rulings)

| Change | Zone | Why |
|---|---|---|
| `ir.attachment.datas` removed → `raw`/`BinaryValue` | Core | `ir.*` model + binary engine |
| `_table_query` → `_table_sql` (`@property`) | Core | ORM engine attribute |
| `fields.X(group_operator=…)` now hard-fails | Core | field **parameter** |
| `read_group` positional order changed | Core | ORM engine method |
| `ir.model.access` + `ir.rule` → `ir.access` | Core | security engine; CE/EE only consume it |
| `card` added as a view type | Core | view engine |
| Owl major bump | Core | frontend engine |
| `upgrade_code` CLI / codemod list | Core | tooling |
| `uom.uom.rounding` removed | **CE** | business model; `uom` is an addon, not the kernel |
| `stock.scrap` → `stock.move.is_scrap` | CE | business model |
| `account.move.tax_totals` Binary → Json | CE | business field type |
| `res.bank` removed; `res.partner.bank` flattened | **Core** | shipped by `base` |
| `res.partner.company_type` / `company_registry` | **Core** | shipped by `base` |
| `mail.thread.cc` removed | **Core** | `mail` is infrastructure |
| `hr.leave.type` → `hr.work.entry.type` | CE | business model |
| `payment.provider.state` removed | CE | business model |
| `industry_fsm*` → `planning_field_service*` | EE | enterprise-only module family |
| EE module adds fields on a CE model | EE | the *addition* is EE; the target model stays CE |
| CE module extends `ir.access` (e.g. a vertical) | Core for the model, **CE impact note** for the extender | ownership stays with the framework |

Two rows deserve emphasis because they are the ones authors get wrong:

- `base`, `web`, `mail` are Core **despite living in an addons directory**. Their
  models (`res.partner`, `res.bank`, `res.partner.bank`, `res.currency`,
  `mail.thread`) are the substrate every business model inherits; a field rename
  there breaks the whole tree, which is precisely the Core criterion.
- Everything else follows the repository. A CE module *extending* a Core model does
  not move the model into CE — ownership is where the symbol is **defined**, not
  where it is used or extended.


## 4. Single ownership + cross-zone impact notes

Every change appears **exactly once**, in full — background, Before/After, source and
verify status — in its owning zone. Other zones get a two-line pointer, never a
second full entry:

```
> **跨区影响（CE）**：`res.partner.bank` 的 `acc_number` 等字段在 §7.2 改了名（`base` 属 Core）；
> 会计/支付侧的自定义视图若按旧字段建 xpath，会静默取空。
```

Duplication is the failure mode this rule exists to prevent: two copies drift, and
the reader cannot tell which one is current. If a change genuinely has two
independent halves (a Core API removal *and* a separate CE model merge), list them
as two entries — they are two changes, not one change with two homes.

## 5. Canonical chapter order inside each zone

Order by **dependency**, not by importance. A break early in the chain masks every
later one, so readers must meet it first.

**Core** — runtime floor → package layout → exports/imports → ORM engine →
security engine → view/frontend engine → HTTP/binary/report engine →
`base`/`web`/`mail` data models → tooling.

**CE** — `uom`/`product` → stock/mrp → account/payment/bank → hr → sale/website/marketing → remaining module churn.

**EE** — by module family, families that rename wholesale first (FSM/planning, AI,
payroll, EE accounting), then the residual module list.

## 6. Structure contract (exact headings)

```
# <Book title>
## 第 0 章 · 导言                     ← mandatory, holds the zone ledger (§7)
# 第一部分 · 内核与技术框架（Core）
## 第 1 章 …
## 第 2 章 …
# 第二部分 · CE 应用（Community addons）
## 第 n 章 …
# 第三部分 · EE 应用（Enterprise modules）
## 第 m 章 …
# 跨区域 · 迁移作业
## 第 k 章 · 迁移实战清单              ← exactly one cross-zone chapter, last
## 附录 A / B / C
```

Mechanical rules (enforced by `scripts/check_zones.py`, §8):

1. Exactly **three** part dividers, in the order Core → CE → EE, with the canonical
   names above (any language, but the words `Core` / `CE` / `EE` must appear).
2. `第 0 章` precedes the first part divider; every other chapter sits inside a part.
3. Chapter numbers are contiguous from `0` and strictly increase down the file.
4. Section headings are `### <chapter>.<n>`; `n` starts at 1 and increases with no
   gaps inside a chapter (this is what catches "10.5 before 10.3" edit damage).
5. At most one cross-zone divider, placed after the EE part, holding exactly one
   numbered chapter (the migration playbook — it spans all three zones by nature).
6. Appendices come after every chapter, in `A, B, C` order.
7. No duplicated chapter titles.
8. A part divider's lead-in blockquote must be followed by a **blank line** before the
   `---` that closes the part header — `text` immediately followed by `---` is a setext
   heading in CommonMark, which silently turns the intro paragraph into an `h2`.

Sections may **not** sit directly under a part divider: every piece of content
belongs to a numbered chapter, so cross-references stay stable (`§8.3`).

## 7. The zone ledger (inside `第 0 章`)

One table, right after the "what actually broke" summary, so the reader can pick a
part before reading anything else. Fixed columns — the checker parses them:

| 区域 | 章节区间 | 章数 | 变更条目 | 先读理由 |
|---|---|---|---|---|
| 一 · Core（技术框架） | 1–8 | 8 | 38 | 装不上/跑不起来的问题先在这里（含 `base`/`web`/`mail`） |
| 二 · CE 应用 | 9–12 | 4 | 19 | 业务模型改名与合并 |
| 三 · EE 应用 | 13–13 | 1 | 5 | 模块族整体重组 |

Rules for the ledger: `章节区间` is `第一次–最后一次` chapter number; `章数` must
equal the span; `变更条目` counts the individual breaking changes described (one
per Before/After block); the table lists exactly the three zones, no rows for the
cross-zone chapter or the appendices.

## 8. How the Skill mirrors the zones

The Skill is the cookbook's compression, so the zone split must survive the
compression:

- Each `references/*.md` declares its zone in a blockquote right under the title:
  `> Zone: CORE`, `> Zone: CE`, `> Zone: EE`, or `> Zone: CE+EE` when one file covers
  both application layers. A file that carries a handful of rows from another zone
  declares it inline (`> Zone: CE (CORE rows: res.bank, res.partner.bank)`); when the
  cross-zone share is large enough that a reader would open the file for the wrong
  reason, split it.
- New files use `core-*.md` / `ce-*.md` / `ee-*.md`. Legacy filenames may stay when
  renaming would break inbound links; the header declaration then carries the zone.
- Each Skill `README.md` ships a `reference → zone → cookbook chapter` table so an
  agent can route a question to the right file without opening all of them.
- The pair's consistency script treats zone agreement as part of "no drift": a token
  whose cookbook chapter is in CE but whose reference file declares CORE is a
  finding, not a style nit.

## 9. QA gate — `scripts/check_zones.py`

```bash
# the three zoned volumes; exit 1 on any violation
python3 scripts/check_zones.py ../../cookbooks/Odoo_Migration_Cookbook_17_to_18.md \
    ../../cookbooks/Odoo_Migration_Cookbook_18_to_19.md ../../cookbooks/Odoo_Migration_Cookbook_19_to_20.md
python3 scripts/check_zones.py --self-test                           # gate the gate
```

Checks Z1–Z7 above plus the ledger cross-check (declared chapter counts vs actual).
Exit 1 on any violation. Run it in the same breath as `check_markdown.py`; a book
that violates its own structure contract is not shippable, however good the facts.

## 10. Retrofitting old pairs

Zoning is mandatory for every pair in this workspace; the 19→20, 18→19 and 17→18 books are
all zoned. Retrofitting is a mechanical renumber, and `scripts/retrofit_zones.py` does the
whole of it:

```bash
python3 scripts/retrofit_zones.py --layout work/18to19/zone-layout.json \
    --book ../../cookbooks/Odoo_Migration_Cookbook_18_to_19.md --dry-run   # inspect first
python3 scripts/retrofit_zones.py --layout work/18to19/zone-layout.json \
    --book ../../cookbooks/Odoo_Migration_Cookbook_18_to_19.md
```

The layout file names, for every new chapter, which old chapter/sections feed it
(`"src": [[8, [4]], [9, [3]]]` lifts §8.4 and §9.3 out of two business chapters into one
new Core chapter). The script then:

1. derives `(old chapter, old section) → (new chapter, new section)` from the layout, so
   nothing is renumbered by hand;
2. remaps **every** cross-reference on the *old* text — `§N.M`, `§N`, `第 N.M 节`,
   `第 N.M`, `第 N 章` — before any new text exists, which is what stops a reference into
   the new `§7.2` from being remapped a second time;
3. inserts the part dividers, the `第 0 章` ledger and any chapter intros;
4. leaves facts untouched: only order, numbering and pointers move.

Two things it cannot do, both of which need a human pass afterwards: enumerated
references (`第 7、8、9 章`, `第 4–9 章`) and prose that names a chapter's former scope.
Diff the old and new body lines as a set — every line that "disappears" must be one that
carried a reference. Then run `check_zones.py`, `check_markdown.py` and the pair's
`check_cookbook_consistency.py` (which now also cross-checks the zone columns).

Do the retrofit in **one commit** so no intermediate state ships a half-renumbered book.
