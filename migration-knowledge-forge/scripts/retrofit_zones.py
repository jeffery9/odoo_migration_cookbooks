#!/usr/bin/env python3
"""Retrofit a topic-ordered cookbook into the Core / CE / EE zoned structure.

The mechanical half of references/cookbook-zoning.md §10: renumber chapters and
sections, remap every cross-reference, insert the three part dividers. Facts are
never touched — only order, numbering and pointers.

The layout file describes where each old chapter/section goes:

    {
      "parts": [
        {"head": "# 第一部分 · 内核与技术框架（Core）",
         "lead": "> **本部分收录**：…",
         "chapters": [
           {"num": 1, "title": "框架与运行时",
            "src": [[1, [1, 2, 3, 4, 5]]]},
           {"num": 7, "title": "`base` 与 `mail` 的框架数据模型",
            "intro": "…",
            "src": [[8, [4]], [9, [3]]]}
         ]}
      ],
      "cross": {"head": "# 跨区域 · 迁移作业", "lead": "> …",
                "chapter": {"num": 14, "title": "…", "src": [[13, [1, 2, 3]]]}},
      "zero_insert": {"before": 3, "title": "…", "text": "…"},
      "zero_shift": {"3": 4, "4": 5, "5": 6, "6": 7}
    }

`src` entries are `[old_chapter, [old_section, …]]`; a chapter may draw sections
from several old chapters, which is how `base`/`mail` rows get lifted out of
business chapters into Core.

Reference remapping runs on the **old** text before any new text is inserted, so a
`§7.2` written today and a `§7.2` created by the layout cannot be confused.
Patterns handled: `§N.M`, `§N`, `第 N.M 节`, `第 N.M`, `第 N 章`.

Usage:
  python3 retrofit_zones.py --layout layout.json --book BOOK.md [--dry-run]
"""
import argparse
import json
import re
import sys

H2_CH = re.compile(r'^##\s+第\s*(\d+)\s*章\s*[·:：—–-]\s*(.*)$')
H2_AP = re.compile(r'^##\s+附录\s*([A-Z])')
SEC = re.compile(r'^###\s*(\d+)\.(\d+)')
FENCE = re.compile(r'^\s*(```|~~~)')
DASH = re.compile(r'^---\s*$')

REF = re.compile(
    r'§\s*(?P<sa>\d+)\.(?P<sb>\d+)'
    r'|§\s*(?P<bare>\d+)(?![\d.])'
    r'|第\s*(?P<ca>\d+)\.(?P<cb>\d+)\s*(?P<jie>节?)'
    r'|第\s*(?P<chap>\d+)\s*章'
)


def fenced_mask(lines):
    out, inside = [], False
    for line in lines:
        if FENCE.match(line):
            out.append(True)
            inside = not inside
            continue
        out.append(inside)
    return out


def split_book(text):
    lines = text.splitlines()
    mask = fenced_mask(lines)
    heads = []
    for i, line in enumerate(lines):
        if mask[i]:
            continue
        m = H2_CH.match(line)
        if m:
            heads.append((i, 'ch', int(m.group(1)), m.group(2).strip()))
            continue
        m = H2_AP.match(line)
        if m:
            heads.append((i, 'apx', m.group(1), line.strip()))
    if not heads:
        raise SystemExit('no `## 第 N 章` headings found — already zoned?')
    preamble = '\n'.join(lines[:heads[0][0]]).rstrip()
    blocks = []
    for k, (i, kind, key, title) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        body = lines[i + 1:end]
        while body and not body[-1].strip():
            body.pop()
        while body and DASH.match(body[-1]):
            body.pop()
            while body and not body[-1].strip():
                body.pop()
        blocks.append((kind, key, title, body))
    return preamble, blocks


def split_sections(body):
    lead, secs, cur, buf, inside = [], {}, None, [], False
    for line in body:
        if FENCE.match(line):
            inside = not inside
        m = None if inside else SEC.match(line)
        if m:
            if cur is not None:
                secs[cur] = '\n'.join(buf).rstrip()
            cur, buf = int(m.group(2)), [line]
            continue
        (lead if cur is None else buf).append(line)
    if cur is not None:
        secs[cur] = '\n'.join(buf).rstrip()
    return {'lead': '\n'.join(lead).strip(), 'secs': secs}


