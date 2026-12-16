"""Evaluate stash items (docs/items.txt, parsed to reports/items_ru_parsed.json) on
the imported level-23 character slot ninja_char3 via PoB2 what-if.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/items_stash_eval.py
"""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402

SLOT = "ninja_char3"
ACT2 = {"resistancePenalty": -10, "enemyIsBoss": "None", "enemyDistance": 10,
        "conditionEnemyShocked": False,
        "questAct 1ClearfellBeira": True,
        "questAct 1FreythornKing In The Mists": True,
        "questAct 1Ogham ManorCandlemass": True}


def mk(name, base, mods, ilvl=20, req=16, levelreq=1, props=None, implicits=None,
       rarity="RARE"):
    lines = [f"Rarity: {rarity}", name, base]
    for p in (props or []):
        lines.append(p)
    lines += [f"Unique ID: test_{abs(hash(name + base)) % 100000}",
              f"Item Level: {ilvl}", f"LevelReq: {levelreq}"]
    imp = implicits or []
    lines.append(f"Implicits: {len(imp)}")
    lines += imp
    lines += mods
    return "\n".join(lines) + "\n"


ITEMS = [
    # (key, item#, slot, title, text)
    ("h4", 4, "Helmet", "Войлочная шляпа (Восто рж. спаситель) #4",
     mk("Joyous Saviour", "Felt Cap", [
         "9% increased Evasion Rating", "+6 to maximum Mana", "+13 to maximum Mana",
         "+10 to Intelligence"], ilvl=13, levelreq=10, props=["Evasion: 63"])),
    ("h9", 9, "Helmet", "Химерический спаситель (Felt Cap) #9",
     mk("Chimeric Saviour", "Felt Cap", [
         "+33 to maximum Life", "15% increased Evasion Rating", "+16 to maximum Life",
         "11% increased Critical Hit Chance", "+6 to Dexterity"],
        ilvl=18, levelreq=12, props=["Evasion: 67"])),
    ("h10", 10, "Helmet", "Катастрофический ореол (Felt Cap) #10",
     mk("Catastrophic Halo", "Felt Cap", [
         "+31 to maximum Mana", "19% increased Evasion Rating", "+14 to maximum Life",
         "+14% to Lightning Resistance", "+7% to Fire Resistance", "+10 to Dexterity"],
        ilvl=17, levelreq=12, props=["Evasion: 69"])),
    ("h22", 22, "Helmet", "Разрушительный кров (Iron Crown) #22",
     mk("Ruinous Blood", "Iron Crown", [
         "+14 to Armour", "+7 to maximum Energy Shield",
         "9% increased Rarity of Items found", "20% increased Armour and Energy Shield",
         "+11 to maximum Mana", "3.9 Life Regeneration per second",
         "+25 to Accuracy Rating", "+13% to Lightning Resistance"],
        ilvl=19, levelreq=12, props=["Armour: 48", "Energy Shield: 24"])),
    ("b23", 23, "Body Armour", "Звериный авторитет (Shrouded Vest) #23",
     mk("Bestial Authority", "Shrouded Vest", [
         "2 to 4 Physical Thorns damage", "+18 to maximum Life", "+13 to Evasion Rating",
         "16% increased Evasion Rating", "+7 to Dexterity", "+10 to Stun Threshold",
         "5.4 Life Regeneration per second"],
        ilvl=23, levelreq=16, props=["Evasion: 164"])),
    ("b25", 25, "Body Armour", "Энтропическое отражение (Bone Raiment) #25",
     mk("Entropic Reflection", "Bone Raiment", [
         "11% increased Energy Shield", "+8 to maximum Life", "+32 to Spirit",
         "+26 to maximum Life", "+7% to Lightning Resistance"],
        ilvl=20, levelreq=16, props=["Energy Shield: 60"])),
    ("b7", 7, "Body Armour", "Солнечный спаситель (Marabout Garb) #7",
     mk("Solar Saviour", "Marabout Garb", [
         "20% increased Evasion and Energy Shield", "+12 to maximum Life",
         "+13% to Cold Resistance", "+10 to Dexterity", "+16 to Stun Threshold"],
        ilvl=17, levelreq=16, props=["Evasion: 85", "Energy Shield: 36"])),
    ("g33", 33, "Gloves", "Роковые гвозди (Stocky Mitts) #33",
     mk("Fatal Nails", "Stocky Mitts", [
         "+45 to Armour", "+9% to Lightning Resistance", "+12 to Dexterity",
         "+6% to Fire Resistance"], ilvl=13, levelreq=8, props=["Armour: 60"])),
    ("g32", 32, "Gloves", "Нежелающие гвозди (Stocky Mitts) #32",
     mk("Loath Nails", "Stocky Mitts", [
         "Adds 2 to 3 Fire Damage to Attacks", "+14 to Accuracy Rating",
         "+11 to maximum Life", "+6 to Dexterity", "Gain 6 Life per enemy killed"],
        ilvl=7, levelreq=1, props=["Quality: +5%", "Armour: 16"])),
    ("boot8", 8, "Boots", "Здоровые Меховые сапоги облака #8",
     mk("Healthy Secured Leggings of the Cloud", "Secured Leggings", [
         "+24 to maximum Life", "+6% to Lightning Resistance"],
        ilvl=17, levelreq=16, props=["Armour: 41", "Energy Shield: 15"])),
    ("belt5", 5, "Belt", "Фениксовая верность (Wide Belt) #5",
     mk("Phoenix Loyalty", "Wide Belt", [
         "+19 to Armour", "9% increased Mana Recovery from Flasks",
         "7% increased Charm Charges gained", "+10 to Strength"],
        ilvl=14, levelreq=14,
        implicits=["28% increased Flask Charges gained", "Has 1 Charm Slot"])),
    ("belt34", 34, "Belt", "Ремень из сыромятной кожи #34",
     mk("Rawhide Belt", "Rawhide Belt", [], ilvl=13, levelreq=1, rarity="NORMAL",
        implicits=["35% increased Life Recovery from Flasks", "Has 1 Charm Slot"])),
    ("r11", 11, "Ring 1", "Нечестивое Кольцо с рубином #11",
     mk("Impious Ruby Ring of the Flatworm", "Ruby Ring", [
         "12% increased Chaos Damage", "3.3 Life Regeneration per second"],
        ilvl=13, levelreq=8, implicits=["+20% to Fire Resistance"])),
    ("r16", 16, "Ring 1", "Кольцо с сапфиром #16",
     mk("Sapphire Ring", "Sapphire Ring", [], ilvl=12, levelreq=12, rarity="NORMAL",
        implicits=["+21% to Cold Resistance"])),
    ("r12", 12, "Ring 1", "Кольцо с лазуритом #12",
     mk("Lazuli Ring", "Lazuli Ring", [], ilvl=11, levelreq=1, rarity="NORMAL",
        implicits=["+20 to maximum Mana"])),
    ("a19", 19, "Amulet", "Звериная цепь (Azure Amulet) #19",
     mk("Beast Collar", "Azure Amulet", [
         "13% increased Evasion Rating", "+14 to maximum Energy Shield",
         "+2 to all Attributes", "10% increased Critical Hit Chance"],
        ilvl=7, levelreq=4, implicits=["25% increased Mana Regeneration Rate"])),
    ("a13", 13, "Amulet", "Крепкий Алый амулет углей #13",
     mk("Sturdy Crimson Amulet of Embers", "Crimson Amulet", [
         "+16 to maximum Life", "+8% to Fire Resistance"],
        ilvl=10, levelreq=1, implicits=["2.2 Life Regeneration per second"])),
    ("q35", 35, "Weapon 2", "Покалывающий Broadhead Quiver #35",
     mk("Shocking Broadhead Quiver of Skill", "Broadhead Quiver", [
         "Adds 1 to 4 Lightning Damage to Attacks", "6% increased Attack Speed"],
        ilvl=7, levelreq=1,
        implicits=["Adds 1 to 3 Physical Damage to Attacks"])),
    ("q28", 28, "Weapon 2", "Рассекающий Broadhead Quiver #28",
     mk("Cleaving Broadhead Quiver of Success", "Broadhead Quiver", [
         "Adds 2 to 3 Physical Damage to Attacks", "Gain 5 Life per enemy killed"],
        ilvl=13, levelreq=1,
        implicits=["Adds 1 to 3 Physical Damage to Attacks"])),
    ("q30", 30, "Weapon 2", "Прохладный Broadhead Quiver #30",
     mk("Cool Broadhead Quiver of Victory", "Broadhead Quiver", [
         "Adds 1 to 3 Cold Damage to Attacks", "Gain 9 Life per enemy killed"],
        ilvl=20, levelreq=8,
        implicits=["Adds 1 to 3 Physical Damage to Attacks"])),
    ("w31", 31, "Weapon 1", "Прохладный Composite Bow угрозы #31",
     mk("Chilling Composite Bow of Menace", "Composite Bow", [
         "Adds 1 to 4 Cold Damage", "14% increased Critical Hit Chance"],
        ilvl=23, levelreq=22,
        props=["Physical Damage: 19-31", "Cold Damage: 1-4",
               "Critical Hit Chance: 5.70%", "Attacks per Second: 1.20"])),
    ("w24", 24, "Weapon 1", "Загнутый лук (Recurve Bow) #24",
     mk("Recurve Bow", "Recurve Bow", [], ilvl=20, levelreq=16, rarity="NORMAL",
        props=["Physical Damage: 15-31", "Critical Hit Chance: 5.00%",
               "Attacks per Second: 1.10"])),
]

