"""Engine probe: drive poe2brain BuildService in-process (faster than one CLI call per action).

Run from the project venv:
  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/sniper_probe.py
"""
import os
import pickle
import sys
import time

os.environ.setdefault("POE2BRAIN_CACHE_DIR", "F:/JAVA/POE2/.cache")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from poe2brain.mcp.common import get_build_service  # noqa: E402

SLOT = "snip"
BOW = open("F:/JAVA/POE2/items/sniper/bow_l12_magic.txt", encoding="utf-8").read()

t0 = time.time()
svc = get_build_service()
print("service ready", round(time.time() - t0, 1))

t0 = time.time()
st = svc.create_character("Ranger", "Deadeye", level=24, slot=SLOT)
print("created", round(time.time() - t0, 1))

t0 = time.time()
svc.set_gem_links("Lightning Arrow 20/0 1\nInnervate 20/0 1\nElemental Armament 20/0 1", slot=SLOT, set_main=True)
svc.set_gem_links("Lightning Rod 20/0 1\nElemental Armament 20/0 1", slot=SLOT, set_main=False)
print("gems", round(time.time() - t0, 1))

t0 = time.time()
st = svc.equip_item(BOW, target_slot="Weapon 1", slot=SLOT)
print("equip", round(time.time() - t0, 1))

d = st.model_dump(mode="json")
keys = ["main_skill", "source_skill_group", "skill_groups", "full_dps", "total_dps", "attack_cast_speed",
        "crit_chance", "mana_cost", "mana_net_sustain", "mana_payable", "allocated_nodes", "attributes_met",
        "active_skills", "import_warnings", "unmodeled_1_0_elements", "unresolved_equipment_slots"]
for k in keys:
    print(k, "=", d.get(k))
print("ALL KEYS:", list(d.keys()))

t0 = time.time()
st2 = svc.alloc_passive_nodes([28992], slot=SLOT)
print("alloc honed instincts", round(time.time() - t0, 1), st2.full_dps, st2.total_dps, st2.allocated_nodes)
