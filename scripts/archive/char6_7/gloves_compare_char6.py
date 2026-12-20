"""Compare in-game current gloves vs found Bound Bracers on imported level-32 char (ninja_char6).

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/gloves_compare_char6.py
"""
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402

SLOT = "ninja_char6"
CFG = S.stage_config(32)
CFG.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
            "resistancePenalty": -20})

CURRENT = """Rarity: RARE
Eagle Fists
Firm Bracers
{evasion}Unique ID: gloves_current
Item Level: 27
Quality: 0
Sockets: S
Rune: Lesser Iron Rune
LevelReq: 12
Implicits: 1
{{enchant}}{{rune}}14% increased Armour, Evasion and Energy Shield
Adds 3 to 4 Physical Damage to Attacks
+4% to Chaos Resistance
+6% to Fire Resistance
+12% to Cold Resistance
"""

CANDIDATE = """Rarity: RARE
Blessed Grip
Bound Bracers
{evasion}Unique ID: gloves_candidate
Item Level: 33
Quality: 0
Sockets: S
{Rune}LevelReq: 24
Implicits: {imp}
{RuneMods}16% increased Evasion Rating
+13 to maximum Life
+33 to Evasion Rating
Adds 1 to 3 Physical Damage to Attacks
+12 to Dexterity
Gain 4 Life per Enemy Hit with Attacks
"""

CANDIDATE_NO_RUNE = """Rarity: RARE
Blessed Grip
Bound Bracers
{evasion}Unique ID: gloves_candidate_norune
Item Level: 33
Quality: 0
Sockets: S
LevelReq: 24
Implicits: 0
16% increased Evasion Rating
+13 to maximum Life
+33 to Evasion Rating
Adds 1 to 3 Physical Damage to Attacks
+12 to Dexterity
Gain 4 Life per Enemy Hit with Attacks
"""

RUNE_IMPLICIT = "{enchant}{rune}14% increased Armour, Evasion and Energy Shield"


def current(evasion=""):
    return CURRENT.format(evasion=f"Evasion: {evasion}\n" if evasion else "").replace("{{", "{").replace("}}", "}")


def candidate(evasion="", rune=True):
    if not rune:
        return CANDIDATE_NO_RUNE.format(evasion=f"Evasion: {evasion}\n" if evasion else "")
    return CANDIDATE.format(
        evasion=f"Evasion: {evasion}\n" if evasion else "",
        Rune="Rune: Lesser Iron Rune\n",
        imp=1,
        RuneMods=RUNE_IMPLICIT + "\n",
    )


def brief(tag, a, base):
    d0, e0 = base["total_dps"] or 1, base["total_ehp"] or 1
    dps = a.get("total_dps") or 0
    ehp = a.get("total_ehp") or 0
    res = [round(a.get(k) or 0) for k in ("fire_resist", "cold_resist", "lightning_resist", "chaos_resist")]
    return (f"{tag:<26} dps={round(dps):>6,} ({(dps / d0 - 1) * 100:+5.1f}%) "
            f"ehp={round(ehp):>5,} ({(ehp / e0 - 1) * 100:+5.1f}%) life={round(a.get('life') or 0):>4} "
            f"es={round(a.get('energy_shield') or 0):>3} ev={round(a.get('evasion') or 0):>4} "
            f"ev%={round(a.get('evade_chance') or 0)} res={res[0]}/{res[1]}/{res[2]}/{res[3]} "
            f"mana={round(a.get('mana') or 0)} mana/s={round(a.get('mana_net_sustain') or 0, 2)} "
            f"attrs={a.get('attributes_met')} str/dex/int={a.get('str_total')}/{a.get('dex_total')}/{a.get('int_total')} "
            f"req={a.get('req_str')}/{a.get('req_dex')}/{a.get('req_int')} "
            f"evade_chance={a.get('evade_chance')}")


def main():
    svc = L.service()
    L.ensure_loaded(svc, SLOT)
    svc.set_config(CFG, slot=SLOT)
    base = L.summary(svc.get_stats(slot=SLOT))
    L.log("char6 (with old Dragon Grip):", brief("char6 loaded", base, base))
    cases = [
        ("current Firm (rune)", current("")),
        ("current Firm +Ev35", current("35")),
        ("candidate no rune", candidate("", rune=False)),
        ("candidate +rune", candidate("", rune=True)),
        ("candidate +rune Ev97", candidate("97", rune=True)),
    ]
    out = {"char6_base": base, "cases": {}}
    for i, (tag, text) in enumerate(cases):
        L.log("---", tag)
        L.log(text)
        r = svc.what_if(slot=SLOT, equip_items={"Gloves": text}, set_config=CFG)
        d = r.model_dump(mode="json")
        a = d.get("after_stats") or d.get("after") or {}
        line = brief(tag, a, base)
        L.log(line)
        out["cases"][tag] = {k: a.get(k) for k in (
            "total_dps", "total_ehp", "life", "energy_shield", "evasion", "evade_chance",
            "armour", "fire_resist", "cold_resist", "lightning_resist", "chaos_resist",
            "mana", "mana_net_sustain", "mana_sustainable", "mana_cost", "attributes_met",
            "str_total", "dex_total", "int_total", "req_str", "req_dex", "req_int")}
        out["cases"][tag]["log_line"] = line
    L.dump_json(out, "gloves_compare_char6.json")


if __name__ == "__main__":
    main()
