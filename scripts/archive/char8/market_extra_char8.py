"""Second-pass live trade collection for boots, bow, cheap belt/quiver listings."""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
sys.path.insert(0, "F:/JAVA/POE2/scripts/archive/char8")
sys.path.insert(0, "F:/JAVA/POE2/poe2brain/src")

import sniper_lib as L  # noqa: E402
from trade_find import flat_stats, resolve_stat  # noqa: E402
from poe2brain.trade.link_builder import build_trade_link  # noqa: E402
from poe2brain.trade.trade2_client import Trade2Client  # noqa: E402
from market_collect_char8 import heuristic_stats, OUT_PATH, LEAGUE, MAX_LEVEL  # noqa: E402

BUDGET = {"exalted": 4, "regal": 13, "alch": 7}

# (slot, category, currencies, filters, stat_specs)
QUERIES = [
    ("Boots", "armour.boots", ["exalted", "regal", "alch"],
     dict(min_ev=80), ["movespeed>=15", "life>=25"]),
    ("Boots", "armour.boots", ["regal", "alch"],
     dict(), ["movespeed>=20"]),
    ("Weapon 1", "weapon.bow", ["exalted", "regal", "alch"],
     dict(min_dps=90, min_aps=1.15), []),
    ("Weapon 1", "weapon.bow", ["exalted", "regal", "alch"],
     dict(), ["projectile skills>=1"]),
    ("Belt", "accessory.belt", ["regal", "alch"],
     dict(), ["life>=25", "res>=25"]),
    ("Weapon 2", "armour.quiver", ["regal", "alch"],
     dict(), ["lightning damage to attacks>=1"]),
]


def main():
    old = json.load(open(OUT_PATH, encoding="utf-8"))
    candidates = old.get("candidates", {})
    seen_by_slot = {s: {r["listing_id"] for r in rows} for s, rows in candidates.items()}

    def save():
        old["candidates"] = candidates
        tmp = OUT_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(old, fh, ensure_ascii=False, indent=1)
        import os
        os.replace(tmp, OUT_PATH)

    with Trade2Client() as client:
        stats = flat_stats(client)
        for slot, category, currencies, filters, stat_specs in QUERIES:
            resolved = []
            for spec in stat_specs:
                tid, lo, hi, label = resolve_stat(spec, stats)
                resolved.append((tid, lo, hi))
            L.log(f"\n=== {slot} {category} {filters} {stat_specs}")
            for currency in currencies:
                nf = 20
                try:
                    link = build_trade_link(
                        league=LEAGUE, category=category, rarity="rare",
                        max_level=MAX_LEVEL, max_price=BUDGET[currency],
                        price_currency=currency, stats=resolved or None,
                        live=False, **filters)
                    resp = client.search(link.trade2_query, league=LEAGUE,
                                         securable_only=True, sort={"price": "asc"})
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
                save()
    save()
    L.log("counts:", {k: len(v) for k, v in candidates.items()})


if __name__ == "__main__":
    main()
