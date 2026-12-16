"""Feature test for sniper_lib: ascendancy alloc, spirit gem, config, audit, support ranking.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/sniper_feature_test.py
"""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402

SLOT = "snip_test"
svc = L.service()
svc.create_character("Ranger", "Deadeye", level=88, slot=SLOT)

bow = L.weapon_text("Warmonger Bow", [
    "120% increased Physical Damage", "Adds 1 to 55 Lightning Damage", "Adds 1 to 60 Cold Damage",
    "+2 to Level of all Projectile Skills", "14% increased Attack Speed"], ilvl=77, quality=20)
quiv = L.weapon_text("Primed Quiver", ["+1 to Level of all Projectile Skills", "31% increased Damage with Bow Skills",
                                       "Adds 5 to 9 Cold Damage to Attacks", "+40 to maximum Life"], ilvl=55)
print(bow)
print(quiv)
st = svc.equip_item(bow, target_slot="Weapon 1", slot=SLOT)
st = svc.equip_item(quiv, target_slot="Weapon 2", slot=SLOT)

groups = [
    L.group("Lightning Arrow", ["Innervate", "Elemental Armament", "Chain", "Fork"], 20, quality=20),
    L.group("Lightning Rod", ["Multishot", "Elemental Armament", "Deliberation", "Alignment"], 20, quality=20),
    L.group("Herald of Thunder", [], 20, spirit_slot="Weapon 1"),
]
for i, g in enumerate(groups):
    st = svc.set_gem_links("\n".join(g["lines"]), slot=SLOT, set_main=(i == 0), include_in_full_dps=(i < 2),
                           slot_name=g["slot"])

ids, steps = L.path_to_targets(["Honed Instincts", "Clean Shot", "Heavy Ammunition", "Vile Wounds", "Blur",
                                "Escape Velocity"])
st = svc.alloc_passive_nodes(ids, slot=SLOT, connect_path=False)
print("nodes", L.summary(st)["allocated_nodes"], "full", round(st.full_dps), "total", round(st.total_dps))

# ascendancy: Projectile Proximity Specialisation (42416) + Point Blank (41875) / Far Shot (59542)
for nid in (42416, 41875):
    try:
        st = svc.alloc_passive_nodes([nid], slot=SLOT, connect_path=False)
        d = st.model_dump(mode="json")
        print("asc alloc", nid, "asc_notables=", d["ascendancy_notables"], "nodes", d["allocated_nodes"],
              "full", round(st.full_dps or 0))
    except Exception as e:  # noqa: BLE001
        print("asc alloc failed", nid, repr(e)[:300])

st = svc.set_config({"conditionEnemyShocked": True, "enemyDistance": 60, "useFrenzyCharges": True}, slot=SLOT)
s = L.summary(st)
print(json.dumps({k: s[k] for k in ("full_dps", "total_dps", "skill_groups", "mana_net_sustain", "mana_sustainable",
                                    "spirit_total", "spirit_reserved", "attributes_met", "req_dex", "dex_total")},
                 ensure_ascii=False))

rep = svc.rank_support_gems(slot=SLOT, group_index=1, max_tier=5, include_lineage=False, top_n=12)
d = rep.model_dump(mode="json")
print("SUPPORT KEYS", list(d.keys()))
for c in (d.get("candidates") or d.get("supports") or [])[:12]:
    print("  ", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in c.items() if k in
                  ("name", "support_tier", "uncut_gem_tier", "dps_delta_pct", "new_full_dps", "replaces_gem",
                   "mana_sustainable", "compatible", "reason")})

ups = svc.rank_passive_upgrades(slot=SLOT, mode="total", stat="FullDPS", max_path_dist=10, top_n=12)
for u in ups[:12]:
    du = u.model_dump(mode="json")
    print("NODE", {k: du.get(k) for k in ("name", "node_id", "path_node_ids", "dps_delta_pct", "per_point_pct",
                                           "total_dps_delta_pct")})

aud = svc.audit_build(slot=SLOT)
da = aud.model_dump(mode="json")
print("AUDIT KEYS", list(da.keys()))
L.save_slot(svc, SLOT)
print("saved", SLOT)
