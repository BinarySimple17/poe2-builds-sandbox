"""Pull the latest PoB export of a poe.ninja PoE2 profile character and analyse it.

What it does:
  1. Fetches the public poe.ninja character model JSON (the same data the profile
     page loads; page URL locale/slug is parsed automatically).
  2. Saves the raw model to reports/ninja_model_latest.json.
  3. Extracts pathOfBuildingExport, decodes it to XML and compares with the latest
     reports/ninja_charN.xml snapshot:
       - unchanged -> reuses ninja_charN;
       - changed   -> writes reports/ninja_char{N+1}_code.txt and .xml.
  4. Loads the build into headless PoB2, applies the campaign config for its level
     (resistance penalty by level, white mob 10 m, not shocked), measures it and
     writes reports/ninja_sync.log / reports/ninja_sync.json.
  5. If a previous snapshot exists, diffs level/class, equipped items by slot,
     gem groups, passive nodes and attribute-node choices, plus key stat deltas.

Character parameters (account, league, character) are read from F:/JAVA/POE2/.env
(or --env-file) and can be overridden by CLI args. Copy .env.example to .env;
.env is gitignored. Recognised variables:
  POE_NINJA_ACCOUNT, POE_NINJA_LEAGUE, POE_NINJA_CHARACTER, POE_NINJA_COOKIE

Refreshing poe.ninja itself:
  The profile's "Refresh character" button calls
    POST /poe2/api/account/refresh-character/{league}/{characterName}
  which requires a logged-in poe.ninja session (anonymous POST gives 401).
  Pass --refresh with POE_NINJA_COOKIE set (in .env or the environment) to call it
  before pulling the model. The cookie is used in memory only and never written
  to reports or logs.

Usage:
  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/ninja_sync.py
  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/ninja_sync.py --refresh
  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/ninja_sync.py --account MEGAPIXAR9000-0826 --league conquerorsofwraeclast --character soft_pickles
"""
import argparse
import base64
import difflib
import json
import os
import re
import subprocess
import sys
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402

ROOT = Path("F:/JAVA/POE2")
REPORTS = ROOT / "reports"
DEFAULT_LEAGUE = "conquerorsofwraeclast"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

LOG_LINES = []


def log(*a):
    line = " ".join(str(x) for x in a)
    LOG_LINES.append(line)
    print(line, flush=True)


def http(url, *, method="GET", extra_headers=()):
    """curl wrapper (urllib gets Cloudflare 403 on poe.ninja endpoints)."""
    cmd = ["curl", "-sS", "-L", "--compressed", "-m", "60", "-A", UA,
           "-H", "Accept-Language: en-US,en;q=0.9",
           "-H", "Sec-Fetch-Site: same-origin", "-H", "Sec-Fetch-Mode: cors",
           "-H", "Sec-Fetch-Dest: empty", *extra_headers]
    if method != "GET":
        cmd += ["-X", method]
    cmd += ["-w", "\n__HTTP__%{http_code}", url]
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=90)
    except FileNotFoundError as e:
        raise RuntimeError("curl not found in PATH") from e
    raw = out.stdout.decode("utf-8", "replace")
    m = re.search(r"\n__HTTP__(\d+)$", raw)
    status = int(m.group(1)) if m else 0
    body = raw[:m.start()] if m else raw
    return status, body


def parse_profile_url(url):
    m = re.search(r"/poe2/profile/([^/]+)/([^/]+)/character/([^/?#]+)", url)
    if not m:
        raise SystemExit(f"cannot parse poe.ninja profile URL: {url}")
    return m.group(1), m.group(2), m.group(3)


def read_env_file(path):
    """Parse KEY=VALUE lines from a .env file; supports comments and quotes."""
    data = {}
    p = Path(path)
    if not p.is_file():
        return data
    for raw in p.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key:
            data[key] = value
    return data


def setting(cli_value, key, file_env, default=None):
    """CLI value > process environment > .env file > default."""
    if cli_value not in (None, ""):
        return cli_value
    for source in (os.environ, file_env):
        value = source.get(key)
        if value not in (None, ""):
            return value
    return default


