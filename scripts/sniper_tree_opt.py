"""Greedy passive-tree optimizer with a hard point budget and an offence/defence pick schedule.

For every round it measures each candidate notable's marginal FullDPS and TotalEHP per new
point in the real engine (alloc -> stats -> dealloc), then takes the best pick for the round's
quota. Output: ordered pick list (usable as a leveling order) + stats after each pick.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/sniper_tree_opt.py \
      <slot> <budget> <phase1_end> <phase1_off_ratio> <phase2_off_ratio> <out.json>
"""
import json
import sys
import time

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402

OFFENCE = [
    # projectile / bow
    "Honed Instincts", "Clean Shot", "Heavy Ammunition", "Careful Aim", "Remorseless", "Eagle Eye",
    "Precision Salvo", "Locked On", "Honed Blade", "Giantslayer", "Death from Afar", "Headshot", "Sniper",
    "Ricochet", "Trick Shot", "Kite Runner", "Quick Fingers", "Run and Gun", "Master Fletching",
    "Wrapped Quiver", "Feathered Fletching", "Far Sighted", "Piercing Shot", "Split Shot",
    # lightning / ailments
    "Vile Wounds", "Harness the Elements", "General Electric", "Essence of the Storm", "Surging Currents",
    "Storm Swell", "Storm Surge", "Flash Storm", "Frazzled", "Alternating Current", "Catalysis",
    "Primal Sundering", "Thunderstruck", "Electrotherapy", "Electrocution", "Spreading Shocks", "Exploit",
    "Forces of Nature", "Lightning Rod", "Wasting", "Essence of the Mountain", "Bond of the Owl",
    "Piercing Ice", "Nature's Bite", "Coming Calamity", "Doomsayer",
    # attack speed / damage
    "Flow Like Water", "Flow State", "Acceleration", "Agile Succession", "Falcon Technique",
    "Adrenaline Rush", "Maiming Strike", "Concussive Attack", "Blinding Strike", "Chakra of Thought",
    "Deep Trance", "Chakra of Impact", "Unexpected Finesse", "Bond of the Wolf", "Sand in the Eyes",
    "Proficiency", "Disorientation",
    # marks (Voltaic Mark / Called Shots)
    "Coming Calamity", "Marked for Sickness", "Marked Agility", "The Noble Wolf",
]
DEFENCE = [
    "Blur", "Catlike Agility", "Escape Velocity", "Freedom of Movement", "High Alert", "Step Like Mist",
    "Mindful Awareness", "Shimmering", "Beastial Skin", "Subterfuge Mask", "Immaterial", "The Wild Cat",
    "Enhanced Reflexes", "The Quick Fox", "Staunch Deflection", "Careful Consideration", "Escape Strategy",
    "Afterimage", "Agile Sprinter", "Time Manipulation", "Chakra of Breathing", "Energising Deflection",
    "First Teachings of the Keeper", "Glancing Deflection", "Trained Deflection", "Enduring Deflection",
    "Wary Dodging", "Marathon Runner", "Natural Immunity", "Shedding Skin", "Fan the Flames",
    "Feel the Earth", "Battle-hardened", "Feel no Pain", "Chakra of Life", "Infused Flesh", "The Great Boar",
    "Saqawal's Hide", "Saqawal's Talon", "Brinerot Ferocity", "Mutewind Agility", "Tolerant Equipment",
    "Insulated Treads", "Spectral Ward", "Distant Dreamer", "Strong Chin", "First Principle of the Hollow",
    "General's Bindings", "Mystic Stance", "Hard to Kill", "Life from Death", "Taste for Blood",
    "Grounded Chalice", "Deep Chalice", "Tempered Chalice", "High Alert",
]


def dedupe(seq):
    return list(dict.fromkeys(seq))