# combos: list of (key, [(slot, text), ...])
BY_KEY = {k: t for k, _, _, _, t in ITEMS}
COMBOS = [
    ("belt5 + h10", [("Belt", BY_KEY["belt5"]), ("Helmet", BY_KEY["h10"])]),
    ("belt5 + b25", [("Belt", BY_KEY["belt5"]), ("Body Armour", BY_KEY["b25"])]),
    ("belt5 + h9", [("Belt", BY_KEY["belt5"]), ("Helmet", BY_KEY["h9"])]),
    ("h10 + r11", [("Helmet", BY_KEY["h10"]), ("Ring 1", BY_KEY["r11"])]),
    ("b25 (spirit) + h10", [("Body Armour", BY_KEY["b25"]), ("Helmet", BY_KEY["h10"])]),
]


def row(a, d0, e0):
    dps = a.get("total_dps") or 0
    ehp = a.get("total_ehp") or 0
    return {
        "dps": round(dps), "dps_pct": round((dps / d0 - 1) * 100, 1),
        "ehp": round(ehp), "ehp_pct": round((ehp / e0 - 1) * 100, 1),
        "life": round(a.get("life") or 0),
        "es": round(a.get("energy_shield") or 0),
        "evasion": round(a.get("evasion") or 0),
        "res": [round(a.get("fire_resist") or 0), round(a.get("cold_resist") or 0),
                round(a.get("lightning_resist") or 0), round(a.get("chaos_resist") or 0)],
        "attrs_met": a.get("attributes_met"),
        "str": a.get("str_total"), "dex": a.get("dex_total"), "int": a.get("int_total"),
        "req": [a.get("req_str"), a.get("req_dex"), a.get("req_int")],
        "mana_s": round(a.get("mana_net_sustain") or 0, 2),
        "spirit": [a.get("spirit_total"), a.get("spirit_reserved")],
    }