def campaign_penalty(level):
    if level <= 14:
        return 0
    if level <= 29:
        return -10
    if level <= 44:
        return -20
    if level <= 54:
        return -30
    if level <= 60:
        return -40
    if level <= 68:
        return -50
    return -60


def decode_pob(code):
    b = base64.urlsafe_b64decode(code + "=" * (-len(code) % 4))
    return zlib.decompress(b).decode("utf-8")


def parse_snapshot(xml_text):
    root = ET.fromstring(xml_text)
    b = root.find("Build")
    info = {
        "level": int(b.get("level")) if b is not None else None,
        "class": b.get("className") if b is not None else None,
        "ascendancy": b.get("ascendClassName") if b is not None else None,
        "main_socket_group": b.get("mainSocketGroup") if b is not None else None,
    }
    items_root = root.find("Items")
    raw_items = {}
    if items_root is not None:
        for it in items_root.findall("Item"):
            lines = [x.strip() for x in (it.text or "").splitlines() if x.strip()]
            base = lines[2] if len(lines) > 2 and not lines[2].startswith(("Unique ID", "Item Level")) else ""
            raw_items[it.get("id")] = {
                "name": lines[1] if len(lines) > 1 else "?",
                "base": base or "?",
                "rarity": (lines[0].replace("Rarity:", "").strip() if lines else "?"),
                "lines": lines,
                "norm": "\n".join(x for x in lines if not x.startswith("Unique ID:")),
            }
    slots = {}
    if items_root is not None:
        itemset = items_root.find("ItemSet")
        if itemset is not None:
            for s in itemset.findall("Slot"):
                iid = s.get("itemId")
                if iid and iid != "0" and iid in raw_items:
                    slots[s.get("name")] = raw_items[iid]
    groups = []
    skills = root.find("Skills")
    if skills is not None:
        for ss in skills.findall("SkillSet"):
            for idx, sk in enumerate(ss.findall("Skill"), 1):
                gems = []
                for g in sk.findall("Gem"):
                    nm = g.get("nameSpec")
                    if not nm and g.get("gemId"):
                        nm = g.get("gemId").rsplit("/", 1)[-1]
                    gems.append({"name": nm or "?", "level": g.get("level"),
                                 "quality": g.get("quality"),
                                 "enabled": g.get("enabled")})
                groups.append({"index": idx, "label": gems[0]["name"] if gems else "?",
                               "slot": sk.get("slot"), "source": sk.get("source"),
                               "enabled": sk.get("enabled"), "gems": gems})
    spec = root.find("Tree/Spec")
    nodes = [x for x in (spec.get("nodes") or "").split(",") if x] if spec is not None else []
    ao = root.find("Tree/Spec/Overrides/AttributeOverride")
    attr_override = {}
    if ao is not None:
        for k in ("strNodes", "dexNodes", "intNodes"):
            attr_override[k] = [x for x in (ao.get(k) or "").split(",") if x]
    return {"build": info, "slots": slots, "groups": groups, "nodes": nodes,
            "attr_override": attr_override}


def node_name(con, nid):
    row = con.execute(
        "select name,node_type,is_ascendancy,ascendancy_name from passive_nodes "
        "where node_id=?", (str(nid),)).fetchone()
    if not row:
        return f"node {nid}", "?", 0, None
    return row


