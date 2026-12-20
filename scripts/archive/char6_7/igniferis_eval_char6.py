"""Evaluate Igniferis amulet swap on level-32 char (ninja_char6, current Eagle Fists gloves).

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/igniferis_eval_char6.py
"""
import sys
import xml.etree.ElementTree as ET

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

IGNIFERIS = """Rarity: UNIQUE
Igniferis
Crimson Amulet
Unique ID: igniferis_user
Item Level: 35
Implicits: 1
2.3 Life Regeneration per second
Grants Skill: Level 9 Warmth
+17% to Fire Resistance
26% increased Mana Regeneration Rate
25% increased Light Radius
Life Recovery from Regeneration is not applied
Every 4 seconds, Recover 4 Life for every 0.5 Life Recovery per second from Regeneration
"""

IGNIFERIS_NO_GRANT = """Rarity: UNIQUE
Igniferis
Crimson Amulet
Unique ID: igniferis_user2
Item Level: 35
Implicits: 1
2.3 Life Regeneration per second
+17% to Fire Resistance
26% increased Mana Regeneration Rate
25% increased Light Radius
Life Recovery from Regeneration is not applied
Every 4 seconds, Recover 4 Life for every 0.5 Life Recovery per second from Regeneration
"""


def brief(tag, a, base):
    d0, e0 = base.get("total_dps") or 1, base.get("total_ehp") or 1
    vals = {}
    for key in ("life", "energy_shield", "mana", "mana_net_sustain", "fire_resist", "cold_resist",
                "lightning_resist", "chaos_resist", "evasion", "evade_chance", "deflect_chance",
                "spirit_total", "spirit_reserved", "phys_max_hit", "fire_max_hit", "cold_max_hit",
                "lightning_max_hit", "chaos_max_hit", "life_recovery", "life_regen", "mana_regen",
                "life_regen_per_second", "mana_regen_per_second", "total_dps", "total_ehp",
                "attributes_met", "req_str", "req_dex", "req_int", "str_total", "dex_total",
                "int_total"):
        if key in a:
            vals[key] = a[key]
    dps = a.get("total_dps") or 0
    ehp = a.get("total_ehp") or 0
    return (f"{tag:<22} dps={round(dps):>6,} ({(dps / d0 - 1) * 100:+5.1f}%) "
            f"ehp={round(ehp):>5,} ({(ehp / e0 - 1) * 100:+5.1f}%) life={round(a.get('life') or 0)} "
            f"es={round(a.get('energy_shield') or 0)} mana={round(a.get('mana') or 0)} "
            f"mana/s={round(a.get('mana_net_sustain') or 0, 2)} "
            f"res={round(a.get('fire_resist') or 0)}/{round(a.get('cold_resist') or 0)}/"
            f"{round(a.get('lightning_resist') or 0)}/{round(a.get('chaos_resist') or 0)} "
            f"spirit={a.get('spirit_total')}/{a.get('spirit_reserved')} "
            f"hits phys/fire/cold/light/chaos={round(a.get('phys_max_hit') or 0)}/"
            f"{round(a.get('fire_max_hit') or 0)}/{round(a.get('cold_max_hit') or 0)}/"
            f"{round(a.get('lightning_max_hit') or 0)}/{round(a.get('chaos_max_hit') or 0)}"), vals


def main():
    svc = L.service()
    L.ensure_loaded(svc, SLOT)
    svc.set_config(CFG, slot=SLOT)
    r0 = svc.what_if(slot=SLOT, equip_items={"Gloves": CURRENT_GLOVES}, set_config=CFG)
    d0 = r0.model_dump(mode="json")
    base = d0.get("after_stats") or d0.get("after") or {}
    line, _ = brief("old amulet", base, base)
    L.log(line)
    out = {"base": base, "cases": {}}
    for tag, text in (("Igniferis", IGNIFERIS), ("Igniferis (no grant line)", IGNIFERIS_NO_GRANT)):
        L.log("---", tag)
        L.log(text)
        r = svc.what_if(slot=SLOT, equip_items={"Gloves": CURRENT_GLOVES, "Amulet": text}, set_config=CFG)
        d = r.model_dump(mode="json")
        a = d.get("after_stats") or d.get("after") or {}
        line, vals = brief(tag, a, base)
        L.log(line)
        L.log("  fields:", {k: a.get(k) for k in sorted(a) if any(s in k.lower() for s in (
            "regen", "recoup", "recover", "leech", "recovery", "sustain", "skill", "reserved", "spirit"))})
        out["cases"][tag] = {"line": line, **vals}
    # Load full build with item swapped to inspect skill groups and audit
    root = ET.parse("F:/JAVA/POE2/reports/ninja_char6.xml").getroot()
    for it in root.find("Items").findall("Item"):
        lines = (it.text or "").strip().splitlines()
        nm = lines[1] if len(lines) > 1 else ""
        if nm == "Dragon Medallion":
            it.text = "\n" + IGNIFERIS
        if nm == "Dragon Grip":
            it.text = "\n" + CURRENT_GLOVES
    xml = ET.tostring(root, encoding="unicode")
    slot = "tmp_igni"
    svc.bridge.call("load_build_xml", {"slot": slot, "xml": xml, "name": slot})
    svc.set_config(CFG, slot=slot)
    st = svc.get_stats(slot=slot)
    raw = st.model_dump(mode="json")
    L.log("full stats selected:", {k: raw.get(k) for k in (
        "level", "main_skill", "skill_groups", "active_skills", "total_dps", "total_ehp",
        "life", "energy_shield", "mana", "mana_net_sustain", "mana_sustainable",
        "spirit_total", "spirit_reserved", "fire_resist", "cold_resist", "lightning_resist",
        "chaos_resist", "evade_chance", "phys_max_hit", "fire_max_hit", "cold_max_hit",
        "lightning_max_hit", "chaos_max_hit")})
    L.log("all stat keys with regen/mana/recoup/recover/life:", {k: v for k, v in raw.items()
          if any(s in k.lower() for s in ("regen", "recoup", "recover", "sustain", "leech"))})
    aud = svc.audit_build(slot=slot).model_dump(mode="json")
    L.log("audit:", {k: aud.get(k) for k in ("dps_inflation_pct", "unparsed_modifiers", "warnings")})
    out["full_stats"] = {k: raw.get(k) for k in (
        "main_skill", "skill_groups", "active_skills", "total_dps", "total_ehp", "life",
        "energy_shield", "mana", "mana_net_sustain", "mana_sustainable", "spirit_total",
        "spirit_reserved", "fire_resist", "cold_resist", "lightning_resist", "chaos_resist",
        "evade_chance", "phys_max_hit", "fire_max_hit", "cold_max_hit", "lightning_max_hit",
        "chaos_max_hit")}
    out["audit"] = {k: aud.get(k) for k in ("dps_inflation_pct", "unparsed_modifiers", "warnings")}
    L.dump_json(out, "igniferis_eval_char6.json")


if __name__ == "__main__":
    main()
