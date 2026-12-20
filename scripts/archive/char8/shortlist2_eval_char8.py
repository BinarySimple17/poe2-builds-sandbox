"""Evaluate shortlisted bows + boots from market_candidates_char8.json in PoB2."""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
sys.path.insert(0, "F:/JAVA/POE2/poe2brain/src")

import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402

XML = "F:/JAVA/POE2/reports/ninja_char8.xml"
CAND = "F:/JAVA/POE2/reports/market_candidates_char8.json"
OUT = "F:/JAVA/POE2/reports/shortlist2_eval_char8.json"
CFG = S.stage_config(37)
CFG.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
            "resistancePenalty": -20})

# (slot, name, currency, amount)
PICKS = [
    ("Weapon 1", "Blood Rain", "exalted", 1.0),
    ("Weapon 1", "Mind Wing", "regal", 3.0),
    ("Weapon 1", "Bramble Horn", "regal", 1.0),
    ("Weapon 1", "Rune Siege", "exalted", 1.0),
    ("Weapon 1", "Pandemonium Barrage", "regal", 1.0),
    ("Weapon 1", "Morbid Reach", "regal", 1.0),
    ("Weapon 1", "Skull Branch", "regal", 1.0),
    ("Weapon 1", "Demon Wing", "exalted", 1.0),
    ("Weapon 1", "Sorrow Volley", "exalted", 1.0),
    ("Weapon 1", "Damnation Arch", "alch", 1.0),
    ("Weapon 1", "Dread Fletch", "exalted", 1.0),
    ("Weapon 1", "Foe Breeze", "exalted", 1.0),
    ("Weapon 1", "Golem Reach Dualstring", "exalted", 1.0),
    ("Weapon 1", "Phoenix Strike", "regal", 1.0),
    ("Weapon 1", "Ghoul Volley", "exalted", 1.0),
    ("Weapon 1", "Tempest Branch", "exalted", 1.0),
    ("Boots", "Woe Road", "regal", 1.0),
    ("Boots", "Invasion Dash", "exalted", 1.0),
    ("Boots", "Havoc Hoof", "regal", 2.0),
    ("Boots", "Victory Pace", "exalted", 1.0),
    ("Boots", "Brimstone Spur", "exalted", 1.0),
    ("Boots", "Mind Road", "exalted", 1.0),
    ("Boots", "Entropy Trail", "exalted", 1.0),
    ("Boots", "Dusk Hoof", "exalted", 1.0),
    ("Boots", "Havoc Tread", "exalted", 1.0),
    ("Boots", "Rage Stride", "regal", 1.0),
    ("Boots", "Pandemonium Pace", "regal", 2.0),
    ("Boots", "Hate March", "regal", 1.0),
    ("Boots", "Torment Span", "regal", 1.0),
    ("Boots", "Pain Road", "exalted", 1.0),
    ("Belt", "Tempest Girdle", "alch", 3.0),
    ("Belt", "Plague Shackle", "alch", 5.0),
    ("Weapon 1", "Golem Reach", "exalted", 1.0),
    ("Weapon 2", "Wrath Brand", "exalted", 1.0),
    ("Weapon 2", "Storm Skewer", "regal", 1.0),
    ("Weapon 2", "Gloom Skewer", "regal", 1.0),
    ("Weapon 2", "Demon Impaler", "regal", 1.0),
    ("Weapon 2", "Miracle Impaler", "alch", 1.0),
]


def vals(a):
    return {k: a.get(k) for k in (
        "total_dps", "total_ehp", "life", "energy_shield", "evasion", "evade_chance",
        "fire_resist", "cold_resist", "lightning_resist", "chaos_resist", "mana",
        "mana_net_sustain", "mana_sustainable", "spirit_total", "spirit_reserved",
        "attributes_met", "str_total", "dex_total", "int_total", "req_str", "req_dex",
        "req_int", "attack_cast_speed", "crit_chance", "crit_multiplier",
        "phys_max_hit", "fire_max_hit", "cold_max_hit", "lightning_max_hit", "chaos_max_hit")}


def load_char(svc):
    xml = open(XML, encoding="utf-8").read()
    L.load(svc, "char8_eval2", xml)
    saved = L.summary(svc.get_stats(slot="char8_eval2"))
    for k, v in (saved.get("skill_groups") or {}).items():
        if v == "Lightning Arrow":
            svc.bridge.call("load_build_xml", {"slot": "char8_eval2", "xml": xml,
                                               "name": "char8_eval2", "skillGroup": int(k)})
            break
    svc.set_config(CFG, slot="char8_eval2")
    return L.summary(svc.get_stats(slot="char8_eval2"))


def main():
    data = json.load(open(CAND, encoding="utf-8"))
    svc = L.service()
    base = load_char(svc)
    base_v = vals(base)
    try:
        out = json.load(open(OUT, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        out = {"baseline": base_v, "items": {}}
    out["baseline"] = base_v
    for slot, name, currency, amount in PICKS:
        key = f"{slot}|{name}|{currency}|{amount}"
        if key in out["items"]:
            continue
        found = None
        for r in data["candidates"].get(slot, []):
            if (r["name"] == name and r["price_currency"] == currency
                    and float(r["price_amount"]) == amount):
                found = r
                break
        if not found:
            L.log("MISSING", key)
            continue
        try:
            rep = svc.what_if(slot="char8_eval2", equip_items={slot: found["pob_text"]},
                              set_config=CFG)
            d = rep.model_dump(mode="json")
            a = d.get("after_stats") or d.get("after") or {}
            v = vals(a)
            d_dps = (v["total_dps"] / base_v["total_dps"] - 1) * 100
            d_ehp = (v["total_ehp"] / base_v["total_ehp"] - 1) * 100
            line = (f"{slot:<9} {name:<24} {amount:g}{currency[:2]} "
                    f"dps={round(v['total_dps']):>5} ({d_dps:+6.1f}%) "
                    f"ehp={round(v['total_ehp']):>5} ({d_ehp:+5.1f}%) life={round(v['life'] or 0):>3} "
                    f"ev={round(v['evasion'] or 0):>4} ev%={round(v['evade_chance'] or 0):>2} "
                    f"res={round(v['fire_resist'] or 0)}/{round(v['cold_resist'] or 0)}/"
                    f"{round(v['lightning_resist'] or 0)}/{round(v['chaos_resist'] or 0)} "
                    f"mana={round(v['mana'] or 0):>3} m/s={round(v['mana_net_sustain'] or 0,2):>6} "
                    f"attrs={v['attributes_met']} str={round(v['str_total'] or 0)} dex={round(v['dex_total'] or 0)} int={round(v['int_total'] or 0)}")
            L.log(line)
            out["items"][key] = {
                "slot": slot, "name": name, "base": found["base"], "currency": currency,
                "amount": amount, "price_exalted": found["price_exalted"],
                "req_level": found["req_level"], "mods": found["mods"],
                "pob_text": found["pob_text"], "line": line, **v,
                "dps_pct": round(d_dps, 1), "ehp_pct": round(d_ehp, 1),
            }
            tmp = OUT + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(out, fh, ensure_ascii=False, indent=1)
            import os
            os.replace(tmp, OUT)
        except Exception as e:  # noqa: BLE001
            L.log("ERROR", key, type(e).__name__, e)
    L.log("done", len(out["items"]))


if __name__ == "__main__":
    main()
