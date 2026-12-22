"""Re-verify all 23 stash item prices with low-level-aware trade2 comparables.

For each item we run a targeted trade2 search (base type + rarity + relevant stats
+ level/ilvl cap), fetch the cheapest listings, and store the raw price distribution.
Falls back to a broader query when fewer than MIN_MATCHES listings are found.

Run in batches:
  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/archive/char10_stash/stash_reprice_char10.py --start 0 --end 12
  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/archive/char10_stash/stash_reprice_char10.py --start 12 --end 23
Output: reports/stash_reprice_char10.json (updated incrementally).
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, "F:/JAVA/POE2/scripts")
sys.path.insert(0, "F:/JAVA/POE2/scripts/archive/char10_stash")
sys.path.insert(0, "F:/JAVA/POE2/poe2brain/src")

from stash_items_char10 import ITEMS  # noqa: E402
from poe2brain.trade.link_builder import build_trade_link  # noqa: E402
from poe2brain.trade.trade2_client import Trade2Client  # noqa: E402

LEAGUE = "Conquerors of Wraeclast"
OUT = "F:/JAVA/POE2/reports/stash_reprice_char10.json"
FETCH_N = 20
MIN_MATCHES = 3

# Trade stat ids (from poe2brain parser output for these items)
S_ACC = "explicit.stat_691932474"
S_ACC2 = "explicit.stat_803737631"
S_PHYS_ADD = "explicit.stat_3032590688"
S_FIRE_ADD = "explicit.stat_1573130764"
S_LIGHT_ADD = "explicit.stat_1754445556"
S_COLD_ADD = "explicit.stat_4067062424"
S_FIRE_RES = "explicit.stat_3372524247"
S_COLD_RES = "explicit.stat_4220027924"
S_CHAOS_RES = "explicit.stat_2923486259"
S_ALL_RES = "explicit.stat_2901986750"
S_LIFE = "explicit.stat_3299347043"
S_MANA = "explicit.stat_1050105434"
S_ES = "explicit.stat_3489782002"
S_REGEN = "explicit.stat_3325883026"
S_MS = "explicit.stat_2250533757"
S_STR = "explicit.stat_4080418644"
S_DEX = "explicit.stat_3261801346"
S_INT = "explicit.stat_328541901"
S_FIRE_DMG = "explicit.stat_3962278098"
S_EVASION = "explicit.stat_2144192055"
S_RARITY = "explicit.stat_3917489142"
S_LEECH = "explicit.stat_55876295"
S_SPIRIT = "explicit.stat_2704225257"
S_LOH = "fractured.stat_2797971005"
S_FRAC_PHYS = "fractured.stat_3032590688"
S_FRAC_PHYS_LOCAL = "fractured.stat_1940865751"
S_CRIT = "explicit.stat_587431675"
S_CRIT_DMG = "explicit.stat_2694482655"
S_AS = "explicit.stat_210067635"
S_PHYS_INC = "explicit.stat_1509134228"
S_SPELL_LEVEL = "explicit.stat_124131830"

# spec = (label, kwargs for build_trade_link); first spec with enough matches wins.
QUERIES = {
    0: [
        ("linen_belt_rare_lvl<=10", dict(category="accessory.belt", base_type="Linen Belt",
                                        rarity="rare", max_level=10)),
        ("linen_belt_rare_all", dict(category="accessory.belt", base_type="Linen Belt",
                                    rarity="rare")),
    ],
    1: [
        ("iron_ring_rare_lvl<=12", dict(category="accessory.ring", base_type="Iron Ring",
                                       rarity="rare", max_level=12)),
        ("iron_ring_rare_all", dict(category="accessory.ring", base_type="Iron Ring",
                                   rarity="rare")),
    ],
    2: [
        ("crimson_+1spell_lvl<=20", dict(category="accessory.amulet", base_type="Crimson Amulet",
                                        rarity="rare", max_level=20,
                                        stats=[(S_SPELL_LEVEL, 1, None)])),
        ("amulet_+1spell_ilvl<=25_lvl<=15", dict(
            category="accessory.amulet", rarity="rare", max_level=15, max_ilvl=25,
            stats=[(S_SPELL_LEVEL, 1, None)])),
        ("crimson_+1spell_all", dict(category="accessory.amulet", base_type="Crimson Amulet",
                                    rarity="rare", stats=[(S_SPELL_LEVEL, 1, None)])),
    ],
    3: [
        ("dualstring_fracphys_crit_lvl<=35", dict(
            category="weapon.bow", base_type="Dualstring Bow", rarity="rare", max_level=35,
            stats=[(S_FRAC_PHYS_LOCAL, 10, None), (S_CRIT, 20, None)])),
        ("dualstring_rare_lvl<=35", dict(category="weapon.bow", base_type="Dualstring Bow",
                                        rarity="rare", max_level=35)),
        ("dualstring_rare_all", dict(category="weapon.bow", base_type="Dualstring Bow",
                                    rarity="rare")),
    ],
    4: [
        ("dualstring_light_aps_lvl<=50", dict(
            category="weapon.bow", base_type="Dualstring Bow", rarity="rare", max_level=50,
            stats=[(S_LIGHT_ADD, 6, None), (S_AS, 9, None), (S_ACC, 40, None)])),
        ("dualstring_light_lvl<=50", dict(
            category="weapon.bow", base_type="Dualstring Bow", rarity="rare", max_level=50,
            stats=[(S_LIGHT_ADD, 6, None)])),
        ("dualstring_rare_all", dict(category="weapon.bow", base_type="Dualstring Bow",
                                    rarity="rare")),
    ],
    5: [
        ("gloves_fractured_phys_lvl<=30", dict(
            category="armour.gloves", rarity="rare", fractured=True, max_level=30,
            stats=[(S_FRAC_PHYS, 3, None)])),
        ("firm_bracers_rare_lvl<=20", dict(
            category="armour.gloves", base_type="Firm Bracers", rarity="rare", max_level=20)),
        ("firm_bracers_rare_all", dict(
            category="armour.gloves", base_type="Firm Bracers", rarity="rare")),
    ],
    6: [
        ("apron_unique", dict(category="armour.chest", unique_name="Apron of Emiran")),
    ],
    7: [
        ("diadem_unique", dict(category="armour.helmet", unique_name="The Devouring Diadem")),
    ],
    8: [
        ("threaded_ms_life_lvl<=20", dict(
            category="armour.boots", base_type="Threaded Shoes", rarity="rare", max_level=20,
            stats=[(S_MS, 15, None), (S_LIFE, 22, None)])),
        ("threaded_rare_lvl<=20", dict(
            category="armour.boots", base_type="Threaded Shoes", rarity="rare", max_level=20)),
        ("threaded_rare_all", dict(
            category="armour.boots", base_type="Threaded Shoes", rarity="rare")),
    ],
    9: [
        ("fire_quiver_rare_lvl<=20", dict(
            category="armour.quiver", base_type="Fire Quiver", rarity="rare", max_level=20,
            stats=[(S_LIGHT_ADD, 1, None), (S_COLD_ADD, 5, None)])),
        ("fire_quiver_rare_all", dict(
            category="armour.quiver", base_type="Fire Quiver", rarity="rare")),
    ],
    10: [
        ("artillery_bow_leech_lvl<=55", dict(
            category="weapon.bow", base_type="Artillery Bow", max_level=55,
            stats=[(S_LEECH, 5, None)])),
        ("artillery_bow_any_lvl<=55", dict(
            category="weapon.bow", base_type="Artillery Bow", max_level=55)),
    ],
    11: [
        ("artillery_bow_normal", dict(
            category="weapon.bow", base_type="Artillery Bow", rarity="normal")),
    ],
    12: [
        ("artillery_bow_normal_q>=10", dict(
            category="weapon.bow", base_type="Artillery Bow", rarity="normal",
            min_quality=10)),
    ],
    13: [
        ("zealot_bow_normal", dict(
            category="weapon.bow", base_type="Zealot Bow", rarity="normal")),
    ],
    14: [
        ("double_belt_magic_lvl<=48", dict(
            category="accessory.belt", base_type="Double Belt", rarity="magic", max_level=48)),
        ("double_belt_magic_all", dict(
            category="accessory.belt", base_type="Double Belt", rarity="magic")),
    ],
    15: [
        ("igniferis_unique", dict(category="accessory.amulet", unique_name="Igniferis")),
    ],
    16: [
        ("unset_ring_normal", dict(
            category="accessory.ring", base_type="Unset Ring", rarity="normal")),
    ],
    17: [
        ("shortbow_rare_lvl<=10", dict(
            category="weapon.bow", base_type="Shortbow", rarity="rare", max_level=10)),
        ("shortbow_rare_lvl<=15", dict(
            category="weapon.bow", base_type="Shortbow", rarity="rare", max_level=15)),
    ],
    18: [
        ("artillery_bow_normal", dict(
            category="weapon.bow", base_type="Artillery Bow", rarity="normal")),
    ],
    19: [
        ("emerald_phys_fire_cold_lvl<=35", dict(
            category="accessory.ring", base_type="Emerald Ring", rarity="rare", max_level=35,
            stats=[(S_PHYS_ADD, 4, None), (S_FIRE_DMG, 15, None), (S_COLD_RES, 14, None)])),
        ("emerald_rare_lvl<=30", dict(
            category="accessory.ring", base_type="Emerald Ring", rarity="rare", max_level=30)),
        ("emerald_rare_all", dict(
            category="accessory.ring", base_type="Emerald Ring", rarity="rare")),
    ],
    20: [
        ("ruby_fire_allres_fireres_lvl<=45", dict(
            category="accessory.ring", base_type="Ruby Ring", rarity="rare", max_level=45,
            stats=[(S_FIRE_ADD, 10, None), (S_ALL_RES, 10, None), (S_FIRE_RES, 25, None),
                   (S_EVASION, 9, None)])),
        ("ruby_fire_allres_lvl<=45", dict(
            category="accessory.ring", base_type="Ruby Ring", rarity="rare", max_level=45,
            stats=[(S_FIRE_ADD, 10, None), (S_ALL_RES, 10, None)])),
        ("ruby_rare_lvl<=35", dict(
            category="accessory.ring", base_type="Ruby Ring", rarity="rare", max_level=35)),
    ],
    21: [
        ("amulet_spirit40_lvl<=45", dict(
            category="accessory.amulet", rarity="rare", max_level=45,
            stats=[(S_SPIRIT, 40, None)])),
        ("pearlescent_rare_lvl<=45", dict(
            category="accessory.amulet", base_type="Pearlescent Amulet", rarity="rare",
            max_level=45)),
        ("amulet_spirit40_all", dict(
            category="accessory.amulet", rarity="rare",
            stats=[(S_SPIRIT, 40, None)])),
    ],
    22: [
        ("emerald_fire_eva_rar_lvl<=45", dict(
            category="accessory.ring", base_type="Emerald Ring", rarity="rare", max_level=45,
            stats=[(S_FIRE_ADD, 10, None), (S_EVASION, 80, None), (S_RARITY, 15, None)])),
        ("emerald_fire_eva_lvl<=45", dict(
            category="accessory.ring", base_type="Emerald Ring", rarity="rare", max_level=45,
            stats=[(S_FIRE_ADD, 10, None), (S_EVASION, 80, None)])),
        ("emerald_rare_all", dict(
            category="accessory.ring", base_type="Emerald Ring", rarity="rare")),
    ],
}


def summarize(prices):
    prices = sorted(p for p in prices if p is not None)
    if not prices:
        return None
    n = len(prices)
    def pct(q):
        i = min(n - 1, max(0, round((n - 1) * q)))
        return prices[i]
    return {"n": n, "min": round(prices[0], 4), "p25": round(pct(0.25), 4),
            "median": round(pct(0.5), 4), "p75": round(pct(0.75), 4),
            "max": round(prices[-1], 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=len(ITEMS))
    ap.add_argument("--delay", type=float, default=2.5)
    args = ap.parse_args()

    data = {}
    if os.path.isfile(OUT):
        data = json.load(open(OUT, encoding="utf-8"))
    by_num = {it["num"]: it for it in ITEMS}

    with Trade2Client() as client:
        for num in range(args.start, args.end):
            it = by_num[num]
            rec = {"num": num, "name_ru": it["name_ru"], "base": it["base"],
                   "slot": it["slot"], "req_level": it["req_level"], "attempts": []}
            chosen = None
            for label, kw in QUERIES.get(num, []):
                full = dict(league=LEAGUE, live=False, sort={"price": "asc"}, **kw)
                try:
                    link = build_trade_link(**full)
                    resp = client.search(link.trade2_query, league=LEAGUE,
                                         securable_only=True, sort={"price": "asc"})
                    total = resp.total
                    listings = []
                    if resp.result:
                        raw = client.fetch(resp.result[:FETCH_N], query_id=resp.id,
                                           browser_url=resp.trade_url)
                        ls = client.parse_listings(raw, league=LEAGUE)
                        ls.sort(key=lambda x: x.price_exalted)
                        for l in ls:
                            listings.append({
                                "name": l.item_name, "base": l.base_type,
                                "price_amount": l.price_amount,
                                "price_currency": l.price_currency,
                                "price_exalted": round(l.price_exalted, 4),
                                "ilvl": l.item_level,
                                "req": getattr(l, "required_level", None),
                                "account": l.account_name,
                            })
                    summary = summarize([l["price_exalted"] for l in listings])
                    rec["attempts"].append({"label": label, "total_matches": total,
                                            "fetched": len(listings), "summary": summary,
                                            "trade_url": resp.trade_url,
                                            "listings": listings[:12]})
                    print(f"#{num:<2} {label:<38} total={total:<6} fetched={len(listings):<2} "
                          f"summary={summary}", flush=True)
                    if total >= MIN_MATCHES and listings:
                        chosen = rec["attempts"][-1]
                        break
                except Exception as e:  # noqa: BLE001
                    rec["attempts"].append({"label": label, "error": repr(e)})
                    print(f"#{num:<2} {label:<38} ERR {e!r}", flush=True)
                    time.sleep(5)
            rec["chosen"] = chosen
            data[str(num)] = rec
            with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=1)
            time.sleep(args.delay)
    print("saved", OUT)


if __name__ == "__main__":
    main()
