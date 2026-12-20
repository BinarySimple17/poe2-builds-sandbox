"""Compare new rings vs actual current pair: Storm Whorl + Phoenix Grasp (Topaz) on char6.

Baseline: ninja_char6 (level 32) with current Eagle Fists gloves and Dragon Medallion amulet,
Ring 1 = Storm Whorl (+29 mana), Ring 2 = Phoenix Grasp (+23% lightning, 1-18 lightning, +35 life).

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/ring_compare_char7.py
"""
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402

SLOT = "ninja_char6"
CFG = S.stage_config(32)
CFG.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
            "resistancePenalty": -20})

CURRENT_GLOVES = """Rarity: RARE
Eagle Fists
Firm Bracers
Unique ID: gloves_current
Item Level: 27
Quality: 0
Sockets: S
Rune: Lesser Iron Rune
LevelReq: 12
Implicits: 1
{enchant}{rune}14% increased Armour, Evasion and Energy Shield
Adds 3 to 4 Physical Damage to Attacks
+4% to Chaos Resistance
+6% to Fire Resistance
+12% to Cold Resistance
"""

PHOENIX = """Rarity: RARE
Phoenix Grasp
Topaz Ring
Unique ID: ring_phoenix_current
Item Level: 28
LevelReq: 19
Implicits: 1
+23% to Lightning Resistance
Adds 1 to 18 Lightning Damage to Attacks
+35 to maximum Life
Gain 9 Life per enemy killed
14% increased Rarity of Items found
"""

RING_A = """Rarity: RARE
Dusky Rim
Emerald Ring
Unique ID: ring_test_a
Item Level: 38
LevelReq: 26
Implicits: 1
+141 to Accuracy Rating
Adds 4 to 7 Physical Damage to Attacks
15% increased Fire Damage
+14% to Cold Resistance
5.2 Life Regeneration per second
"""

RING_B = """Rarity: RARE
Grieving Grip
Topaz Ring
Unique ID: ring_test_b
Item Level: 38
LevelReq: 20
Implicits: 1
+25% to Lightning Resistance
Adds 4 to 8 Cold Damage to Attacks
Adds 3 to 8 Physical Damage to Attacks
16% increased Chaos Damage
+20% to Lightning Resistance
9% increased Cast Speed
"""


def brief(tag, a, base):
    d0, e0 = base.get("total_dps") or 1, base.get("total_ehp") or 1
    dps = a.get("total_dps") or 0
    ehp = a.get("total_ehp") or 0
    res = [round(a.get(k) or 0) for k in ("fire_resist", "cold_resist", "lightning_resist", "chaos_resist")]
    hits = [round(a.get(k) or 0) for k in ("phys_max_hit", "fire_max_hit", "cold_max_hit",
                                           "lightning_max_hit", "chaos_max_hit")]
    return (f"{tag:<34} dps={round(dps):>6,} ({(dps / d0 - 1) * 100:+5.1f}%) "
            f"ehp={round(ehp):>5,} ({(ehp / e0 - 1) * 100:+5.1f}%) life={round(a.get('life') or 0):>4} "
            f"es={round(a.get('energy_shield') or 0):>3} mana={round(a.get('mana') or 0):>3} "
            f"mana/s={round(a.get('mana_net_sustain') or 0, 2):>6} "
            f"res={res[0]}/{res[1]}/{res[2]}/{res[3]} "
            f"hits={hits[0]}/{hits[1]}/{hits[2]}/{hits[3]}/{hits[4]} "
            f"attrs={a.get('attributes_met')} str/dex/int={a.get('str_total')}/{a.get('dex_total')}/{a.get('int_total')} "
            f"req={a.get('req_str')}/{a.get('req_dex')}/{a.get('req_int')}")


def main():
    svc = L.service()
    L.ensure_loaded(svc, SLOT)
    svc.set_config(CFG, slot=SLOT)
    base_eq = {"Gloves": CURRENT_GLOVES, "Ring 2": PHOENIX}
    r0 = svc.what_if(slot=SLOT, equip_items=base_eq, set_config=CFG)
    d0 = r0.model_dump(mode="json")
    base = d0.get("after_stats") or d0.get("after") or {}
    L.log("BASE:", brief("Storm Whorl + Phoenix Grasp", base, base))
    out = {"base": base, "cases": {}}
    cases = [
        ("A (Emerald) in Ring 1", {**base_eq, "Ring 1": RING_A}),
        ("A (Emerald) in Ring 2", {**base_eq, "Ring 2": RING_A}),
        ("B (Topaz) in Ring 1", {**base_eq, "Ring 1": RING_B}),
        ("B (Topaz) in Ring 2", {**base_eq, "Ring 2": RING_B}),
        ("A Ring1 + B Ring2", {**base_eq, "Ring 1": RING_A, "Ring 2": RING_B}),
        ("B Ring1 + A Ring2", {**base_eq, "Ring 1": RING_B, "Ring 2": RING_A}),
        ("B Ring1 + Phoenix Ring2", {**base_eq, "Ring 1": RING_B}),
    ]
    for tag, equip in cases:
        L.log("---", tag)
        r = svc.what_if(slot=SLOT, equip_items=equip, set_config=CFG)
        d = r.model_dump(mode="json")
        a = d.get("after_stats") or d.get("after") or {}
        line = brief(tag, a, base)
        L.log(line)
        out["cases"][tag] = {k: a.get(k) for k in (
            "total_dps", "total_ehp", "life", "energy_shield", "mana", "mana_net_sustain",
            "mana_regen", "life_regen", "fire_resist", "cold_resist", "lightning_resist",
            "chaos_resist", "evade_chance", "phys_max_hit", "fire_max_hit", "cold_max_hit",
            "lightning_max_hit", "chaos_max_hit", "attributes_met", "str_total", "dex_total",
            "int_total", "req_str", "req_dex", "req_int", "crit_chance", "crit_multiplier",
            "attack_cast_speed", "accuracy", "hit_chance")}
        out["cases"][tag]["log_line"] = line
    L.dump_json(out, "ring_compare_char7.json")


if __name__ == "__main__":
    main()
