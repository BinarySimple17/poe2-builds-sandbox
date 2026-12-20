"""Round 3: compare best finalist loadouts, including a free Dex->Str attribute-node swap."""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
sys.path.insert(0, "F:/JAVA/POE2/poe2brain/src")

import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402

XML = "F:/JAVA/POE2/reports/ninja_char8.xml"
CAND = "F:/JAVA/POE2/reports/market_candidates_char8.json"
OUT = "F:/JAVA/POE2/reports/combo_eval3_char8.json"
CFG = S.stage_config(37)
CFG.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
            "resistancePenalty": -20})


def swapped_xml(xml):
    old_dex = "dexNodes=\"7526,11825,24287,27500,28050,34015,35901,43044,54984,60505,63888\""
    new_dex = "dexNodes=\"11825,24287,27500,28050,34015,35901,43044,54984,60505,63888\""
    old_str = "strNodes=\"2582,48116\""
    new_str = "strNodes=\"2582,48116,7526\""
    assert old_dex in xml and old_str in xml
    return xml.replace(old_dex, new_dex).replace(old_str, new_str)


def load_xml(svc, slot, xml):
    L.load(svc, slot, xml)
    saved = L.summary(svc.get_stats(slot=slot))
    for k, v in (saved.get("skill_groups") or {}).items():
        if v == "Lightning Arrow":
            svc.bridge.call("load_build_xml", {"slot": slot, "xml": xml,
                                               "name": slot, "skillGroup": int(k)})
            break
    svc.set_config(CFG, slot=slot)
    return L.summary(svc.get_stats(slot=slot))


def vals(a):
    keys = ("total_dps", "total_ehp", "life", "energy_shield", "evasion", "evade_chance",
            "fire_resist", "cold_resist", "lightning_resist", "chaos_resist",
            "fire_resist_overcap", "cold_resist_overcap", "lightning_resist_overcap",
            "mana", "mana_net_sustain", "mana_sustainable", "spirit_total", "spirit_reserved",
            "attributes_met", "str_total", "dex_total", "int_total", "req_str", "req_dex", "req_int",
            "attack_cast_speed", "crit_chance", "crit_multiplier",
            "phys_max_hit", "fire_max_hit", "cold_max_hit", "lightning_max_hit", "chaos_max_hit")
    return {k: a.get(k) for k in keys}


