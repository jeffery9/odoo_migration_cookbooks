#!/usr/bin/env python3
"""Scaffold migration artifacts for a new Odoo version pair (pipeline D + F).

Two modes:

  • Odoo mode  (--odoo, or --versions "20.0,21.0"): one-shot, contract-compliant
    build of BOTH artifacts for an Odoo X→Y pair, under the real workspace layout:
      - cookbooks/Odoo_Migration_Cookbook_{X}_to_{Y}.md   (zoned skeleton, passes check_zones.py)
      - odoo-migration/odoo-{X}-to-{Y}-migration/          (SKILL.md + README + references/ + scripts/)
      - work/{X}to{Y}/check_cookbook_consistency.py        (Zone-aligned consistency gate)
    The folder name and the `name:` frontmatter are auto-derived as
    `odoo-{X}-to-{Y}-migration` so they stay identical (naming contract).

  • Generic mode (--dir / --name, no Odoo detection): the original product-agnostic
    skill scaffolder — produces SKILL.md + README + references/01-mapping.md + scanner.

Examples:
  # Odoo one-shot (cookbook skeleton + skill + consistency gate)
  python3 skill_scaffold.py --odoo --versions "20.0,21.0" --author "you"

  # Generic skill only (--dir present ⇒ never treated as an Odoo pair)
  python3 skill_scaffold.py --dir /path/NewSkill --name my_migration \
      --title "My 1→2 Migration" --versions "1.0,2.0" \
      --description "Use when migrating X from 1 to 2 ..."

Self-test (build into a temp dir, verify gates, clean up):
  python3 skill_scaffold.py --self-test
"""
import argparse
import shutil
import sys
import tempfile
import subprocess
from pathlib import Path

# --------------------------------------------------------------------------
# Generic templates (product-agnostic)
# --------------------------------------------------------------------------
SKILL_TMPL = """---
name: {name}
description: {description}
version: 0.1.0
author: {author}
category: migration
odoo_versions: [{versions_q}]
tags: [{tags}]
---

# {title}

## Goal
Take a {old} custom addon/codebase to {new} with no leftover old-version API,
using automated codemods first and verified manual mappings second.

## Sources (authoritative)
- `references/*.md` in this skill (source-verified tables; provenance column per row).
- Upstream trees: branch `{old}` and `{new}` of the product repository.
- Bundled codemods of the product, if any (record commands in a reference file).
- Items tagged **[EE-verify]** (or vendor-private) must be re-checked against the
  private tree before deployment; never present them as verified.

## Workflow
1. **Triage** — `python3 scripts/scanner.py /path/to/code` (add `--json`); read the report.
2. **Codemod first** — run the product's bundled codemods on a clean branch, dry-run first;
   review the diff and commit.
3. **Manual mappings** — apply replacements from `references/01-mapping.md` (extend per topic).
4. **Validate** — re-run the scanner (expect 0), then update + run the test suite.
5. **Report** — codemod changes, manual edits with reference anchors, private-tree items, tests.

## Hard rules
- Do not invent identifiers: look them up in the `{new}` tree or cite the mapping table.
- Every completed/clipped value records its provenance tier (doc / public source / reconstruction).
- Markdown stays strict-renderer safe: `check_markdown.py` must report 0 issues.
"""

README_TMPL = """# {title} — agent skill

## Install
Copy this folder into your plugin/skills directory (e.g. `plugin/skills/` of
odoo-agent-pro-kit, or `~/.claude/skills/`).

## Use
1. `python3 scripts/scanner.py /path/to/code`
2. Ask the agent to migrate using the `{name}` skill.

## QA
`python3 scripts/check_markdown.py SKILL.md README.md references/*.md` → 0 issues.
"""

REF_TMPL = """# Mapping tables ({old} → {new})

Provenance column: `src` = verified in `{new}` tree (cite file), `doc` = corpus,
`rec` = reconstruction (flag in changelog), `EE` = private tree, needs review.

| {old} | {new} | provenance |
|---|---|---|
| `example.old_api()` | `example.new_api()` | src: path/to/file.py |
"""

