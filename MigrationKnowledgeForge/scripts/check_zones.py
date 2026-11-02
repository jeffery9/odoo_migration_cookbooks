#!/usr/bin/env python3
"""Structural gate for a zoned migration cookbook (Core / CE / EE).

See references/cookbook-zoning.md for the contract. Checks:

  Z1  exactly three part dividers, canonical order, canonical names
  Z2  `# 第 0 章` precedes the first part; every other chapter sits in a part
  Z3  chapter numbers contiguous from 0 and strictly increasing
  Z4  section headings are `### <chapter>.<n>`, n = 1..k without gaps
  Z5  at most one cross-zone divider, after the EE part, holding one chapter
  Z6  appendices come after all chapters, in A/B/C order
  Z7  no duplicated chapter titles
  Z8  the zone ledger inside 第 0 章 matches the real chapter ranges

Usage:
  python3 check_zones.py BOOK.md [...]        # exit 1 on any violation
  python3 check_zones.py --self-test          # gate the gate
"""
import re
import sys

PART = re.compile(r'^#\s+(第[一二三四五六]部分)\s*[·:：—–-]?\s*(.*)$')
CROSS = re.compile(r'^#\s*(跨区域|跨區|Cross-zone)\s*[·:：—–-]?\s*(.*)$')
CHAP = re.compile(r'^##\s+第\s*(\d+)\s*章\s*[·:：—–-]?\s*(.*)$')
SEC = re.compile(r'^###\s+(\d+)\.(\d+)\s*[.．·:：—–-]?\s*(.*)$')
APPX = re.compile(r'^##\s+附录\s*([A-Z])(?:\b|\s)(.*)$')
FENCE = re.compile(r'^\s*(```|~~~)')

PART_ORDER = [('第一部分', 'Core'), ('第二部分', 'CE'), ('第三部分', 'EE')]
ZONE_KEY = ['Core', 'CE', 'EE']


def scan(path):
    """Return (parts, chapters, sections, appendices, cross, ledger_rows)."""
    lines = open(path, encoding='utf-8').read().splitlines()
    parts, chapters, sections, appendices, cross = [], [], [], [], []
    ledger, ledger_hdr = [], None
    in_fence = False
    for no, raw in enumerate(lines, 1):
        if FENCE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = PART.match(raw)
        if m:
            parts.append((no, m.group(1), m.group(2).strip()))
            continue
        m = CROSS.match(raw)
        if m:
            cross.append((no, m.group(2).strip()))
            continue
        m = CHAP.match(raw)
        if m:
            chapters.append({'line': no, 'num': int(m.group(1)), 'title': m.group(2).strip()})
            continue
        m = APPX.match(raw)
        if m:
            appendices.append((no, m.group(1)))
            continue
        m = SEC.match(raw)
        if m:
            sections.append((no, int(m.group(1)), int(m.group(2)), m.group(3).strip()))
            continue
        # zone ledger: a table whose header names the three zone columns
        if raw.strip().startswith('|'):
            cells = [c.strip() for c in raw.strip().strip('|').split('|')]
            if ledger_hdr is None and len(cells) >= 3 and '区域' in cells[0] and '章节区间' in cells[1]:
                ledger_hdr = cells
                continue
            if ledger_hdr is not None and cells and not set(''.join(cells)) <= set('-: '):
                if re.search(r'\d', raw):
                    ledger.append((no, cells))
                continue
        elif ledger_hdr is not None and raw.strip():
            ledger_hdr = None
    return parts, chapters, sections, appendices, cross, ledger


