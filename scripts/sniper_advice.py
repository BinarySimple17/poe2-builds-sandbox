"""Practical advice for an imported character: accuracy, supports, mana.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/sniper_advice.py <slot>
"""
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402

CFG = {"resistancePenalty": 0, "enemyIsBoss": "None", "enemyDistance": 10,
       "conditionEnemyShocked": False}


def brief(svc, slot, tag):
    st = svc.get_stats(slot=slot)
    s = L.summary(st)
    L.log(f"{tag:<28} dps={round(s['total_dps'] or 0):>7,} life={round(s['life'] or 0):>4} "
          f"ehp={round(s['total_ehp'] or 0):>6,} res={round(s['fire_resist'])}/{round(s['cold_resist'])}/"
          f"{round(s['lightning_resist'])} mana/s={round(s['mana_net_sustain'] or 0):>5} "
          f"cost={s['mana_cost']} aps={round(s['attack_cast_speed'] or 0, 2)}")
    return s


def main():
    slot = sys.argv[1] if len(sys.argv) > 1 else "ninja_char"
    svc = L.service()
    L.ensure_loaded(svc, slot)
    svc.set_config(CFG, slot=slot)
    base = brief(svc, slot, "base")
    d0 = base["total_dps"] or 1.0

    # 1) accuracy: best nearby accuracy nodes, marginal DPS per point
    nodes, start = L.tree()
    dist = L.bfs()
    raw = svc.bridge.call("get_build_summary", {"slot": slot, "includeItemRaw": False})
    alloc = {int(x) for x in ((raw.get("tree") or {}).get("allocatedNodeIds") or [])}

    def d(nid):
        c = 0
        cur = nid
        while cur in dist and dist[cur][1] is not None:
            cur = dist[cur][1]
            c += 1
        return c

    acc = []
    for n in nodes.values():
        st = " ".join(n.get("stats") or [])
        if "Accuracy Rating" in st and not n.get("asc"):
            dd = d(n["id"])
            if dd and dd <= 12:
                acc.append((dd, n["name"], n["id"], st[:70]))
    L.log("-- accuracy nodes nearby:")
    for dd, name, nid, st in sorted(acc)[:10]:
        L.log(f"   dist={dd:<2} {name:<24} {st}")
    best = None
    for dd, name, nid, st in sorted(acc):
        path = []
        cur = nid
        while cur is not None:
            path.append(cur)
            cur = dist[cur][1] if cur in dist else None
        path.reverse()
        new = [x for x in path if x not in alloc]
        if not new or len(new) > 4:
            continue
        stt = svc.alloc_passive_nodes(new, slot=slot, connect_path=False)
        svc.dealloc_passive_nodes(new, slot=slot)
        g = (stt.total_dps or 1.0) / d0 - 1
        L.log(f"   alloc {name:<24} +{len(new)}pt -> dps {g*100:+.1f}%")
        if best is None or g / len(new) > best[0]:
            best = (g / len(new), name, len(new), g)
    if best:
        L.log(f"   best accuracy pick: {best[1]} +{best[2]}pt {best[3]*100:+.1f}%")

    # 2) supports for the main group, limited to uncut support tier 1
    rep = svc.rank_support_gems(slot=slot, group_index=1, max_tier=3, include_lineage=False, top_n=20)
    cands = rep.model_dump(mode="json").get("candidates") or []
    L.log("-- support candidates (uncut tier 1 only):")
    for c in cands:
        try:
            tier = L.gem_info(c["name"])["uncut_tier"]
        except KeyError:
            continue
        if tier is None or tier > 1:
            continue
        L.log(f"   {c['name']:<24} t{c['support_tier']} dps{c.get('dps_pct') or 0:+6.1f}% "
              f"replaces={c.get('replaces_gem')}")

    # 3) what-if: accuracy on the quiver, and Efficiency I in LA
    for mods, tag in ((["+150 to Accuracy Rating"], "quiver +150 acc"),
                      (["+80 to Accuracy Rating", "+80 to maximum Life"], "quiver +80acc+80life")):
        rep2 = svc.what_if(slot=slot, edit_slot="Weapon 2", add_mod_lines=mods, set_config=CFG)
        r = rep2.model_dump(mode="json")
        after = r.get("after") or {}
        L.log(f"-- what-if {tag}: dps {r.get('dps_delta_pct')}% ehp {r.get('ehp_delta_pct')}% "
              f"(after dps={round(after.get('total_dps') or 0)})")

    # 4) mana: Efficiency I instead of the second support on LA
    raw2 = svc.bridge.call("get_build_summary", {"slot": slot, "includeItemRaw": False})
    groups = (raw2.get("skills") or {}).get("socketGroups") or []
    L.log("-- current groups:")
    for g in groups:
        L.log(f"   g{g['index']} {g['mainActiveSkillName']}: {[x['name'] for x in g['gems']]}")


if __name__ == "__main__":
    main()