def brief_stats(a):
    res = [round(a.get(k) or 0) for k in ("fire_resist", "cold_resist", "lightning_resist", "chaos_resist")]
    hits = [round(a.get(k) or 0) for k in ("phys_max_hit", "fire_max_hit", "cold_max_hit",
                                           "lightning_max_hit", "chaos_max_hit")]
    return (f"dps={round(a.get('total_dps') or 0):,} ehp={round(a.get('total_ehp') or 0):,} "
            f"life={round(a.get('life') or 0)} es={round(a.get('energy_shield') or 0)} "
            f"mana={round(a.get('mana') or 0)} mana/s={round(a.get('mana_net_sustain') or 0, 2)} "
            f"sustain={a.get('mana_sustainable')} spirit={a.get('spirit_total')}/{a.get('spirit_reserved')} "
            f"res={res[0]}/{res[1]}/{res[2]}/{res[3]} "
            f"attrs={a.get('attributes_met')} "
            f"str/dex/int={a.get('str_total')}/{a.get('dex_total')}/{a.get('int_total')} "
            f"req={a.get('req_str')}/{a.get('req_dex')}/{a.get('req_int')} "
            f"aps={round(a.get('attack_cast_speed') or 0, 2)} "
            f"crit={round(a.get('crit_chance') or 0, 2)}x{round(a.get('crit_multiplier') or 0, 2)} "
            f"evade%={round(a.get('evade_chance') or 0)} "
            f"hits={hits[0]}/{hits[1]}/{hits[2]}/{hits[3]}/{hits[4]} "
            f"nodes={a.get('allocated_nodes')}")


def measure(svc, slot, xml_text, level, main_skill="Lightning Arrow"):
    L.load(svc, slot, xml_text)
    saved = L.summary(svc.get_stats(slot=slot))
    chosen = None
    if main_skill:
        for k, v in (saved.get("skill_groups") or {}).items():
            if v == main_skill:
                chosen = int(k)
                break
    if chosen is not None:
        svc.bridge.call("load_build_xml", {
            "slot": slot, "xml": xml_text, "name": slot, "skillGroup": chosen})
    cfg = S.stage_config(level)
    cfg.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
                "resistancePenalty": campaign_penalty(level)})
    svc.set_config(cfg, slot=slot)
    st = svc.get_stats(slot=slot)
    summ = L.summary(st)
    raw = st.model_dump(mode="json")
    extra = {k: raw.get(k) for k in (
        "life_regen", "mana_regen", "mana_per_second_cost", "mana_payable",
        "evade_chance", "movement_speed_mod", "spirit_unreserved", "accuracy",
        "hit_chance", "total_dps", "player_skill_dps") if k in raw}
    return summ, raw, extra, cfg, chosen


