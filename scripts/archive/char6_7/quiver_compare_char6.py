"""Compare current Hypotonic Nails quiver vs two found quivers on level-32 char (ninja_char6).

Baseline uses the character's currently worn gloves ("Eagle Fists" / Firm Bracers) since
the last PoB code still had older Dragon Grip gloves.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/quiver_compare_char6.py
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

CURRENT_QUIVER = """Rarity: RARE
Hypnotic Nails
Fire Quiver
Unique ID: 6ea0f493b30fb2e2195d22634a62724278906ea8432a724adb8680f52ed304e5
Item Level: 23
LevelReq: 12
Implicits: 1
Adds 3 to 5 Fire damage to Attacks
Adds 1 to 10 Lightning damage to Attacks
Adds 5 to 9 Cold damage to Attacks
Adds 1 to 3 Physical Damage to Attacks
Gain 9 Life per enemy killed
Gain 4 Mana per enemy killed
+14% Surpassing chance to Pierce a target
"""

QUIVER_A = """Rarity: RARE
Vampiric Needle
Broadhead Quiver
Unique ID: quiver_test_a
Item Level: 33
LevelReq: 12
Implicits: 1
Adds 1 to 3 Physical Damage to Attacks
Adds 2 to 3 Fire Damage to Attacks
Adds 6 to 9 Cold Damage to Attacks
14% increased Critical Damage Bonus for Attack Damage
Gain 8 Life per enemy killed
"""

QUIVER_B = """Rarity: RARE
Defiled Brand
Blunt Quiver
Unique ID: quiver_test_b
Item Level: 33
LevelReq: 32
Implicits: 1
34% increased Stun Buildup
Adds 3 to 8 Physical Damage to Attacks
+12% Surpassing chance to Pierce a target
+12 to Dexterity
Gain 9 Life per enemy killed
"""


def brief(tag, a, base):
    d0, e0 = base["total_dps"] or 1, base["total_ehp"] or 1
    dps = a.get("total_dps") or 0
    ehp = a.get("total_ehp") or 0
    res = [round(a.get(k) or 0) for k in ("fire_resist", "cold_resist", "lightning_resist", "chaos_resist")]
    return (f"{tag:<28} dps={round(dps):>6,} ({(dps / d0 - 1) * 100:+5.1f}%) "
            f"ehp={round(ehp):>5,} ({(ehp / e0 - 1) * 100:+5.1f}%) life={round(a.get('life') or 0):>4} "
            f"ev={round(a.get('evasion') or 0):>4} res={res[0]}/{res[1]}/{res[2]}/{res[3]} "
            f"mana={round(a.get('mana') or 0)} mana/s={round(a.get('mana_net_sustain') or 0, 2)} "
            f"aps={round(a.get('attack_cast_speed') or 0, 2)} crit={round(a.get('crit_chance') or 0, 2)} "
            f"critmult={round(a.get('crit_multiplier') or 0, 2)} "
            f"attrs={a.get('attributes_met')} str/dex/int={a.get('str_total')}/{a.get('dex_total')}/{a.get('int_total')} "
            f"req={a.get('req_str')}/{a.get('req_dex')}/{a.get('req_int')}")


def main():
    svc = L.service()
    L.ensure_loaded(svc, SLOT)
    svc.set_config(CFG, slot=SLOT)

    # baseline with current gloves + current quiver
    r0 = svc.what_if(slot=SLOT, equip_items={"Gloves": CURRENT_GLOVES}, set_config=CFG)
    d0 = r0.model_dump(mode="json")
    base = d0.get("after_stats") or d0.get("after") or {}
    L.log("BASE (current gloves + Hypnotic Nails):", brief("base", base, base))

    cases = [
        ("current Hypnotic Nails", CURRENT_QUIVER),
        ("A Vampiric Needle (Broadhead)", QUIVER_A),
        ("B Defiled Brand (Blunt)", QUIVER_B),
    ]
    out = {"base": base, "cases": {}}
    for tag, qtext in cases:
        L.log("---", tag)
        L.log(qtext)
        r = svc.what_if(slot=SLOT, equip_items={"Gloves": CURRENT_GLOVES, "Weapon 2": qtext}, set_config=CFG)
        d = r.model_dump(mode="json")
        a = d.get("after_stats") or d.get("after") or {}
        line = brief(tag, a, base)
        L.log(line)
        out["cases"][tag] = {k: a.get(k) for k in (
            "total_dps", "total_ehp", "life", "energy_shield", "evasion", "evade_chance",
            "fire_resist", "cold_resist", "lightning_resist", "chaos_resist", "mana",
            "mana_net_sustain", "mana_sustainable", "mana_cost", "attack_cast_speed",
            "crit_chance", "crit_multiplier", "attributes_met", "str_total", "dex_total",
            "int_total", "req_str", "req_dex", "req_int")}
        out["cases"][tag]["log_line"] = line
    L.dump_json(out, "quiver_compare_char6.json")


if __name__ == "__main__":
    main()
