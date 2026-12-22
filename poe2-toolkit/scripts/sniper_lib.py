"""Shared headless PoB2 helpers for building and measuring PoE2 builds.

Builds PoB2 XML from plain specs, loads it into the headless engine through the
poe2brain BuildService and measures it. Run scripts with the poe2brain venv:

  uv run --project <POE2BRAIN_HOME> python -I scripts/<script>.py

Paths, cache and defaults come from `poe2_config` (`.env` / environment).
"""
import collections
import json
import os
import re
import sqlite3
import sys
from xml.sax.saxutils import escape, quoteattr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poe2_config as C  # noqa: E402

os.environ.setdefault("POE2BRAIN_CACHE_DIR", str(C.cache_dir()))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = str(C.root())
DB = C.db_uri()
ITEMS_DIR = str(C.items_dir())
REPORTS = str(C.reports_dir())
BUILDS = str(C.builds_dir())
GEMS_LUA = str(C.gems_lua())
SKILLS_DIR = str(C.pob2_skills_dir())

SLOT_ORDER = ["Weapon 1", "Weapon 2", "Helmet", "Body Armour", "Gloves", "Boots", "Amulet",
              "Ring 1", "Ring 2", "Belt", "Flask 1", "Flask 2"]
# Deadeye ascendancy: notable -> (entry small node id, notable id)
ASC = {
    "Projectile Proximity Specialisation": (61461, 42416),
    "Endless Munitions": (46854, 12033),
    "Gathering Winds": (3987, 30),
    "Mirage Deadeye": (39723, 5817),
    "Called Shots": (49165, 59913),
    "Bullseye": (29871, 24226),
    "Avidity": (24295, 37336),
    "Thrilling Chase": (35801, 23508),
}
ASC_START = 46990
VARIANT = {"Far Shot": 59542, "Point Blank": 41875}


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------- gamedata ---
def db():
    return sqlite3.connect(DB, uri=True)


def base_info(name):
    con = db()
    r = con.execute(
        "select name,item_class,drop_level,implicits_json,properties_json from base_items "
        "where name=? and is_live_poe2=1 order by drop_level desc limit 1", (name,)).fetchone()
    if not r:
        raise KeyError("base not found: " + name)
    return {"name": r[0], "class": r[1], "ilvl": r[2], "implicits": json.loads(r[3] or "[]"),
            "props": json.loads(r[4] or "{}")}


def gem_info(name):
    con = db()
    r = con.execute(
        "select id,name,gem_kind,uncut_gem_tier,support_tier,required_level,req_str,req_dex,req_int,"
        "description from gems where is_live_poe2=1 and lower(name)=lower(?) order by support_tier limit 1",
        (name,)).fetchone()
    if not r:
        raise KeyError("gem not found: " + name)
    return {"id": r[0], "name": r[1], "kind": r[2], "uncut_tier": r[3], "support_tier": r[4],
            "level": r[5], "req": (r[6], r[7], r[8]), "desc": r[9]}


_GEMS = None


def gems_index():
    """name(lower) -> (gemId, name, skillId, variantId) parsed from PoB2 Gems.lua."""
    global _GEMS
    if _GEMS is None:
        txt = open(GEMS_LUA, encoding="utf-8", errors="replace").read().replace("\r\n", "\n")
        out = {}
        for m in re.finditer(r'\n\t\["(Metadata/Items/[^\"]+)"\] = \{\n(.*?)\n\t\},', txt, re.S):
            gid, body = m.group(1), m.group(2)
            name = re.match(r'\t*name = "([^"]+)"', body)
            if not name:
                continue
            var = re.search(r'variantId = "([^"]+)"', body)
            eff = re.search(r'grantedEffectId = "([^"]+)"', body)
            out[name.group(1).lower()] = (gid, name.group(1), eff.group(1) if eff else "",
                                          var.group(1) if var else "")
        _GEMS = out
    return _GEMS


_SKILL_LEVELS = {}