def plan(layout, blocks):
    chapters = {b[1]: b for b in blocks if b[0] == 'ch'}
    groups = [(p['head'], p['lead'], p['chapters']) for p in layout['parts']]
    if layout.get('cross'):
        c = layout['cross']
        groups.append((c['head'], c['lead'], [c['chapter']]))
    sec_map, owners, order = {}, {}, []
    for head, lead, chs in groups:
        built = []
        for spec in chs:
            k = 0
            for old_ch, secs in spec['src']:
                if spec['num'] == 0:
                    continue
                for s in secs:
                    k += 1
                    sec_map[(int(old_ch), int(s))] = (spec['num'], k)
                    owners.setdefault(int(old_ch), []).append(spec['num'])
            built.append(spec)
        order.append((head, lead, built))
    chap_map = {}
    for old_ch, new_chs in owners.items():
        if len(set(new_chs)) == 1:
            chap_map[old_ch] = new_chs[0]
        else:
            weight = {}
            for (oc, _s), (nc, _k) in sec_map.items():
                if oc == old_ch:
                    weight[nc] = weight.get(nc, 0) + 1
            chap_map[old_ch] = max(weight.items(), key=lambda x: (x[1], -x[0]))[0]
    return chapters, sec_map, chap_map, order


def make_remapper(sec_map, chap_map, zero_shift):
    def sub(m):
        if m.group('sa') is not None:
            a, b = int(m.group('sa')), int(m.group('sb'))
            if a == 0:
                nb = zero_shift.get(b, b)
                return m.group(0) if nb == b else f'§0.{nb}'
            hit = sec_map.get((a, b))
            return m.group(0) if not hit else f'§{hit[0]}.{hit[1]}'
        if m.group('bare') is not None:
            a = int(m.group('bare'))
            hit = chap_map.get(a) if a else None
            return m.group(0) if not hit else f'§{hit}'
        if m.group('ca') is not None:
            a, b, jie = int(m.group('ca')), int(m.group('cb')), m.group('jie')
            if a == 0:
                nb = zero_shift.get(b, b)
                return m.group(0) if nb == b else f'第 0.{nb}{jie}'
            hit = sec_map.get((a, b))
            return m.group(0) if not hit else f'第 {hit[0]}.{hit[1]}' + (' 节' if jie else '')
        a = int(m.group('chap'))
        hit = chap_map.get(a) if a else None
        return m.group(0) if not hit else f'第 {hit} 章'
    return lambda text: REF.sub(sub, text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--layout', required=True)
    ap.add_argument('--book', required=True)
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    layout = json.load(open(args.layout, encoding='utf-8'))
    text = open(args.book, encoding='utf-8').read()
    preamble, blocks = split_book(text)
    chapters, sec_map, chap_map, order = plan(layout, blocks)
    zero_shift = {int(k): int(v) for k, v in (layout.get('zero_shift') or {}).items()}
    remap = make_remapper(sec_map, chap_map, zero_shift)
    zi = layout.get('zero_insert') or {}

    pieces = [remap(preamble), '']
    zblk = blocks[0]  # first chapter block is the intro (becomes 第 0 章)
    zbody = split_sections(zblk[3])
    pieces.append(f'## 第 0 章 · {zblk[2]}')
    pieces.append('')
    if zbody['lead']:
        pieces += [remap(zbody['lead']), '']
    k = 0
    for s in sorted(zbody['secs']):
        if zi and zi.get('before') == s:
            k += 1
            pieces += [f'### 0.{k} {zi["title"]}', '', zi['text'].strip(), '']
        k += 1
        pieces += [remap(SEC.sub(f'### 0.{k}', zbody['secs'][s], count=1)), '']

    for head, lead, built in order:
        pieces += ['---', '', head, '', lead, '', '---', '']
        for spec in built:
            body, kk, lead_done = [], 0, False
            if spec.get('intro'):
                body.append(spec['intro'])
                lead_done = True
            for old_ch, secs in spec['src']:
                src = split_sections(chapters[old_ch][3])
                if not lead_done and src['lead']:
                    body.append(remap(src['lead']))
                    lead_done = True
                for s in secs:
                    kk += 1
                    body.append(remap(SEC.sub(f'### {spec["num"]}.{kk}',
                                              src['secs'][s], count=1)))
            pieces += [f'## 第 {spec["num"]} 章 · {spec["title"]}', '']
            for chunk in body:
                pieces += chunk.splitlines() + ['']
            pieces += ['---', '']

    for kind, key, title, body in blocks:
        if kind != 'apx':
            continue
        pieces += [title, '']
        pieces += [remap(line) for line in body]
        pieces += ['']

    out, blank = [], 0
    for line in pieces:
        if not line.strip():
            blank += 1
            continue
        if blank and out:
            out.append('')
        blank = 0
        out.append(line)
    while out and DASH.match(out[-1]):
        out.pop()
    new = '\n'.join(out).rstrip() + '\n'

    if args.dry_run:
        sys.stdout.write(new)
        return 0
    open(args.book, 'w', encoding='utf-8').write(new)
    print(f'== {args.book}: rezoned')
    for old, nc in sorted(chap_map.items()):
        print(f'   旧第 {old} 章 -> 新第 {nc} 章')
    return 0


if __name__ == '__main__':
    sys.exit(main())