def main():
    svc = L.service()
    L.ensure_loaded(svc, SLOT)
    svc.set_config(ACT2, slot=SLOT)
    base = L.summary(svc.get_stats(slot=SLOT))
    b = row(base, base["total_dps"] or 1, base["total_ehp"] or 1)
    L.log(f"BASE dps={b['dps']:,} ehp={b['ehp']:,} life={b['life']} es={b['es']} "
          f"ev={b['evasion']} res={b['res']} attrs={b['attrs_met']} "
          f"str/dex/int={b['str']}/{b['dex']}/{b['int']} req={b['req']} "
          f"mana/s={b['mana_s']} spirit={b['spirit']}")
    results = {"base": b, "items": [], "combos": []}
    d0, e0 = base["total_dps"] or 1.0, base["total_ehp"] or 1.0
    for key, num, slot, title, text in ITEMS:
        try:
            r = svc.what_if(slot=SLOT, equip_items={slot: text}, set_config=ACT2)
            d = r.model_dump(mode="json")
            a = d.get("after_stats") or d.get("after") or {}
            m = row(a, d0, e0)
            err = ""
        except Exception as e:  # noqa: BLE001
            m, err = {}, str(e)
        L.log(f"{key:<7} #{num:<2} {title:<44} "
              + (f"dps {m['dps_pct']:+6.1f}% ehp {m['ehp_pct']:+6.1f}% life={m['life']} "
                 f"res={m['res']} attrs={m['attrs_met']} str/dex/int={m['str']}/{m['dex']}/{m['int']} "
                 f"mana/s={m['mana_s']} spirit={m['spirit']}" if m else "ERR " + err))
        results["items"].append({"key": key, "num": num, "slot": slot, "title": title,
                                 **m, "error": err or None})
    for name, eq in COMBOS:
        try:
            r = svc.what_if(slot=SLOT, equip_items=dict(eq), set_config=ACT2)
            d = r.model_dump(mode="json")
            a = d.get("after_stats") or d.get("after") or {}
            m = row(a, d0, e0)
            err = ""
        except Exception as e:  # noqa: BLE001
            m, err = {}, str(e)
        L.log(f"COMBO {name:<20} "
              + (f"dps {m['dps_pct']:+6.1f}% ehp {m['ehp_pct']:+6.1f}% life={m['life']} "
                 f"res={m['res']} attrs={m['attrs_met']} str/dex/int={m['str']}/{m['dex']}/{m['int']} "
                 f"mana/s={m['mana_s']} spirit={m['spirit']}" if m else "ERR " + err))
        results["combos"].append({"name": name, **m, "error": err or None})
    L.dump_json(results, "items_stash_eval.json")


if __name__ == "__main__":
    main()
