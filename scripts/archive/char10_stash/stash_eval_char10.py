"""Evaluate all 23 stash items from docs/items.txt on the synced char10 (Deadeye 43).

What it does:
  1. Translates the Russian dump to English in-game texts
     (scripts/archive/char10_stash/stash_items_char10.py)
     and parses them with poe2brain's clipboard parser (checks unrecognized mods).
  2. Measures each item with PoB2 `what_if` on slot ninja_char10 (same campaign config
     as ninja_sync: Act 3, 10 m, normal mob, not shocked, resistance penalty -20).
     Rings are tried in both Ring 1 and Ring 2 (best slot kept, both stored).
  3. Price-checks each exact item on live trade2 (`TradeAdvisor.price_check_item`).
  4. Writes reports/items_stash_eval_char10.{json,log,md}.

Run:
  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/archive/char10_stash/stash_eval_char10.py
  ... --no-price   # PoB2 only
"""
import argparse
import json
import sys
import time

sys.path.insert(0, "F:/JAVA/POE2/scripts")
sys.path.insert(0, "F:/JAVA/POE2/scripts/archive/char10_stash")
sys.path.insert(0, "F:/JAVA/POE2/poe2brain/src")

import sniper_lib as L  # noqa: E402
from stash_items_char10 import ITEMS  # noqa: E402
from poe2brain.trade.item_parser import (  # noqa: E402
    parse_clipboard_item,
    parsed_item_to_pob2_text,
)

SLOT = "ninja_char10"
LEAGUE = "Conquerors of Wraeclast"
CFG = {"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
       "resistancePenalty": -20}
CHAR_LEVEL = 43

LOG_LINES = []


def log(*a):
    line = " ".join(str(x) for x in a)
    LOG_LINES.append(line)
    print(line, flush=True)


def stats_row(a):
    return {
        "dps": round(a.get("total_dps") or 0, 1),
        "combined_dps": round(a.get("combined_dps") or 0, 1),
        "ehp": round(a.get("total_ehp") or 0, 1),
        "life": round(a.get("life") or 0),
        "es": round(a.get("energy_shield") or 0),
        "evasion": round(a.get("evasion") or 0),
        "evade_pct": round(a.get("evade_chance") or 0, 1),
        "res": [round(a.get(k) or 0) for k in ("fire_resist", "cold_resist",
                                               "lightning_resist", "chaos_resist")],
        "res_overcap": [round(a.get(k) or 0) for k in (
            "fire_resist_overcap", "cold_resist_overcap", "lightning_resist_overcap")],
        "mana": round(a.get("mana") or 0),
        "mana_s": round(a.get("mana_net_sustain") or 0, 2),
        "mana_sustainable": a.get("mana_sustainable"),
        "spirit": [a.get("spirit_total"), a.get("spirit_reserved")],
        "attrs_met": a.get("attributes_met"),
        "str_dex_int": [a.get("str_total"), a.get("dex_total"), a.get("int_total")],
        "req": [a.get("req_str"), a.get("req_dex"), a.get("req_int")],
        "movement": round(a.get("movement_speed_mod") or 0, 3),
        "phys_max_hit": round(a.get("phys_max_hit") or 0),
        "fire_max_hit": round(a.get("fire_max_hit") or 0),
        "cold_max_hit": round(a.get("cold_max_hit") or 0),
        "lightning_max_hit": round(a.get("lightning_max_hit") or 0),
        "chaos_max_hit": round(a.get("chaos_max_hit") or 0),
    }


def delta(row, base):
    d0 = base["dps"] or 1.0
    e0 = base["ehp"] or 1.0
    out = dict(row)
    out["dps_pct"] = round((row["dps"] / d0 - 1) * 100, 2)
    out["ehp_pct"] = round((row["ehp"] / e0 - 1) * 100, 2)
    out["d_life"] = row["life"] - base["life"]
    out["d_es"] = row["es"] - base["es"]
    out["d_mana"] = row["mana"] - base["mana"]
    out["d_mana_s"] = round(row["mana_s"] - base["mana_s"], 2)
    out["d_res"] = [row["res"][i] - base["res"][i] for i in range(4)]
    out["d_overcap"] = [row["res_overcap"][i] - base["res_overcap"][i] for i in range(3)]
    return out


