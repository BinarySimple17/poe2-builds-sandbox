"""Evaluate inventory candidates (docs/items.txt -> inv_items_char8.py) on char8.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/inventory_eval_char8.py
"""
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
sys.path.insert(0, "F:/JAVA/POE2/scripts/archive/char8")
import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402
from inv_items_char8 import ITEMS  # noqa: E402

SLOT = "tmp_char8_eval"
XML = "F:/JAVA/POE2/reports/ninja_char8.xml"
CFG = S.stage_config(37)
CFG.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
            "resistancePenalty": -20})


def load_for_eval(svc, slot, xml_text):
    L.load(svc, slot, xml_text)
    saved = L.summary(svc.get_stats(slot=slot))
    chosen = None
    for k, v in (saved.get("skill_groups") or {}).items():
        if v == "Lightning Arrow":
            chosen = int(k)
            break
    if chosen is not None:
        svc.bridge.call("load_build_xml", {
            "slot": slot, "xml": xml_text, "name": slot, "skillGroup": chosen})
    return chosen


def vals(a):
    return {k: a.get(k) for k in (
        "total_dps", "total_ehp", "life", "energy_shield", "evasion", "evade_chance",
        "fire_resist", "cold_resist", "lightning_resist", "chaos_resist", "mana",
        "mana_net_sustain", "mana_sustainable", "spirit_total", "spirit_reserved",
        "attributes_met", "str_total", "dex_total", "int_total", "req_str", "req_dex",
        "req_int", "attack_cast_speed", "crit_chance", "crit_multiplier",
        "phys_max_hit", "fire_max_hit", "cold_max_hit", "lightning_max_hit", "chaos_max_hit")}


def fmt(tag, a, base):
    d0, e0 = base.get("total_dps") or 1, base.get("total_ehp") or 1
    d, e = a.get("total_dps") or 0, a.get("total_ehp") or 0
    res = "/".join(str(round(a.get(k) or 0)) for k in (
        "fire_resist", "cold_resist", "lightning_resist", "chaos_resist"))
    return (f"{tag:<24} dps={round(d):>5,} ({(d/d0-1)*100:+5.1f}%) "
            f"ehp={round(e):>5,} ({(e/e0-1)*100:+5.1f}%) life={round(a.get('life') or 0):>3} "
            f"ev={round(a.get('evasion') or 0):>4} ev%={round(a.get('evade_chance') or 0):>2} "
            f"res={res} mana={round(a.get('mana') or 0):>3} m/s={round(a.get('mana_net_sustain') or 0,2):>6} "
            f"attrs={a.get('attributes_met')} str={round(a.get('str_total') or 0)}")


def main():
    svc = L.service()
    xml_text = open(XML, encoding="utf-8").read()
    chosen = load_for_eval(svc, SLOT, xml_text)
    svc.set_config(CFG, slot=SLOT)
    base = L.summary(svc.get_stats(slot=SLOT))
    L.log(f"baseline (LA group {chosen}):", fmt("BASE", base, base))
    out = {"baseline": vals(base), "cases": {}}
    for key, (slot, text) in ITEMS.items():
        if slot == "Ring":
            slot = "Ring 1"
        r = svc.what_if(slot=SLOT, equip_items={slot: text}, set_config=CFG)
        d = r.model_dump(mode="json")
        a = d.get("after_stats") or d.get("after") or {}
        line = fmt(key, a, base)
        L.log(line)
        out["cases"][key] = {"slot": slot, "line": line, **vals(a)}
    L.dump_json(out, "inventory_eval_char8.json")


if __name__ == "__main__":
    main()
