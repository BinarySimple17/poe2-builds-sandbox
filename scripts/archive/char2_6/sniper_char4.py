"""Measure updated imported character (slot ninja_char4, level 24) and diff against ninja_char3.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/archive/char2_6/sniper_char4.py
"""
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402

SLOT = "ninja_char4"
PREV = "ninja_char3"


def brief(tag, s):
    L.log(f"{tag:<24} dps={round(s['total_dps'] or 0):>7,} ehp={round(s['total_ehp'] or 0):>6,} "
          f"life={round(s['life'] or 0):>4} es={round(s['energy_shield'] or 0):>3} res={round(s['fire_resist'])}/"
          f"{round(s['cold_resist'])}/{round(s['lightning_resist'])}/{round(s['chaos_resist'])} "
          f"ev%={round(s['evade_chance'] or 0)} attrs_ok={s['attributes_met']} "
          f"str/dex/int={s['str_total']}/{s['dex_total']}/{s['int_total']} "
          f"req={s['req_str']}/{s['req_dex']}/{s['req_int']} cost={s['mana_cost']} "
          f"aps={round(s['attack_cast_speed'] or 0,2)} mana/s={round(s['mana_net_sustain'] or 0,2)} "
          f"spirit={s['spirit_total']}/{s['spirit_reserved']} nodes={s['allocated_nodes']}")


def nodes_of(path):
    r = ET.parse(path).getroot()
    spec = r.find("Tree").find("Spec")
    return [x for x in (spec.get("nodes") or "").split(",") if x], r


def main():
    xml = open("F:/JAVA/POE2/reports/ninja_char4.xml", encoding="utf-8").read()
    svc = L.service()
    cfg = S.stage_config(24)
    cfg.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False})
    st = L.load(svc, SLOT, xml)
    svc.set_config(cfg, slot=SLOT)
    base = L.summary(svc.get_stats(slot=SLOT))
    L.log("level", st.level, "class", st.ascendancy_class if hasattr(st, "ascendancy_class") else "")
    brief("char4 lvl24", base)
    cfg3 = S.stage_config(24)
    cfg3.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
                 "resistancePenalty": -10})
    xml3 = open("F:/JAVA/POE2/reports/ninja_char3.xml", encoding="utf-8").read()
    L.load(svc, "tmp_char3_cmp", xml3)
    svc.set_config(cfg3, slot="tmp_char3_cmp")
    b3 = L.summary(svc.get_stats(slot="tmp_char3_cmp"))
    brief("char3 lvl23", b3)
    L.log("delta dps %", round(((base["total_dps"] or 0) / (b3["total_dps"] or 1) - 1) * 100, 1),
          "ehp %", round(((base["total_ehp"] or 0) / (b3["total_ehp"] or 1) - 1) * 100, 1))

    n4, r4 = nodes_of("F:/JAVA/POE2/reports/ninja_char4.xml")
    n3, _ = nodes_of("F:/JAVA/POE2/reports/ninja_char3.xml")
    added = [x for x in n4 if x not in set(n3)]
    rem = [x for x in n3 if x not in set(n4)]
    L.log("nodes added:", added, "removed:", rem)
    try:
        con = L.db()
        for nid in added + rem:
            row = row = con.execute("select node_id,name,node_type,stats_json from passive_nodes where node_id=?", (str(nid),)).fetchall()
            L.log("  node", nid, row[:1])
    except Exception as e:  # noqa: BLE001
        L.log("node lookup err", e)

    # item / skill diff by Unique ID / gem names
    def items(root):
        out = {}
        for it in root.find("Items"):
            ls = [x.strip() for x in (it.text or "").split("\n") if x.strip()]
            uid = next((x for x in ls if x.startswith("Unique ID:")), "")
            name = ls[1] if len(ls) > 1 else "?"
            out[uid] = (it.get("id"), name, " | ".join(ls))
        return out

    i4, i3 = items(r4), items(r4 if False else ET.parse("F:/JAVA/POE2/reports/ninja_char3.xml").getroot())
    for uid, (iid, name, txt) in i4.items():
        if uid not in i3:
            L.log("NEW ITEM", name, "::", txt.replace("\n", " / ")[:400])
        elif txt != i3[uid][2]:
            L.log("CHANGED ITEM", name, "::", txt.replace("\n", " / ")[:400])
    for uid, (iid, name, txt) in i3.items():
        if uid not in i4:
            L.log("REMOVED ITEM", name)

    raw = svc.bridge.call("get_build_summary", {"slot": SLOT, "includeItemRaw": False})
    L.log("-- groups:")
    for g in (raw.get("skills") or {}).get("socketGroups") or []:
        L.log(f"   g{g['index']} {g['mainActiveSkillName']}: {[(x['name'], x.get('level')) for x in g['gems']]}")
    L.dump_json({"base24": base, "base23": b3, "nodes_added": added, "nodes_removed": rem},
                "sniper_char4.json")


if __name__ == "__main__":
    main()
