"""Print mechanics_facts / keywords / patch deltas from the poe2brain gamedata DB.

Usage:
  python -I scripts/facts_dump.py list [substr]          # slugs + titles
  python -I scripts/facts_dump.py fact <slug> [slug...]  # full rule text
  python -I scripts/facts_dump.py kw <substr>            # keyword definitions
  python -I scripts/facts_dump.py delta <substr>         # patch 1.0 deltas by name
"""
import sqlite3
import sys

DB = "file:F:/JAVA/POE2/poe2brain/data/poe2.sqlite?mode=ro"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def connect():
    return sqlite3.connect(DB, uri=True)


def main():
    mode = sys.argv[1]
    args = sys.argv[2:]
    con = connect()
    if mode == "list":
        sub = (args[0] if args else "").lower()
        for slug, title, cat, prelim in con.execute(
            "select slug,title,category,preliminary from mechanics_facts order by category,slug"
        ):
            if sub in (slug + " " + title).lower():
                print(f"{cat:<14} {'PRELIM ' if prelim else ''}{slug} | {title}")
    elif mode == "fact":
        for slug in args:
            r = con.execute(
                "select slug,title,poe2_live_rule,formula_expr,pob2_calc_status,preliminary,"
                "poe1_or_stale_trap,changed_in_patch from mechanics_facts where slug=?", (slug,)
            ).fetchone()
            if not r:
                print("NOT FOUND", slug)
                continue
            print(f"### {r[0]} | {r[1]} | pob2={r[4]} prelim={r[5]} changed={r[7]}")
            print(r[2])
            if r[3]:
                print("FORMULA:", r[3])
            print("TRAP:", r[6])
            print()
    elif mode == "kw":
        sub = args[0].lower()
        for term, cat, rule in con.execute(
            "select term,category,definition_clean from keywords order by term"
        ):
            if sub in term.lower():
                print(f"### {term} [{cat}]\n{rule}\n")
    elif mode == "delta":
        sub = args[0].lower()
        for name, kind, ch, summ, det in con.execute(
            "select name,entity_type,change_type,summary,details_json from patch_1_0_deltas "
            "order by entity_type,name"
        ):
            if sub in (name + " " + summ).lower():
                print(f"### [{kind}/{ch}] {name}: {summ}\n{det[:900]}\n")


if __name__ == "__main__":
    main()
