"""Reference endgame build probe for the Lightning Arrow Deadeye.

  uv run --project <POE2BRAIN_HOME> python -I scripts/sniper_ref.py
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sniper_lib as L  # noqa: E402

SLOT = "snip_ref"
IT = L.item

OFFENCE = ["Honed Instincts", "Clean Shot", "Heavy Ammunition", "Careful Aim", "Precision Salvo",
           "Locked On", "Vile Wounds", "Harness the Elements", "General Electric", "Essence of the Storm",
           "Surging Currents", "Catalysis", "Primal Sundering", "Exploit", "Death from Afar", "Storm Surge"]
SPEED = ["Agile Succession", "Flow Like Water", "Flow State", "Master Fletching", "Feathered Fletching"]
DEFENCE = ["Blur", "Catlike Agility", "Escape Velocity", "Freedom of Movement", "High Alert",
           "Mindful Awareness", "Shimmering", "Beastial Skin", "Subterfuge Mask", "The Wild Cat",
           "Enhanced Reflexes", "The Quick Fox", "Time Manipulation"]


def gear(tier):
    q20 = 20 if tier != "cheap" else 10
    if tier == "cheap":
        bow = IT("Artillery Bow", ["110% increased Physical Damage", "Adds 1 to 55 Lightning Damage",
                                   "Adds 17 to 26 Cold Damage", "+2 to Level of all Projectile Skills",
                                   "12% increased Attack Speed", "Gain 29 Life per enemy killed"], 46, q20)
        quiv = IT("Two-Point Quiver", ["+1 to Level of all Projectile Skills", "26% increased Damage with Bow Skills",
                                       "Adds 7 to 12 Cold Damage to Attacks", "+70 to maximum Life",
                                       "+30% to Lightning Resistance"], 48)
        helm = IT("Hunter Hood", ["+90 to maximum Life", "+30% to Fire Resistance", "+30% to Cold Resistance",
                                  "+30 to Dexterity"], 60)
        body = IT("Corsair Vest", ["+110 to maximum Life", "+30% to Lightning Resistance", "+35% to Fire Resistance",
                                   "+25 to Dexterity"], 60)
        gloves = IT("Fine Bracers", ["Adds 1 to 35 Lightning Damage to Attacks", "Adds 5 to 12 Physical Damage to Attacks",
                                     "+70 to maximum Life", "+30% to Cold Resistance"], 60)
        boots = IT("Flared Boots", ["30% increased Movement Speed", "+80 to maximum Life", "+30% to Fire Resistance",
                                    "+30% to Cold Resistance"], 60)
        amul = IT("Bloodstone Amulet", ["+30 to maximum Life", "+40 to Dexterity", "+16% to all Elemental Resistances"], 50)
        r1 = IT("Topaz Ring", ["Adds 1 to 25 Lightning Damage to Attacks", "+70 to maximum Life",
                               "+31% to Lightning Resistance"], 50)
        r2 = IT("Sapphire Ring", ["Adds 5 to 15 Cold Damage to Attacks", "+70 to maximum Life",
                                  "+31% to Cold Resistance"], 50)
        belt = IT("Forking Belt", ["+90 to maximum Life", "+31% to Fire Resistance", "+31% to Chaos Resistance"], 50)
    elif tier == "mid":
        bow = IT("Rider Bow", ["135% increased Physical Damage", "Adds 1 to 90 Lightning Damage",
                               "Adds 40 to 62 Cold Damage", "+3 to Level of all Projectile Skills",
                               "14% increased Attack Speed", "Gain 28 Mana per enemy killed"], 60, q20)
        quiv = IT("Two-Point Quiver", ["+1 to Level of all Projectile Skills", "35% increased Damage with Bow Skills",
                                       "Adds 14 to 22 Cold Damage to Attacks", "+90 to maximum Life",
                                       "+31% to Lightning Resistance"], 60)
        helm = IT("Viper Cap", ["+100 to maximum Life", "+31% to Fire Resistance", "+31% to Cold Resistance",
                                "+30 to Dexterity"], 60)
        body = IT("Exquisite Vest", ["+130 to maximum Life", "+31% to Lightning Resistance", "+36% to Fire Resistance",
                                     "+28 to Dexterity"], 65)
        gloves = IT("Hardened Bracers", ["Adds 1 to 3 Lightning Damage to Attacks", "+120 to maximum Life",
                                         "12% increased Attack Speed", "+31% to Cold Resistance"], 60)
        boots = IT("Leatherplate Boots", ["30% increased Movement Speed", "+100 to maximum Life",
                                          "+36% to Lightning Resistance", "+36% to Fire Resistance"], 65)
        amul = IT("Jade Amulet", ["+100 to maximum Life", "+30 to Dexterity", "+16% to all Elemental Resistances",
                                  "+40 to Spirit"], 65)
        r1 = IT("Topaz Ring", ["Adds 1 to 3 Lightning Damage to Attacks", "+90 to maximum Life",
                               "+31% to Lightning Resistance"], 60)
        r2 = IT("Sapphire Ring", ["Adds 16 to 25 Cold Damage to Attacks", "+90 to maximum Life",
                                  "+31% to Cold Resistance"], 65)
        belt = IT("Sinew Belt", ["+140 to maximum Life", "+31% to Fire Resistance", "+20% to Chaos Resistance"], 60)
    else:
        bow = IT("Warmonger Bow", ["170% increased Physical Damage", "Adds 1 to 160 Lightning Damage",
                                   "Adds 55 to 83 Cold Damage", "+3 to Level of all Projectile Skills",
                                   "15% increased Attack Speed", "Gain 35 Mana per enemy killed"], 82, 20)
        quiv = IT("Volant Quiver", ["+1 to Level of all Projectile Skills", "43% increased Damage with Bow Skills",
                                    "Adds 16 to 25 Cold Damage to Attacks", "+100 to maximum Life",
                                    "+31% to Lightning Resistance"], 82, 20)
        helm = IT("Corsair Cap", ["+150 to maximum Life", "+36% to Fire Resistance", "+36% to Cold Resistance",
                                  "+30 to Dexterity"], 82, 20)
        body = IT("Wyrmscale Coat", ["+225 to maximum Life", "+36% to Lightning Resistance", "+41% to Fire Resistance",
                                     "+31 to Dexterity"], 82, 20)
        gloves = IT("Barbed Bracers", ["Adds 1 to 4 Lightning Damage to Attacks", "+130 to maximum Life",
                                       "12% increased Attack Speed", "+36% to Cold Resistance"], 82, 20)
        boots = IT("Dragonscale Boots", ["30% increased Movement Speed", "+140 to maximum Life",
                                         "+36% to Lightning Resistance", "+36% to Fire Resistance"], 82, 20)
        amul = IT("Jade Amulet", ["+120 to maximum Life", "+30 to Dexterity", "+20 to Intelligence",
                                  "+16% to all Elemental Resistances", "+40 to Spirit"], 82)
        r1 = IT("Topaz Ring", ["Adds 1 to 4 Lightning Damage to Attacks", "+110 to maximum Life",
                               "+36% to Lightning Resistance"], 82)
        r2 = IT("Sapphire Ring", ["Adds 21 to 32 Cold Damage to Attacks", "+110 to maximum Life",
                                  "+36% to Cold Resistance"], 82)
        belt = IT("Sinew Belt", ["+160 to maximum Life", "+36% to Fire Resistance", "+20% to Chaos Resistance"], 82)
    return {"Weapon 1": bow, "Weapon 2": quiv, "Helmet": helm, "Body Armour": body, "Gloves": gloves,
            "Boots": boots, "Amulet": amul, "Ring 1": r1, "Ring 2": r2, "Belt": belt}


GROUPS = [
    L.group("Lightning Arrow", ["Fork", "Longshot II", "Elemental Focus", "Elemental Armament II"],
            L.gem_level_for("Lightning Arrow", 88), 20),
    L.group("Lightning Rod", ["Concentrated Area", "Longshot II", "Elemental Focus", "Deliberation"],
            L.gem_level_for("Lightning Rod", 88), 20),
    L.group("Electrocuting Arrow", ["Longshot II", "Elemental Focus", "Deliberation", "Elemental Armament II"],
            L.gem_level_for("Electrocuting Arrow", 88), 20),
    L.group("Magnetic Salvo", ["Longshot II", "Elemental Focus", "Deliberation", "Elemental Armament II"],
            L.gem_level_for("Magnetic Salvo", 88), 20),
    L.group("Voltaic Mark", [], L.gem_level_for("Voltaic Mark", 88), 20),
    L.group("Herald of Thunder", [], L.gem_level_for("Herald of Thunder", 88), 20,
            spirit_slot="Weapon 1", include=False),
    L.group("Wind Dancer", [], L.gem_level_for("Wind Dancer", 88), 20,
            spirit_slot="Weapon 1", include=False),
]

CONFIG = {"enemyIsBoss": "Pinnacle", "conditionEnemyShocked": True, "enemyDistance": 60,
          "useFrenzyCharges": False,
          # permanent (check-type) campaign quest rewards — engine defaults them on, we export them
          # explicitly so the build is reproducible and the audit stops flagging them
          "questAct 1ClearfellBeira": True,
          "questAct 1FreythornKing In The Mists": True,
          "questAct 1Ogham ManorCandlemass": True,
          "questAct 2Spires of DesharSisters of Garukhan Shrine": True,
          "questAct 3Azak BogIgnagduk": True,
          "questAct 3Jiquani's MachinariumBlackjaw": True,
          "questAct 4Eye of HinekoraSilent Hall": True,
          # 1.0 moved these to Acts 5-6; the engine keys them by Description ("Interlude N").
          # A key that does not exist is silently ignored, so the names below come from
          # Data/QuestRewards.lua, not from the in-game act numbering.
          "questInterlude 2Khari CrossingMolten Shrine": True,
          "questInterlude 3Kriar VillageLythara": True,
          # list-type quest rewards default to "Nothing"; pick the ones a real character takes
          "questAct 4Halls Of The DeadTawhoa's Test": "+5 to Dexterity",
          "questAct 4Halls Of The DeadTasalio's Test": "+5 to Intelligence",
          "questAct 4Halls Of The DeadNgamahu's Test": "+5 to Strength",
          "questInterlude 2QimahSeven Pillars": "+5 to all Attributes",
          "questAct 3Venom CryptsVenom Draught": "25% increased Mana Regeneration Rate",
          "questAct 4Eye of HinekoraTribal Medicine":
              "30% increased Global Armour, Evasion and Energy Shield",
          "questAct 4Abandoned PrisonGoddess of Justice": "30% increased Mana Recovery from Flasks",
          "questAct 2Valley of the TitansMedallion": "30% increased Charm Charges Gained\n\t+1 Charm Slot"}


def main():
    ap = argparse.ArgumentParser(description="Reference endgame build probe")
    ap.parse_args()
    svc = L.service()
    ids, steps = L.path_to_targets(OFFENCE + SPEED + DEFENCE)
    off = [s["cumulative"] for s in steps[:len(OFFENCE)]][-1]
    spd = [s["cumulative"] for s in steps[len(OFFENCE):len(OFFENCE) + len(SPEED)]][-1]
    tot = steps[-1]["cumulative"]
    L.log(f"points: offence={off} +speed={spd - off} +defence={tot - spd} = {tot}")
    for tier in ("good",):
        xml = L.build_xml(88, GROUPS, gear(tier), ids, ["Projectile Proximity Specialisation", "Endless Munitions",
                                                        "Gathering Winds", "Mirage Deadeye"], ["Far Shot"], CONFIG)
        st = L.load(svc, SLOT, xml)
        L.log(tier, L.brief(st))
        raw = svc.bridge.call("get_build_summary", {"slot": SLOT, "includeItemRaw": False})
        L.log("SKILLS RAW:", json.dumps(raw.get("skills"), ensure_ascii=False)[:3000])
        ch = raw.get("character") or {}
        L.log("character:", {k: ch.get(k) for k in ("passivePointsUsed", "ascendancyPointsUsed")})
        for gi in (1, 2, 3, 4):
            rep = svc.rank_support_gems(slot=SLOT, group_index=gi, max_tier=5, include_lineage=False, top_n=14)
            d = rep.model_dump(mode="json")
            L.log(f"--- supports group {gi}: {d.get('active_skill_label')} sockets={d.get('max_support_sockets')} full={d.get('supports_full')}")
            for c in d.get("candidates") or []:
                L.log("   ", json.dumps(c, ensure_ascii=False)[:330])
        L.save_slot(svc, SLOT)


if __name__ == "__main__":
    main()