SCANNER_TMPL = '''#!/usr/bin/env python3
"""Scanner skeleton: fill PATTERNS with (id, extensions, regex, mode, fix, reference).
mode: 'auto' = a bundled codemod fixes it, 'manual' = hand edit. Exit 1 on findings."""
import argparse, json, re, sys
from pathlib import Path

PATTERNS = [
    # ('old-api', {'py'}, re.compile(r'\\\\bold_api\\\\('), 'manual',
    #  'new_api() (see references/01-mapping.md)', '01-mapping.md'),
]
EXT = {'.py': 'py', '.xml': 'xml', '.csv': 'csv', '.js': 'js'}


def scan(root):
    out = []
    for p in sorted(root.rglob('*')):
        if not p.is_file() or '__pycache__' in p.parts:
            continue
        ext = EXT.get(p.suffix)
        if not ext:
            continue
        text = p.read_text(encoding='utf-8', errors='ignore')
        for pid, exts, rx, mode, fix, ref in PATTERNS:
            if ext not in exts:
                continue
            for m in rx.finditer(text):
                out.append({'file': str(p), 'line': text.count(chr(10), 0, m.start()) + 1,
                            'id': pid, 'mode': mode, 'fix': fix, 'ref': ref})
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('root')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    f = scan(Path(a.root))
    print(json.dumps(f, indent=1) if a.json else
          '\\n'.join(f"{x['file']}:{x['line']} [{x['mode']}] {x['id']} -> {x['fix']}" for x in f)
          or 'clean')
    sys.exit(1 if f else 0)
'''


# --------------------------------------------------------------------------
# Odoo templates
# --------------------------------------------------------------------------
ODOO_SKILL_TMPL = """---
name: {name}
description: Migrates custom Odoo {old}.0 addons to {new}.0 (CE and EE). Use when the user asks to upgrade/migrate modules from {old} to {new}, fix {new}.0 breakages, run or extend odoo-bin upgrade_code codemods (target branch {new}.0; none for targets <= 17), or validate a migrated addon. Also use when reviewing migration diffs or grepping for leftover {old}-only APIs.
version: 0.1.0
author: {author}
category: migration
odoo_versions: ["{old}.0", "{new}.0"]
tags: [odoo, migration, upgrade, codemod, orm, views, security, {old}to{new}]
---

# Odoo {old} → {new} Migration

## Goal

Take a {old}.0 custom addon (or a whole addons tree) to {new}.0 with no leftover
{old}-only API, using automated codemods first and verified manual mappings second.

## Sources (authoritative)

- `references/*.md` — condensed, source-verified tables. Each opens with a
  `> Zone:` line (`CORE` / `CE` / `EE` / `CE+EE`) that mirrors the cookbook's three parts.
- Upstream trees: `odoo/odoo` and `odoo/odoo-enterprise` branches `{old}.0`, `{new}.0`.
- Bundled codemods: `odoo/upgrade_code/` + `odoo-bin upgrade_code` (`references/upgrade-code.md`).
- Items tagged `[EE-verify]` are Enterprise-only: re-check against the Enterprise `{new}.0`
  tree before deployment; never present them as verified.

## Workflow

1. **Triage** — `python3 scripts/scan_addon.py /path/to/addons` (exit 1 = findings).
2. **Codemod first** — run `odoo-bin upgrade_code --from {old}.0` on a clean branch
   (targets ≤ 17 ship no codemods; all PATTERNS are `manual`).
3. **Manual mappings** — apply replacements from `references/*.md` (extend per topic).
4. **Validate** — re-run the scanner (expect 0), then `-u` + tests.
5. **Report** — codemod changes, manual edits with reference anchors, private-tree items, tests.

## Hard rules

- **Three-zone split (mandatory):** every breaking change lives in exactly one zone —
  Core (framework/`base`/`web`/`mail`) → CE (community business modules) → EE (enterprise
  modules). A change appears in full once; other zones carry a 2-line pointer only.
- **Version scope:** a change enters this X→Y skill only if it *first appears at ≥ {old}.0
  and ≤ {new}.0*. Do not re-list breaks owned by another pair (see `Odoo_Version_Knowledge.md` §3/§4).
- **No invented identifiers:** an xml-id/method that cannot be located in the `{new}.0` tree
  stays unwritten or flagged `[verify]`/`[EE-verify]`.
- **Fact-aligned to the cookbook:** `references/` must mirror
  `cookbooks/Odoo_Migration_Cookbook_{old}_to_{new}.md`; never add claims absent from it.
  After edits, run `work/{pair}/check_cookbook_consistency.py` → 0 drift.
- Markdown strictness: `scripts/check_markdown.py` ⇒ 0 issues.
"""

