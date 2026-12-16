"""Compare support-gem sets for the final build (damage vs mana sustain) on the real engine.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/sniper_links.py <plan.json> [slot]
"""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402
import sniper_ref as R  # noqa: E402

VARIANTS = [
    ("d60 shock", 1, None, {"enemyDistance": 60, "conditionEnemyShocked": True}),
    ("d10 shock", 1, None, {"enemyDistance": 10, "conditionEnemyShocked": True}),
    ("d10 noshock", 1, None, {"enemyDistance": 10, "conditionEnemyShocked": False}),
    ("d60 noshock", 1, None, {"enemyDistance": 60, "conditionEnemyShocked": False}),
    ("d10 noShock+eff2", 1, ["Fork", "Longshot II", "Efficiency II", "Elemental Armament II"],
     {"enemyDistance": 10, "conditionEnemyShocked": False}),
]


def main():
    plan = json.load(open(sys.argv[1], encoding="utf-8"))
    slot = sys.argv[2] if len(sys.argv) > 2 else "snip_links"
    ids = plan.get("allocated") or []
    svc = L.service()
    rows = []
    for v in VARIANTS:
        name, gi, sups, cfg_override = v[0], v[1], v[2], (v[3] if len(v) > 3 else {})
        groups = []
        for g in R.GROUPS:
            gg = dict(g)
            if sups is not None and R.GROUPS.index(g) == gi - 1:
                gg["supports"] = list(sups)
            groups.append(gg)
        xml = L.build_xml(88, groups, R.gear("good"), ids,
                          ["Projectile Proximity Specialisation", "Endless Munitions", "Gathering Winds",
                           "Mirage Deadeye"], ["Far Shot"], {**R.CONFIG, **cfg_override})
        st = L.load(svc, slot, xml)
        rep = svc.rank_support_gems(slot=slot, group_index=gi, max_tier=3, include_lineage=False, top_n=1)
        d = rep.model_dump(mode="json")
        cands = d.get("candidates") or []
        gdps = cands[0]["dps_before"] if cands else 0
        s = L.summary(st)
        rows.append({"variant": name, "group": gi, "supports": sups, "group_dps": round(gdps or 0),
                     "full_dps": round(s["full_dps"] or 0), "mana_sustain": round(s["mana_net_sustain"] or 0),
                     "mana_cost": s["mana_cost"], "attrs_ok": s["attributes_met"]})
        L.log(f"{name:<16} g{gi} dps={round(gdps or 0):>9,} full={round(s['full_dps'] or 0):>9,} "
              f"mana/s={round(s['mana_net_sustain'] or 0):>5} cost={s['mana_cost']} :: {sups}")
    L.dump_json(rows, "sniper_links.json")


if __name__ == "__main__":
    main()
