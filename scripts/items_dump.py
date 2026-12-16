"""Dump item bases and modifier tiers from the poe2brain gamedata DB (read-only).

Usage:
  python -I scripts/items_dump.py bases <class-substr> [max-level]
  python -I scripts/items_dump.py mods <base-group-substr> [min-tier] [max-level]
  python -I scripts/items_dump.py uniques <substr>
  python -I scripts/items_dump.py find <stat-substr> [class-substr]
"""
import json
import sqlite3
import sys

DB = "file:F:/JAVA/POE2/poe2brain/data/poe2.sqlite?mode=ro"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def connect():
    return sqlite3.connect(DB, uri=True)


def bases(sub, max_level=100):
    con = connect()
    for name, cls, lvl, pre, suf, tags, imp, props in con.execute(
        "select name,item_class,drop_level,max_prefixes,max_suffixes,tags_json,implicits_json,"
        "properties_json from base_items where is_live_poe2=1 and item_class like ? "
        "and drop_level<=? order by drop_level,name", ("%" + sub + "%", int(max_level))
    ):
        p = json.loads(props or "{}")
        slim = {k: v for k, v in p.items() if k not in ("dds_file",)}
        print(f"[{cls}] {name} ilvl{lvl} pre{pre}/suf{suf} {json.dumps(slim, ensure_ascii=False)} "
              f"imp={imp}")


def mods(sub, min_tier="1", max_level=100):
    con = connect()
    rows = con.execute(
        "select base_group_slug,mod_type,affix_name,display_tier,required_level,stat_text,weight,"
        "is_alloy,boss_tag from mod_tiers where base_group_slug like ? and display_tier<=? "
        "and required_level<=? order by mod_type,family_id,display_tier",
        ("%" + sub + "%", int(min_tier), int(max_level)),
    ).fetchall()
    last = None
    for slug, side, name, tier, lvl, text, w, alloy, boss in rows:
        key = (side, name)
        if key != last:
            print(f"\n== [{side}] {name}")
            last = key
        print(f"  T{tier} ilvl{lvl:<3} w={w} {text}")


def uniques(sub):
    con = connect()
    for name, base, cat, lvl, imp, exp, src in con.execute(
        "select name,base_type,slot_category,req_level,implicits_json,explicits_json,drop_source "
        "from uniques where is_live_poe2=1 and (name like ? or base_type like ? or slot_category like ?) "
        "order by req_level,name", ("%" + sub + "%",) * 3
    ):
        print(f"## {name} | {base} | {cat} | lvl {lvl} | {src}")
        for m in json.loads(imp or "[]"):
            print("   (implicit)", m)
        for m in json.loads(exp or "[]"):
            print("   ", m)


def find(sub, cls=""):
    con = connect()
    seen = set()
    for slug, side, name, tier, lvl, text in con.execute(
        "select base_group_slug,mod_type,affix_name,display_tier,required_level,stat_text from mod_tiers "
        "where stat_text like ? and display_tier<=2 order by base_group_slug,mod_type,required_level",
        ("%" + sub + "%",)
    ):
        if cls and cls.lower() not in slug.lower():
            continue
        key = (slug, side, name)
        if key in seen:
            continue
        seen.add(key)
        print(f"{slug:<34} [{side}] {name} T{tier} ilvl{lvl} :: {text}")


if __name__ == "__main__":
    mode = sys.argv[1]
    a = sys.argv[2:]
    if mode == "bases":
        bases(a[0], a[1] if len(a) > 1 else 100)
    elif mode == "mods":
        mods(a[0], a[1] if len(a) > 1 else "3", a[2] if len(a) > 2 else 100)
    elif mode == "uniques":
        uniques(a[0])
    elif mode == "find":
        find(a[0], a[1] if len(a) > 1 else "")