def main():
    ap = argparse.ArgumentParser(description="Pull poe.ninja character PoB export and analyse it")
    ap.add_argument("--env-file", default=str(ROOT / ".env"),
                    help="path to .env with account/league/character defaults")
    ap.add_argument("--url", help="poe.ninja profile character URL")
    ap.add_argument("--account", help="poe.ninja account slug (default: POE_NINJA_ACCOUNT from .env)")
    ap.add_argument("--league", help="league slug (default: POE_NINJA_LEAGUE from .env)")
    ap.add_argument("--character", help="character name (default: POE_NINJA_CHARACTER from .env)")
    ap.add_argument("--refresh", action="store_true",
                    help="POST poe.ninja refresh-character first (needs POE_NINJA_COOKIE)")
    ap.add_argument("--no-pob", action="store_true", help="only pull/decode, skip PoB2 analysis")
    ap.add_argument("--main-skill", default="Lightning Arrow",
                    help='skill group to measure (default: "Lightning Arrow")')
    args = ap.parse_args()

    file_env = read_env_file(args.env_file)
    # keep PoB2 cache inside the project even when the caller forgot the env var
    os.environ.setdefault("POE2BRAIN_CACHE_DIR",
                          file_env.get("POE2BRAIN_CACHE_DIR") or str(ROOT / ".cache"))

    url_account = url_league = url_character = None
    if args.url:
        url_account, url_league, url_character = parse_profile_url(args.url)
    account = args.account or url_account or setting(None, "POE_NINJA_ACCOUNT", file_env)
    league = (args.league or url_league or setting(None, "POE_NINJA_LEAGUE", file_env)
              or DEFAULT_LEAGUE)
    character = args.character or url_character or setting(None, "POE_NINJA_CHARACTER", file_env)
    if not account or not character:
        raise SystemExit("account/character are not set: pass --account and --character, "
                         "or set POE_NINJA_ACCOUNT and POE_NINJA_CHARACTER in .env "
                         "(copy .env.example to .env)")
    # poe.ninja profile/API uses the account-tag slug with '-' in URLs
    account = account.replace("#", "-")
    profile_url = (args.url or
                   f"https://poe.ninja/ru/poe2/profile/{urllib.parse.quote(account)}/"
                   f"{urllib.parse.quote(league)}/character/{urllib.parse.quote(character)}")
    log(f"poe.ninja profile: account={account} league={league} character={character}")

    if args.refresh:
        cookie = (setting(None, "POE_NINJA_COOKIE", file_env) or "").strip()
        if not cookie:
            log("--refresh skipped: POE_NINJA_COOKIE is not set (refresh needs a logged-in poe.ninja session)")
        else:
            status, body = http(
                f"https://poe.ninja/poe2/api/account/refresh-character/{league}/{character}",
                method="POST", extra_headers=[
                    "-H", f"Cookie: {cookie}",
                    "-H", "Accept: application/json, text/plain, */*",
                    "-H", f"Referer: {profile_url}",
                ])
            log(f"refresh-character -> HTTP {status} {body[:200]}")
            if status not in (200, 201, 202):
                log("refresh failed; continuing with currently cached poe.ninja model")

    model_url = ("https://poe.ninja/api/protected/characters/poe2/profile/characters/"
                 f"{urllib.parse.quote(account)}/{urllib.parse.quote(league)}/"
                 f"{urllib.parse.quote(character)}/model/0")
    status, body = http(model_url, extra_headers=[
        "-H", "Accept: application/json, text/plain, */*",
        "-H", f"Referer: {profile_url}",
    ])
    if status != 200:
        raise SystemExit(f"poe.ninja model API returned HTTP {status}: {body[:300]}")
    try:
        model = json.loads(body)
    except json.JSONDecodeError as e:
        raise SystemExit(f"poe.ninja model API did not return JSON (HTTP {status}): {body[:300]}") from e
    if model.get("type") != "found":
        raise SystemExit(f"character model not found: {body[:300]}")
    cm = model["charModel"]
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "ninja_model_latest.json").write_text(text_model(model), encoding="utf-8")
    log(f"model: level={cm.get('level')} class={cm.get('class')} account={cm.get('account')} "
        f"updatedUtc={cm.get('updatedUtc')} updatedChecked={cm.get('lastCheckedUtc')}")
    log("raw model saved to reports/ninja_model_latest.json")

    code = (cm.get("pathOfBuildingExport") or "").strip()
    if not code:
        raise SystemExit("charModel.pathOfBuildingExport is empty (private/unindexed character?)")
    xml_text = decode_pob(code)

    # find snapshot numbering
    snaps = sorted(REPORTS.glob("ninja_char*.xml"),
                   key=lambda p: int(re.search(r"ninja_char(\d+)", p.name).group(1))
                   if re.search(r"ninja_char(\d+)", p.name) else -1)
    snap_nums = [int(m.group(1)) for p in snaps
                 if (m := re.search(r"ninja_char(\d+)\.xml$", p.name))]
    prev_num = max(snap_nums) if snap_nums else 0
    prev_xml = REPORTS / f"ninja_char{prev_num}.xml" if prev_num else None
    prev_text = prev_xml.read_text(encoding="utf-8") if prev_xml and prev_xml.exists() else None
    changed = prev_text != xml_text
    if not changed:
        num = prev_num
        log(f"PoB export UNCHANGED vs ninja_char{num}")
        cmp_num = num - 1 if num > 1 and (REPORTS / f"ninja_char{num - 1}.xml").exists() else None
    else:
        num = prev_num + 1
        (REPORTS / f"ninja_char{num}_code.txt").write_text(code + "\n", encoding="utf-8")
        (REPORTS / f"ninja_char{num}.xml").write_text(xml_text, encoding="utf-8")
        log(f"PoB export CHANGED -> saved reports/ninja_char{num}_code.txt + ninja_char{num}.xml "
            f"({len(code)} chars code, {len(xml_text.encode('utf-8'))} bytes XML)")
        cmp_num = prev_num if prev_num else None
    slot = f"ninja_char{num}"

    cmp_text = (REPORTS / f"ninja_char{cmp_num}.xml").read_text(encoding="utf-8") if cmp_num else None
    cur = parse_snapshot(xml_text)
    prev = parse_snapshot(cmp_text) if cmp_text else None
    log(f"--- build: level={cur['build']['level']} class={cur['build']['class']} "
        f"ascendancy={cur['build']['ascendancy']} mainSocketGroup={cur['build']['main_socket_group']}")
    log("equipped items:")
    for slot_name in ("Weapon 1", "Weapon 2", "Helmet", "Body Armour", "Gloves", "Boots",
                      "Amulet", "Ring 1", "Ring 2", "Belt", "Charm 1", "Flask 1", "Flask 2"):
        if slot_name in cur["slots"]:
            it = cur["slots"][slot_name]
            log(f"  {slot_name:<12} {it['name']} ({it['base']}, {it['rarity']})")

    # diffs vs previous snapshot
    if prev:
        if changed:
            log("--- changes vs ninja_char%d ---" % cmp_num)
        else:
            log("--- recap of changes vs ninja_char%d ---" % cmp_num)
        pb, cb = prev["build"], cur["build"]
        if pb != cb:
            log(f"build attrs: {pb} -> {cb}")
        ps, cs = prev["slots"], cur["slots"]
        any_item = False
        for slot_name in sorted(set(ps) | set(cs)):
            a, b = ps.get(slot_name), cs.get(slot_name)
            if not a and b:
                log(f"  + {slot_name}: {b['name']} ({b['base']})")
                any_item = True
            elif a and not b:
                log(f"  - {slot_name}: {a['name']} ({a['base']})")
                any_item = True
            elif a["norm"] != b["norm"]:
                log(f"  ~ {slot_name}: {a['name']} -> {b['name']} ({a['base']} -> {b['base']})")
                diff = list(difflib.unified_diff(a["lines"], b["lines"], lineterm="", n=0))
                for line in diff[2:22]:
                    if line.startswith(("+", "-")):
                        log(f"      {line}")
                any_item = True
        if not any_item:
            log("  items: no changes")
        # skills diff
        pg = ["g%d %s: %s" % (g["index"], g["slot"] or "", "; ".join(
            f"{x['name']} {x['level']}" for x in g["gems"])) for g in prev["groups"]]
        cg = ["g%d %s: %s" % (g["index"], g["slot"] or "", "; ".join(
            f"{x['name']} {x['level']}" for x in g["gems"])) for g in cur["groups"]]
        if pg == cg:
            log("  skills: no changes")
        else:
            sdiff = list(difflib.unified_diff(pg, cg, lineterm="", n=0))
            for line in sdiff[2:30]:
                if line.startswith(("+", "-")):
                    log(f"  {line}")
        # tree diff
        pn, cn = set(prev["nodes"]), set(cur["nodes"])
        con = L.db()
        if pn == cn:
            log("  passive tree: no changes")
        else:
            for nid in sorted(cn - pn, key=int):
                nm, nt, is_asc, asc = node_name(con, nid)
                log(f"  + node {nid}: {nm} ({nt}{', ' + asc if is_asc and asc else ''})")
            for nid in sorted(pn - cn, key=int):
                nm, nt, is_asc, asc = node_name(con, nid)
                log(f"  - node {nid}: {nm} ({nt}{', ' + asc if is_asc and asc else ''})")
        po, co = prev["attr_override"], cur["attr_override"]
        if po != co:
            for k in ("strNodes", "dexNodes", "intNodes"):
                if po.get(k) != co.get(k):
                    log(f"  attribute override {k}: {po.get(k)} -> {co.get(k)}")

    if args.no_pob:
        return

    svc = L.service()
    # measure previous snapshot separately if available (for stat deltas)
    prev_summ = None
    if cmp_text and prev:
        p_lvl = prev["build"]["level"] or cur["build"]["level"]
        try:
            prev_summ, _, _, _, _ = measure(svc, "ninja_prev_cmp", cmp_text, p_lvl, args.main_skill)
        except Exception as e:  # noqa: BLE001
            log("warning: could not measure previous snapshot:", e)
    summ, raw, extra, cfg, chosen = measure(svc, slot, xml_text, cur["build"]["level"], args.main_skill)
    L.save_slot(svc, slot)
    log("--- PoB2 measurement ---")
    log("config:", {k: cfg.get(k) for k in ("enemyIsBoss", "enemyDistance",
                                             "conditionEnemyShocked", "resistancePenalty")})
    if args.main_skill:
        if chosen is not None:
            log(f"main skill requested: {args.main_skill} (group {chosen})")
        else:
            log(f"main skill requested: {args.main_skill} NOT FOUND; using saved group")
    log("main skill:", summ.get("main_skill"), "| groups:",
        ", ".join(f"g{k}={v}" for k, v in (summ.get("skill_groups") or {}).items()))
    log(brief_stats(summ))
    log("extra stats:", {k: round(v, 3) if isinstance(v, float) else v for k, v in extra.items()
                         if k not in ("total_dps", "player_skill_dps")})
    if prev_summ:
        deltas = {}
        for k in ("total_dps", "total_ehp", "life", "energy_shield", "mana",
                  "mana_net_sustain", "fire_resist", "cold_resist", "lightning_resist",
                  "chaos_resist", "phys_max_hit", "fire_max_hit", "cold_max_hit",
                  "lightning_max_hit", "chaos_max_hit"):
            a, b = prev_summ.get(k) or 0, summ.get(k) or 0
            if k in ("total_dps", "total_ehp"):
                deltas[k] = f"{b - a:+.0f} ({(b / a - 1) * 100:+.1f}%)" if a else f"{b:+.0f}"
            else:
                deltas[k] = f"{b - a:+.1f}" if isinstance(a, float) or isinstance(b, float) else f"{b - a:+d}"
        log("deltas vs ninja_char%d: %s" % (cmp_num, deltas))

    log("gem groups:")
    for g in cur["groups"]:
        log(f"  g{g['index']} [{g['slot'] or g['source'] or '-'}] {g['label']}: " +
            ", ".join(f"{x['name']}({x['level']})" for x in g["gems"]))
    aud = svc.audit_build(slot=slot).model_dump(mode="json")
    log("audit:", {k: aud.get(k) for k in ("dps_inflation_pct", "unparsed_modifiers", "warnings")})
    log("refresh note: poe.ninja model updatedUtc=%s; forcing a poe.ninja refresh needs a "
        "logged-in session (--refresh with POE_NINJA_COOKIE) or the site button." % cm.get("updatedUtc"))

    out = {
        "source_url": profile_url,
        "account": account, "league": league, "character": character,
        "model": {k: cm.get(k) for k in ("level", "class", "account", "name", "league",
                                         "updatedUtc", "lastCheckedUtc", "lastSeenUtc",
                                         "passiveCounts", "defensiveStats")},
        "snapshot": {"slot": slot, "number": num, "changed": changed,
                     "prev_number": cmp_num,
                     "code_len": len(code), "xml_bytes": len(xml_text.encode("utf-8"))},
        "main_skill_requested": args.main_skill, "main_skill_group": chosen,
        "build": cur["build"], "items": {k: {"name": v["name"], "base": v["base"],
                                             "rarity": v["rarity"]} for k, v in cur["slots"].items()},
        "groups": cur["groups"], "nodes": cur["nodes"], "attr_override": cur["attr_override"],
        "stats": summ, "extra": extra, "config": cfg,
        "prev_stats": prev_summ,
        "audit": {k: aud.get(k) for k in ("dps_inflation_pct", "unparsed_modifiers", "warnings")},
    }
    (REPORTS / "ninja_sync.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                             encoding="utf-8")
    (REPORTS / "ninja_sync.log").write_text("\n".join(LOG_LINES) + "\n", encoding="utf-8")
    log("wrote reports/ninja_sync.log, reports/ninja_sync.json")


def text_model(model):
    return json.dumps(model, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
