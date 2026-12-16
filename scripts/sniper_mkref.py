"""Create a clean reference slot (gear + gems + config, empty tree) for tree optimisation.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/sniper_mkref.py <slot> <tier> <level>
"""
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402
import sniper_ref as R  # noqa: E402

slot, tier, level = sys.argv[1], sys.argv[2], int(sys.argv[3])
svc = L.service()
ids, _ = L.path_to_targets([])
xml = L.build_xml(level, R.GROUPS, R.gear(tier), ids,
                  ["Projectile Proximity Specialisation", "Endless Munitions", "Gathering Winds",
                   "Mirage Deadeye"], ["Far Shot"], R.CONFIG)
st = L.load(svc, slot, xml)
L.log(level, tier, L.brief(st))
L.save_slot(svc, slot)
