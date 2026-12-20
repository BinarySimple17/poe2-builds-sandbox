"""Test concrete fixes on imported level-32 character (reports/ninja_char6.xml).

Variants: add Efficiency II / I to Lightning Arrow group; remove the duplicate
Guillotine 4 gem group (item-granted Guillotine stays); both together.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/archive/char2_6/sniper_char6_fixes.py
"""
import copy
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402

SRC = "F:/JAVA/POE2/reports/ninja_char6.xml"
CFG = S.stage_config(32)
CFG.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
            "resistancePenalty": -20})
G_LA = 7       # zero-based index of Lightning Arrow group in the XML
G_GUIL = 1     # zero-based index of the standalone Guillotine 4 group


def gem_el(name):
    gid, real, skill, var = L.gems_index()[name.lower()]
    el = ET.Element("Gem", {"enabled": "true", "gemId": gid, "level": "1", "nameSpec": real,
                            "quality": "0", "skillId": skill})
    if var:
        el.set("variantId", var)
    return el


def variant(root, *, add=None, drop_group=None, attr_str=False, replace=None):
    t = copy.deepcopy(root)
    skills = t.find("Skills/SkillSet")
    groups = skills.findall("Skill")
    target = G_LA
    if drop_group is not None:
        skills.remove(groups[drop_group])
        groups = skills.findall("Skill")
        if drop_group < G_LA:
            target -= 1
        t.find("Build").set("mainSocketGroup", str(target + 1))
    if attr_str:
        ao = t.find("Tree/Spec/Overrides/AttributeOverride")
        dex = [n for n in (ao.get("dexNodes") or "").split(",") if n and n != "48116"]
        st = [n for n in (ao.get("strNodes") or "").split(",") if n]
        st.append("48116")
        ao.set("dexNodes", ",".join(dex))
        ao.set("strNodes", ",".join(st))
    sk = groups[target]
    if replace:
        for gem in sk.findall("Gem"):
            nm = gem.get("nameSpec")
            if nm in replace:
                newel = gem_el(replace[nm])
                idx = list(sk).index(gem)
                sk.remove(gem)
                sk.insert(idx, newel)
    if add:
        for new in add:
            sk.append(gem_el(new))
    return ET.tostring(t, encoding="unicode")


def brief(tag, svc, slot):
    s = L.summary(svc.get_stats(slot=slot))
    L.log(f"{tag:<30} main={s['main_skill']:<16} dps={round(s['total_dps'] or 0):>5,} "
          f"ehp={round(s['total_ehp'] or 0):>5,} life={round(s['life'] or 0):>4} "
          f"attrs={s['attributes_met']} str/dex/int={s['str_total']}/{s['dex_total']}/{s['int_total']} "
          f"req={s['req_str']}/{s['req_dex']}/{s['req_int']} cost={s['mana_cost']} "
          f"aps={round(s['attack_cast_speed'] or 0,2)} mana/s={round(s['mana_net_sustain'] or 0,2)} "
          f"mana_sustainable={s['mana_sustainable']} res={round(s['fire_resist'])}/"
          f"{round(s['cold_resist'])}/{round(s['lightning_resist'])}/{round(s['chaos_resist'])}")
    return s


def main():
    svc = L.service()
    root = ET.parse(SRC).getroot()
    cases = [
        ("base", {}),
        ("+Efficiency II (LA 5-link)", {"add": ["Efficiency II"]}),
        ("+Efficiency I (LA 5-link)", {"add": ["Efficiency I"]}),
        ("remove Guillotine 4 gem", {"drop_group": G_GUIL}),
        ("remove Guillotine 4 + Eff II", {"drop_group": G_GUIL, "add": ["Efficiency II"]}),
        ("attr node -> Str", {"attr_str": True}),
        ("attr Str + Eff II", {"attr_str": True, "add": ["Efficiency II"]}),
        ("attr Str + remove Guil + Eff II",
         {"attr_str": True, "drop_group": G_GUIL, "add": ["Efficiency II"]}),
        ("attr Str + no Guil + Rapid->Eff II",
         {"attr_str": True, "drop_group": G_GUIL, "replace": {"Rapid Attacks I": "Efficiency II"}}),
    ]
    out = {}
    for i, (tag, kw) in enumerate(cases):
        slot = f"c6fix{i}"
        xml = variant(root, **kw)
        svc.bridge.call("load_build_xml", {"slot": slot, "xml": xml, "name": slot})
        svc.set_config(CFG, slot=slot)
        out[tag] = brief(tag, svc, slot)
    L.dump_json(out, "sniper_char6_fixes.json")


if __name__ == "__main__":
    main()
