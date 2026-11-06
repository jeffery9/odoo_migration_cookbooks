#!/usr/bin/env python3
"""Odoo migration router — version-pair parser and hop planner.

Given a migration spec (e.g. "14->16", "upgrade from 16 to 17", "migrate 14.0 to 20.0"),
this script:

  1. Parses the source and target *major* Odoo versions.
  2. Validates the request (range 5..20, upgrade-only, both present).
  3. Decomposes a multi-hop upgrade into sequential single-version hops
     (14->16 => 14->15, 15->16).
  4. Maps every hop to its concrete skill folder
     `odoo-migration/odoo-{X}-to-{Y}-migration` and verifies the folder (and its
     SKILL.md) actually exists.

Exit code 0  => a valid plan was produced.
Exit code 1  => invalid request (out of range / downgrade / missing pair).
Exit code 2  => valid plan but at least one concrete skill folder is missing.

Output is a compact, machine-readable plan (one JSON object per line) plus a
human-readable summary on stderr.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# Covered range — keep in sync with the cookbook matrix (5.0 .. 20.0).
MIN_VER = 5
MAX_VER = 20

# Locate the workspace root (the folder that contains odoo-migration/).
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent  # odoo-migration/scripts -> workspace root


def skill_root() -> Path:
    """Folder that holds the per-version skill folders."""
    return ROOT / "odoo-migration"


def parse_versions(spec: str) -> tuple[int, int] | None:
    """Extract (source, target) major versions from a free-form spec.

    Accepts forms like:
      "14 to 15", "14.0 -> 15.0", "14→16", "migrate from 14 to 20",
      "upgrade 16 to 17", "16->17".
    Returns None if fewer than two distinct integers are found.
    """
    # Split on common directional tokens so "14 to 15" yields ["14", "15"].
    parts = re.split(
        r"\s*(?:→|->|➜|to|升级到|迁移到|升级至|迁移至|upgrade to|migrate to|->)\s*",
        spec,
        flags=re.IGNORECASE,
    )
    nums: list[int] = []
    for p in parts:
        m = re.search(r"\b(\d{1,2})(?:\.0)?\b", p)
        if m:
            nums.append(int(m.group(1)))
    if len(nums) >= 2:
        # If more than two were found, take the first and the last (endpoints).
        return nums[0], nums[-1]
    return None


def plan_hops(src: int, tgt: int) -> list[tuple[int, int]]:
    """Decompose src->tgt into consecutive single-version hops."""
    return [(v, v + 1) for v in range(src, tgt)]


def folder_for(a: int, b: int) -> Path:
    return skill_root() / f"odoo-{a}-to-{b}-migration"


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        sys.stderr.write(
            "usage: route.py <spec>   e.g. route.py '14->16'\n"
            "        route.py --from 14 --to 16\n"
        )
        return 1

    spec = argv[1]
    if spec in ("--from", "-f"):
        # route.py --from 14 --to 16
        i = 2
        src = tgt = None
        while i < len(argv):
            if argv[i] in ("--from", "-f"):
                src = int(re.search(r"\d+", argv[i + 1]).group())
            elif argv[i] in ("--to", "-t"):
                tgt = int(re.search(r"\d+", argv[i + 1]).group())
            i += 2
        if src is None or tgt is None:
            sys.stderr.write("error: --from/--to require a version\n")
            return 1
    else:
        parsed = parse_versions(spec)
        if parsed is None:
            sys.stderr.write(
                f"error: could not parse two version numbers from: {spec!r}\n"
            )
            return 1
        src, tgt = parsed

    # ---- validation -------------------------------------------------------
    if not (MIN_VER <= src <= MAX_VER):
        sys.stderr.write(
            f"error: source version {src} out of covered range [{MIN_VER}..{MAX_VER}]\n"
        )
        return 1
    if not (MIN_VER <= tgt <= MAX_VER):
        sys.stderr.write(
            f"error: target version {tgt} out of covered range [{MIN_VER}..{MAX_VER}]\n"
        )
        return 1
    if tgt == src:
        sys.stderr.write("error: source and target are identical (no migration needed)\n")
        return 1
    if tgt < src:
        sys.stderr.write(
            f"error: downgrade {src}->{tgt} is not supported "
            "(these skills cover upgrades only)\n"
        )
        return 1

    hops = plan_hops(src, tgt)
    sys.stderr.write(
        f"plan: {src}.0 -> {tgt}.0  ({len(hops)} hop{'s' if len(hops)!=1 else ''})\n"
    )

    missing = False
    for a, b in hops:
        folder = folder_for(a, b)
        skill = folder / "SKILL.md"
        exists = folder.is_dir() and skill.is_file()
        if not exists:
            missing = True
        sys.stderr.write(
            f"  hop {a}->{b}: {folder.name}/  "
            f"skill={('odoo-%d-to-%d-migration' % (a, b))}  "
            f"[{'OK' if exists else 'MISSING'}]\n"
        )
        print(
            json.dumps(
                {
                    "from": a,
                    "to": b,
                    "folder": folder.name,
                    "skill_name": f"odoo-{a}-to-{b}-migration",
                    "skill_path": str(skill.relative_to(ROOT)),
                    "exists": exists,
                },
                ensure_ascii=False,
            )
        )

    return 2 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