def skill_levels(name):
    """[(gem_level, required_char_level)] for a gem, parsed from PoB2 Data/Skills.

    In 1.0 skill gems have 40 levels gated by character level (20 -> level 90, 19 -> 84);
    support gems have exactly one level.
    """
    key = name.lower()
    if key in _SKILL_LEVELS:
        return _SKILL_LEVELS[key]
    eff = gems_index()[key][2]
    out = []
    if eff:
        pat = 'skills["%s"]' % eff
        for fn in os.listdir(SKILLS_DIR):
            if not fn.endswith(".lua"):
                continue
            txt = open(os.path.join(SKILLS_DIR, fn), encoding="utf-8", errors="replace").read()
            if pat not in txt:
                continue
            i = txt.index(pat)
            m = re.search(r"\n\tlevels = \{(.*?)\n\t\}", txt[i:], re.S)
            if m:
                for lvl, body in re.findall(r"\[(\d+)\] = \{([^\n]*)", m.group(1)):
                    req = re.search(r"levelRequirement = (\d+)", body)
                    out.append((int(lvl), int(req.group(1)) if req else 0))
            break
    _SKILL_LEVELS[key] = out
    return out


def gem_level_for(name, char_level, cap=20):
    """Highest gem level a character of this level may equip (natural, no +skill modifiers)."""
    best = 1
    for lvl, req in skill_levels(name):
        if lvl <= cap and req <= char_level:
            best = max(best, lvl)
    return best


# ------------------------------------------------------------------ items ----
def _req_lines(req, level=0):
    out = []
    if level:
        out.append(f"Level: {level}")
    for n, v in zip(("Str", "Dex", "Int"), req):
        if v:
            out.append(f"{n}: {v}")
    return out


def _weapon_numbers(base, mods, quality):
    p = base_info(base)["props"]
    w = 1.0 + quality / 100.0
    inc = sum(int(m.split("%")[0]) for m in mods if m.endswith("% increased Physical Damage"))
    flat = []
    for m in mods:
        if m.startswith("Adds") and m.endswith("Physical Damage"):
            mm = re.match(r"Adds (\d+) to (\d+) Physical Damage", m)
            flat.append((int(mm.group(1)), int(mm.group(2))))
    pmin = round((p.get("physical_damage_min", 0) + sum(f[0] for f in flat)) * (1 + inc / 100.0) * w)
    pmax = round((p.get("physical_damage_max", 0) + sum(f[1] for f in flat)) * (1 + inc / 100.0) * w)
    as_ = p.get("attacks_per_second", 1.0) * (1 + sum(
        int(m.split("%")[0]) for m in mods if m.endswith("% increased Attack Speed")) / 100.0)
    return p, pmin, pmax, as_


def item(base, mods, ilvl, quality=0, name=None, rarity="Rare", source="", extra=None):
    """Item spec dict. `mods` = explicit lines; `extra` = implicit lines if not from the base."""
    return {"base": base, "mods": list(mods), "ilvl": ilvl, "quality": quality,
            "name": name or base, "rarity": rarity, "source": source, "extra": extra or []}


def item_pob_text(it):
    """PoB internal item text (as exported by PoB2 in <Item> elements)."""
    b = base_info(it["base"])
    lines = [f"Rarity: {it['rarity'].upper()}", it["name"], it["base"]]
    if b["class"] in ("Bow", "Quiver", "Crossbow", "Staff", "Wand", "Spear", "Dagger"):
        p, pmin, pmax, as_ = _weapon_numbers(it["base"], it["mods"], it["quality"])
        lines += [f"Physical Damage: {pmin}-{pmax}", f"Attacks per Second: {as_:.2f}",
                  f"Critical Hit Chance: {p.get('critical_strike_chance', 5):.2f}%"]
    else:
        p = b["props"]
        for k, label in (("armour", "Armour"), ("evasion", "Evasion Rating"), ("energy_shield", "Energy Shield")):
            if p.get(k):
                lines.append(f"{label}: {round(p[k] * (1 + it['quality'] / 100.0))}")
    lines += [f"Item Level: {it['ilvl']}", f"Quality: {it['quality']}"]
    if b["class"] not in ("Ring", "Amulet", "Belt", "Quiver", "Charm", "Life Flask", "Mana Flask", "Jewel"):
        lines.append("Sockets: S S" if b["class"] == "Body Armour" else "Sockets: S")
    implicits = list(b["implicits"]) + list(it["extra"])
    lines.append(f"Implicits: {len(implicits)}")
    lines += implicits + it["mods"]
    return "\n".join(lines) + "\n"