def pob_text_for(p, req_level):
    txt = parsed_item_to_pob2_text(p)
    if "LevelReq:" not in txt and req_level:
        lines = txt.splitlines()
        for i, ln in enumerate(lines):
            if ln.startswith("Item Level:"):
                lines.insert(i + 1, f"LevelReq: {req_level}")
                break
        txt = "\n".join(lines) + "\n"
    return txt


def fmt_row(tag, d, base):
    res = "/".join(str(x) for x in d["res"])
    return (f"{tag:<11} dps={d['dps']:>7,.0f} ({d['dps_pct']:+6.1f}%) "
            f"ehp={d['ehp']:>6,.0f} ({d['ehp_pct']:+6.1f}%) life={d['life']:>4} es={d['es']:>3} "
            f"ev={d['evasion']:>4} res={res:<14} mana={d['mana']:>3} m/s={d['mana_s']:>6} "
            f"spirit={d['spirit'][0]}/{d['spirit'][1]} attrs={d['attrs_met']} "
            f"sdi={d['str_dex_int']} req={d['req']}")


def price_summary(res):
    d = res.model_dump(mode="json")
    dist = d.get("distribution") or {}
    listings = []
    for l in (d.get("listings") or [])[:6]:
        listings.append({
            "name": l.get("item_name"), "base": l.get("base_type"),
            "price_amount": l.get("price_amount"), "price_currency": l.get("price_currency"),
            "price_exalted": l.get("price_exalted"), "ilvl": l.get("item_level"),
            "req_level": l.get("required_level"), "account": l.get("account_name"),
            "indexed_at": l.get("indexed_at"),
        })
    return {
        "estimated_exalted": d.get("estimated_exalted"),
        "recommended_market_value_exalted": d.get("recommended_market_value_exalted"),
        "price_basis": d.get("price_basis"),
        "total_matches": d.get("total_matches"),
        "distribution": {
            k: dist.get(k) for k in (
                "count_total", "count_securable", "min_exalted", "securable_min_exalted",
                "p25_exalted", "median_exalted", "securable_median_exalted",
                "p75_exalted", "count_whisper")},
        "query_strategy": d.get("query_strategy"),
        "relaxation_steps": d.get("relaxation_steps"),
        "matched_filters": d.get("matched_filters"),
        "dropped_filters": d.get("dropped_filters"),
        "trade_url": d.get("trade_url"),
        "listings": listings,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-price", action="store_true")
    ap.add_argument("--delay", type=float, default=1.5)
    args = ap.parse_args()

    svc = L.service()
    L.ensure_loaded(svc, SLOT)
    svc.set_config(CFG, slot=SLOT)
    base_raw = L.summary(svc.get_stats(slot=SLOT))
    base = stats_row(base_raw)
    log(f"BASE level={base_raw.get('level')} main={base_raw.get('main_skill')} "
        f"calc_group={base_raw.get('calculated_skill_group')} "
        f"dps={base['dps']:,.0f} combined={base['combined_dps']:,.0f} ehp={base['ehp']:,.0f} "
        f"life={base['life']} es={base['es']} evasion={base['evasion']} ({base['evade_pct']}%) "
        f"res={base['res']} mana={base['mana']} mana/s={base['mana_s']} "
        f"spirit={base['spirit']} attrs={base['attrs_met']} "
        f"sdi={base['str_dex_int']} req={base['req']}")

    advisor = None
    if not args.no_price:
        from poe2brain.mcp.common import get_trade_advisor
        advisor = get_trade_advisor()

    out = {"slot": SLOT, "league": LEAGUE, "config": CFG, "char_level": CHAR_LEVEL,
           "base": base, "base_raw": base_raw, "items": []}

    for it in ITEMS:
        key = it["key"]
        rec = {"key": key, "num": it["num"], "name_ru": it["name_ru"],
               "base": it["base"], "slot": it["slot"], "req_level": it["req_level"],
               "usable_now": it["req_level"] <= CHAR_LEVEL}
        log(f"\n--- #{it['num']} {it['name_ru']} ({it['base']}, {it['slot']}, req {it['req_level']})")
        try:
            p = parse_clipboard_item(it["text"])
        except Exception as e:  # noqa: BLE001
            log("  parse ERR", repr(e))
            rec["parse_error"] = str(e)
            out["items"].append(rec)
            continue
        rec["parsed"] = {
            "rarity": p.rarity.value, "name": p.name, "base_type": p.base_type,
            "item_level": p.item_level, "mods": len(p.mods),
            "unrecognized_mods": p.unrecognized_mods,
            "granted_skills": p.granted_skills,
            "fractured": p.fractured,
            "mods_list": [{"text": m.raw_text, "domain": m.domain.value,
                           "affix": m.affix_name, "tier": m.display_tier,
                           "tids": m.trade_stat_ids} for m in p.mods],
        }
        if p.unrecognized_mods:
            log("  parse unrecognized:", p.unrecognized_mods)
        ptxt = pob_text_for(p, it["req_level"])
        slots = ["Ring 1", "Ring 2"] if it["slot"] == "Ring" else [it["slot"]]
        results = []
        for sl in slots:
            try:
                r = svc.what_if(slot=SLOT, equip_items={sl: ptxt}, set_config=CFG)
                d = r.model_dump(mode="json")
                a = d.get("after_stats") or d.get("after") or {}
                row = delta(stats_row(a), base)
                row["slot_tested"] = sl
                results.append(row)
                log("  " + fmt_row(sl, row, base))
            except Exception as e:  # noqa: BLE001
                log(f"  {sl} what_if ERR", repr(e))
                results.append({"slot_tested": sl, "error": str(e)})
        valid = [r for r in results if "error" not in r]
        if valid:
            best = max(valid, key=lambda r: (r["dps_pct"] + r["ehp_pct"],
                                             r.get("attrs_met") is True))
            rec["pob"] = {"best": best, "all_slots": results, "pob_text": ptxt}
            verdict = []
            if best["dps_pct"] >= 1.0:
                verdict.append(f"DPS +{best['dps_pct']:.1f}%")
            if best["ehp_pct"] >= 1.0:
                verdict.append(f"EHP +{best['ehp_pct']:.1f}%")
            if best["attrs_met"] and not base["attrs_met"]:
                verdict.append("attrs_met fixed")
            if not best["attrs_met"] and base["attrs_met"]:
                verdict.append("WRONG: attrs_met false")
            rec["verdict_hint"] = verdict
        else:
            rec["pob"] = {"all_slots": results}

        if advisor is not None:
            try:
                res = advisor.price_check_item(it["text"], league=LEAGUE,
                                               roll_tolerance=0.9, securable_only=True)
                ps = price_summary(res)
                rec["price"] = ps
                dist = ps["distribution"]
                log(f"  price: est={ps.get('estimated_exalted')}ex "
                    f"median={dist.get('securable_median_exalted')}ex "
                    f"min={dist.get('securable_min_exalted')}ex "
                    f"matches={ps.get('total_matches')} strategy={ps.get('query_strategy')} "
                    f"listed={len(ps.get('listings') or [])}")
            except Exception as e:  # noqa: BLE001
                log("  price ERR", repr(e))
                rec["price_error"] = str(e)
            time.sleep(args.delay)
        out["items"].append(rec)

    path = L.dump_json(out, "items_stash_eval_char10.json")
    with open("F:/JAVA/POE2/reports/items_stash_eval_char10.log", "w", encoding="utf-8",
              newline="\n") as fh:
        fh.write("\n".join(LOG_LINES) + "\n")
    log("\nsaved", path)


if __name__ == "__main__":
    main()
