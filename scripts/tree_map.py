"""Passive-tree explorer over the poe2brain gamedata DB (read-only).

Usage:
  python -I scripts/tree_map.py near <class> <max-dist> [kw,kw,...] [--all]
      notables within max-dist steps of the class start; keywords filter stats/names
  python -I scripts/tree_map.py info <node-id|name> [...]
      full info for nodes (stats, neighbours, BFS distance from every class start)
  python -I scripts/tree_map.py path <class> <node-id|name> [...]
      BFS path from the class start through each target in order
"""
import collections
import json
import sqlite3
import sys

DB = "file:F:/JAVA/POE2/poe2brain/data/poe2.sqlite?mode=ro"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load():
    con = sqlite3.connect(DB, uri=True)
    nodes = {}
    for r in con.execute(
        "select node_id,name,node_type,is_keystone,is_notable,is_ascendancy,is_jewel_socket,"
        "is_class_start,class_name,ascendancy_name,stats_json,connections_json,options_json,"
        "is_multiple_choice from passive_nodes where tree_version='1_0'"
    ):
        d = dict(zip(["id", "name", "type", "keystone", "notable", "asc", "jewel", "start",
                      "class_name", "asc_name", "stats", "links", "options", "multi"], r))
        d["id"] = int(d["id"])
        d["links"] = [int(x) for x in json.loads(d["links"] or "[]")]
        d["stats"] = json.loads(d["stats"] or "[]")
        d["options"] = json.loads(d["options"] or "{}")
        nodes[d["id"]] = d
    starts = {name: int(sid) for name, sid in con.execute(
        "select name,start_node_id from passive_tree_classes where start_node_id is not null")}
    return nodes, starts


def bfs(nodes, start, asc_ok=False):
    """Return {node_id: (dist, prev_id)} ignoring ascendancy nodes."""
    dist = {start: (0, None)}
    dq = collections.deque([start])
    while dq:
        cur = dq.popleft()
        d, _ = dist[cur]
        for nxt in nodes[cur]["links"]:
            if nxt not in nodes or nxt in dist:
                continue
            n = nodes[nxt]
            if n["asc"] and not asc_ok:
                continue
            dist[nxt] = (d + 1, cur)
            dq.append(nxt)
    return dist


def fmt_stats(n):
    return " | ".join(n["stats"]) or "(" + n["type"] + ")"


def main():
    nodes, starts = load()
    mode = sys.argv[1]
    if mode == "near":
        cls, maxd = sys.argv[2], int(sys.argv[3])
        kws = [k.strip().lower() for k in (sys.argv[4].split(",") if len(sys.argv) > 4 and
                                           not sys.argv[4].startswith("--") else []) if k.strip()]
        dist = bfs(nodes, starts[cls])
        rows = []
        for nid, (d, _) in dist.items():
            n = nodes[nid]
            if not n["notable"] and not n["keystone"]:
                continue
            if d > maxd:
                continue
            text = (n["name"] + " " + " ".join(n["stats"])).lower()
            if kws and not any(k in text for k in kws):
                continue
            rows.append((d, n))
        rows.sort(key=lambda x: (x[0], x[1]["name"]))
        for d, n in rows:
            tag = "K" if n["keystone"] else "N"
            print(f"{d:>3} {tag} {n['id']:<6} {n['name']:<34} {fmt_stats(n)[:230]}")
    elif mode == "info":
        per = {c: bfs(nodes, s) for c, s in starts.items()}
        for key in sys.argv[2:]:
            hits = [n for n in nodes.values() if str(n["id"]) == key or n["name"].lower() == key.lower()]
            for n in hits:
                cls = n["class_name"] or ""
                d = per.get(cls, {}).get(n["id"], (None,))[0] if cls in per else None
                print(f"## {n['id']} {n['name']} [{n['type']}] region={cls} asc={n['asc_name']} "
                      f"dist_from_{cls}={d}")
                for s in n["stats"]:
                    print("    ", s)
                for k, v in n["options"].items():
                    print("     option:", k, v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)[:200])
                print("      links:", [(x, nodes[x]["name"] or nodes[x]["type"]) for x in n["links"] if x in nodes])
    elif mode == "path":
        cls = sys.argv[2]
        dist = bfs(nodes, starts[cls])
        allocated = set()
        for key in sys.argv[3:]:
            hits = [n for n in nodes.values() if str(n["id"]) == key or n["name"].lower() == key.lower()]
            if not hits:
                print("NOT FOUND", key)
                continue
            for n in hits:
                if n["id"] not in dist:
                    print("UNREACHABLE", key)
                    continue
                path = []
                cur = n["id"]
                while cur is not None:
                    path.append(cur)
                    cur = dist[cur][1]
                path.reverse()
                new = [x for x in path if x not in allocated]
                for x in new:
                    allocated.add(x)
                print(f"{n['name']} ({n['id']}) total_len={len(path)} new_nodes={len(new)} cumulative={len(allocated)}")
                print("   new:", ", ".join(f"{x}:{nodes[x]['name'] or nodes[x]['type']}" for x in new))


if __name__ == "__main__":
    main()