def item_ctrlc_text(it):
    """Ctrl+C-style text for items/ (validated by `poe2 trade parse`)."""
    b = base_info(it["base"])
    p = b["props"]
    lines = [f"Rarity: {it['rarity']}", it["name"], it["base"]]
    lines += list(b["implicits"]) + list(it["extra"])
    lines.append("--------")
    lines.append(f"Quality: +{it['quality']}")
    if b["class"] in ("Bow", "Quiver"):
        _, pmin, pmax, as_ = _weapon_numbers(it["base"], it["mods"], it["quality"])
        lines += [f"Physical Damage: {pmin}-{pmax}",
                  f"Critical Hit Chance: {p.get('critical_strike_chance', 5):.2f}%",
                  f"Attacks per Second: {as_:.2f}"]
    else:
        for k, label in (("armour", "Armour"), ("evasion", "Evasion Rating"), ("energy_shield", "Energy Shield")):
            if p.get(k):
                lines.append(f"{label}: {round(p[k] * (1 + it['quality'] / 100.0))}")
    req = p.get("requirements", {})
    rq = _req_lines((req.get("str", 0), req.get("dex", 0), req.get("int", 0)),
                    max(int(req.get("level", 0) or 0), int(it["ilvl"] and 0)))
    lines.append("--------")
    if rq:
        lines += ["Requirements:"] + rq + ["--------"]
    if b["class"] not in ("Ring", "Amulet", "Belt", "Jewel"):
        lines.append("Sockets: S S" if b["class"] == "Body Armour" else "Sockets: S")
        lines.append("--------")
    lines += [f"Item Level: {it['ilvl']}", "--------"] + it["mods"]
    if it["source"]:
        lines += ["--------", f"Source: {it['source']}"]
    return "\n".join(lines) + "\n"


def save_item(fname, it):
    os.makedirs(ITEMS_DIR, exist_ok=True)
    path = os.path.join(ITEMS_DIR, fname)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(item_ctrlc_text(it))
    return path


# ------------------------------------------------------------------- tree ----
_TREE = None


def tree():
    global _TREE
    if _TREE is None:
        con = db()
        nodes = {}
        for r in con.execute(
            "select node_id,name,node_type,is_keystone,is_notable,is_ascendancy,is_jewel_socket,"
            "is_class_start,class_name,ascendancy_name,stats_json,connections_json,options_json "
            "from passive_nodes where tree_version='1_0'"
        ):
            d = dict(zip(["id", "name", "type", "keystone", "notable", "asc", "jewel", "start", "cls",
                          "asc_name", "stats", "links", "options"], r))
            d["id"] = int(d["id"])
            d["links"] = [int(x) for x in json.loads(d["links"] or "[]")]
            d["stats"] = json.loads(d["stats"] or "[]")
            nodes[d["id"]] = d
        start = con.execute("select start_node_id from passive_tree_classes where name='Ranger'").fetchone()[0]
        _TREE = (nodes, int(start))
    return _TREE


def bfs():
    nodes, start = tree()
    dist = {start: (0, None)}
    dq = collections.deque([start])
    while dq:
        cur = dq.popleft()
        d, _ = dist[cur]
        for nxt in nodes[cur]["links"]:
            if nxt not in nodes or nxt in dist or nodes[nxt]["asc"]:
                continue
            dist[nxt] = (d + 1, cur)
            dq.append(nxt)
    return dist


def find_node(key):
    nodes, _ = tree()
    hits = [n for n in nodes.values() if str(n["id"]) == str(key) or n["name"].lower() == str(key).lower()]
    if not hits:
        raise KeyError("node not found: " + str(key))
    return hits


def path_to_targets(targets):
    """Ordered BFS path through target node names/ids -> (node_ids, per-target step info)."""
    nodes, start = tree()
    dist = bfs()
    allocated = [start]
    seen = {start}
    steps = []
    for t in targets:
        cand = [n for n in find_node(t) if n["id"] in dist] or find_node(t)
        n = cand[0]
        path = []
        cur = n["id"]
        while cur is not None:
            path.append(cur)
            cur = dist[cur][1] if cur in dist else None
        path.reverse()
        new = [x for x in path if x not in seen]
        for x in new:
            seen.add(x)
            allocated.append(x)
        steps.append({"target": n["name"], "id": n["id"], "new": len(new), "cumulative": len(allocated)})
    return allocated, steps


