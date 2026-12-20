"""Test concrete gem/level variants on the imported character without touching the source XML.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/archive/char2_6/sniper_char2_variants.py
"""
import copy
import json
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402

SRC = "F:/JAVA/POE2/reports/ninja_char2_code.txt.fixed6370_x.xml"
ACT2 = {"resistancePenalty": -10, "enemyIsBoss": "None", "enemyDistance": 10,
        "conditionEnemyShocked": False}
G_LA = 3      # zero-based index of the Lightning Arrow group
G_LR = 1      # Lightning Rod
G_HOT = 0     # Herald of Thunder


def gem_el(name):
    gid, real, skill, var = L.gems_index()[name.lower()]
    el = ET.Element("Gem", {"enabled": "true", "gemId": gid, "level": "1", "nameSpec": real,
                            "quality": "0", "skillId": skill})
    if var:
        el.set("variantId", var)
    return el


def variant(root, *, la_level=None, replace=None, add=None, group=G_LA):
    t = copy.deepcopy(root)
    sk = t.find("Skills/SkillSet").findall("Skill")[group]
    gems = sk.findall("Gem")
    if la_level:
        gems[0].set("level", str(la_level))
    for slot, new in (replace or {}).items():
        gems[slot] = gem_el(new)
    for new in (add or []):
        gems.append(gem_el(new))
    for g in sk.findall("Gem"):
        sk.remove(g)
    for g in gems:
        sk.append(g)
    return ET.tostring(t, encoding="unicode")


def main():
    svc = L.service()
    root = ET.parse(SRC).getroot()
    rows = []
    cases = [
        ("base", {}),
        ("LA gem 5 (max for lvl 15)", {"la_level": 5}),
        ("Innervate->Lightning Attunement", {"replace": {1: "Lightning Attunement"}}),
        ("Innervate->Rapid Attacks I", {"replace": {1: "Rapid Attacks I"}}),
        ("Innervate->Ambrosia I", {"replace": {1: "Ambrosia I"}}),
        ("EA I->EA II", {"replace": {2: "Elemental Armament II"}}),
        ("Innerv->LAtt + EA I->EA II", {"replace": {1: "Lightning Attunement",
                                                    2: "Elemental Armament II"}}),
        ("Innervate->Efficiency I", {"replace": {1: "Efficiency I"}}),
        ("EA I->Efficiency I", {"replace": {2: "Efficiency I"}}),
        ("+Rapid Attacks as 3rd support", {"add": ["Rapid Attacks I"]}),
        ("+Lightning Attunement 3rd support",
         {"replace": {1: "Lightning Attunement"}, "add": ["Rapid Attacks I"]}),
    ]
    for i, (tag, kw) in enumerate(cases):
        slot = f"c2v{i}"
        xml = variant(root, **kw)
        svc.bridge.call("load_build_xml", {"slot": slot, "xml": xml, "name": slot})
        svc.set_config(ACT2, slot=slot)
        s = L.summary(svc.get_stats(slot=slot))
        rows.append({"tag": tag, "dps": s["total_dps"], "ehp": s["total_ehp"],
                     "mana": s["mana_net_sustain"], "cost": s["mana_cost"],
                     "aps": s["attack_cast_speed"]})
        L.log(f"{tag:<34} dps={round(s['total_dps'] or 0):>6,} ehp={round(s['total_ehp'] or 0):>5,} "
              f"cost={s['mana_cost']} aps={round(s['attack_cast_speed'] or 0,2)} mana/s={round(s['mana_net_sustain'] or 0,2)}")
    L.dump_json(rows, "sniper_char2_variants.json")

    # other groups: what is worth changing
    for gi, nm in ((1, "Herald of Thunder"), (2, "Lightning Rod")):
        rep = svc.rank_support_gems(slot="c2v0", group_index=gi + 1, max_tier=2,
                                    include_lineage=False, top_n=8).model_dump(mode="json")
        L.log(f"-- group {gi+1} {nm}: full={rep.get('supports_full')} sockets={rep.get('max_support_sockets')}")
        for c in rep.get("candidates") or []:
            L.log(f"   {c['name']:<26} t{c['support_tier']} {c.get('dps_pct') or 0:+7.1f}% replaces={c.get('replaces_gem')}")


if __name__ == "__main__":
    main()