def main():
    slot, budget, phase1_end, r1, r2, out = (
        sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), sys.argv[6])
    pools = {"off": dedupe(OFFENCE), "def": dedupe(DEFENCE)}
    svc = L.service()
    L.ensure_loaded(svc, slot)
    nodes, start = L.tree()
    dist = L.bfs()
    base = svc.get_stats(slot=slot)
    allocated = {start, L.ASC_START}
    raw = svc.bridge.call("get_build_summary", {"slot": slot, "includeItemRaw": False})
    for x in ((raw.get("tree") or {}).get("allocatedNodeIds") or []):
        allocated.add(int(x))
    used = len([a for a in allocated if not nodes[a]["asc"] and a != start])
    picks = []
    log = []
    exhausted = {"off": False, "def": False}
    off_pts = 0
    def_pts = 0
    t0 = time.time()
    L.log(f"start: used={used} budget={budget} phase1_end={phase1_end} r1={r1} r2={r2}")
    while used < budget:
        ratio = r1 if used < phase1_end else r2
        want_off = (off_pts + def_pts) == 0 or (off_pts / (off_pts + def_pts) < ratio)
        if exhausted["off"]:
            want_off = False
        if exhausted["def"]:
            want_off = True
        kind = "off" if want_off else "def"
        pool = pools[kind]
        d0 = base.full_dps or 1.0
        e0 = base.total_ehp or 1.0
        best = None
        for name in pool:
            if any(p["name"] == name for p in picks):
                continue
            cands = [n for n in L.find_node(name) if n["id"] in dist]
            if not cands:
                continue
            nid = cands[0]["id"]
            path = []
            cur = nid
            while cur is not None:
                path.append(cur)
                cur = dist[cur][1] if cur in dist else None
            path.reverse()
            new = [x for x in path if x not in allocated]
            if not new or len(new) > 9 or used + len(new) > budget:
                continue
            st = svc.alloc_passive_nodes(new, slot=slot, connect_path=False)
            svc.dealloc_passive_nodes(new, slot=slot)
            d1 = st.full_dps or 1.0
            e1 = st.total_ehp or 1.0
            dps_g = d1 / d0 - 1.0
            ehp_g = e1 / e0 - 1.0
            if dps_g <= 0.0005 and ehp_g <= 0.0005:
                continue
            s_off = dps_g / len(new)
            s_def = ehp_g / len(new)
            score = s_off if want_off else s_def
            if score <= 0.0002:
                continue
            if best is None or score > best["score"]:
                best = {"name": name, "id": nid, "new": new, "cost": len(new), "score": score,
                        "dps_g": dps_g, "ehp_g": ehp_g}
        if best is None:
            L.log(f"pool '{kind}' has no positive candidate left")
            exhausted[kind] = True
            if exhausted["off"] and exhausted["def"]:
                break
            continue
        st = svc.alloc_passive_nodes(best["new"], slot=slot, connect_path=False)
        for x in best["new"]:
            allocated.add(x)
        used += best["cost"]
        if want_off:
            off_pts += best["cost"]
        else:
            def_pts += best["cost"]
        base = st
        rec = {"name": best["name"], "id": best["id"], "cost": best["cost"], "used": used, "kind": "off" if want_off else "def",
               "new": best["new"],
               "full_dps": round(st.full_dps or 0), "ehp": round(st.total_ehp or 0), "life": round(st.life or 0),
               "evade": round(st.evade_chance or 0, 1), "deflect": round(st.deflect_chance or 0, 1),
               "dps_g": round(best["dps_g"] * 100, 2), "ehp_g": round(best["ehp_g"] * 100, 2)}
        picks.append(rec)
        log.append(rec)
        L.log(f"{used:>3}/{budget} [{rec['kind']}] {best['name']:<32} +{best['cost']}pt dps{rec['dps_g']:+}% ehp{rec['ehp_g']:+}% "
              f"-> full={rec['full_dps']:>9,} ehp={rec['ehp']:>7,} ev={rec['evade']}% ({time.time() - t0:.0f}s)")
    st = base
    L.log("FINAL", L.brief(st))
    L.dump_json({"slot": slot, "budget": budget, "picks": log, "allocated": sorted(allocated)},
                out.split("/")[-1].split("\\")[-1])


if __name__ == "__main__":
    main()