ODOO_README_TMPL = """# {name} — agent skill

An agent skill (Claude/agent-skills `SKILL.md` format, compatible with the
`odoo-agent-pro-kit` plugin layout) for migrating custom Odoo **{old}.0** addons
to **{new}.0**, CE and EE.

## Contents

```
{name}/
├── SKILL.md                      # frontmatter + workflow + hard rules
├── references/                   # progressive-disclosure tables, each tagged "> Zone: …"
│   ├── core-framework.md         # CORE  framework / runtime / orm / security / views / http
│   ├── ce-apps.md                # CE    community business modules
│   └── ee-apps.md                # EE    enterprise-only modules
└── scripts/
    ├── scan_addon.py             # TODO: port the 66-rule scanner pattern from 19→20
    ├── check_markdown.py         # markdown compatibility linter
    └── normalize_markdown.py     # inserts missing blank lines at block boundaries
```

## Zones (Core / CE / EE)

The companion cookbook is split into three parts, and these tables mirror them so a
question can be routed without opening all files. See
`migration-knowledge-forge/references/cookbook-zoning.md` for the classification rules
(`base`, `web` and `mail` are **Core** even though they live in an addons directory).

| Zone | Cookbook part | Chapters | Reference files |
|---|---|---|---|
| CORE | 第一部分 · 内核与技术框架 | 1 | `core-framework` |
| CE | 第二部分 · CE 应用 | 2 | `ce-apps` |
| EE | 第三部分 · EE 应用 | 3 | `ee-apps` |
| cross-zone | 跨区域 · 迁移作业 | 4 | — (the playbook only) |

## Install

- **odoo-agent-pro-kit plugin**: copy the folder into `plugin/skills/`.
- **Claude Code / generic agent skills**: copy into your skills directory or reference it
  in your plugin manifest.
- No dependencies: the scanner is Python stdlib; the skill itself is markdown.

## Use

1. Triage an addons tree:
   `python3 odoo-migration/{name}/scripts/scan_addon.py /path/to/addons`
2. Ask the agent: *"migrate addon `my_module` from {old} to {new} using the {name} skill"*.

## Provenance

Tables are condensed from the companion cookbook
`cookbooks/Odoo_Migration_Cookbook_{old}_to_{new}.md`, whose entries were verified against
the `odoo/odoo` branches `{old}.0`/`{new}.0`. Enterprise-only rows carry **[EE-verify]**
and must be re-checked against the Enterprise `{new}.0` tree.
"""

ODOO_REF_TMPL = """# {title} ({zone})

> Zone: {zone}

Provenance column: `src` = verified in the `{new}.0` tree (cite `path:line`), `doc` = corpus,
`rec` = reconstruction (flag in changelog), `EE` = private tree, needs review.

| {old} → {new} change | symptom | provenance |
|---|---|---|
| `example.old_api()` | install-time KeyError / dead feature | src: addons/.../file.py:NN |
"""

