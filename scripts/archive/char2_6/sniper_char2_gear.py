"""Gear what-ifs on the imported character + full audit lines.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/archive/char2_6/sniper_char2_gear.py
"""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402

SLOT = "ninja_char2"
ACT2 = {"resistancePenalty": -10, "enemyIsBoss": "None", "enemyDistance": 10,
        "conditionEnemyShocked": False}

TESTS = [
    ("Weapon 1", ["Adds 1 to 15 Lightning Damage"], "bow +1-15 lightning"),
    ("Weapon 1", ["Adds 3 to 10 Physical Damage"], "bow +3-10 phys"),
    ("Weapon 2", ["Adds 1 to 8 Lightning Damage to Attacks"], "quiver +1-8 lightning"),
    ("Body Armour", ["+150 to Evasion Rating"], "body +150 evasion"),
    ("Body Armour", ["+60 to maximum Life"], "body +60 life"),
    ("Gloves", ["Adds 1 to 8 Lightning Damage to Attacks"], "gloves +1-8 lightning"),
    ("Belt", ["+60 to maximum Life"], "belt +60 life"),
    ("Amulet", ["+40% to all Elemental Resistances"], "amulet +40% all res"),
    ("Ring 1", ["+30% to Fire Resistance"], "ring1 +30 fire res"),
    ("Ring 2", ["+30% to Lightning Resistance"], "ring2 +30 light res"),
]


def main():
    svc = L.service()
    L.ensure_loaded(svc, SLOT)
    svc.set_config(ACT2, slot=SLOT)
    base = L.summary(svc.get_stats(slot=SLOT))
    L.log(f"base: dps={round(base['total_dps'] or 0):,} ehp={round(base['total_ehp'] or 0):,} "
          f"life={round(base['life'] or 0)} res={round(base['fire_resist'])}/"
          f"{round(base['cold_resist'])}/{round(base['lightning_resist'])}")
    for slotname, mods, tag in TESTS:
        r = svc.what_if(slot=SLOT, edit_slot=slotname, add_mod_lines=mods, set_config=ACT2)
        d = r.model_dump(mode="json")
        after = d.get("after") or d.get("after_stats") or {}
        L.log(f"{tag:<26} dps {d.get('dps_delta_pct') if 'dps_delta_pct' in d else d.get('effective_dps_delta_pct')}"
              f"%  ehp {d.get('ehp_delta_pct') if 'ehp_delta_pct' in d else d.get('total_ehp_delta_pct')}%"
              f"  -> dps {round(after.get('total_dps') or 0):,} ehp {round(after.get('total_ehp') or 0):,}")

    aud = svc.audit_build(slot=SLOT).model_dump(mode="json")
    L.log("-- warnings:")
    for w in aud.get("warnings") or []:
        L.log("   " + str(w))
    L.log("-- bottlenecks:")
    for b in aud.get("bottlenecks") or []:
        L.log("   " + json.dumps(b, ensure_ascii=False)[:300])
    L.log("-- attribute_margins:", json.dumps(aud.get("attribute_margins"), ensure_ascii=False))
    raw = svc.bridge.call("get_build_summary", {"slot": SLOT, "includeItemRaw": False})
    ch = raw.get("character") or {}
    L.log("-- spirit:", json.dumps({k: ch.get(k) for k in ch if "spirit" in k.lower()},
                                   ensure_ascii=False))
    st = svc.get_stats(slot=SLOT).model_dump(mode="json")
    L.log("-- spirit stats:", {k: st.get(k) for k in st if "spirit" in k.lower()})


if __name__ == "__main__":
    main()
