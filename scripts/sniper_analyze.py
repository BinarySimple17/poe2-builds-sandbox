"""Analyse a loaded PoB2 slot: per-group DPS, support ranking per uncut tier, node value, audit.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/sniper_analyze.py <slot> [max_tier]
"""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402


def group_dps(svc, slot):
    out = {}
    rep = svc.rank_support_gems(slot=slot, group_index=1, max_tier=5, include_lineage=False, top_n=1)
    return out


def analyze(slot, max_tier=5, top=14, nodes_top=30):
    svc = L.service()
    L.ensure_loaded(svc, slot)
    st = svc.get_stats(slot=slot)
    L.log("BRIEF", L.brief(st))
    raw = svc.bridge.call("get_build_summary", {"slot": slot, "includeItemRaw": False})
    groups = (raw.get("skills") or {}).get("socketGroups") or []
    res = {"slot": slot, "brief": L.summary(st), "groups": [], "supports": {}, "nodes": []}
    for g in groups:
        names = [x["name"] for x in g["gems"]]
        res["groups"].append({"index": g["index"], "gems": names, "include": g["includeInFullDPS"],
                              "main": g["mainActiveSkillName"]})
    for g in groups:
        gi = g["index"]
        if len(g["gems"]) >= 2 or g["mainActiveSkillName"] in ("Lightning Rod",):
            rep = svc.rank_support_gems(slot=slot, group_index=gi, max_tier=max_tier,
                                        include_lineage=False, top_n=top)
            d = rep.model_dump(mode="json")
            cands = d.get("candidates") or []
            before = cands[0]["dps_before"] if cands else None
            res["groups"][gi - 1]["dps"] = before
            res["supports"][str(gi)] = [
                {"name": c["name"], "tier": c["support_tier"], "pct": round(c.get("dps_pct") or 0, 2),
                 "replaces": c.get("replaces_gem")} for c in cands]
    for gg in res["groups"]:
        L.log(f"  group {gg['index']}: {gg['main']:<18} dps={round(gg.get('dps') or 0):>9,} include={gg['include']} :: {gg['gems']}")
    for gi, lst in res["supports"].items():
        L.log(f"-- supports for group {gi} ({res['groups'][int(gi) - 1]['main']}), max uncut tier {max_tier}:")
        L.log("   " + " | ".join(f"{c['name']}(t{c['tier']},{c['pct']:+}%)" for c in lst[:18]))
    for stat in ("FullDPS", "TotalEHP"):
        ups = svc.rank_passive_upgrades(slot=slot, mode="total", stat=stat, max_path_dist=10, top_n=nodes_top)
        for u in ups:
            du = u.model_dump(mode="json")
            res["nodes"].append({"stat": stat, "name": du.get("name"), "id": du.get("node_id"),
                                 "path": du.get("path_node_ids"), "per_point": du.get("per_point_pct"),
                                 "total": du.get("total_dps_delta_pct")})
        L.log(f"-- nodes by {stat} per point (total path mode):")
        for n in [x for x in res["nodes"] if x["stat"] == stat][:22]:
            L.log(f"   {n['name']:<32} {len(n['path'] or [])}pt  perPt={round(n['per_point'] or 0, 2)}  total={round(n['total'] or 0, 2)}")
    aud = svc.audit_build(slot=slot).model_dump(mode="json")
    keys = ["configured_boss", "audited_boss", "dps_inflation_pct", "ehp_inflation_pct", "stripped_flags",
            "unparsed_modifiers", "unmodeled_mechanics", "unmodeled_1_0_elements", "warnings", "warning_codes",
            "bottlenecks", "bottleneck_codes", "attribute_margins", "pinnacle_ready"]
    res["audit"] = {k: aud.get(k) for k in keys}
    L.log("-- audit:", json.dumps(res["audit"], ensure_ascii=False)[:2600])
    return res


if __name__ == "__main__":
    slot = sys.argv[1]
    tier = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    r = analyze(slot, tier)
    L.dump_json(r, f"sniper_analyze_{slot}.json")
