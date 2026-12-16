"""Allocate a starting path in a PoB2 slot and persist it (used to seed the tree optimizer).

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/sniper_seed.py <slot> "<node>" ...
"""
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402


def main():
    slot = sys.argv[1]
    targets = sys.argv[2:]
    ids, steps = L.path_to_targets(targets)
    svc = L.service()
    L.ensure_loaded(svc, slot)
    L.log("before:", L.brief(svc.get_stats(slot=slot)))
    st = svc.alloc_passive_nodes(ids[1:], slot=slot, connect_path=False)
    L.log("after :", L.brief(st))
    for s in steps:
        L.log(f"   {s['target']:<28} +{s['new']:>2} cum={s['cumulative']}")
    L.save_slot(svc, slot)
    L.log("saved", slot)


if __name__ == "__main__":
    main()
