"""Final measurement pass for the updated character with a realistic Act-2 config.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/archive/char2_6/sniper_char2_final.py
"""
import copy
import json
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402

SRC = "F:/JAVA/POE2/reports/ninja_char2_code.txt.fixed6370_x.xml"
SLOT = "ninja_char2"
# Act 2: -10% all res; Act-1 permanent quest rewards taken (30 spirit, +20 life)
CFG = {"resistancePenalty": -10, "enemyIsBoss": "None", "enemyDistance": 10,
       "conditionEnemyShocked": False,
       "questAct 1ClearfellBeira": True,
       "questAct 1FreythornKing In The Mists": True,
       "questAct 1Ogham ManorCandlemass": True}


def setcfg(svc, slot):
    svc.set_config(CFG, slot=slot)


def measure(svc, slot, tag):
    setcfg(svc, slot)
    s = L.summary(svc.get_stats(slot=slot))
    L.log(f"{tag:<32} dps={round(s['total_dps'] or 0):>6,} ehp={round(s['total_ehp'] or 0):>5,} "
          f"life={round(s['life'] or 0)} res={round(s['fire_resist'])}/{round(s['cold_resist'])}/"
          f"{round(s['lightning_resist'])} ev%={round(s['evade_chance'] or 0)} "
          f"cost={s['mana_cost']} aps={round(s['attack_cast_speed'] or 0,2)} "
          f"mana/s={round(s['mana_net_sustain'] or 0,2)} spirit={s['spirit_total']}")
    return s


def main():
    svc = L.service()
    L.ensure_loaded(svc, SLOT)
    base = measure(svc, SLOT, "base (act2 + act1 quests)")

    # per-group DPS: which skill actually hits
    raw = svc.bridge.call("get_build_summary", {"slot": SLOT, "includeItemRaw": False})
    groups = (raw.get("skills") or {}).get("socketGroups") or []
    L.log("-- per-group main-skill dps:")
    for g in groups:
        if len(g["gems"]) < 2:
            continue
        rep = svc.rank_support_gems(slot=SLOT, group_index=g["index"], max_tier=1,
                                    include_lineage=False, top_n=1).model_dump(mode="json")
        cands = rep.get("candidates") or []
        L.log(f"   g{g['index']} {g['mainActiveSkillName']:<22} dps={round((cands[0]['dps_before'] if cands else 0) or 0):>7,} "
              f"sockets={rep.get('max_support_sockets')} full={rep.get('supports_full')}")

    # gear what-ifs on the validated character
    for slotname, mods, tag in (
            ("Body Armour", ["+150 to Evasion Rating"], "body +150 evasion"),
            ("Body Armour", ["+80 to maximum Life"], "body +80 life"),
            ("Amulet", ["+40% to all Elemental Resistances"], "amulet +40% all res"),
            ("Ring 1", ["+30% to Fire Resistance", "+30% to Cold Resistance"], "ring1 +60 res"),
            ("Weapon 1", ["Adds 1 to 15 Lightning Damage"], "bow +1-15 lightning"),
            ("Weapon 2", ["Adds 1 to 8 Lightning Damage to Attacks"], "quiver +1-8 lightning"),
            ("Gloves", ["Adds 1 to 8 Lightning Damage to Attacks"], "gloves +1-8 lightning")):
        r = svc.what_if(slot=SLOT, edit_slot=slotname, add_mod_lines=mods, set_config=CFG)
        d = r.model_dump(mode="json")
        after = d.get("after_stats") or d.get("after") or {}
        ddps = after.get("total_dps") or 0
        d0 = base["total_dps"] or 1
        dehp = after.get("total_ehp") or 0
        e0 = base["total_ehp"] or 1
        L.log(f"   {tag:<24} dps {ddps/d0-1:+7.1%} ehp {dehp/e0-1:+7.1%}")

    # passives worth taking next
    alloc = set()
    up = svc.rank_passive_upgrades(slot=SLOT, mode="total", stat="FullDPS", max_path_dist=10, top_n=10)
    cand = [(u.model_dump(mode="json")) for u in up]
    L.log("-- candidate nodes (measured by allocating the path):")
    d0 = base["total_dps"] or 1
    for c in cand[:8]:
        path = c.get("path_node_ids") or []
        new = [n for n in path if n not in alloc]
        if not new or len(new) > 10:
            continue
        st = svc.alloc_passive_nodes(new, slot=SLOT, connect_path=False)
        svc.dealloc_passive_nodes(new, slot=SLOT)
        g = (st.total_dps or 1) / d0 - 1
        L.log(f"   {str(c.get('name')):<28} {len(new)}pt dps {g*100:+6.1f}%  ({g/len(new)*100:+.1f}%/pt)")
    L.dump_json({"base": base}, "sniper_char2_final.json")


if __name__ == "__main__":
    main()
