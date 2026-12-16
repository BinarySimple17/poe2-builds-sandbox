"""Export every measured slot to builds/<name>.xml + <name>_code.txt.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/sniper_export.py
"""
import json
import os
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import sniper_lib as L  # noqa: E402

STAGES = ["a1_l12", "a2_l24", "a3_l35", "a4_l50", "a6_l62", "maps_l75"]
FINAL = "snip_final"


def main():
    svc = L.service()
    os.makedirs(L.BUILDS, exist_ok=True)
    rows = []
    for st in STAGES + [None]:
        slot = FINAL if st is None else "snip_" + st
        name = "sniper_la_" + ("endgame" if st is None else st)
        L.ensure_loaded(svc, slot)
        xml = svc.export_build(slot=slot, fmt="xml")
        code = svc.export_build(slot=slot, fmt="code")
        if hasattr(xml, "model_dump"):
            xml = xml.model_dump(mode="json").get("content") or xml.model_dump(mode="json").get("xml")
        if hasattr(code, "model_dump"):
            code = code.model_dump(mode="json").get("content") or code.model_dump(mode="json").get("code")
        with open(os.path.join(L.BUILDS, name + ".xml"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(xml if isinstance(xml, str) else json.dumps(xml))
        with open(os.path.join(L.BUILDS, name + "_code.txt"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(code if isinstance(code, str) else json.dumps(code))
        s = L.summary(svc.get_stats(slot=slot))
        rows.append({"name": name, "slot": slot, "level": s["level"], "full_dps": s["full_dps"],
                     "main_dps": s["total_dps"], "ehp": s["total_ehp"], "life": s["life"],
                     "attributes_met": s["attributes_met"], "res": [s["fire_resist"], s["cold_resist"],
                                                                    s["lightning_resist"], s["chaos_resist"]],
                     "mana_net_sustain": s["mana_net_sustain"]})
        L.log(f"exported {name}: {L.brief(svc.get_stats(slot=slot))}")
    L.dump_json(rows, "sniper_export.json")


if __name__ == "__main__":
    main()
