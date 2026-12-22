"""Measure campaign snapshots of the Lightning Arrow Deadeye.

Each stage = character level + point budget + support-tier cap + campaign gear.
The passive tree is the prefix of the optimised endgame plan that fits the budget
(union of BFS paths to the first N notables), so the guide's leveling order is the
same order the engine ranked.

  uv run --project <POE2BRAIN_HOME> python -I scripts/sniper_stages.py <plan.json> [stage ...]
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sniper_lib as L  # noqa: E402
import sniper_ref as R  # noqa: E402

IT = L.item

# level, point budget (level-1 + 2 per quest done by that area level), support uncut tier cap,
# support sockets (gem + supports), bow base, gear ilvl
STAGES = [
    {"name": "a1_l12", "level": 12, "points": 15, "sup_tier": 1, "sockets": 3, "bow": "Warden Bow", "ilvl": 12},
    {"name": "a2_l24", "level": 24, "points": 27, "sup_tier": 2, "sockets": 4, "bow": "Composite Bow", "ilvl": 24},
    {"name": "a3_l35", "level": 35, "points": 44, "sup_tier": 3, "sockets": 5, "bow": "Cultist Bow", "ilvl": 35},
    {"name": "a4_l50", "level": 50, "points": 61, "sup_tier": 4, "sockets": 5, "bow": "Tribal Bow", "ilvl": 50},
    {"name": "a6_l62", "level": 62, "points": 81, "sup_tier": 5, "sockets": 5, "bow": "Heavy Bow", "ilvl": 62},
    {"name": "maps_l75", "level": 75, "points": 98, "sup_tier": 5, "sockets": 5, "bow": "Cavalry Bow", "ilvl": 75},
]


def campaign_gear(stage):
    """Plausible self-found rares for the stage: life + resists, modest damage on the bow."""
    lv, bow = stage["level"], stage["bow"]
    if lv <= 12:
        w = IT(bow, ["50% increased Physical Damage", "Adds 1 to 8 Lightning Damage",
                     "10% increased Attack Speed", "Gain 5 Life per enemy killed"], stage["ilvl"], 0)
        q = IT("Fire Quiver", ["+10% increased Damage with Bow Skills", "Adds 1 to 4 Lightning Damage to Attacks"], stage["ilvl"])
        h = IT("Felt Cap", ["+25 to maximum Life", "+20% to Fire Resistance", "+15% to Cold Resistance"], stage["ilvl"])
        b = IT("Waxed Jacket", ["+30 to maximum Life", "+20% to Lightning Resistance", "+15% to Cold Resistance"], stage["ilvl"])
        g = IT("Firm Bracers", ["Adds 1 to 4 Lightning Damage to Attacks", "+20 to maximum Life", "+10% to Lightning Resistance"], stage["ilvl"])
        s = IT("Laced Boots", ["15% increased Movement Speed", "+20 to maximum Life", "+20% to Fire Resistance"], stage["ilvl"])
        a = IT("Jade Amulet", ["+20 to maximum Life", "+12 to Dexterity", "+12 to Intelligence"], stage["ilvl"])
        r1 = IT("Iron Ring", ["+20 to maximum Life", "+20% to Lightning Resistance"], stage["ilvl"])
        r2 = IT("Sapphire Ring", ["Adds 1 to 3 Cold Damage to Attacks", "+20 to maximum Life", "+15% to Fire Resistance"], stage["ilvl"])
        bl = IT("Rawhide Belt", ["+25 to maximum Life", "+10 to Strength", "+15% to Fire Resistance"], stage["ilvl"])
    elif lv <= 24:
        w = IT(bow, ["70% increased Physical Damage", "Adds 1 to 24 Lightning Damage",
                     "Adds 4 to 8 Cold Damage", "10% increased Attack Speed"], stage["ilvl"], 0)
        q = IT("Two-Point Quiver", ["16% increased Damage with Bow Skills", "Adds 1 to 8 Lightning Damage to Attacks",
                                    "+35 to maximum Life"], stage["ilvl"])
        h = IT("Lace Hood", ["+50 to maximum Life", "+25% to Cold Resistance", "+20% to Fire Resistance"], stage["ilvl"])
        b = IT("Rhoahide Coat", ["+60 to maximum Life", "+25% to Lightning Resistance", "+20% to Cold Resistance"], stage["ilvl"])
        g = IT("Bound Bracers", ["Adds 1 to 12 Lightning Damage to Attacks", "+40 to maximum Life", "+10% to Lightning Resistance", "+10 to Dexterity"], stage["ilvl"])
        s = IT("Embossed Boots", ["20% increased Movement Speed", "+40 to maximum Life", "+25% to Fire Resistance"], stage["ilvl"])
        a = IT("Bloodstone Amulet", ["+35 to maximum Life", "+15 to Dexterity", "+15 to Intelligence", "+10% to all Elemental Resistances"], stage["ilvl"])
        r1 = IT("Topaz Ring", ["+35 to maximum Life", "+25% to Lightning Resistance"], stage["ilvl"])
        r2 = IT("Sapphire Ring", ["Adds 2 to 6 Cold Damage to Attacks", "+35 to maximum Life", "+25% to Cold Resistance"], stage["ilvl"])
        bl = IT("Long Belt", ["+45 to maximum Life", "+12 to Strength", "+25% to Fire Resistance"], stage["ilvl"])
    elif lv <= 35:
        w = IT(bow, ["90% increased Physical Damage", "Adds 1 to 45 Lightning Damage",
                     "Adds 8 to 14 Cold Damage", "+1 to Level of all Projectile Skills", "11% increased Attack Speed"], stage["ilvl"], 0)
        q = IT("Blunt Quiver", ["+1 to Level of all Projectile Skills", "22% increased Damage with Bow Skills",
                                    "+55 to maximum Life", "+20% to Lightning Resistance"], stage["ilvl"])
        h = IT("Hunter Hood", ["+65 to maximum Life", "+25% to Fire Resistance", "+25% to Cold Resistance"], stage["ilvl"])
        b = IT("Scout's Vest", ["+80 to maximum Life", "+25% to Lightning Resistance", "+20 to Dexterity"], stage["ilvl"])
        g = IT("Spined Bracers", ["Adds 1 to 20 Lightning Damage to Attacks", "+55 to maximum Life", "+20% to Cold Resistance"], stage["ilvl"])
        s = IT("Lizardscale Boots", ["25% increased Movement Speed", "+55 to maximum Life", "+25% to Fire Resistance"], stage["ilvl"])
        a = IT("Stellar Amulet", ["+50 to maximum Life", "+20 to Dexterity", "+10% to all Elemental Resistances"], stage["ilvl"])
        r1 = IT("Emerald Ring", ["+50 to maximum Life", "+25% to Lightning Resistance"], stage["ilvl"])
        r2 = IT("Topaz Ring", ["Adds 4 to 9 Cold Damage to Attacks", "+50 to maximum Life", "+25% to Cold Resistance"], stage["ilvl"])
        bl = IT("Sinew Belt", ["+60 to maximum Life", "+25% to Fire Resistance", "+12% to Chaos Resistance"], stage["ilvl"])
    elif lv <= 50:
        w = IT(bow, ["110% increased Physical Damage", "Adds 1 to 70 Lightning Damage",
                     "Adds 12 to 20 Cold Damage", "+2 to Level of all Projectile Skills", "12% increased Attack Speed"], stage["ilvl"], 0)
        q = IT("Serrated Quiver", ["+1 to Level of all Projectile Skills", "28% increased Damage with Bow Skills",
                                    "+70 to maximum Life", "+25% to Lightning Resistance"], stage["ilvl"])
        h = IT("Corsair Cap", ["+80 to maximum Life", "+30% to Fire Resistance", "+30% to Cold Resistance"], stage["ilvl"])
        b = IT("Corsair Vest", ["+100 to maximum Life", "+30% to Lightning Resistance", "+25 to Dexterity"], stage["ilvl"])
        g = IT("Fine Bracers", ["Adds 1 to 28 Lightning Damage to Attacks", "+70 to maximum Life", "+25% to Cold Resistance"], stage["ilvl"])
        s = IT("Flared Boots", ["25% increased Movement Speed", "+70 to maximum Life", "+30% to Fire Resistance"], stage["ilvl"])
        a = IT("Corona Amulet", ["+65 to maximum Life", "+25 to Dexterity", "+12% to all Elemental Resistances"], stage["ilvl"])
        r1 = IT("Gold Ring", ["+65 to maximum Life", "+28% to Lightning Resistance"], stage["ilvl"])
        r2 = IT("Prismatic Ring", ["Adds 7 to 13 Cold Damage to Attacks", "+65 to maximum Life", "+28% to Cold Resistance"], stage["ilvl"])
        bl = IT("Heavy Belt", ["+75 to maximum Life", "+28% to Fire Resistance", "+15% to Chaos Resistance"], stage["ilvl"])
    elif lv <= 62:
        w = IT(bow, ["130% increased Physical Damage", "Adds 1 to 100 Lightning Damage",
                     "Adds 18 to 28 Cold Damage", "+2 to Level of all Projectile Skills", "13% increased Attack Speed"], stage["ilvl"], 0)
        q = IT("Volant Quiver", ["+1 to Level of all Projectile Skills", "34% increased Damage with Bow Skills",
                                    "+85 to maximum Life", "+28% to Lightning Resistance"], stage["ilvl"])
        h = IT("Velvet Cap", ["+110 to maximum Life", "+32% to Fire Resistance", "+32% to Cold Resistance"], stage["ilvl"])
        b = IT("Hardleather Coat", ["+140 to maximum Life", "+32% to Lightning Resistance", "+28 to Dexterity"], stage["ilvl"])
        g = IT("Hardened Bracers", ["Adds 1 to 34 Lightning Damage to Attacks", "+90 to maximum Life", "+28% to Cold Resistance"], stage["ilvl"])
        s = IT("Leatherplate Boots", ["25% increased Movement Speed", "+90 to maximum Life", "+32% to Fire Resistance"], stage["ilvl"])
        a = IT("Absent Amulet", ["+85 to maximum Life", "+28 to Dexterity", "+14% to all Elemental Resistances", "+30 to Spirit"], stage["ilvl"])
        r1 = IT("Biostatic Ring", ["Adds 1 to 4 Lightning Damage to Attacks", "+85 to maximum Life", "+30% to Lightning Resistance"], stage["ilvl"])
        r2 = IT("Two-Stone Ring", ["Adds 12 to 19 Cold Damage to Attacks", "+85 to maximum Life", "+30% to Cold Resistance"], stage["ilvl"])
        bl = IT("Utility Belt", ["+95 to maximum Life", "+30% to Fire Resistance", "+18% to Chaos Resistance"], stage["ilvl"])
    else:
        w = IT(bow, ["150% increased Physical Damage", "Adds 1 to 130 Lightning Damage",
                     "Adds 30 to 45 Cold Damage", "+3 to Level of all Projectile Skills", "14% increased Attack Speed"], stage["ilvl"], 10)
        q = IT("Visceral Quiver", ["+1 to Level of all Projectile Skills", "38% increased Damage with Bow Skills",
                                    "+95 to maximum Life", "+30% to Lightning Resistance"], stage["ilvl"])
        h = IT("Plumed Cap", ["+130 to maximum Life", "+34% to Fire Resistance", "+34% to Cold Resistance", "+25 to Dexterity"], stage["ilvl"])
        b = IT("Exquisite Vest", ["+180 to maximum Life", "+34% to Lightning Resistance", "+30 to Dexterity"], stage["ilvl"])
        g = IT("Engraved Bracers", ["Adds 1 to 38 Lightning Damage to Attacks", "+110 to maximum Life", "+32% to Cold Resistance"], stage["ilvl"])
        s = IT("Embroidered Boots", ["30% increased Movement Speed", "+110 to maximum Life", "+34% to Fire Resistance"], stage["ilvl"])
        a = IT("Scarlet Pendant", ["+100 to maximum Life", "+30 to Dexterity", "+15% to all Elemental Resistances", "+35 to Spirit"], stage["ilvl"])
        r1 = IT("Biostatic Ring", ["Adds 1 to 4 Lightning Damage to Attacks", "+95 to maximum Life", "+32% to Lightning Resistance"], stage["ilvl"])
        r2 = IT("Two-Stone Ring", ["Adds 16 to 25 Cold Damage to Attacks", "+95 to maximum Life", "+32% to Cold Resistance"], stage["ilvl"])
        bl = IT("Fine Belt", ["+120 to maximum Life", "+32% to Fire Resistance", "+20% to Chaos Resistance"], stage["ilvl"])
    kit = {12: (20, 16, 0), 24: (12, 16, 0), 35: (33, 20, 12), 50: (35, 20, 15),
           62: (38, 20, 15), 75: (25, 25, 15)}.get(lv, (30, 20, 15))
    g["mods"].append(f"+{max(8, kit[0] - 10)} to Dexterity")
    s["mods"].append(f"+{kit[0]} to Dexterity")
    a["mods"].append(f"+{kit[1]} to Intelligence")
    bl["mods"].append(f"+{max(8, kit[2])} to Strength")
    return {"Weapon 1": w, "Weapon 2": q, "Helmet": h, "Body Armour": b, "Gloves": g,
            "Boots": s, "Amulet": a, "Ring 1": r1, "Ring 2": r2, "Belt": bl}


# skills unlocked by level (from the gem DB: Lightning Arrow/Rod at 1, spirits at 11, EA at 15,
# Voltaic Mark at 23, Magnetic Salvo at 53) with the best supports known at each stage
def stage_groups(stage):
    lv = stage["level"]
    sup = stage["sup_tier"]
    nsup = stage["sockets"] - 1

    def family(name):
        return re.sub(r"\s+(III|II|IV|V|I)$", "", name)

    def sup_list(*names):
        out = []
        for n in names:
            if L.gem_info(n)["uncut_tier"] > sup:
                continue
            fam = family(n)
            for i, x in enumerate(out):
                if family(x) == fam:
                    if L.gem_info(n)["uncut_tier"] > L.gem_info(x)["uncut_tier"]:
                        out[i] = n
                    break
            else:
                out.append(n)
        return out[:nsup]

    gl = lambda n: L.gem_level_for(n, lv)  # noqa: E731
    groups = [L.group("Lightning Arrow",
                      sup_list("Innervate", "Elemental Armament I", "Elemental Armament II", "Fork",
                               "Longshot II", "Elemental Focus", "Chain I"),
                      gl("Lightning Arrow"))]
    if lv >= 3:
        groups.append(L.group("Lightning Rod",
                              sup_list("Elemental Armament I", "Elemental Armament II", "Concentrated Area",
                                       "Longshot II", "Elemental Focus", "Deliberation"),
                              gl("Lightning Rod")))
    if lv >= 15:
        groups.append(L.group("Electrocuting Arrow",
                              sup_list("Elemental Armament I", "Elemental Armament II", "Longshot II",
                                       "Elemental Focus", "Deliberation"),
                              gl("Electrocuting Arrow")))
    if lv >= 23:
        groups.append(L.group("Voltaic Mark", [], gl("Voltaic Mark")))
    if lv >= 53:
        groups.append(L.group("Magnetic Salvo",
                              sup_list("Elemental Armament I", "Elemental Armament II", "Longshot II",
                                       "Elemental Focus", "Deliberation"),
                              gl("Magnetic Salvo")))
    if lv >= 11:
        groups.append(L.group("Herald of Thunder", [], gl("Herald of Thunder"), spirit_slot="Weapon 1", include=False))
    if lv >= 36:
        groups.append(L.group("Wind Dancer", [], gl("Wind Dancer"), spirit_slot="Weapon 1", include=False))
    return groups


def plan_prefix(plan, budget):
    """Node set for a level: full picks while they fit, then the next path partially filled."""
    nodes, start = L.tree()
    dist = L.bfs()
    ids = [start]
    picked = ["Honed Instincts", "Clean Shot"]

    def path_of(name):
        cands = [n for n in L.find_node(name) if n["id"] in dist]
        if not cands:
            return []
        path = []
        cur = cands[0]["id"]
        while cur is not None:
            path.append(cur)
            cur = dist[cur][1] if cur in dist else None
        path.reverse()
        return path

    for seed in picked:
        for x in path_of(seed):
            if x not in ids:
                ids.append(x)

    for rec in plan["picks"]:
        path = path_of(rec["name"])
        new = [x for x in path if x not in ids]
        if rec["used"] <= budget:
            ids += new
            picked.append(rec["name"])
            continue
        for x in new:
            if len(ids) - 1 >= budget:
                break
            ids.append(x)
        break
    return ids, picked


QUEST_LEVELS = [
    ("questAct 1ClearfellBeira", 1),
    ("questAct 1FreythornKing In The Mists", 11),
    ("questAct 1Ogham ManorCandlemass", 15),
    ("questAct 2Spires of DesharSisters of Garukhan Shrine", 30),
    ("questAct 3Azak BogIgnagduk", 36),
    ("questAct 3Jiquani's MachinariumBlackjaw", 37),
    ("questAct 4Eye of HinekoraSilent Hall", 51),
    ("questInterlude 3Kriar VillageLythara", 61),
    ("questInterlude 2Khari CrossingMolten Shrine", 64),
]

# ascendancy points come from the trials: 2 per trial, first trial in Act 2 (~lvl 25)
ASC_ORDER = ["Projectile Proximity Specialisation", "Endless Munitions", "Gathering Winds", "Mirage Deadeye"]


PENALTY = {12: 0, 24: -10, 35: -20, 50: -30, 62: -50, 75: -60}


LIST_LEVELS = {
    # key: (area level, chosen option)
    "questAct 2Valley of the TitansMedallion": (26, "30% increased Charm Charges Gained\n\t+1 Charm Slot"),
    "questAct 3Venom CryptsVenom Draught": (35, "25% increased Mana Regeneration Rate"),
    "questAct 4Abandoned PrisonGoddess of Justice": (51, "30% increased Mana Recovery from Flasks"),
    "questAct 4Eye of HinekoraTribal Medicine": (51, "30% increased Global Armour, Evasion and Energy Shield"),
    "questAct 4Halls Of The DeadTawhoa's Test": (52, "+5 to Dexterity"),
    "questAct 4Halls Of The DeadTasalio's Test": (52, "+5 to Intelligence"),
    "questAct 4Halls Of The DeadNgamahu's Test": (52, "+5 to Strength"),
    "questInterlude 2QimahSeven Pillars": (63, "+5 to all Attributes"),
}


def stage_config(level):
    """Config for one stage: every quest reward the character cannot have yet is switched off.

    A quest key that is left at its endgame value silently inflates a low-level snapshot
    (a level-12 character does not have Medallion, Tribal Medicine or Goddess of Justice).
    """
    cfg = dict(R.CONFIG)
    cfg["resistancePenalty"] = PENALTY.get(level, -60)
    for key in [k for k in cfg if k.startswith("quest")]:
        cfg.pop(key)
    for key, area in QUEST_LEVELS:
        cfg[key] = level >= area
    for key, (area, option) in LIST_LEVELS.items():
        cfg[key] = option if level >= area else None
    return {k: v for k, v in cfg.items() if v is not None}


def main():
    ap = argparse.ArgumentParser(description="Measure campaign snapshots of the build plan")
    ap.add_argument("plan", help="path to plan.json")
    ap.add_argument("stages", nargs="*", help="stage names to measure (default: all)")
    args = ap.parse_args()
    with open(args.plan, encoding="utf-8") as fh:
        plan = json.load(fh)
    wanted = args.stages
    svc = L.service()
    out = []
    for st in STAGES:
        if wanted and st["name"] not in wanted:
            continue
        ids, picked = plan_prefix(plan, st["points"])
        groups = stage_groups(st)
        n_asc = 0 if st["level"] < 25 else 1 if st["level"] < 35 else 2 if st["level"] < 50 else 3 if st["level"] < 62 else 4
        asc = ASC_ORDER[:n_asc]
        xml = L.build_xml(st["level"], groups, campaign_gear(st), ids, asc, ["Far Shot"],
                          stage_config(st["level"]))
        slot = "snip_" + st["name"]
        s = L.load(svc, slot, xml)
        L.log(f"== {st['name']} lvl{st['level']} pts<={st['points']} picked={len(picked)} asc={n_asc}: {L.brief(s)}")
        L.log("   gems:", [(g['main'], g['level'], g['supports']) for g in groups])
        L.save_slot(svc, slot)
        out.append({"stage": st["name"], "level": st["level"], "points": st["points"], "asc": asc,
                    "picked": picked, "gems": [(g['main'], g['level'], g['supports']) for g in groups],
                    "stats": L.summary(s)})
    L.dump_json(out, "sniper_stages.json")


if __name__ == "__main__":
    main()
