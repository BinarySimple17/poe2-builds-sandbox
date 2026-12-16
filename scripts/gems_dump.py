"""Dump gem tables from the poe2brain gamedata DB (read-only).

Usage: python -I scripts/gems_dump.py <mode> [filter]
  modes: tiers | bow | supports <substr,...> | gem <name> | skills <level-max>
"""
import json
import sqlite3
import sys

DB = "file:F:/JAVA/POE2/poe2brain/data/poe2.sqlite?mode=ro"


def connect():
    return sqlite3.connect(DB, uri=True)


def row_to_gem(row):
    keys = [
        "id", "name", "gem_kind", "support_tier", "uncut_gem_tier", "required_level",
        "req_str", "req_dex", "req_int", "max_copies", "tags", "color", "description",
        "quality", "alt_quality",
    ]
    return dict(zip(keys, row))


def fetch_gems(where="1=1"):
    con = connect()
    q = (
        "select id,name,gem_kind,support_tier,uncut_gem_tier,required_level,"
        "req_str,req_dex,req_int,max_copies_per_char,tags_json,color,description,"
        "quality_stats_json,alt_quality_stats_json from gems where is_live_poe2=1 and "
        + where + " order by required_level,name"
    )
    return [row_to_gem(r) for r in con.execute(q)]


def mode_tiers():
    con = connect()
    rows = con.execute(
        "select gem_kind,uncut_gem_tier,support_tier,min(required_level),"
        "max(required_level),count(*) from gems where is_live_poe2=1 "
        "group by 1,2,3 order by 1,2,3"
    ).fetchall()
    for r in rows:
        print(r)


def mode_bow():
    con = connect()
    ids = [r[0] for r in con.execute(
        "select skill_id from skill_mechanics where skill_types_json like '%\"Bow\"%'")]
    gems = fetch_gems("gem_kind in ('active','spirit','meta')")
    for g in gems:
        sm = con.execute(
            "select skill_types_json,level_scaling_json,mana_cost_l1,cast_time,cooldown"
            " from skill_mechanics where name=? ", (g["name"],)).fetchone()
        if not sm or '"Bow"' not in sm[0]:
            continue
        print(f"{g['name']:<26} {g['gem_kind']:<7} tier={g['uncut_gem_tier']} lvl={g['required_level']}"
              f" | {g['description'][:200]}")


def mode_supports(filter_str):
    where = "gem_kind in ('support')"
    gems = fetch_gems(where)
    subs = [s.strip().lower() for s in filter_str.split(",")] if filter_str else []
    for g in gems:
        text = (g["name"] + " " + (g["description"] or "") + " " + g["tags"]).lower()
        if subs and not any(s in text for s in subs):
            continue
        print(f"{g['name']:<30} t{g['support_tier']} lvl={g['required_level']:<3} "
              f"{(g['description'] or '')[:170]}")


def mode_gem(name):
    con = connect()
    for r in con.execute(
        "select id,name,gem_kind,support_tier,uncut_gem_tier,required_level,req_str,"
        "req_dex,req_int,max_copies_per_char,tags_json,color,description,"
        "quality_stats_json,alt_quality_stats_json,recommended_supports_json from gems "
        "where is_live_poe2=1 and lower(name)=lower(?)", (name,)
    ):
        print(json.dumps(r, ensure_ascii=False, indent=1))
    for r in con.execute(
        "select skill_id,cast_time,crit_chance,mana_cost_l1,mana_cost_l20,cooldown,"
        "skill_types_json,stat_sets_json,level_scaling_json from skill_mechanics "
        "where lower(name)=lower(?)", (name,)
    ):
        print("SKILL", r[0], "cast", r[1], "crit", r[2], "mana", r[3], "->", r[4], "cd", r[5])
        print("types", r[6])
        print("stat_sets", r[7][:3000])
        ls = json.loads(r[8] or "[]")
        for lv in ls:
            if lv.get("gem_level") not in (1, 3, 5, 8, 10, 13, 15, 18, 20):
                continue
            keep = {k: v for k, v in lv.items() if v not in (None, {}, []) and k not in
                    ("req_str", "req_int", "spirit_cost", "crit_chance", "cooldown")}
            print("  ", json.dumps(keep, ensure_ascii=False))


def mode_skills(level_max):
    gems = fetch_gems("gem_kind in ('active','spirit','meta') and required_level<=%s" % int(level_max))
    for g in gems:
        print(f"{g['required_level']:<3} {g['uncut_gem_tier']!s:<4} {g['gem_kind']:<7} {g['name']:<28} "
              f"[{g['tags'].replace('grants_active_skill,','')}]")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "tiers"
    arg = sys.argv[2] if len(sys.argv) > 2 else ""
    {"tiers": mode_tiers, "bow": mode_bow, "supports": lambda: mode_supports(arg),
     "gem": lambda: mode_gem(arg), "skills": lambda: mode_skills(arg)}[mode]()