def check(path):
    issues = []
    parts, chapters, sections, appendices, cross, ledger = scan(path)

    # Z1 — three parts, canonical order and names
    if len(parts) != 3:
        issues.append((parts[0][0] if parts else 1, 'Z1',
                       f'expected 3 part dividers, found {len(parts)}'))
    for i, (no, label, text) in enumerate(parts[:3]):
        want_label, want_key = PART_ORDER[i]
        if label != want_label:
            issues.append((no, 'Z1', f'part {i + 1} is {label}, expected {want_label}'))
        if want_key not in text:
            issues.append((no, 'Z1', f'part {i + 1} heading must name the zone ({want_key}): {text!r}'))

    # zone of each chapter = the last part divider seen before it; chapters after
    # the cross-zone divider are cross-zone, not members of the last part.
    zone_of, part_lines = {}, [p[0] for p in parts]
    cross_line = cross[0][0] if cross else None
    for ch in chapters:
        if cross_line and ch['line'] > cross_line:
            zone_of[ch['num']] = None
            continue
        owners = [i for i, ln in enumerate(part_lines) if ln < ch['line']]
        if not owners:
            if ch['num'] != 0:
                issues.append((ch['line'], 'Z2',
                               f'chapter {ch["num"]} sits before the first part divider'))
            zone_of[ch['num']] = None
        else:
            zone_of[ch['num']] = min(owners[-1], 2) if len(part_lines) >= 3 else None

    # Z1b — parts must not float above a chapter-less region (order already checked)

    # Z2b — cross-zone divider placement
    if len(cross) > 1:
        issues.append((cross[1][0], 'Z5', f'expected at most 1 cross-zone divider, found {len(cross)}'))
    if cross and parts and cross[0][0] < parts[-1][0]:
        issues.append((cross[0][0], 'Z5', 'cross-zone divider must come after the EE part'))

    # Z3 — chapter numbering
    nums = [c['num'] for c in chapters]
    if not nums:
        issues.append((1, 'Z3', 'no chapters found'))
    else:
        if nums[0] != 0:
            issues.append((chapters[0]['line'], 'Z3', f'first chapter must be 0, found {nums[0]}'))
        for prev, cur, ch in zip(nums, nums[1:], chapters[1:]):
            if cur != prev + 1:
                issues.append((ch['line'], 'Z3',
                               f'chapter {cur} follows {prev} (expected {prev + 1})'))

    # Z3b — the cross-zone chapter must be the last one
    if cross and chapters:
        last_cross = cross[-1][0]
        after = [c for c in chapters if c['line'] > last_cross]
        if len(after) != 1:
            issues.append((last_cross, 'Z5',
                           f'cross-zone part must hold exactly 1 chapter, found {len(after)}'))

    # Z4 — sections numbered per chapter without gaps
    cur_ch, seen = None, {}
    for no, cno, sno, title in sections:
        if cur_ch is None or cno != cur_ch:
            cur_ch = cno
            seen = {}
        if cno not in nums:
            issues.append((no, 'Z4', f'section {cno}.{sno} has no chapter {cno}'))
        want = max(seen) + 1 if seen else 1
        if sno != want:
            issues.append((no, 'Z4', f'section {cno}.{sno} out of order (expected {cno}.{want})'))
        seen[sno] = 1

    # Z4b — every chapter has at least one section
    for ch in chapters:
        if ch['num'] not in {s[1] for s in sections}:
            issues.append((ch['line'], 'Z4', f'chapter {ch["num"]} has no numbered sections'))

    # Z5b — appendices after everything
    if appendices:
        last_chapter = max(c['line'] for c in chapters) if chapters else 0
        if appendices[0][0] < last_chapter:
            issues.append((appendices[0][0], 'Z6', 'appendix appears before the last chapter'))
        letters = [a[1] for a in appendices]
        if letters != sorted(letters):
            issues.append((appendices[0][0], 'Z6', f'appendices out of order: {letters}'))

    # Z7 — duplicate chapter titles
    seen_titles = {}
    for ch in chapters:
        key = re.sub(r'\s+', '', ch['title'])
        if key in seen_titles:
            issues.append((ch['line'], 'Z7', f'duplicate chapter title {ch["title"]!r}'))
        seen_titles[key] = 1

    # Z8 — ledger vs reality
    if not ledger:
        issues.append((1, 'Z8', 'no zone ledger table (区域 / 章节区间 / 章数) in 第 0 章'))
    else:
        actual = {}
        for z in range(3):
            got = sorted(n for n, i in zone_of.items() if i == z)
            actual[z] = (min(got), max(got), len(got)) if got else None
        if len(ledger) != 3:
            issues.append((ledger[0][0], 'Z8', f'ledger must have exactly 3 zone rows, found {len(ledger)}'))
        for i, (no, cells) in enumerate(ledger[:3]):
            key = ZONE_KEY[i]
            if key.lower() not in cells[0].lower():
                issues.append((no, 'Z8', f'ledger row {i + 1} must name {key}: {cells[0]!r}'))
            rng = re.search(r'(\d+)\s*[–\-~—]\s*(\d+)', cells[1]) if len(cells) > 1 else None
            if not rng:
                issues.append((no, 'Z8', f'ledger row {i + 1}: 章节区间 must be "lo–hi": {cells[1]!r}'))
                continue
            lo, hi = int(rng.group(1)), int(rng.group(2))
            if len(cells) > 2:
                cnt = re.fullmatch(r'(\d+)', cells[2].strip())
                if cnt and int(cnt.group(1)) != hi - lo + 1:
                    issues.append((no, 'Z8',
                                   f'ledger row {i + 1}: 章数 {cells[2]} != span {lo}–{hi}'))
            if actual[i] is None:
                issues.append((no, 'Z8', f'ledger claims {lo}–{hi} for {key} but that zone is empty'))
            elif actual[i][:2] != (lo, hi):
                issues.append((no, 'Z8',
                               f'ledger says {lo}–{hi} for {key}, actual {actual[i][0]}–{actual[i][1]}'))
    return issues


