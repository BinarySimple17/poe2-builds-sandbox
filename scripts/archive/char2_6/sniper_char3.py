"""Measure the updated imported character (slot ninja_char3, level 23).

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/archive/char2_6/sniper_char3.py
"""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402

SLOT = "ninja_char3"
ACT2 = {"resistancePenalty": -10, "enemyIsBoss": "None", "enemyDistance": 10,
        "conditionEnemyShocked": False,
        "questAct 1ClearfellBeira": True,
        "questAct 1FreythornKing In The Mists": True,
        "questAct 1Ogham ManorCandlemass": True}


def brief(tag, s):
    L.log(f"{tag:<26} dps={round(s['total_dps'] or 0):>7,} ehp={round(s['total_ehp'] or 0):>6,} "
          f"life={round(s['life'] or 0):>4} res={round(s['fire_resist'])}/{round(s['cold_resist'])}/"
          f"{round(s['lightning_resist'])}/{round(s['chaos_resist'])} ev%={round(s['evade_chance'] or 0)} "
          f"attrs_ok={s['attributes_met']} str/dex/int={s['str_total']}/{s['dex_total']}/{s['int_total']} "
          f"req={s['req_str']}/{s['req_dex']}/{s['req_int']} cost={s['mana_cost']} "
          f"aps={round(s['attack_cast_speed'] or 0,2)} mana/s={round(s['mana_net_sustain'] or 0,2)} "
          f"spirit={s['spirit_total']}/{s['spirit_reserved']}")


def main():
    svc = L.service()
    L.ensure_loaded(svc, SLOT)
    svc.set_config(ACT2, slot=SLOT)
    base = L.summary(svc.get_stats(slot=SLOT))
    brief("act2 + act1 quests", base)
    for k in ("main_skill", "mana_sustainable", "deflect_chance", "evasion", "armour",
              "attack_cast_speed", "crit_chance"):
        if k in base:
            L.log(f"   {k}: {base[k]}")

    raw = svc.bridge.call("get_build_summary", {"slot": SLOT, "includeItemRaw": False})
    L.log("-- groups:")
    for g in (raw.get("skills") or {}).get("socketGroups") or []:
        L.log(f"   g{g['index']} {g['mainActiveSkillName']}: "
              f"{[(x['name'], x.get('level')) for x in g['gems']]}")
    st = svc.get_stats(slot=SLOT).model_dump(mode="json")
    L.log("-- spirit:", {k: st.get(k) for k in st if "spirit" in k.lower()})

    # per-group DPS
    for g in (raw.get("skills") or {}).get("socketGroups") or []:
        if len(g["gems"]) < 2:
            continue
        rep = svc.rank_support_gems(slot=SLOT, group_index=g["index"], max_tier=2,
                                    include_lineage=False, top_n=6).model_dump(mode="json")
        c = rep.get("candidates") or []
        L.log(f"-- g{g['index']} {g['mainActiveSkillName']:<20} dps={round((c[0]['dps_before'] if c else 0) or 0):>7,} "
              f"sockets={rep.get('max_support_sockets')} full={rep.get('supports_full')}")
        for x in c[:6]:
            L.log(f"      {x['name']:<26} t{x['support_tier']} {x.get('dps_pct') or 0:+7.1f}% replaces={x.get('replaces_gem')}")

    # what does the character have to fix: accuracy/attributes
    astr = {"str": base["str_total"], "dex": base["dex_total"], "int": base["int_total"]}
    areq = {"str": base["req_str"], "dex": base["req_dex"], "int": base["req_int"]}
    L.log(f"-- attribute margins: { {k: astr[k]-areq[k] for k in astr} }")

    # items
    L.log("-- items:")
    items = raw.get("items") or []
    if isinstance(items, dict):
        items = items.get("items") or []
    for it in items:
        L.log(f"   {it.get('slot','?'):<14} {it.get('rarity','?'):<7} {it.get('name')} ({it.get('baseName')}) "
              f"runes={it.get('runes')}")

    # nodes: what is next
    ups = svc.rank_passive_upgrades(slot=SLOT, mode="total", stat="FullDPS", max_path_dist=10, top_n=8)
    d0 = base["total_dps"] or 1
    L.log("-- next nodes (measured with connect_path):")
    for u in ups[:8]:
        du = u.model_dump(mode="json")
        path = du.get("path_node_ids") or []
        if not path:
            continue
        svc.alloc_passive_nodes(path, slot=SLOT, connect_path=True)
        s2 = svc.get_stats(slot=SLOT)
        svc.dealloc_passive_nodes(path, slot=SLOT)
        L.log(f"   {str(du.get('name')):<28} {len(path)}pt dps {(s2.total_dps/d0-1)*100:+6.1f}% "
              f"({(s2.total_dps/d0-1)*100/len(path):+.1f}%/pt)")

    # gear what-ifs
    L.log("-- gear what-if:")
    e0 = base["total_ehp"] or 1
    for slotname, mods, tag in (
            ("Body Armour", ["+150 to Evasion Rating"], "body +150 evasion"),
            ("Body Armour", ["+80 to maximum Life"], "body +80 life"),
            ("Amulet", ["+40% to all Elemental Resistances"], "amulet +40% all res"),
            ("Ring 1", ["+30% to Fire Resistance"], "ring1 +30 fire res"),
            ("Ring 2", ["+30% to Lightning Resistance"], "ring2 +30 light res"),
            ("Boots", ["+30% to Cold Resistance"], "boots +30 cold res"),
            ("Weapon 1", ["Adds 1 to 15 Lightning Damage"], "bow +1-15 lightning"),
            ("Weapon 1", ["Adds 5 to 12 Physical Damage"], "bow +5-12 phys"),
            ("Weapon 2", ["Adds 1 to 8 Lightning Damage to Attacks"], "quiver +1-8 lightning"),
            ("Gloves", ["Adds 1 to 8 Lightning Damage to Attacks"], "gloves +1-8 lightning"),
            ("Ring 1", ["+10 to Strength"], "ring1 +10 str"),
            ("Amulet", ["+20 to Strength"], "amulet +20 str")):
        r = svc.what_if(slot=SLOT, edit_slot=slotname, add_mod_lines=mods, set_config=ACT2)
        d = r.model_dump(mode="json")
        after = d.get("after_stats") or d.get("after") or {}
        dd = (after.get("total_dps") or 0) / (base["total_dps"] or 1) - 1
        de = (after.get("total_ehp") or 0) / e0 - 1
        L.log(f"   {tag:<24} dps {dd:+7.1%} ehp {de:+7.1%} attrs={after.get('attributes_met')}")

    aud = svc.audit_build(slot=SLOT).model_dump(mode="json")
    L.log("-- audit keys:", json.dumps({k: aud.get(k) for k in
                                        ("dps_inflation_pct", "ehp_inflation_pct", "unparsed_modifiers",
                                         "unmodeled_mechanics", "warnings", "bottlenecks")},
                                       ensure_ascii=False)[:2500])
    L.dump_json({"base": base}, "sniper_char3.json")


if __name__ == "__main__":
    main()