# Zoned cookbook skeleton — passes check_zones.py (Z1–Z8).
ODOO_COOKBOOK_TMPL = """# Odoo {old} → {new} 迁移烹饪书（骨架 · 待填充）

> **体例**：本卷按 **Core / CE / EE 三区域**编排（判据见 §0.3），与同目录
> `odoo-migration/odoo-{old}-to-{new}-migration/`（Skill）保持事实一致。
> 本骨架由 `migration-knowledge-forge/scripts/skill_scaffold.py --odoo` 生成；
> 结构已通过 `check_zones.py`，内容待按 pipeline B（branch_diff）→ C 填充。

## 第 0 章 · 导言与区域账本

（写：版本作用域、首次出现规则、codemod 是否可用、运行环境下限、本卷覆盖面。）

### 0.1 三区域读法：Core / CE / EE

| 区域 | 章节区间 | 章数 | 变更条目 |
|---|---|---|---|
| Core | 1–1 | 1 | 0 |
| CE | 2–2 | 1 | 0 |
| EE | 3–3 | 1 | 0 |

`变更条目` 的口径 = 该区域带编号的小节数（一小节一个主题）。一条变更只出现一次，
记在所属区域；跨区域影响不重复正文，只用指针。

# 第一部分 · 内核与技术框架（Core）

## 第 1 章 · 内核与技术框架（占位 · 待填）

### 1.1 （待填：按依赖序拆分小节——包/导入/导出、ORM 引擎、安全引擎、视图/前端引擎、HTTP/二进制/报表引擎、`base`/`web`/`mail`）

# 第二部分 · CE 应用（Community addons）

## 第 2 章 · CE 应用（占位 · 待填）

### 2.1 （待填：社区业务模块 `product`/`uom`/`stock`/`mrp`/`sale`/`account`/`payment`/`hr*`/`website*`）

# 第三部分 · EE 应用（Enterprise modules）

## 第 3 章 · EE 应用（占位 · 待填）

### 3.1 （待填：仅由企业仓库发布的模块）

# 跨区域 · 迁移作业

## 第 4 章 · 迁移实战清单（占位 · 待填）

### 4.1 （待填：迁移作业 playbook——读完三部分再来执行）

## 附录 A · 溯源索引

（待填：分支 / 文件 / 命令 / 核对日期。）

## 附录 B · 待核清单

（待填：各 `[verify]` / `[EE-verify]` 条目。）

## 附录 C · 参考表索引（`odoo-migration/odoo-{old}-to-{new}-migration/references/`）

按本书的三区域排列；`区域` 列与各文件头部的 `> Zone:` 声明一致。

| 文件 | 区域 | 覆盖内容 | 对应本书章节 |
|---|---|---|---|
| `core-framework.md` | CORE | （待填） | §1 |
| `ce-apps.md` | CE | （待填） | §2 |
| `ee-apps.md` | EE | （待填） | §3 |
"""

