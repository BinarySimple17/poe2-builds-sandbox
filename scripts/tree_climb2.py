"""Greedy passive-tree optimizer with a hard passive-point cap.

Usage: python -I tree_climb2.py <slot> <cap> [rounds]

The engine happily allocates more passives than a level-100 character can ever
have (what-if does not enforce the budget), so the cap is enforced here: stop as
soon as allocated_nodes reaches the cap.
"""
import json
import os
import subprocess
import sys

REPO = r"F:/JAVA/POE2/poe2brain"
ENV = dict(os.environ, POE2BRAIN_CACHE_DIR=r"F:/JAVA/POE2/.cache")

SLOT = sys.argv[1] if len(sys.argv) > 1 else "legal"
CAP = int(sys.argv[2]) if len(sys.argv) > 2 else 123
ROUNDS = int(sys.argv[3]) if len(sys.argv) > 3 else 60


def run(*args):
    proc = subprocess.run(
        ["uv", "run", "poe2", *args, "--json"],
        cwd=REPO,
        env=ENV,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = (proc.stdout or "").strip()
    try:
        return json.loads(out[out.index("{"):])
    except Exception:
        return {"_error": (proc.stderr or out)[-300:]}


def stats():
    d = run("pob", "stats", "--slot", SLOT)
    return d.get("full_dps"), d.get("total_dps"), d.get("allocated_nodes"), d.get("level")


run("pob", "what-if", "--slot", SLOT, "--level", "100", "--apply")
dps, tdps, nodes, lvl = stats()
print(f"start full={dps} nodes={nodes} level={lvl} cap={CAP}", flush=True)

for i in range(ROUNDS):
    dps, tdps, nodes, lvl = stats()
    if nodes is not None and nodes >= CAP:
        print(f"cap reached at {nodes} nodes", flush=True)
        break
    d = run("pob", "nodes", "--mode", "total", "--slot", SLOT, "--top", "10")
    ups = d.get("upgrades") or []
    if not ups:
        print("no more notables:", d.get("count"), flush=True)
        break
    best = max(ups, key=lambda u: u.get("per_point_pct") or 0)
    ids = [int(x) for x in (best.get("path_node_ids") or [best.get("node_id")]) if x is not None]
    if not ids:
        break
    remaining = CAP - (nodes or 0)
    if len(ids) > remaining:
        ids = ids[:remaining]
        if not ids:
            break
    args = ["pob", "what-if", "--slot", SLOT, "--apply"]
    for nid in ids:
        args += ["--alloc-node", str(nid)]
    run(*args)
    dps, tdps, nodes, lvl = stats()
    print(f"round {i+1}: {best.get('name')} +{len(ids)} node(s) "
          f"perPoint={round(best.get('per_point_pct') or 0, 2)} full={dps} nodes={nodes}", flush=True)

dps, tdps, nodes, lvl = stats()
print(f"FINAL full={dps} total={tdps} nodes={nodes} level={lvl}", flush=True)
