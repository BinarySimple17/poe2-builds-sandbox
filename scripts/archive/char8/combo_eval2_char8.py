"""Second round of full-loadout PoB2 checks (attribute fixes + mana/res comparisons)."""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
sys.path.insert(0, "F:/JAVA/POE2/scripts/archive/char8")
sys.path.insert(0, "F:/JAVA/POE2/poe2brain/src")

import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402
from inv_items_char8 import ITEMS as INV  # noqa: E402

XML = "F:/JAVA/POE2/reports/ninja_char8.xml"
CAND = "F:/JAVA/POE2/reports/market_candidates_char8.json"
OUT = "F:/JAVA/POE2/reports/combo_eval2_char8.json"
CFG = S.stage_config(37)
CFG.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
            "resistancePenalty": -20})


def load_char(svc):
    xml = open(XML, encoding="utf-8").read()
    L.load(svc, "char8_combo2", xml)
    saved = L.summary(svc.get_stats(slot="char8_combo2"))
    for k, v in (saved.get("skill_groups") or {}).items():
        if v == "Lightning Arrow":
            svc.bridge.call("load_build_xml", {"slot": "char8_combo2", "xml": xml,
                                               "name": "char8_combo2", "skillGroup": int(k)})
            break
    svc.set_config(CFG, slot="char8_combo2")
    return L.summary(svc.get_stats(slot="char8_combo2"))


