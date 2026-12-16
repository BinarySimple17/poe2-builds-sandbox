"""Cross-check the conquestcapped guide against our measured build.

Two parts:
  1. quest-reward list choices (guide pick vs our pick) — config only, no rebuild
  2. support-set differences on Lightning Arrow (guide's links vs ours)

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/sniper_guide_check.py
"""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402
import sniper_ref as R  # noqa: E402

SLOT = "snip_final"
PLAN = "F:/JAVA/POE2/reports/sniper_tree_plan.json"
QUESTS = [
    ("questAct 2Valley of the TitansMedallion",
     ["30% increased Charm Charges Gained\n\t+1 Charm Slot",
      "30% increased Charm Effect Duration\n\t+1 Charm Slot"], "Medallion"),
    ("questAct 3Venom CryptsVenom Draught",
     ["25% increased Stun Threshold", "25% increased Mana Regeneration Rate"], "Venom Draught"),
    ("questAct 4Eye of HinekoraTribal Medicine",
     ["30% increased Global Armour, Evasion and Energy Shield",
      "+15% of Armour also applies to Elemental Damage\n\tGain Deflection Rating equal to 12% of Evasion"
      " Rating\n\t12% faster start of Energy Shield Recharge"], "Tribal Medicine"),
    ("questAct 4Halls Of The DeadTawhoa's Test",
     ["+5 to Dexterity", "+5% to Lightning Resistance"], "Tawhoa"),
    ("questAct 4Halls Of The DeadTasalio's Test",
     ["+5 to Intelligence", "+5% to Cold Resistance"], "Tasalio"),
    ("questAct 4Halls Of The DeadNgamahu's Test",
     ["+5 to Strength", "+5% to Fire Resistance"], "Ngamahu"),
    ("questAct 4Abandoned PrisonGoddess of Justice",
     ["30% increased Mana Recovery from Flasks", "30% increased Life Recovery from Flasks"],
     "Goddess of Justice"),
]


def main():
    svc = L.service()
    L.ensure_loaded(svc, SLOT)
    base_cfg = {k: v for k, v in R.CONFIG.items()}
    svc.set_config(base_cfg, slot=SLOT)
    b = L.summary(svc.get_stats(slot=SLOT))
    L.log(f"baseline: full={round(b['full_dps'] or 0):,} main={round(b['total_dps'] or 0):,} "
          f"ehp={round(b['total_ehp'] or 0):,} life={round(b['life'] or 0)} "
          f"res={round(b['fire_resist'])}/{round(b['cold_resist'])}/{round(b['lightning_resist'])} "
          f"attrs_ok={b['attributes_met']} str/dex/int={b['str_total']}/{b['dex_total']}/{b['int_total']} "
          f"mana/s={round(b['mana_net_sustain'] or 0)}")

    for key, opts, name in QUESTS:
        L.log(f"-- {name}")
        for opt in opts:
            cfg = dict(base_cfg)
            cfg[key] = opt
            svc.set_config(cfg, slot=SLOT)
            s = L.summary(svc.get_stats(slot=SLOT))
            L.log(f"   {opt.splitlines()[0][:52]:<54} full={round(s['full_dps'] or 0):>7,} "
                  f"ehp={round(s['total_ehp'] or 0):>6,} life={round(s['life'] or 0)} "
                  f"res={round(s['fire_resist'])}/{round(s['cold_resist'])}/{round(s['lightning_resist'])} "
                  f"attrs={s['attributes_met']} margin {s['str_total']-s['req_str']}/"
                  f"{s['dex_total']-s['req_dex']}/{s['int_total']-s['req_int']} "
                  f"mana/s={round(s['mana_net_sustain'] or 0)}")
    svc.set_config(base_cfg, slot=SLOT)

    # --- support sets on Lightning Arrow: ours vs the guide's campaign/maps links
    plan = json.load(open(PLAN, encoding="utf-8"))
    ids = list(plan.get("allocated") or [])
    if not ids:
        for rec in plan["picks"]:
            ids += rec.get("new") or []
    asc = ["Projectile Proximity Specialisation", "Endless Munitions", "Gathering Winds",
           "Mirage Deadeye"]
    sets = {
        "ours: Fork+Longshot II+EleFocus+EA II": ["Fork", "Longshot II", "Elemental Focus",
                                                  "Elemental Armament II"],
        "guide campaign: Innervate+EA I+ConcArea+Fork": ["Innervate", "Elemental Armament I",
                                                         "Concentrated Area", "Fork"],
        "guide maps: Fork+EA II+ConcArea+Innervate": ["Fork", "Elemental Armament II",
                                                      "Concentrated Area", "Innervate"],
        "ours minus Longshot (Fork+EleFocus+EA II+Conc)": ["Fork", "Elemental Focus",
                                                           "Elemental Armament II", "Concentrated Area"],
        "ours + Innervate instead of Longshot": ["Fork", "Elemental Focus", "Elemental Armament II",
                                                 "Innervate"],
    }
    L.log("-- Lightning Arrow support sets (lvl 88, Pinnacle/shock/d60):")
    for i, (tag, sups) in enumerate(sets.items()):
        groups = [L.group("Lightning Arrow", sups, L.gem_level_for("Lightning Arrow", 88), 20)]
        groups += R.GROUPS[1:]
        xml = L.build_xml(88, groups, R.gear("good"), ids, asc, ["Far Shot"], R.CONFIG)
        slot = f"gc{i}"
        st = L.load(svc, slot, xml)
        s = L.summary(st)
        L.log(f"   {tag:<48} full={round(s['full_dps'] or 0):>7,} la={round(s['total_dps'] or 0):>7,} "
              f"ehp={round(s['total_ehp'] or 0):>6,} mana/s={round(s['mana_net_sustain'] or 0)} "
              f"cost={s['mana_cost']}")


if __name__ == "__main__":
    main()