GOOD = '''# Book

## 第 0 章 · 导言

### 0.1 Ledger

| 区域 | 章节区间 | 章数 | 变更条目 | 先读理由 |
|---|---|---|---|---|
| 一 · Core（技术框架） | 1–2 | 2 | 5 | framework first |
| 二 · CE 应用 | 3–3 | 1 | 4 | business models |
| 三 · EE 应用 | 4–4 | 1 | 2 | module families |

# 第一部分 · 内核与技术框架（Core）

## 第 1 章 · Runtime

### 1.1 Floor

### 1.2 Packages

## 第 2 章 · ORM

### 2.1 read_group

# 第二部分 · CE 应用（Community addons）

## 第 3 章 · Stock

### 3.1 scrap

# 第三部分 · EE 应用（Enterprise modules）

## 第 4 章 · FSM

### 4.1 rename

# 跨区域 · 迁移作业

## 第 5 章 · Checklist

### 5.1 steps

## 附录 A · Provenance
'''

BAD_GAP = GOOD.replace('### 1.2 Packages', '### 1.3 Packages')
BAD_ORDER = GOOD.replace('### 2.1 read_group', '### 2.3 read_group')
BAD_PARTS = GOOD.replace('# 第二部分 · CE 应用（Community addons）', '# 第二部分 · 应用')
BAD_LEDGER = GOOD.replace('| 二 · CE 应用 | 3–3 | 1 |', '| 二 · CE 应用 | 3–4 | 1 |')
BAD_CHAPTER = GOOD.replace('## 第 4 章 · FSM', '## 第 6 章 · FSM')
BAD_SEC_CHAPTER = GOOD.replace('### 4.1 rename', '### 3.1 rename')


def self_test():
    import tempfile
    from pathlib import Path
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'book.md'
        p.write_text(GOOD, encoding='utf-8')
        got = check(p)
        if got:
            ok = False
            print('SELF-TEST FAIL (good sample rejected):')
            for i in got:
                print('   ', i)
        else:
            print('self-test: good sample -> 0 violations')
        cases = [('gap', BAD_GAP, 'Z4'), ('order', BAD_ORDER, 'Z4'),
                 ('part-name', BAD_PARTS, 'Z1'), ('ledger', BAD_LEDGER, 'Z8'),
                 ('chapter-num', BAD_CHAPTER, 'Z3'), ('sec-chapter', BAD_SEC_CHAPTER, 'Z4')]
        for name, text, want in cases:
            p.write_text(text, encoding='utf-8')
            got = check(p)
            kinds = {i[1] for i in got}
            if want not in kinds:
                ok = False
                print(f'SELF-TEST FAIL ({name}): expected {want}, got {sorted(kinds) or "none"}')
            else:
                print(f'self-test: {name} -> {want} caught')
    print('SELF-TEST', 'OK' if ok else 'FAILED')
    return 0 if ok else 1


def main():
    args = [a for a in sys.argv[1:] if a != '--quiet']
    if '--self-test' in sys.argv:
        return self_test()
    if not args:
        print(__doc__)
        return 2
    bad = 0
    for path in args:
        issues = check(path)
        print(f'== {path}: {len(issues)} zone violation(s)')
        for no, kind, txt in issues:
            print(f'   L{no:<5} {kind}: {txt}')
        bad += len(issues)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
