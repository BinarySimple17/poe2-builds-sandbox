"""Collect live trade2 listings for char8 upgrades (metadata only, no PoB per listing).

PoB2 `what_if` takes ~4 s per distinct item text, so this stage fetches a broad
candidate pool cheaply; shortlist_char8.py ranks it heuristically and only then
sends the shortlist through PoB2.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/market_collect_char8.py [--slot Body Armour ...]
"""
import argparse
import json
import re
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
sys.path.insert(0, "F:/JAVA/POE2/poe2brain/src")

import sniper_lib as L  # noqa: E402
from trade_find import flat_stats, resolve_stat  # noqa: E402
from poe2brain.trade.link_builder import build_trade_link  # noqa: E402
from poe2brain.trade.trade2_client import Trade2Client  # noqa: E402

LEAGUE = "Conquerors of Wraeclast"
MAX_LEVEL = 37
OUT_PATH = "F:/JAVA/POE2/reports/market_candidates_char8.json"

# (slot, category, filters, stat_specs)
QUERIES = [
    ("Body Armour", "armour.chest",
     dict(min_ev=280), ["life>=45", "res>=20"]),
    ("Helmet", "armour.helmet",
     dict(min_ev=170), ["life>=35", "res>=15"]),
    ("Gloves", "armour.gloves",
     dict(min_ev=100), ["life>=25", "res>=10"]),
    ("Boots", "armour.boots",
     dict(min_ev=120), ["movespeed>=25", "life>=25", "res>=10"]),
    ("Ring 1", "accessory.ring",
     dict(), ["life>=25", "res>=40"]),
    ("Amulet", "accessory.amulet",
     dict(), ["life>=25", "res>=30"]),
    ("Belt", "accessory.belt",
     dict(), ["life>=35", "res>=35"]),
    ("Weapon 2", "armour.quiver",
     dict(), ["lightning damage to attacks>=1"]),
    ("Weapon 1", "weapon.bow",
     dict(min_dps=80, min_aps=1.15), []),
]

BUDGET = {"exalted": 4, "regal": 13, "alch": 7}
FETCH = {"exalted": 28, "regal": 24, "alch": 20}


def mod_numbers(mods):
    out = []
    for m in mods:
        out.append(m)
    return out


def heuristic_stats(mods):
    """Rough per-item numbers from trade mod lines (for preselect before PoB2)."""
    txt = "\n".join(mods)
    def num(pat):
        return [int(x) for x in re.findall(pat, txt, re.I)]
    return {
        "life": sum(num(r"\+(\d+) to maximum Life")),
        "mana": sum(num(r"\+(\d+) to maximum Mana")),
        "evasion_flat": sum(num(r"\+(\d+) to Evasion Rating")),
        "evasion_pct": sum(num(r"(\d+)% increased Evasion Rating")),
        "fire_res": sum(num(r"\+(\d+)% to Fire Resistance")),
        "cold_res": sum(num(r"\+(\d+)% to Cold Resistance")),
        "light_res": sum(num(r"\+(\d+)% to Lightning Resistance")),
        "all_res": sum(num(r"\+(\d+)% to all Elemental Resistances")),
        "chaos_res": sum(num(r"\+(\d+)% to Chaos Resistance")),
        "movespeed": sum(num(r"(\d+)% increased Movement Speed")),
        "attack_speed": sum(num(r"(\d+)% increased Attack Speed")),
        "light_dmg": len(re.findall(r"Adds \d+ to \d+ Lightning damage to Attacks", txt)),
        "phys_dmg": len(re.findall(r"Adds \d+ to \d+ Physical Damage to Attacks", txt)),
        "proj_skill": sum(num(r"\+(\d+) to Level of all Projectile Skills")),
        "spirit": sum(num(r"\+(\d+) to Spirit")),
        "strength": sum(num(r"\+(\d+) to Strength")),
        "dexterity": sum(num(r"\+(\d+) to Dexterity")),
        "intelligence": sum(num(r"\+(\d+) to Intelligence")),
        "res_total": None,
    }


def save(candidates):
    report = {"league": LEAGUE, "max_level": MAX_LEVEL, "budget": BUDGET,
              "candidates": candidates}
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    import os
    os.replace(tmp, OUT_PATH)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slot", action="append", help="only collect these PoB slots")
    ap.add_argument("--fetch", type=int, default=None)
    args = ap.parse_args()
    only = set(args.slot or [])

    old = {}
    try:
        old = json.load(open(OUT_PATH, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        pass
    candidates = old.get("candidates", {}) if isinstance(old, dict) else {}
    # keep only entries from queries being rerun out; simplest: merge by listing id
    seen_by_slot = {s: {r["listing_id"] for r in rows} for s, rows in candidates.items()}

    with Trade2Client() as client:
        stats = flat_stats(client)
        resolved_cache = {}
        for slot, category, filters, stat_specs in QUERIES:
            if only and slot not in only:
                continue
            resolved = []
            for spec in stat_specs:
                if spec not in resolved_cache:
                    tid, lo, hi, label = resolve_stat(spec, stats)
                    resolved_cache[spec] = (tid, lo, hi)
                resolved.append(resolved_cache[spec])
            L.log(f"\n=== {slot} {category} filters={filters} stats={stat_specs}")
            for currency, max_price in BUDGET.items():
                nf = args.fetch or FETCH.get(currency, 20)
                kwargs = dict(
                    league=LEAGUE, category=category, rarity="rare",
                    max_level=MAX_LEVEL, max_price=max_price,
                    price_currency=currency, stats=resolved or None,
                    live=False, **filters,
                )
                try:
                    link = build_trade_link(**kwargs)
                    payload = link.trade2_query
                    resp = client.search(payload, league=LEAGUE, securable_only=True,
                                         sort={"price": "asc"})
                except Exception as e:  # noqa: BLE001
                    L.log(f"  {currency}: ERROR {type(e).__name__}: {e}")
                    continue
                if not resp.result:
                    L.log(f"  {currency}: 0 matches")
                    continue
                ids = resp.result[:nf]
                raw = client.fetch(ids, query_id=resp.id, browser_url=resp.trade_url)
                listings = client.parse_listings(raw, league=LEAGUE)
                listings.sort(key=lambda x: x.price_exalted)
                added = 0
                for l in listings:
                    if l.listing_id in seen_by_slot.setdefault(slot, set()):
                        continue
                    seen_by_slot[slot].add(l.listing_id)
                    mods = list(l.mod_lines)
                    candidates.setdefault(slot, []).append({
                        "name": l.item_name or "", "base": l.base_type or "",
                        "price_amount": l.price_amount, "price_currency": l.price_currency,
                        "price_exalted": l.price_exalted, "req_level": l.required_level,
                        "ilvl": l.item_level, "listing_id": l.listing_id,
                        "sale_type": str(l.sale_type), "mods": mods,
                        "pob_text": l.pob_item_text,
                        "heuristic": heuristic_stats(mods),
                    })
                    added += 1
                L.log(f"  {currency}: total={resp.total} fetched={len(listings)} new={added}")
                save(candidates)

    save(candidates)
    L.log("wrote", OUT_PATH, "counts:", {k: len(v) for k, v in candidates.items()})


if __name__ == "__main__":
    main()
