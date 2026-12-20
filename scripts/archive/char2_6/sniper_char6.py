"""Measure updated imported character (slot ninja_char6, level 32, Deadeye) and diff vs ninja_char5.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/archive/char2_6/sniper_char6.py
"""
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402

SLOT = "ninja_char6"


def brief(tag, s):
    L.log(f"{tag:<22} dps={round(s['total_dps'] or 0):>6,} ehp={round(s['total_ehp'] or 0):>5,} "
          f"life={round(s['life'] or 0):>4} es={round(s['energy_shield'] or 0):>3} res={round(s['fire_resist'])}/"
          f"{round(s['cold_resist'])}/{round(s['lightning_resist'])}/{round(s['chaos_resist'])} "
          f"ev%={round(s['evade_chance'] or 0)} attrs_ok={s['attributes_met']} "
          f"str/dex/int={s['str_total']}/{s['dex_total']}/{s['int_total']} "
          f"req={s['req_str']}/{s['req_dex']}/{s['req_int']} cost={s['mana_cost']} "
          f"aps={round(s['attack_cast_speed'] or 0,2)} crit={round(s['crit_chance'] or 0,2)} "
          f"mana/s={round(s['mana_net_sustain'] or 0,2)} spirit={s['spirit_total']}/{s['spirit_reserved']} "
          f"nodes={s['allocated_nodes']} ms={s.get('movement_speed_mod')}")


def main():
    xml = open("F:/JAVA/POE2/reports/ninja_char6.xml", encoding="utf-8").read()
    svc = L.service()
    cfg = S.stage_config(32)
    cfg.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
                "resistancePenalty": -20})
    st = L.load(svc, SLOT, xml)
    svc.set_config(cfg, slot=SLOT)
    L.save_slot(svc, SLOT)
    base = L.summary(svc.get_stats(slot=SLOT))
    L.log("level", st.level)
    brief("char6 lvl32", base)
    L.log("main_skill", base["main_skill"], "groups:", base["skill_groups"])
    for k in ("mana_cost", "mana_net_sustain", "mana_sustainable", "attack_cast_speed", "crit_chance",
              "crit_multiplier", "spirit_total", "spirit_reserved"):
        L.log("  ", k, base.get(k))
    raw = svc.bridge.call("get_build_summary", {"slot": SLOT, "includeItemRaw": False})
    L.log("-- groups:")
    for g in (raw.get("skills") or {}).get("socketGroups") or []:
        L.log(f"   g{g['index']} {g['mainActiveSkillName']}: {[(x['name'], x.get('level')) for x in g['gems']]}")
    # node diff vs char5
    def nodes(path):
        sp = ET.parse(path).getroot().find("Tree").find("Spec")
        return [x for x in (sp.get("nodes") or "").split(",") if x]
    a, b = nodes("F:/JAVA/POE2/reports/ninja_char5.xml"), nodes("F:/JAVA/POE2/reports/ninja_char6.xml")
    L.log("nodes +", len(b) - len(a), "removed", sorted(set(a) - set(b), key=int))
    con = L.db()
    for nid in sorted(set(b) - set(a), key=int):
        row = con.execute("select name,node_type,is_ascendancy,ascendancy_name,stats_json from passive_nodes "
                          "where node_id=?", (nid,)).fetchone()
        L.log("  +", nid, row)
    aud = svc.audit_build(slot=SLOT).model_dump(mode="json")
    L.log("audit:", {k: aud.get(k) for k in ("dps_inflation_pct", "unparsed_modifiers", "warnings")})
    # item diff vs char5 by Unique ID / id
    def items(path):
        root = ET.parse(path).getroot()
        out = {}
        for it in root.find("Items").findall("Item"):
            lines = (it.text or "").strip().splitlines()
            out[it.get("id")] = (lines[1] if len(lines) > 1 else "?", "\n".join(lines))
        return out
    ia, ib = items("F:/JAVA/POE2/reports/ninja_char5.xml"), items("F:/JAVA/POE2/reports/ninja_char6.xml")
    for k in sorted(set(ib), key=int):
        if ia.get(k) != ib.get(k):
            L.log(f"item diff id={k}: old={ia.get(k)[0] if k in ia else None} new={ib[k][0]}")
            L.log(ib[k][1][:600])
    L.dump_json({"base": base, "config": cfg}, "sniper_char6.json")


if __name__ == "__main__":
    main()