# Zone-aligned consistency gate template (paths relative to its own location).
CONSISTENCY_TMPL = '''#!/usr/bin/env python3
"""{old}->{new} Cookbook 与 Skill references 的事实一致性校验（中间产物 · 修订时可复用）。

目的：修订 Cookbook 或 references 任一侧时，防止两边对"{old}->{new} 核心变更"的覆盖漂移，
并确保 references 目录里的每份文件都被 Cookbook 附录 C 显式引用（无孤儿参考表）。

用法：
    python3 work/{pair}/check_cookbook_consistency.py
退出码：0 = 一致；1 = 存在漂移（详见输出）。

注意：TOKENS 需按本对真实断裂逐条填充（参考 19to20 脚本的分组方式）；为空时仅校验
Zone 对齐与"无孤儿参考表"，不校验 token 双向覆盖。
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COOKBOOK = os.path.join(ROOT, "cookbooks/Odoo_Migration_Cookbook_{old}_to_{new}.md")
REF_DIR = os.path.join(ROOT, "odoo-migration/odoo-{old}-to-{new}-migration", "references")

# {old}->{new} 核心变更 token：必须同时出现在 Cookbook 与 references 中。
# TODO: 按三区域（Core/CE/EE）逐项填充本对真实断裂。
TOKENS = [
]

# 版本作用域红线：本对禁止把"非 {old}->{{new}} 陈述"写成归属（按需增删）。
FORBIDDEN = {{
}}

read = lambda p: open(p, encoding="utf-8").read() if os.path.isfile(p) else ""


def main():
    cookbook = read(COOKBOOK)
    if not cookbook:
        print(f"[missing] 找不到烹饪书: {{COOKBOOK}}")
        return 1
    issues = []

    ref_names = sorted(f for f in os.listdir(REF_DIR) if f.endswith(".md")) if os.path.isdir(REF_DIR) else []
    if not ref_names:
        print(f"[missing] 找不到 references 目录: {{REF_DIR}}")
        return 1

    # 1) token 双向覆盖
    for tok in TOKENS:
        in_cb = tok in cookbook
        in_ref = any(tok in read(os.path.join(REF_DIR, fn)) for fn in ref_names)
        if not in_cb:
            issues.append(f"[cb-missing]   token {{tok!r}} 未出现在 Cookbook")
        if not in_ref:
            issues.append(f"[ref-missing]  token {{tok!r}} 未出现在任何 references")

    # 2) 版本作用域红线（仅当 FORBIDDEN 非空）
    if FORBIDDEN:
        for needle, why in FORBIDDEN.items():
            for fn in ref_names:
                for lineno, line in enumerate(read(os.path.join(REF_DIR, fn)).splitlines(), 1):
                    if needle in line and "不属于" not in line and "反例" not in line:
                        issues.append(f"[scope-red-line] references:{{fn}}:{{lineno}} 把 {{needle!r}} 当作 {old}->{new} 陈述（{{why}}）")

    # 3) 区域一致性：附录 C 的 区域 列 vs 各参考表头部的 "> Zone:"
    ZONE_ROW = re.compile(r'^\\|\\s*`([a-z0-9-]+\\.md)`\\s*\\|\\s*([A-Z+]{{2,5}})\\b', re.M)
    declared = {{m.group(1): m.group(2) for m in ZONE_ROW.finditer(cookbook)}}
    for fn in ref_names:
        body = read(os.path.join(REF_DIR, fn))
        m = re.search(r'^> Zone:\\s*([A-Z+]{{2,5}})', body, re.M)
        if not m:
            issues.append(f'[zone-missing]  {{fn}} 缺少 "> Zone:" 声明')
            continue
        header = m.group(1)
        if fn not in declared:
            issues.append(f"[zone-uncited]  {{fn}} 未出现在附录 C 的区域表")
        elif declared[fn] != header:
            issues.append(f"[zone-drift]    {{fn}}: 附录 C 标 {{declared[fn]}}，文件头写 {{header}}")

    if issues:
        print("一致性漂移:")
        for it in issues:
            print("  -", it)
        print(f"\\n共 {{len(issues)}} 处漂移；请同步 Cookbook 与 references 后重跑。")
        return 1

    zones = {{}}
    for z in declared.values():
        zones[z] = zones.get(z, 0) + 1
    zsum = "、".join(f"{{k}}×{{v}}" for k, v in sorted(zones.items()))
    print(f"OK: {{len(TOKENS)}} 个 token 双向一致；{{len(ref_names)}} 份参考表全部被 Cookbook 引用；"
          f"区域对齐（{{zsum}}）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


# --------------------------------------------------------------------------
# Generic scaffold (unchanged behaviour)
# --------------------------------------------------------------------------
def scaffold_generic(args):
    root = Path(args.dir)
    (root / 'references').mkdir(parents=True, exist_ok=True)
    (root / 'scripts').mkdir(parents=True, exist_ok=True)
    old, new = [v.strip() for v in args.versions.split(',')]
    (root / 'SKILL.md').write_text(SKILL_TMPL.format(
        name=args.name, description=args.description, author=args.author,
        versions_q=args.versions, tags=args.tags, title=args.title, old=old, new=new))
    (root / 'README.md').write_text(README_TMPL.format(title=args.title, name=args.name))
    (root / 'references' / '01-mapping.md').write_text(REF_TMPL.format(old=old, new=new))
    (root / 'scripts' / 'scanner.py').write_text(SCANNER_TMPL)
    here = Path(__file__).parent
    for s in ('check_markdown.py', 'normalize_markdown.py'):
        shutil.copy(here / s, root / 'scripts' / s)
    import importlib.util
    spec = importlib.util.spec_from_file_location('nm', here / 'normalize_markdown.py')
    nm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(nm)
    for f in [root / 'SKILL.md', root / 'README.md', root / 'references' / '01-mapping.md']:
        f.write_text(nm.normalize(f.read_text()))
    print('scaffolded (generic)', root)


# --------------------------------------------------------------------------
# Odoo scaffold — cookbook skeleton + skill + consistency gate
# --------------------------------------------------------------------------
def scaffold_odoo(old, new, author, base):
    """base: workspace root (real) or a temp dir (self-test)."""
    pair = f"{old}to{new}"
    name = f"odoo-{old}-to-{new}-migration"
    title = f"Odoo {old} → {new} Migration"

    cookbook_path = base / "cookbooks" / f"Odoo_Migration_Cookbook_{old}_to_{new}.md"
    skill_dir = base / "odoo-migration" / name
    ref_dir = skill_dir / "references"
    scripts_dir = skill_dir / "scripts"
    work_dir = base / "work" / pair
    cons_path = work_dir / "check_cookbook_consistency.py"

    for d in (cookbook_path.parent, ref_dir, scripts_dir, work_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1) cookbook skeleton (zoned)
    cookbook_path.write_text(ODOO_COOKBOOK_TMPL.format(old=old, new=new))

    # 2) skill SKILL.md
    skill_desc = (f"Migrates custom Odoo {old}.0 addons to {new}.0 (CE and EE). "
                  f"Use when upgrading/migrating {old}->{new}, fixing {new}.0 breakages, "
                  f"running odoo-bin upgrade_code codemods, or validating a migrated addon.")
    (skill_dir / "SKILL.md").write_text(ODOO_SKILL_TMPL.format(
        name=name, old=old, new=new, author=author, description=skill_desc, pair=pair))
    (skill_dir / "README.md").write_text(ODOO_README_TMPL.format(
        name=name, old=old, new=new, pair=pair))

    # 3) references: one starter file per zone
    (ref_dir / "core-framework.md").write_text(
        ODOO_REF_TMPL.format(title="Core · 内核与技术框架", zone="CORE", old=old, new=new))
    (ref_dir / "ce-apps.md").write_text(
        ODOO_REF_TMPL.format(title="CE · 社区业务应用", zone="CE", old=old, new=new))
    (ref_dir / "ee-apps.md").write_text(
        ODOO_REF_TMPL.format(title="EE · 企业应用", zone="EE", old=old, new=new))

    # 4) scanner + markdown QA
    (scripts_dir / "scanner.py").write_text(SCANNER_TMPL)
    here = Path(__file__).parent
    for s in ('check_markdown.py', 'normalize_markdown.py'):
        shutil.copy(here / s, scripts_dir / s)

    # 5) consistency gate (Zone-aligned)
    cons_path.write_text(CONSISTENCY_TMPL.format(old=old, new=new, pair=pair))

    return {
        "name": name, "pair": pair, "cookbook": cookbook_path,
        "skill_dir": skill_dir, "cons_path": cons_path,
    }


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------
def self_test():
    import importlib.util
    here = Path(__file__).parent
    check_zones = here / "check_zones.py"
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        info = scaffold_odoo("20", "21", "self-test", base)
        # 1) check_zones on the generated cookbook
        r1 = subprocess.run([sys.executable, str(check_zones), str(info["cookbook"])],
                            capture_output=True, text=True)
        # 2) consistency gate
        r2 = subprocess.run([sys.executable, str(info["cons_path"])],
                            capture_output=True, text=True)
        # 3) markdown QA on generated skill docs
        r3 = subprocess.run([sys.executable, str(here / "check_markdown.py"),
                             str(info["skill_dir"] / "SKILL.md"),
                             str(info["skill_dir"] / "README.md")] + sorted(
                             str(p) for p in (info["skill_dir"] / "references").glob("*.md")),
                            capture_output=True, text=True)
        ok = r1.returncode == 0 and r2.returncode == 0 and r3.returncode == 0
        print("=== self-test (20→21 into temp dir) ===")
        print(f"  check_zones.py            exit={r1.returncode}")
        if r1.returncode != 0:
            print("   ", r1.stdout.strip().splitlines()[-1] if r1.stdout.strip() else r1.stderr.strip()[:200])
        print(f"  consistency gate          exit={r2.returncode}")
        if r2.returncode != 0:
            print("   ", r2.stdout.strip().splitlines()[-1] if r2.stdout.strip() else r2.stderr.strip()[:200])
        print(f"  check_markdown.py         exit={r3.returncode}")
        print("  generated:", info["cookbook"].relative_to(base), info["skill_dir"].relative_to(base),
              info["cons_path"].relative_to(base))
        print("RESULT:", "PASS ✅" if ok else "FAIL ❌")
        return 0 if ok else 1


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dir', help="(generic) target skill dir")
    ap.add_argument('--name', help="(generic) skill name")
    ap.add_argument('--title', help="(generic) human title")
    ap.add_argument('--description', help="(generic) description")
    ap.add_argument('--versions', default='19.0,20.0', help='old,new versions e.g. "20.0,21.0"')
    ap.add_argument('--author', default='Independent (migration-knowledge-forge)')
    ap.add_argument('--tags', default='migration, upgrade')
    ap.add_argument('--odoo', action='store_true',
                   help="Odoo mode: auto-derive hyphenated folder/name and emit cookbook+skill+gate")
    ap.add_argument('--self-test', action='store_true', help="build 20→21 into a temp dir and verify gates")
    args = ap.parse_args()

    if args.self_test:
        sys.exit(self_test())

    # Odoo auto-detection: --odoo flag, or versions parse as two ints AND no
    # generic --dir was given (so a generic skill's --versions "1.0,2.0" is not
    # mis-classified as an Odoo pair).
    is_odoo = args.odoo
    if not is_odoo and not args.dir and args.versions:
        parts = [p.strip() for p in args.versions.split(',')]
        if len(parts) == 2 and all(p.split('.')[0].isdigit() for p in parts):
            is_odoo = True
    if is_odoo:
        parts = [p.strip() for p in args.versions.split(',')]
        old, new = parts[0].split('.')[0], parts[1].split('.')[0]
        if not (old.isdigit() and new.isdigit() and int(old) < int(new)):
            print("ERROR: Odoo --versions must be two increasing integers, e.g. '20.0,21.0'")
            sys.exit(2)
        # real workspace root = 3 levels up from this script
        root = Path(__file__).resolve().parent.parent.parent
        info = scaffold_odoo(old, new, args.author, root)
        print("scaffolded (odoo):")
        print("  cookbook :", info["cookbook"])
        print("  skill    :", info["skill_dir"] / "SKILL.md")
        print("  gate     :", info["cons_path"])
        print(f"\nNext: fill the cookbook (pipeline B→C) and references/; run `python3 {info['cons_path']}` "
              f"after edits; then register the pair in README.md / AGENTS.md version matrix.")
        return

    # Generic mode
    if not (args.dir and args.name and args.title and args.description):
        ap.error("generic mode requires --dir, --name, --title, --description")
    scaffold_generic(args)


if __name__ == '__main__':
    main()
