"""Evaluate complete gear loadouts on char8 in PoB2 (multi-slot what-if)."""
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
OUT = "F:/JAVA/POE2/reports/combo_eval_char8.json"
CFG = S.stage_config(37)
CFG.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
            "resistancePenalty": -20})

CUR_PRICE = {"exalted": "ex", "regal": "re", "alch": "al"}


def load_char(svc):
    xml = open(XML, encoding="utf-8").read()
    L.load(svc, "char8_combo", xml)
    saved = L.summary(svc.get_stats(slot="char8_combo"))
    for k, v in (saved.get("skill_groups") or {}).items():
        if v == "Lightning Arrow":
            svc.bridge.call("load_build_xml", {"slot": "char8_combo", "xml": xml,
                                               "name": "char8_combo", "skillGroup": int(k)})
            break
    svc.set_config(CFG, slot="char8_combo")
    return L.summary(svc.get_stats(slot="char8_combo"))


def vals(a):
    return {k: a.get(k) for k in (
        "total_dps", "total_ehp", "life", "energy_shield", "evasion", "evade_chance",
        "fire_resist", "cold_resist", "lightning_resist", "chaos_resist", "mana",
        "mana_net_sustain", "mana_sustainable", "spirit_total", "spirit_reserved",
        "attributes_met", "str_total", "dex_total", "int_total", "req_str", "req_dex",
        "req_int", "attack_cast_speed", "crit_chance", "crit_multiplier",
        "phys_max_hit", "fire_max_hit", "cold_max_hit", "lightning_max_hit", "chaos_max_hit")}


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
                "label": f"{name} ({amt:g}{CUR_PRICE[cur]})"}

    def I(key, slot=None):
        s, text = INV[key]
        return {"slot": slot or s, "text": text, "cost": None, "label": f"inv:{key}"}

    # Each combo: list of (T/I) plus optional slot overrides
    combos = {}

    def add(name, *items):
        combos[name] = list(items)

    # 1) keep Diadem, Mind Wing, strong all-round, res capped via Tempest/Agony/HavocHoof/Beast/Foe/Loath
    add("keep_diadem_mindwing",
        T("Weapon 1", "Mind Wing", "regal", 3),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Body Armour", "Tempest Salvation", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Beast Grip", "alch", 2),
        T("Amulet", "Foe Gorget", "exalted"),
        T("Belt", "Loath Cord", "exalted"),
    )

    # 2) same but Damnation Arch (1 alch) instead of Mind Wing
    add("keep_diadem_damnation",
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Body Armour", "Tempest Salvation", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Beast Grip", "alch", 2),
        T("Amulet", "Foe Gorget", "exalted"),
        T("Belt", "Loath Cord", "exalted"),
    )

    # 3) trade helmet Rage Shelter + Fate Knuckle (int), Carrion body, Mind Wing
    add("trade_helm_mindwing",
        T("Weapon 1", "Mind Wing", "regal", 3),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Carrion Suit", "regal", 1),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Foe Gorget", "exalted"),
        T("Belt", "Loath Cord", "exalted"),
    )

    # 4) trade helmet + Damnation Arch (cheaper regal/alch)
    add("trade_helm_damnation",
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Carrion Suit", "regal", 1),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Foe Gorget", "exalted"),
        T("Belt", "Loath Cord", "exalted"),
    )

    # 5) keep Diadem, Damnation, but Blood Rain 1ex bow and Spirit Skewer 1ex, cheaper boots
    add("keep_diadem_bloodrain",
        T("Weapon 1", "Blood Rain", "exalted"),
        T("Weapon 2", "Spirit Skewer", "exalted"),
        T("Body Armour", "Carrion Suit", "regal", 1),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Invasion Dash", "exalted"),
        T("Ring 1", "Beast Grip", "alch", 2),
        T("Amulet", "Foe Gorget", "exalted"),
        T("Belt", "Loath Cord", "exalted"),
    )

    # 6) keep Diadem, Mind Wing, free inventory Topaz ring in Ring2, Fate ring1, no Phoenix
    add("diadem_mindwing_fatetopaz",
        T("Weapon 1", "Mind Wing", "regal", 3),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Body Armour", "Tempest Salvation", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        I("ring_topaz", "Ring 2"),
        T("Amulet", "Foe Gorget", "exalted"),
        T("Belt", "Dire Twine", "exalted"),
    )

    # 7) trade helmet Rage Shelter + Fate; mana-fixing Blight Choker, Dire Twine, Damnation
    add("trade_helm_manafix",
        T("Weapon 1", "Damnation Arch", "alch", 1),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Helmet", "Rage Shelter", "exalted"),
        T("Body Armour", "Carrion Suit", "regal", 1),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Invasion Dash", "exalted"),
        T("Ring 1", "Fate Knuckle", "regal", 2),
        T("Amulet", "Blight Choker", "regal", 2),
        T("Belt", "Dire Twine", "exalted"),
    )

    # 8) keep Diadem, free Topaz ring1 + sol turn ring2 (replacing Phoenix)
    add("diadem_solturn_topaz",
        T("Weapon 1", "Mind Wing", "regal", 3),
        T("Weapon 2", "Demon Impaler", "regal", 1),
        T("Body Armour", "Tempest Salvation", "exalted"),
        T("Gloves", "Agony Hold", "exalted"),
        T("Boots", "Havoc Hoof", "regal", 2),
        I("ring_topaz", "Ring 1"),
        T("Ring 2", "Sol Turn", "exalted"),
        T("Amulet", "Brood Idol", "exalted"),
        T("Belt", "Loath Cord", "exalted"),
    )

    svc = L.service()
    base = load_char(svc)
    base_v = vals(base)
    L.log("BASE", {k: round(base_v[k], 3) if isinstance(base_v.get(k), float) else base_v[k]
                   for k in ("total_dps", "total_ehp", "life", "energy_shield", "evasion",
                             "evade_chance", "fire_resist", "cold_resist", "lightning_resist",
                             "chaos_resist", "mana", "mana_net_sustain")})
    out = {"baseline": base_v, "combos": {}}
    for name, items in combos.items():
        # drop Ring 2 if Ring 2 explicitly replaced; otherwise keep current Phoenix
        eq = {}
        cost = {"exalted": 0.0, "regal": 0.0, "alch": 0.0}
        labels = []
        for it in items:
            slot = it["slot"]
            eq[slot] = it["text"]
            labels.append(f"{slot}={it['label']}")
            if it["cost"]:
                cost[it["cost"][0]] += it["cost"][1]
        try:
            rep = svc.what_if(slot="char8_combo", equip_items=eq, set_config=CFG)
            d = rep.model_dump(mode="json")
            a = d.get("after_stats") or d.get("after") or {}
            v = vals(a)
            ok_budget = cost["exalted"] <= 4 and cost["regal"] <= 13 and cost["alch"] <= 7
            line = (f"{name:<26} cost={cost['exalted']:g}ex/{cost['regal']:g}re/{cost['alch']:g}al "
                    f"{'OK' if ok_budget else 'OVER'} "
                    f"dps={round(v['total_dps']):>5} ({(v['total_dps']/base_v['total_dps']-1)*100:+5.1f}%) "
                    f"ehp={round(v['total_ehp']):>5} ({(v['total_ehp']/base_v['total_ehp']-1)*100:+5.1f}%) "
                    f"life={round(v['life'] or 0):>4} ev={round(v['evasion'] or 0):>4} ev%={round(v['evade_chance'] or 0):>2} "
                    f"res={round(v['fire_resist'] or 0)}/{round(v['cold_resist'] or 0)}/"
                    f"{round(v['lightning_resist'] or 0)}/{round(v['chaos_resist'] or 0)} "
                    f"mana={round(v['mana'] or 0):>3} m/s={round(v['mana_net_sustain'] or 0,2):>6} "
                    f"attrs={v['attributes_met']} str/dex/int={round(v['str_total'] or 0)}/{round(v['dex_total'] or 0)}/{round(v['int_total'] or 0)}")
            L.log(line)
            L.log("   ", "; ".join(labels))
            out["combos"][name] = {"line": line, "cost": cost, "budget_ok": ok_budget,
                                   "items": labels, "stats": v}
        except Exception as e:  # noqa: BLE001
            L.log("ERROR", name, type(e).__name__, e)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    L.log("saved", OUT)


if __name__ == "__main__":
    main()
