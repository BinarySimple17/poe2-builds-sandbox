"""Assemble or verify the portable `poe2-toolkit/` folder.

Canonical script and skill sources live in `scripts/` and `.zcode/skills/`.
This script copies the allowlisted files into `poe2-toolkit/` so the folder can
be copied elsewhere as a standalone toolkit. Personal reports, snapshots,
archives, `.env`, cache and `poe2brain/` are never included.

Usage:
  python -I scripts/export_toolkit.py          # sync allowlisted files
  python -I scripts/export_toolkit.py --check  # verify copies are up to date
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLKIT = ROOT / "poe2-toolkit"

ALLOWLIST = {
    "scripts/poe2_config.py": "scripts/poe2_config.py",
    "scripts/poe2_doctor.py": "scripts/poe2_doctor.py",
    "scripts/ninja_sync.py": "scripts/ninja_sync.py",
    "scripts/gear_upgrade.py": "scripts/gear_upgrade.py",
    "scripts/stash_price_eval.py": "scripts/stash_price_eval.py",
    "scripts/trade_find.py": "scripts/trade_find.py",
    "scripts/sniper_lib.py": "scripts/sniper_lib.py",
    "scripts/sniper_stages.py": "scripts/sniper_stages.py",
    "scripts/sniper_ref.py": "scripts/sniper_ref.py",
    ".zcode/skills/poe2-character-audit/SKILL.md": "skills/poe2-character-audit/SKILL.md",
    ".zcode/skills/poe2-gear-upgrade/SKILL.md": "skills/poe2-gear-upgrade/SKILL.md",
    ".zcode/skills/poe2-stash-eval/SKILL.md": "skills/poe2-stash-eval/SKILL.md",
    ".env.example": ".env.example",
    "examples/item_example.txt": "examples/item_example.txt",
    "examples/items_template.py": "examples/items_template.py",
}

MANUAL_FILES = (
    "README.md",
    ".gitignore",
)


def sync() -> list[str]:
    changed = []
    for src_rel, dst_rel in ALLOWLIST.items():
        src = ROOT / src_rel
        if not src.is_file():
            raise SystemExit(f"missing canonical source: {src}")
        dst = TOOLKIT / dst_rel
        data = src.read_bytes()
        if dst.is_file() and dst.read_bytes() == data:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        changed.append(dst_rel)
    return changed


def check() -> list[str]:
    problems = []
    for src_rel, dst_rel in ALLOWLIST.items():
        src = ROOT / src_rel
        dst = TOOLKIT / dst_rel
        if not src.is_file():
            problems.append(f"MISSING SOURCE {src_rel}")
        elif not dst.is_file():
            problems.append(f"MISSING COPY {dst_rel}")
        elif src.read_bytes() != dst.read_bytes():
            problems.append(f"DIFF {dst_rel} (re-run export_toolkit.py)")
    for rel in MANUAL_FILES:
        if not (TOOLKIT / rel).is_file():
            problems.append(f"MISSING TOOLKIT FILE {rel}")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="verify copies without writing")
    args = ap.parse_args()

    if args.check:
        problems = check()
        if problems:
            for p in problems:
                print(p)
            print(f"toolkit check failed: {len(problems)} problem(s)")
            return 1
        print(f"toolkit check ok: {len(ALLOWLIST)} synced files match sources")
        return 0

    changed = sync()
    if changed:
        print("updated:")
        for rel in changed:
            print("  " + rel)
    else:
        print("toolkit already up to date")
    missing = [rel for rel in MANUAL_FILES if not (TOOLKIT / rel).is_file()]
    if missing:
        print("warning: missing manual toolkit files: " + ", ".join(missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
