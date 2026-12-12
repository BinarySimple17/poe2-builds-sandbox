"""Greedy passive-tree optimizer driver for the poe2brain CLI.

Usage: python -I tree_climb.py <slot> <rounds>

Kept outside the cloned repo on purpose: it only shells out to `uv run poe2`.
Each round asks the engine for the best reachable notable by per-point gain,
allocates its full path, and re-reads FullDPS.
"""
import json
import os
import subprocess
import sys

REPO = r"F:/JAVA/POE2/poe2brain"
ENV = dict(os.environ, POE2BRAIN_CACHE_DIR=r"F:/JAVA/POE2/.cache")

SLOT = sys.argv[1] if len(sys.argv) > 1 else "main"
ROUNDS = int(sys.argv[2]) if len(sys.argv) > 2 else 40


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
    return d.get("full_dps"), d.get("total_dps"), d.get("level"), d.get("skill_groups")


dps, tdps, lvl, groups = stats()
print(f"start full_dps={dps} total_dps={tdps} level={lvl} groups={groups}", flush=True)

run("pob", "what-if", "--slot", SLOT, "--level", "100", "--apply")

for i in range(ROUNDS):
    d = run("pob", "nodes", "--mode", "total", "--slot", SLOT, "--top", "10")
    ups = d.get("upgrades") or []
    if not ups:
        print("no more notables:", d.get("count"), flush=True)
        break
    best = max(ups, key=lambda u: u.get("per_point_pct") or 0)
    ids = [int(x) for x in (best.get("path_node_ids") or [best.get("node_id")]) if x is not None]
    if not ids:
        break
    args = ["pob", "what-if", "--slot", SLOT, "--apply"]
    for nid in ids:
        args += ["--alloc-node", str(nid)]
    run(*args)
    dps, tdps, lvl, groups = stats()
    print(f"round {i+1}: {best.get('name')} path={len(ids)} "
          f"perPoint={round(best.get('per_point_pct') or 0, 2)} full={dps} total={tdps}", flush=True)

dps, tdps, lvl, groups = stats()
print(f"FINAL full_dps={dps} total_dps={tdps} level={lvl} groups={groups}", flush=True)