def main():
    data = json.load(open(CAND, encoding="utf-8"))
    index = {}
    for slot, rows in data["candidates"].items():
        for r in rows:
            index[(slot, r["name"], r["price_currency"], float(r["price_amount"]))] = r

    def T(slot, name, cur, amt=1.0):
        r = index.get((slot, name, cur, float(amt)))
        if not r and slot in ("Ring 1", "Ring 2"):
            r = index.get(("Ring 1", name, cur, float(amt)))
        if not r:
            raise KeyError((slot, name, cur, amt))
        return {"slot": slot, "text": r["pob_text"], "cost": (cur, amt),
                "label": f"{name} ({amt:g}{cur[:2]})"}

    combos = {}
    def add(name, swap, *items):
        combos[name] = (swap, list(items))

    # gear-only options (attrs true without tree respec)
    add("L_corr_havoc", False,
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Havoc Shell", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Corruption Clasp", "regal", 2),
        T("Belt", "Loath Cord", "exalted"))
    add("L2_spiritskewer_carrion", False,
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Spirit Skewer", "exalted"),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Carrion Suit", "regal", 1),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Corruption Clasp", "regal", 2),
        T("Belt", "Loath Cord", "exalted"))
    add("L3_mindwing_corr", False,
        T("Weapon 1", "Mind Wing", "regal", 3),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Havoc Shell", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Corruption Clasp", "regal", 2),
        T("Belt", "Loath Cord", "exalted"))
    add("L4_oblivion_spirit", False,
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Spirit Skewer", "exalted"),
        T("Helmet", "Oblivion Veil", "regal", 3),
        T("Body Armour", "Havoc Shell", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Corruption Clasp", "regal", 2),
        T("Belt", "Loath Cord", "exalted"))
    # tree-swap options
    add("S1_foe_damnation_swap", True,
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Carrion Suit", "regal", 1),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Foe Gorget", "exalted"),
        T("Belt", "Loath Cord", "exalted"))
    add("S2_foe_mindwing_swap", True,
        T("Weapon 1", "Mind Wing", "regal", 3),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Carrion Suit", "regal", 1),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Foe Gorget", "exalted"),
        T("Belt", "Loath Cord", "exalted"))
    add("S3_foe_damnation_havocbody_swap_OVER", True,
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Havoc Shell", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Foe Gorget", "exalted"),
        T("Belt", "Loath Cord", "exalted"))
    add("S4_foe_spiritskewer_swap", True,
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Spirit Skewer", "exalted"),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Carrion Suit", "regal", 1),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Foe Gorget", "exalted"),
        T("Belt", "Loath Cord", "exalted"))

    svc = L.service()
    xml = open(XML, encoding="utf-8").read()
    base_n = load_xml(svc, "char8_c3", xml)
    base_s = load_xml(svc, "char8_c3s", swapped_xml(xml))
    base_v = vals(base_n)
    L.log("BASE", {k: base_v[k] for k in ("total_dps", "total_ehp", "life", "evasion", "evade_chance",
                                          "fire_resist", "cold_resist", "lightning_resist", "chaos_resist",
                                          "mana", "mana_net_sustain", "str_total", "dex_total", "int_total")})
    out = {"baseline": base_v, "swap_baseline": vals(base_s), "combos": {}}
    for name, (swap, items) in combos.items():
        slot = "char8_c3s" if swap else "char8_c3"
        eq = {}
        cost = {"exalted": 0.0, "regal": 0.0, "alch": 0.0}
        labels = []
        for it in items:
            eq[it["slot"]] = it["text"]
            labels.append(f"{it['slot']}={it['label']}")
            if it["cost"]:
                cost[it["cost"][0]] += it["cost"][1]
        try:
            rep = svc.what_if(slot=slot, equip_items=eq, set_config=CFG)
            d = rep.model_dump(mode="json")
            a = d.get("after_stats") or d.get("after") or {}
            v = vals(a)
            ok = cost["exalted"] <= 4 and cost["regal"] <= 13 and cost["alch"] <= 7
            line = (f"{name:<42} cost={cost['exalted']:g}ex/{cost['regal']:g}re/{cost['alch']:g}al {'OK ' if ok else 'OVER'} "
                    f"dps={round(v['total_dps']):>5} ({(v['total_dps']/base_v['total_dps']-1)*100:+5.1f}%) "
                    f"ehp={round(v['total_ehp']):>5} ({(v['total_ehp']/base_v['total_ehp']-1)*100:+5.1f}%) "
                    f"life={round(v['life'] or 0):>4} es={round(v['energy_shield'] or 0):>2} ev={round(v['evasion'] or 0):>4} ev%={round(v['evade_chance'] or 0):>2} "
                    f"res={round(v['fire_resist'] or 0)}/{round(v['cold_resist'] or 0)}/"
                    f"{round(v['lightning_resist'] or 0)}/{round(v['chaos_resist'] or 0)} "
                    f"over={v.get('fire_resist_overcap')}/{v.get('cold_resist_overcap')}/{v.get('lightning_resist_overcap')} "
                    f"mana={round(v['mana'] or 0):>3} m/s={round(v['mana_net_sustain'] or 0,2):>6} "
                    f"attrs={v['attributes_met']} str/dex/int={round(v['str_total'] or 0)}/{round(v['dex_total'] or 0)}/{round(v['int_total'] or 0)} "
                    f"req={round(v['req_str'] or 0)}/{round(v['req_dex'] or 0)}/{round(v['req_int'] or 0)}")
            L.log(line)
            L.log("   ", "; ".join(labels))
            out["combos"][name] = {"line": line, "cost": cost, "budget_ok": ok, "swap": swap,
                                   "items": labels, "stats": v}
        except Exception as e:  # noqa: BLE001
            L.log("ERROR", name, type(e).__name__, e)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    L.log("saved", OUT)


if __name__ == "__main__":
    main()
