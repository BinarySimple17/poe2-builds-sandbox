"""Compact affix table (one line per tier) from the poe2brain gamedata DB.

Usage:
  python -I scripts/affix_table.py <group,group,...> [max-level] [max-tier] [--pool normal] [--stat "substr"]
Groups are matched exactly (e.g. Bows, Quivers, Gloves_dex, Rings, Amulets).
"""
import sqlite3
import sys

DB = "file:F:/JAVA/POE2/poe2brain/data/poe2.sqlite?mode=ro"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main():
    a = [x for x in sys.argv[1:]]
    pool = None
    stat_sub = None
    if "--pool" in a:
        i = a.index("--pool")
        pool = a[i + 1]
        del a[i:i + 2]
    if "--stat" in a:
        i = a.index("--stat")
        stat_sub = a[i + 1].lower()
        del a[i:i + 2]
    groups = a[0].split(",")
    max_level = int(a[1]) if len(a) > 1 else 100
    max_tier = int(a[2]) if len(a) > 2 else 9
    con = sqlite3.connect(DB, uri=True)
    q = (
        "select mod_type,affix_name,display_tier,required_level,stat_text,family_id,base_group_slug "
        "from mod_tiers where base_group_slug in (%s) and display_tier<=? and required_level<=? %s "
        "order by mod_type,affix_name,display_tier" % (",".join("?" * len(groups)),
                                                      "and source_pool=? " if pool else "")
    )
    params = tuple(groups) + (max_tier, max_level) + ((pool,) if pool else ())
    last = None
    for side, name, tier, lvl, text, fam, slug in con.execute(q, params):
        if stat_sub and stat_sub not in text.lower():
            continue
        key = (side, name, fam, slug)
        if key != last:
            print(f"[{side[:3]}] {name} ({slug})")
            last = key
        print(f"     T{tier} ilvl{lvl:<3} {text}")


if __name__ == "__main__":
    main()
