"""Build and measure the final endgame Lightning Arrow Deadeye from the optimizer plan.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/sniper_endgame.py \
      <plan.json> <slot> [tier] [level]
"""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402
import sniper_ref as R  # noqa: E402


def plan_nodes(plan):
    ids = list(plan.get("allocated") or [])
    if not ids:
        for rec in plan["picks"]:
            ids += rec.get("new") or []
    return ids


def main():
    plan = json.load(open(sys.argv[1], encoding="utf-8"))
    slot = sys.argv[2] if len(sys.argv) > 2 else "snip_final"
    tier = sys.argv[3] if len(sys.argv) > 3 else "good"
    level = int(sys.argv[4]) if len(sys.argv) > 4 else 88
    groups = R.GROUPS if level == 88 else None
    if groups is None:
        sys.exit("only level 88 supported for now")
    ids = plan_nodes(plan)
    nodes, start = L.tree()
    used = len({i for i in ids if i in nodes and not nodes[i]["asc"] and i != start})
    L.log(f"plan nodes={len(ids)} non-asc non-start={used}")
    xml = L.build_xml(level, groups, R.gear(tier), ids,
                      ["Projectile Proximity Specialisation", "Endless Munitions", "Gathering Winds",
                       "Mirage Deadeye"], ["Far Shot"], R.CONFIG)
    svc = L.service()
    st = L.load(svc, slot, xml)
    L.log("STATS", L.brief(st))
    s = L.summary(st)
    L.log(json.dumps({k: s.get(k) for k in (
        "allocated_nodes", "attributes_met", "str_total", "dex_total", "int_total", "req_str", "req_dex",
        "req_int", "fire_resist", "cold_resist", "lightning_resist", "chaos_resist", "phys_max_hit",
        "fire_max_hit", "cold_max_hit", "lightning_max_hit", "chaos_max_hit", "evade_chance",
        "deflect_chance", "evasion", "armour", "spirit_total", "spirit_reserved", "mana",
        "mana_cost", "mana_net_sustain", "mana_sustainable", "attack_cast_speed", "crit_chance",
        "crit_multiplier")}, indent=1, ensure_ascii=False))
    raw = svc.bridge.call("get_build_summary", {"slot": slot, "includeItemRaw": False})
    for g in (raw.get("skills") or {}).get("socketGroups") or []:
        L.log(f"  group {g['index']}: {[x['name'] for x in g['gems']]} include={g['includeInFullDPS']} main={g['mainActiveSkillName']}")
    aud = svc.audit_build(slot=slot).model_dump(mode="json")
    keys = ["dps_inflation_pct", "ehp_inflation_pct", "stripped_flags", "unmodeled_mechanics",
            "unmodeled_1_0_elements", "warnings", "warning_codes", "bottlenecks", "bottleneck_codes",
            "attribute_margins", "pinnacle_ready"]
    L.log("AUDIT", json.dumps({k: aud.get(k) for k in keys}, ensure_ascii=False)[:3000])
    for gi in range(1, len(groups) + 1):
        rep = svc.rank_support_gems(slot=slot, group_index=gi, max_tier=3, include_lineage=False, top_n=10)
        d = rep.model_dump(mode="json")
        cands = d.get("candidates") or []
        L.log(f"-- supports g{gi} ({groups[gi-1]['main']}) sockets={d.get('max_support_sockets')} full={d.get('supports_full')} "
              f"dps={round(cands[0]['dps_before']) if cands else None}")
        for c in cands[:8]:
            L.log(f"   {c['name']:<26} t{c['support_tier']} {round(c.get('dps_pct') or 0, 1):+}% replaces={c.get('replaces_gem')}")
    L.save_slot(svc, slot)
    L.dump_json({"brief": s, "audit": {k: aud.get(k) for k in keys}}, f"sniper_endgame_{slot}.json")


if __name__ == "__main__":
    main()