def vals(a):
    keys = ("total_dps", "total_ehp", "life", "energy_shield", "evasion", "evade_chance",
            "fire_resist", "cold_resist", "lightning_resist", "chaos_resist",
            "fire_resist_overcap", "cold_resist_overcap", "lightning_resist_overcap",
            "missing_fire_resist", "missing_cold_resist", "missing_lightning_resist",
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

    def I(key, slot=None):
        s, text = INV[key]
        return {"slot": slot or s, "text": text, "cost": None, "label": f"inv:{key}"}

    combos = {}
    def add(name, *items):
        combos[name] = list(items)

    core_trade = lambda bow, amulet, belt, boots, body, extra=(): (
        T("Weapon 1", bow, "alch", 1) if bow == "Damnation Arch" else T("Weapon 1", bow, "regal", 3),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", body[0], body[1], body[2]),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", boots[0], boots[1], boots[2]),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", amulet[0], amulet[1], amulet[2]),
        T("Belt", belt[0], belt[1], belt[2]),
        *extra,
    )

    add("A_trade_damn_honour", *core_trade(
        "Damnation Arch", ("Foe Gorget", "exalted", 1), ("Honour Lash", "exalted", 1),
        ("Havoc Hoof", "regal", 2), ("Carrion Suit", "regal", 1)))
    add("B_trade_damn_empyrean", *core_trade(
        "Damnation Arch", ("Empyrean Heart", "exalted", 1), ("Loath Cord", "exalted", 1),
        ("Havoc Hoof", "regal", 2), ("Carrion Suit", "regal", 1)))
    add("C_trade_damn_corruption", *core_trade(
        "Damnation Arch", ("Corruption Clasp", "regal", 2), ("Loath Cord", "exalted", 1),
        ("Havoc Hoof", "regal", 2), ("Carrion Suit", "regal", 1)))
    add("D_trade_mind_honour", *core_trade(
        "Mind Wing", ("Foe Gorget", "exalted", 1), ("Honour Lash", "exalted", 1),
        ("Havoc Hoof", "regal", 2), ("Carrion Suit", "regal", 1)))
    add("E_trade_mind_empyrean", *core_trade(
        "Mind Wing", ("Empyrean Heart", "exalted", 1), ("Loath Cord", "exalted", 1),
        ("Havoc Hoof", "regal", 2), ("Carrion Suit", "regal", 1)))
    add("F_trade_damn_glyphbody", *core_trade(
        "Damnation Arch", ("Foe Gorget", "exalted", 1), ("Honour Lash", "exalted", 1),
        ("Havoc Hoof", "regal", 2), ("Glyph Pelt", "regal", 2)))
    add("G_diadem_damn_honour", *(
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Body Armour", "Tempest Salvation", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Beast Grip", "alch", 2),
        T("Amulet", "Foe Gorget", "exalted"),
        T("Belt", "Honour Lash", "exalted"),
    ))
    add("H_diadem_damn_honour_havocbody", *(
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Body Armour", "Havoc Shell", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Beast Grip", "alch", 2),
        T("Amulet", "Foe Gorget", "exalted"),
        T("Belt", "Honour Lash", "exalted"),
    ))
    add("I_trade_damn_manafix", *(
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Carrion Suit", "regal", 1),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Invasion Dash", "exalted"),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Blight Choker", "regal", 2),
        T("Belt", "Honour Lash", "exalted"),
    ))
    add("J_diadem_mind_manafix", *(
        T("Weapon 1", "Mind Wing", "regal", 3),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Body Armour", "Havoc Shell", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Blight Choker", "regal", 2),
        T("Belt", "Honour Lash", "exalted"),
    ))
    add("K_trade_damn_chimera_bootsTread", *(
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Carrion Suit", "regal", 1),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Tread", "exalted"),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Foe Gorget", "exalted"),
        I("belt_chimera", "Belt"),
    ))

    svc = L.service()
    base = load_char(svc)
    base_v = vals(base)
    L.log("BASE", {k: base_v[k] for k in ("total_dps", "total_ehp", "life", "evasion", "evade_chance",
                                          "fire_resist", "cold_resist", "lightning_resist", "chaos_resist",
                                          "mana", "mana_net_sustain")})
    out = {"baseline": base_v, "combos": {}}
    for name, items in combos.items():
        eq = {}
        cost = {"exalted": 0.0, "regal": 0.0, "alch": 0.0}
        labels = []
        for it in items:
            eq[it["slot"]] = it["text"]
            labels.append(f"{it['slot']}={it['label']}")
            if it["cost"]:
                cost[it["cost"][0]] += it["cost"][1]
        try:
            rep = svc.what_if(slot="char8_combo2", equip_items=eq, set_config=CFG)
            d = rep.model_dump(mode="json")
            a = d.get("after_stats") or d.get("after") or {}
            v = vals(a)
            ok = cost["exalted"] <= 4 and cost["regal"] <= 13 and cost["alch"] <= 7
            line = (f"{name:<34} cost={cost['exalted']:g}ex/{cost['regal']:g}re/{cost['alch']:g}al {'OK ' if ok else 'OVER'} "
                    f"dps={round(v['total_dps']):>5} ({(v['total_dps']/base_v['total_dps']-1)*100:+5.1f}%) "
                    f"ehp={round(v['total_ehp']):>5} ({(v['total_ehp']/base_v['total_ehp']-1)*100:+5.1f}%) "
                    f"life={round(v['life'] or 0):>4} ev={round(v['evasion'] or 0):>4} ev%={round(v['evade_chance'] or 0):>2} "
                    f"res={round(v['fire_resist'] or 0)}/{round(v['cold_resist'] or 0)}/"
                    f"{round(v['lightning_resist'] or 0)}/{round(v['chaos_resist'] or 0)} "
                    f"over={v.get('fire_resist_overcap')}/{v.get('cold_resist_overcap')}/{v.get('lightning_resist_overcap')} "
                    f"mana={round(v['mana'] or 0):>3} m/s={round(v['mana_net_sustain'] or 0,2):>6} "
                    f"attrs={v['attributes_met']} str/dex/int={round(v['str_total'] or 0)}/{round(v['dex_total'] or 0)}/{round(v['int_total'] or 0)} "
                    f"req={round(v['req_str'] or 0)}/{round(v['req_dex'] or 0)}/{round(v['req_int'] or 0)}")
            L.log(line)
            L.log("   ", "; ".join(labels))
            out["combos"][name] = {"line": line, "cost": cost, "budget_ok": ok,
                                   "items": labels, "stats": v}
        except Exception as e:  # noqa: BLE001
            L.log("ERROR", name, type(e).__name__, e)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    L.log("saved", OUT)


if __name__ == "__main__":
    main()