def asc_nodes(notables, choice=None):
    ids = [ASC_START]
    for n in notables:
        small, notable = ASC[n]
        ids += [small, notable]
    return ids


# ------------------------------------------------------------------- gems ----
def group(main, supports, level=20, quality=0, support_level=None, label="", spirit_slot=None,
          include=True):
    """Skill group spec. Supports auto-level in place (1.0), so they default to `level`."""
    return {"main": main, "supports": list(supports), "level": level, "quality": quality,
            "support_level": support_level if support_level is not None else level,
            "support_quality": quality, "label": label, "slot": spirit_slot, "include": include}


def _gem_xml(name, level, quality, enabled=True):
    gid, gname, eff, var = gems_index()[name.lower()]
    return ("        <Gem corruptLevel=\"0\" corrupted=\"false\" count=\"1\" enableGlobal1=\"true\" "
            f"enableGlobal2=\"true\" enabled=\"{str(enabled).lower()}\" gemId={quoteattr(gid)} level=\"{level}\" "
            f"nameSpec={quoteattr(gname)} quality=\"{quality}\" skillId={quoteattr(eff)} statSetIndex=\"nil\" "
            f"statSetIndexCalcs=\"nil\" variantId={quoteattr(var)}/>")


def _skills_xml(groups, main_group):
    out = ["  <Skills activeSkillSet=\"1\" defaultGemLevel=\"normalMaximum\" defaultGemQuality=\"nil\" "
           "showLegacyGems=\"false\" showSupportGemTypes=\"ALL\" sortGemsByDPS=\"true\" "
           "sortGemsByDPSField=\"CombinedDPS\">", "    <SkillSet id=\"1\">"]
    for g in groups:
        slot = f" slot={quoteattr(g['slot'])}" if g["slot"] else ""
        out.append(f"      <Skill enabled=\"true\" includeInFullDPS=\"{str(g['include']).lower()}\" "
                   f"label={quoteattr(g['label'])} mainActiveSkill=\"1\" mainActiveSkillCalcs=\"1\" "
                   f"set1=\"true\" set2=\"true\" set3=\"true\"{slot}>")
        out.append(_gem_xml(g["main"], g["level"], g["quality"]))
        for s in g["supports"]:
            out.append(_gem_xml(s, g["support_level"], g["support_quality"]))
        out.append("      </Skill>")
    out += ["    </SkillSet>", "  </Skills>"]
    return "\n".join(out)


def _items_xml(items):
    """items: dict slot -> item spec."""
    out = ["  <Items activeItemSet=\"1\" showStatDifferences=\"true\" weaponSet=\"1\">"]
    ids = {}
    for i, (slot, it) in enumerate(items.items(), start=1):
        ids[slot] = i
        out.append(f"    <Item id=\"{i}\">\n{escape(item_pob_text(it))}    </Item>")
    out.append("    <ItemSet id=\"1\" title=\"Default\" weaponSet=\"1\">")
    for slot in SLOT_ORDER:
        iid = ids.get(slot, 0)
        out.append(f"      <Slot itemId=\"{iid}\" itemPbURL=\"\" name={quoteattr(slot)}/>")
        if slot in ("Weapon 1", "Weapon 2"):
            out.append(f"      <Slot itemId=\"{iid}\" itemPbURL=\"\" name={quoteattr(slot + ' Swap')}/>")
    out += ["    </ItemSet>", "  </Items>"]
    return "\n".join(out)


def _config_xml(config):
    out = ["  <Config activeConfigSet=\"1\">", "    <ConfigSet id=\"1\">"]
    for name, value in (config or {}).items():
        if isinstance(value, bool):
            out.append(f"      <Input name={quoteattr(name)} boolean=\"{str(value).lower()}\"/>")
        elif isinstance(value, (int, float)):
            out.append(f"      <Input name={quoteattr(name)} number=\"{value}\"/>")
        else:
            out.append(f"      <Input name={quoteattr(name)} string={quoteattr(str(value))}/>")
    out += ["    </ConfigSet>", "  </Config>"]
    return "\n".join(out)


