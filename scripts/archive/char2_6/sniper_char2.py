"""Measure the updated imported character (slot ninja_char2) and compare against the guide stages.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/archive/char2_6/sniper_char2.py
"""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402

SLOT = "ninja_char2"

# Act 2 for a level-15 character: -10% all res, normal mobs at close range
ACT2 = {"resistancePenalty": -10, "enemyIsBoss": "None", "enemyDistance": 10,
        "conditionEnemyShocked": False}
ACT1 = {"resistancePenalty": 0, "enemyIsBoss": "None", "enemyDistance": 10,
        "conditionEnemyShocked": False}
BOSS = {"resistancePenalty": -10, "enemyIsBoss": "Pinnacle", "enemyDistance": 30,
        "conditionEnemyShocked": True}


def show(svc, tag, cfg):
    svc.set_config(cfg, slot=SLOT)
    st = svc.get_stats(slot=SLOT)
    L.log(f"{tag:<22} {L.brief(st)}")
    return L.summary(st)


def main():
    svc = L.service()
    L.ensure_loaded(svc, SLOT)
    s0 = show(svc, "default cfg", {})
    a1 = show(svc, "act1 (d10,noshock)", ACT1)
    a2 = show(svc, "act2 (-10 res)", ACT2)
    bs = show(svc, "boss cfg", BOSS)
    for k in ("main_skill", "mana_cost", "mana_net_sustain", "mana_sustainable", "evasion",
              "evade_chance", "accuracy", "movement_speed_mod", "crit_chance"):
        if k in a2:
            L.log(f"   {k}: {a2[k]}")

    raw = svc.bridge.call("get_build_summary", {"slot": SLOT, "includeItemRaw": False})
    L.log("character:", json.dumps(raw.get("character") or {}, ensure_ascii=False)[:800])
    for g in ((raw.get("skills") or {}).get("socketGroups") or []):
        L.log(f"   g{g['index']} {g['mainActiveSkillName']}: "
              f"{[(x['name'], x.get('level')) for x in g['gems']]} sockets={g.get('maxSupportSockets')}")
    L.log("items:", json.dumps(raw.get("items"), ensure_ascii=False)[:1800])

    svc.set_config(ACT2, slot=SLOT)
    d0 = (svc.get_stats(slot=SLOT).total_dps or 1.0)
    L.log(f"-- baseline LA dps {d0:,.0f}")
    for tier in (1, 2):
        rep = svc.rank_support_gems(slot=SLOT, group_index=4, max_tier=tier, include_lineage=False, top_n=12)
        d = rep.model_dump(mode="json")
        L.log(f"-- LA supports, uncut tier <= {tier}:")
        for c in d.get("candidates") or []:
            L.log(f"   {c['name']:<26} t{c['support_tier']} {c.get('dps_pct') or 0:+7.1f}% "
                  f"replaces={c.get('replaces_gem')}")

    ups = svc.rank_passive_upgrades(slot=SLOT, mode="total", stat="FullDPS", max_path_dist=10, top_n=12)
    L.log("-- nodes by FullDPS (total path):")
    for u in ups[:12]:
        du = u.model_dump(mode="json")
        L.log(f"   {str(du.get('name')):<30} {len(du.get('path_node_ids') or [])}pt "
              f"perPt={round(du.get('per_point_pct') or 0, 2)} total={round(du.get('total_dps_delta_pct') or 0, 2)}")
    ups = svc.rank_passive_upgrades(slot=SLOT, mode="total", stat="TotalEHP", max_path_dist=10, top_n=8)
    L.log("-- nodes by TotalEHP (total path):")
    for u in ups[:8]:
        du = u.model_dump(mode="json")
        L.log(f"   {str(du.get('name')):<30} {len(du.get('path_node_ids') or [])}pt "
              f"perPt={round(du.get('per_point_pct') or 0, 2)} total={round(du.get('total_ehp_delta_pct') or 0, 2)}")

    aud = svc.audit_build(slot=SLOT).model_dump(mode="json")
    L.log("-- audit:", json.dumps({k: aud.get(k) for k in
                                 ("dps_inflation_pct", "ehp_inflation_pct", "unparsed_modifiers",
                                  "unmodeled_mechanics", "warnings", "attribute_margins",
                                  "bottlenecks")}, ensure_ascii=False)[:1500])
    L.dump_json({"act1": a1, "act2": a2, "boss": bs, "default": s0}, "sniper_char2.json")


if __name__ == "__main__":
    main()
