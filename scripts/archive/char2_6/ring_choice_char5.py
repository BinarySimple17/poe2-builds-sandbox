"""Choose 1 of 3 rare rings for imported level-31 Deadeye (slot ninja_char5).

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/archive/char2_6/ring_choice_char5.py
"""
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402

SLOT = "ninja_char5"


def mk(name, base, mods, ilvl=28, levelreq=17, implicits=None, props=None, rarity="RARE"):
    lines = [f"Rarity: {rarity}", name, base]
    lines += props or []
    lines += [f"Unique ID: ringtest_{abs(hash(name + base)) % 100000}",
              f"Item Level: {ilvl}", f"LevelReq: {levelreq}"]
    imp = implicits or []
    lines.append(f"Implicits: {len(imp)}")
    lines += imp
    lines += mods
    return "\n".join(lines) + "\n"


RINGS = [
    ("sapphire", "Sorrowful Spiral", "Sapphire Ring", 17, [
        "+33 to maximum Mana",
        "+9% to Fire Resistance",
        "8% increased Rarity of Items found",
        "+15 to Dexterity",
    ], ["+21% to Cold Resistance"]),
    ("ruby", "Exultant Rim", "Ruby Ring", 17, [
        "+27 to maximum Life",
        "+15 to Strength",
        "+6% to Chaos Resistance",
        "7% increased Rarity of Items found",
    ], ["+25% to Fire Resistance"]),
    ("topaz", "Phoenix Grasp", "Topaz Ring", 19, [
        "Adds 1 to 18 Lightning Damage to Attacks",
        "+35 to maximum Life",
        "Gain 9 Life per enemy killed",
        "14% increased Rarity of Items found",
    ], ["+23% to Lightning Resistance"]),
]


def brief(tag, a, b):
    d0, e0 = b["total_dps"] or 1, b["total_ehp"] or 1
    dps = a.get("total_dps") or 0
    ehp = a.get("total_ehp") or 0
    res = [round(a.get(k) or 0) for k in ("fire_resist", "cold_resist", "lightning_resist", "chaos_resist")]
    return (f"{tag:<28} dps={round(dps):>6,} ({(dps / d0 - 1) * 100:+5.1f}%) "
            f"ehp={round(ehp):>5,} ({(ehp / e0 - 1) * 100:+5.1f}%) "
            f"life={round(a.get('life') or 0):>4} es={round(a.get('energy_shield') or 0):>3} "
            f"res={res[0]}/{res[1]}/{res[2]}/{res[3]} "
            f"attrs={a.get('attributes_met')} str/dex/int={a.get('str_total')}/{a.get('dex_total')}/{a.get('int_total')} "
            f"req={a.get('req_str')}/{a.get('req_dex')}/{a.get('req_int')} "
            f"mana={round(a.get('mana') or 0)} mana/s={round(a.get('mana_net_sustain') or 0, 2)} "
            f"cost={a.get('mana_cost')}")


def main():
    svc = L.service()
    L.ensure_loaded(svc, SLOT)
    cfg = S.stage_config(31)
    cfg.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
                "resistancePenalty": -20})
    svc.set_config(cfg, slot=SLOT)
    base = L.summary(svc.get_stats(slot=SLOT))
    L.log("base:", brief("CURRENT (Storm Whorl + Blood Knuckle)", base, base))
    L.log("  full base fields:", {k: base.get(k) for k in (
        "main_skill", "total_dps", "full_dps", "total_ehp", "life", "energy_shield", "mana",
        "mana_net_sustain", "mana_sustainable", "mana_cost", "fire_resist", "cold_resist",
        "lightning_resist", "chaos_resist", "attributes_met", "str_total", "dex_total",
        "int_total", "req_str", "req_dex", "req_int", "evasion", "movement_speed_mod")})
    out = {"base": base, "config": cfg, "candidates": []}
    for key, name, base_type, req, mods, imp in RINGS:
        text = mk(name, base_type, mods, ilvl=28, levelreq=req, implicits=imp)
        L.log(f"-- {key}: {name} ({base_type}) text:")
        L.log(text)
        rec = {"key": key, "name": name, "base": base_type, "text": text, "slots": {}}
        for slot in ("Ring 1", "Ring 2"):
            r = svc.what_if(slot=SLOT, equip_items={slot: text}, set_config=cfg)
            d = r.model_dump(mode="json")
            a = d.get("after_stats") or d.get("after") or {}
            L.log("  ", brief(f"{key} -> {slot}", a, base))
            rec["slots"][slot] = {k: a.get(k) for k in (
                "total_dps", "total_ehp", "life", "energy_shield", "fire_resist", "cold_resist",
                "lightning_resist", "chaos_resist", "attributes_met", "str_total", "dex_total",
                "int_total", "req_str", "req_dex", "req_int", "mana", "mana_net_sustain",
                "mana_sustainable", "mana_cost", "evasion")}
        out["candidates"].append(rec)
    L.dump_json(out, "ring_choice_char5.json")


if __name__ == "__main__":
    main()
