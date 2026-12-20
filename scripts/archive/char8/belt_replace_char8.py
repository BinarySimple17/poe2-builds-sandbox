"""Evaluate affordable replacement belts on the final set B loadout (char8)."""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
sys.path.insert(0, "F:/JAVA/POE2/poe2brain/src")

import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402

XML = "F:/JAVA/POE2/reports/ninja_char8.xml"
CAND = "F:/JAVA/POE2/reports/market_candidates_char8.json"
OUT = "F:/JAVA/POE2/reports/belt_replace_char8.json"
CFG = S.stage_config(37)
CFG.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
            "resistancePenalty": -20})


def vals(a):
    keys = ("total_dps", "total_ehp", "life", "energy_shield", "evasion", "evade_chance",
            "fire_resist", "cold_resist", "lightning_resist", "chaos_resist",
            "fire_resist_overcap", "cold_resist_overcap", "lightning_resist_overcap",
            "mana", "mana_net_sustain", "mana_sustainable", "spirit_total", "spirit_reserved",
            "attributes_met", "str_total", "dex_total", "int_total", "req_str", "req_dex", "req_int",
            "phys_max_hit", "fire_max_hit", "cold_max_hit", "lightning_max_hit", "chaos_max_hit")
    return {k: a.get(k) for k in keys}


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


def main():
    data = json.load(open(CAND, encoding="utf-8"))
    index = {}
    for slot, rows in data["candidates"].items():
        for r in rows:
            index[(slot, r["name"], r["price_currency"], float(r["price_amount"]))] = r

    def T(slot, name, cur, amt=1.0):
        r = index.get((slot, name, cur, float(amt)))
        if not r:
            raise KeyError((slot, name, cur, amt))
        return {"slot": slot, "text": r["pob_text"], "cost": (cur, amt),
                "label": f"{name} ({amt:g}{cur[:2]})"}

    fixed = [
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Havoc Shell", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Corruption Clasp", "regal", 2),
    ]

    belts = []
    for r in data["candidates"].get("Belt", []):
        cur = r.get("price_currency")
        amt = float(r.get("price_amount") or 0)
        if (cur == "regal" and amt <= 7) or (cur == "alch" and amt <= 6):
            belts.append(r)

    svc = L.service()
    xml = open(XML, encoding="utf-8").read()
    base = vals(load_xml(svc, "char8_belt", xml))
    out = {"baseline_old_belt": base, "fixed": [x["label"] for x in fixed], "belts": {}}
    L.log("BASE old belt",
          f"dps={round(base['total_dps'])} ehp={round(base['total_ehp'])} life={round(base['life'] or 0)} "
          f"ev={round(base['evasion'] or 0)} ev%={round(base['evade_chance'] or 0)} "
          f"res={round(base['fire_resist'] or 0)}/{round(base['cold_resist'] or 0)}/"
          f"{round(base['lightning_resist'] or 0)}/{round(base['chaos_resist'] or 0)} "
          f"mana={round(base['mana'] or 0)} m/s={round(base['mana_net_sustain'] or 0,2)} "
          f"attrs={base['attributes_met']}")

    for r in belts:
        belt = {"slot": "Belt", "text": r["pob_text"], "cost": (r["price_currency"], float(r["price_amount"])),
                "label": f"{r['name']} ({r['price_amount']:g}{r['price_currency'][:2]})"}
        eq = {x["slot"]: x["text"] for x in fixed}
        eq["Belt"] = belt["text"]
        labels = [x["label"] for x in fixed] + [belt["label"]]
        rep = svc.what_if(slot="char8_belt", equip_items=eq, set_config=CFG)
        d = rep.model_dump(mode="json")
        a = d.get("after_stats") or d.get("after") or {}
        v = vals(a)
        line = (f"{r['name']:<16} {r['price_amount']:g} {r['price_currency']:<6} "
                f"dps={round(v['total_dps']):>5} ({(v['total_dps']/base['total_dps']-1)*100:+5.1f}%) "
                f"ehp={round(v['total_ehp']):>5} ({(v['total_ehp']/base['total_ehp']-1)*100:+5.1f}%) "
                f"life={round(v['life'] or 0):>4} ev={round(v['evasion'] or 0):>4} ev%={round(v['evade_chance'] or 0):>2} "
                f"res={round(v['fire_resist'] or 0)}/{round(v['cold_resist'] or 0)}/"
                f"{round(v['lightning_resist'] or 0)}/{round(v['chaos_resist'] or 0)} "
                f"over={v.get('fire_resist_overcap')}/{v.get('cold_resist_overcap')}/{v.get('lightning_resist_overcap')} "
                f"mana={round(v['mana'] or 0):>3} m/s={round(v['mana_net_sustain'] or 0,2):>6} "
                f"attrs={v['attributes_met']} id={r['listing_id']}")
        L.log(line)
        out["belts"][r["name"] + f"::{r['price_amount']:g}{r['price_currency']}"] = {
            "line": line, "cost": {"currency": r["price_currency"], "amount": float(r["price_amount"])},
            "listing_id": r["listing_id"], "mods": r.get("mods", []), "stats": v,
        }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    L.log("saved", OUT)


if __name__ == "__main__":
    main()
