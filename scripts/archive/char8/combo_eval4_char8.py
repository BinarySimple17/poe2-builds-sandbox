"""Small final checks: alternative boots and the free inventory Topaz ring."""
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
OUT = "F:/JAVA/POE2/reports/combo_eval4_char8.json"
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

    base_items = [
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Havoc Shell", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Corruption Clasp", "regal", 2),
        T("Belt", "Loath Cord", "exalted"),
    ]

    def replace(base, slot, new):
        return [new if x["slot"] == slot else x for x in base]

    combos = {
        "L_woe_boots": replace(base_items, "Boots", T("Boots", "Woe Road", "regal", 1)),
        "L_hate_boots": replace(base_items, "Boots", T("Boots", "Hate March", "regal", 1)),
        "L_free_topaz_ring2": replace(base_items, "Ring 2", I("ring_topaz", "Ring 2")),
    }

    svc = L.service()
    xml = open(XML, encoding="utf-8").read()
    L.load(svc, "char8_c4", xml)
    saved = L.summary(svc.get_stats(slot="char8_c4"))
    for k, v in (saved.get("skill_groups") or {}).items():
        if v == "Lightning Arrow":
            svc.bridge.call("load_build_xml", {"slot": "char8_c4", "xml": xml,
                                               "name": "char8_c4", "skillGroup": int(k)})
            break
    svc.set_config(CFG, slot="char8_c4")
    base = vals(L.summary(svc.get_stats(slot="char8_c4")))
    out = {"baseline": base, "combos": {}}
    for name, items in combos.items():
        eq = {}
        cost = {"exalted": 0.0, "regal": 0.0, "alch": 0.0}
        labels = []
        for it in items:
            eq[it["slot"]] = it["text"]
            labels.append(f"{it['slot']}={it['label']}")
            if it["cost"]:
                cost[it["cost"][0]] += it["cost"][1]
        rep = svc.what_if(slot="char8_c4", equip_items=eq, set_config=CFG)
        d = rep.model_dump(mode="json")
        a = d.get("after_stats") or d.get("after") or {}
        v = vals(a)
        line = (f"{name:<24} cost={cost['exalted']:g}ex/{cost['regal']:g}re/{cost['alch']:g}al "
                f"dps={round(v['total_dps']):>5} ({(v['total_dps']/base['total_dps']-1)*100:+5.1f}%) "
                f"ehp={round(v['total_ehp']):>5} ({(v['total_ehp']/base['total_ehp']-1)*100:+5.1f}%) "
                f"life={round(v['life'] or 0):>4} ev={round(v['evasion'] or 0):>4} ev%={round(v['evade_chance'] or 0):>2} "
                f"res={round(v['fire_resist'] or 0)}/{round(v['cold_resist'] or 0)}/"
                f"{round(v['lightning_resist'] or 0)}/{round(v['chaos_resist'] or 0)} "
                f"over={v.get('fire_resist_overcap')}/{v.get('cold_resist_overcap')}/{v.get('lightning_resist_overcap')} "
                f"mana={round(v['mana'] or 0):>3} m/s={round(v['mana_net_sustain'] or 0,2):>6} attrs={v['attributes_met']}")
        L.log(line)
        L.log("   ", "; ".join(labels))
        out["combos"][name] = {"line": line, "cost": cost, "items": labels, "stats": v}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    L.log("saved", OUT)


if __name__ == "__main__":
    main()