def build_xml(level, groups, items, nodes, ascendancy, variant=None, config=None, main_group=1, notes=""):
    nodes = list(dict.fromkeys(list(nodes) + asc_nodes(ascendancy)))
    variants = ""
    for name in (variant or []):
        variants += f"\n          <VariantOverride nodeId=\"{ASC['Projectile Proximity Specialisation'][1]}\" effectId=\"{VARIANT[name]}\"/>"
    xml = "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>', "<PathOfBuilding2>",
        f"  <Build ascendClassName=\"Deadeye\" characterLevelAutoMode=\"false\" className=\"Ranger\" "
        f"level=\"{level}\" mainSocketGroup=\"{main_group}\" targetVersion=\"0_1\" viewMode=\"NOTES\"/>",
        _config_xml(config), _items_xml(items), _skills_xml(groups, main_group),
        "  <Tree activeSpec=\"1\">",
        "    <Spec ascendClassId=\"1\" ascendancyInternalId=\"Ranger1\" classId=\"2\" classInternalId=\"2\" "
        f"masteryEffects=\"\" nodes=\"{','.join(map(str, nodes))}\" treeVersion=\"1_0\">",
        "      <Sockets/>", "      <Overrides>",
        "        <AttributeOverride dexNodes=\"\" intNodes=\"\" strNodes=\"\"/>" + variants,
        "      </Overrides>", "    </Spec>", "  </Tree>", "</PathOfBuilding2>", ""])
    return xml


# ----------------------------------------------------------------- engine ----
def service():
    from poe2brain.mcp.common import get_build_service
    return get_build_service()


def load(svc, slot, xml):
    svc.bridge.call("load_build_xml", {"slot": slot, "xml": xml, "name": slot})
    return svc.get_stats(slot=slot)


def summary(st):
    d = st.model_dump(mode="json")
    keep = ["level", "main_skill", "source_skill_group", "skill_groups", "full_dps", "total_dps",
            "combined_dps", "total_ehp", "life", "energy_shield", "mana", "mana_cost", "mana_net_sustain",
            "mana_sustainable", "spirit_total", "spirit_reserved", "fire_resist", "cold_resist",
            "lightning_resist", "chaos_resist", "evade_chance", "deflect_chance", "evasion", "armour",
            "str_total", "dex_total", "int_total", "req_str", "req_dex", "req_int", "attributes_met",
            "attack_cast_speed", "crit_chance", "crit_multiplier", "allocated_nodes", "notables",
            "ascendancy_notables", "keystones", "active_skills", "import_warnings",
            "unmodeled_1_0_elements", "unresolved_equipment_slots", "movement_speed_mod",
            "phys_max_hit", "fire_max_hit", "cold_max_hit", "lightning_max_hit", "chaos_max_hit"]
    return {k: d.get(k) for k in keep}


def brief(st):
    s = summary(st)
    return (f"full={round(s['full_dps'] or 0):>9,} main={round(s['total_dps'] or 0):>9,} "
            f"ehp={round(s['total_ehp'] or 0):>8,} life={round(s['life'] or 0)} ev%={round(s['evade_chance'] or 0)} "
            f"nodes={s['allocated_nodes']} attrs_ok={s['attributes_met']} "
            f"res={round(s['fire_resist'])}/{round(s['cold_resist'])}/{round(s['lightning_resist'])}"
            f"/{round(s['chaos_resist'])} mana/s={round(s['mana_net_sustain'] or 0)}")


def ensure_loaded(svc, slot):
    """Hydrate the engine slot from .cache/pob_slots/<slot>.xml if it is not live yet."""
    from poe2brain.mcp.common import ensure_pob_slot_loaded
    ensure_pob_slot_loaded(svc, slot, require_existing=True)


def save_slot(svc, slot):
    from poe2brain.mcp.common import save_pob_slot_snapshot
    return str(save_pob_slot_snapshot(svc, slot))


def export_build(svc, slot, name):
    """Export builds/<name>.xml + <name>_code.txt (AGENTS.md artefact pair)."""
    os.makedirs(BUILDS, exist_ok=True)
    xml = svc.export_build(slot=slot, fmt="xml")
    code = svc.export_build(slot=slot, fmt="code")
    with open(os.path.join(BUILDS, name + ".xml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(xml)
    with open(os.path.join(BUILDS, name + "_code.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(code.strip() + "\n")
    return name


def dump_json(obj, name):
    os.makedirs(REPORTS, exist_ok=True)
    path = os.path.join(REPORTS, name)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
    return path


if __name__ == "__main__":
    import argparse

    argparse.ArgumentParser(description=__doc__).parse_args()
