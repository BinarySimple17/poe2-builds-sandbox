"""Live trade2 item finder + PoB2 what-if evaluator.

Search the official PoE2 trade for any item, optionally evaluate every listing on a
loaded PoB2 slot (non-destructive `what_if`) and rank by DPS / EHP / balanced score.

Usage
-----
  uv run --project <POE2BRAIN_HOME> python -I scripts/trade_find.py \
      --slot ninja_char3 --equip "Ring 1" --budget 5 \
      --stat "str>=8" --stat "life>=30" --stat "res>=25"

  # boots for a build slot (campaign config is derived from the slot character level)
  ... --slot ninja_char3 --equip "Boots" --budget 3 \
      --stat "movespeed>=25" --stat "life>=40"

  # search only (no PoB slot needed)
  ... --category boots --stat "movespeed>=20" --stat "life>=60" --budget 10 --list-only

  # unique / base type lookup
  ... --unique "The Devouring Diadem" --budget 20 --list-only
  ... --base "Shortbow" --min-pdps 200 --stat "lightning damage>=1" --list-only

If `POE2_SLOT` is set in `.env`/environment, `--slot` may be omitted when
`--equip` is given. League defaults to `POE2_LEAGUE` (see `poe2_config`).

Stat syntax: "<name-or-id> <op> <value>" with op in >= <= = > < (omit op = stat present).
Names are resolved through a short alias table (str/dex/int/life/mana/es/res/fireres/
coldres/lightres/chaosres/allres/movespeed/attributes) and then by substring match against
the live trade2 stat list (the resolved id is printed, so you can pass it explicitly next time).
A raw trade id like "explicit.stat_4080418644" or "pseudo.pseudo_total_life" is used as-is.

Configs for evaluation (--config):
  campaign  - level-derived resistance penalty, Act 1..N quest rewards by level, normal mob,
              10 m, no shock (default for --slot)
  endgame   - Pinnacle boss, shocked, 60 m (same as sniper_ref.CONFIG)
  slot      - keep the slot's current engine config untouched
"""
import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poe2_config as C  # noqa: E402
import sniper_lib as L  # noqa: E402
import sniper_ref as R  # noqa: E402
from trade_pacer import (  # noqa: E402
    DEFAULT_RATE_LIMITS,
    TradeSearchPacer,
    parse_rate_windows,
)
from poe2brain.trade.link_builder import build_trade_link  # noqa: E402
from poe2brain.trade.trade2_client import Trade2Client  # noqa: E402

SLOT_CATEGORY = {
    "Helmet": "armour.helmet",
    "Body Armour": "armour.chest",
    "Gloves": "armour.gloves",
    "Boots": "armour.boots",
    "Amulet": "accessory.amulet",
    "Ring 1": "accessory.ring",
    "Ring 2": "accessory.ring",
    "Belt": "accessory.belt",
}

CLASS_CATEGORY = {
    "Bow": "weapon.bow",
    "Crossbow": "weapon.crossbow",
    "Quiver": "armour.quiver",
    "Wand": "weapon.wand",
    "Sceptre": "weapon.sceptre",
    "Staff": "weapon.staff",
    "Quarterstaff": "weapon.warstaff",
    "Dagger": "weapon.dagger",
    "Claw": "weapon.claw",
    "Spear": "weapon.spear",
    "Flail": "weapon.flail",
}

ALIASES = {
    "str": "pseudo.pseudo_total_strength",
    "strength": "pseudo.pseudo_total_strength",
    "dex": "pseudo.pseudo_total_dexterity",
    "dexterity": "pseudo.pseudo_total_dexterity",
    "int": "pseudo.pseudo_total_intelligence",
    "intelligence": "pseudo.pseudo_total_intelligence",
    "attributes": "pseudo.pseudo_total_attributes",
    "all attributes": "pseudo.pseudo_total_all_attributes",
    "all attrs": "pseudo.pseudo_total_all_attributes",
    "attrs": "pseudo.pseudo_total_all_attributes",
    "life": "pseudo.pseudo_total_life",
    "mana": "pseudo.pseudo_total_mana",
    "es": "pseudo.pseudo_total_energy_shield",
    "energy shield": "pseudo.pseudo_total_energy_shield",
    "res": "pseudo.pseudo_total_elemental_resistance",
    "elemental resistance": "pseudo.pseudo_total_elemental_resistance",
    "allres": "pseudo.pseudo_total_all_elemental_resistances",
    "all res": "pseudo.pseudo_total_all_elemental_resistances",
    "fireres": "pseudo.pseudo_total_fire_resistance",
    "fire res": "pseudo.pseudo_total_fire_resistance",
    "fire resistance": "pseudo.pseudo_total_fire_resistance",
    "coldres": "pseudo.pseudo_total_cold_resistance",
    "cold res": "pseudo.pseudo_total_cold_resistance",
    "cold resistance": "pseudo.pseudo_total_cold_resistance",
    "lightres": "pseudo.pseudo_total_lightning_resistance",
    "light res": "pseudo.pseudo_total_lightning_resistance",
    "lightning res": "pseudo.pseudo_total_lightning_resistance",
    "lightning resistance": "pseudo.pseudo_total_lightning_resistance",
    "chaosres": "pseudo.pseudo_total_chaos_resistance",
    "chaos res": "pseudo.pseudo_total_chaos_resistance",
    "movespeed": "pseudo.pseudo_increased_movement_speed",
    "movement speed": "pseudo.pseudo_increased_movement_speed",
    "move speed": "pseudo.pseudo_increased_movement_speed",
}

STAT_RE = re.compile(
    r"^(?P<name>.+?)\s*(?P<op>>=|<=|==|=|>|<)\s*(?P<val>[+-]?\d+(?:\.\d+)?)%?\s*$"
)


# --------------------------------------------------------------- helpers -----
def flat_stats(client):
    out = {}
    for group in client.get_static_data("stats"):
        for e in group.get("entries") or []:
            if isinstance(e, dict) and e.get("id"):
                out[e["id"]] = str(e.get("text") or e.get("label") or "")
    return out


def norm_text(s):
    return re.sub(r"\s+", " ", str(s).lower().replace("#", " ")).strip()


def resolve_stat(spec, stats):
    """Return (trade_id, min, max, label)."""
    spec = spec.strip()
    m = STAT_RE.match(spec)
    if m:
        name, op, val = m.group("name").strip(), m.group("op"), float(m.group("val"))
    else:
        name, op, val = spec, None, None
    low = norm_text(name)
    if "." in name:  # raw trade id
        return name, (val if op in (">=", "=", "==", ">") else None), \
            (val if op in ("<=", "=", "==", "<") else None), stats.get(name, name)
    tid = ALIASES.get(low)
    if tid:
        label = stats.get(tid, tid)
    else:
        hits = [(k, v) for k, v in stats.items()
                if set(k.split(".")[0].split("|")) & {"explicit", "implicit", "pseudo", "crafted"}
                and low in norm_text(v)]
        if not hits:
            # try matching without common words
            words = [w for w in low.split() if w not in ("to", "of", "the", "increased")]
            hits = [(k, v) for k, v in stats.items()
                    if set(k.split(".")[0].split("|")) & {"explicit", "implicit", "pseudo", "crafted"}
                    and all(w in norm_text(v) for w in words)]
        if not hits:
            raise SystemExit(f"Cannot resolve stat {spec!r}: no trade2 stat text matches")
        # prefer pseudo for aggregate names, then shortest text, then explicit
        hits.sort(key=lambda kv: (0 if kv[0].startswith("pseudo.") else 1, len(kv[1])))
        tid, label = hits[0]
        if len(hits) > 1:
            L.log(f"   [stat] {spec!r} -> {tid} ({label}); other matches: "
                  + "; ".join(f"{k} ({v})" for k, v in hits[1:4]))
    lo = val if op in (">=", "=", "==", ">") else None
    hi = val if op in ("<=", "=", "==", "<") else None
    if op == ">" and lo is not None:
        lo += 1
    if op == "<" and hi is not None:
        hi -= 1
    return tid, lo, hi, label


def item_category(svc, slot, equip):
    if equip in SLOT_CATEGORY:
        return SLOT_CATEGORY[equip]
    # weapons / quivers: derive from the equipped base type
    try:
        raw = svc.bridge.call("get_build_summary", {"slot": slot, "includeItemRaw": False})
        items = raw.get("items") or []
        if isinstance(items, dict):
            items = items.get("items") or []
        for it in items:
            if it.get("slot") == equip:
                base = it.get("baseName") or ""
                try:
                    cls = L.base_info(base).get("class") or ""
                except KeyError:
                    cls = ""
                if cls in CLASS_CATEGORY:
                    return CLASS_CATEGORY[cls]
                for key, cat in CLASS_CATEGORY.items():
                    if key.lower() in (cls + " " + base).lower():
                        return cat
                return "weapon"
    except Exception:  # noqa: BLE001
        pass
    return None


def penalty_for_level(level):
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


def evaluation_config(svc, slot, mode, penalty):
    if mode in ("slot", "none"):
        return None
    if mode == "endgame":
        return dict(R.CONFIG)
    # campaign: level-derived penalty + level-gated quest rewards
    level = int(L.summary(svc.get_stats(slot=slot))["level"] or 1)
    try:
        import sniper_stages as S  # noqa: PLC0415
        cfg = S.stage_config(level)
    except Exception:  # noqa: BLE001
        cfg = {"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False}
    cfg["resistancePenalty"] = penalty_for_level(level) if penalty is None else penalty
    # stage_config inherits the endgame boss/distance flags from sniper_ref.CONFIG;
    # a leveling character fights normal monsters up close, not a shocked Pinnacle boss
    cfg["enemyIsBoss"] = "None"
    cfg["enemyDistance"] = 10
    cfg["conditionEnemyShocked"] = False
    return cfg


def row_from_listing(l):
    return {"name": l.item_name or "(no name)", "base": l.base_type, "price_amount": l.price_amount,
            "price_currency": l.price_currency, "price_exalted": l.price_exalted,
            "req_level": l.required_level, "ilvl": l.item_level, "online": l.online,
            "sale_type": str(l.sale_type), "listing_id": l.listing_id, "account": l.account_name,
            "mods": l.mod_lines, "pob_text": l.pob_item_text}


# ------------------------------------------------------------------- main ----
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--slot", help="loaded PoB slot to evaluate candidates on (e.g. ninja_char3)")
    ap.add_argument("--equip", help='PoB equipment slot to replace (e.g. "Ring 1", "Boots", "Weapon 1")')
    ap.add_argument("--budget", type=float, default=5.0, help="max price in --currency (default: 5 ex)")
    ap.add_argument("--currency", default="exalted")
    ap.add_argument("--max-level", type=int, default=None, help="required level ceiling (default: slot level)")
    ap.add_argument("--league", default=None, help="trade league (default: POE2_LEAGUE)")
    ap.add_argument("--category", default=None,
                    help="trade2 category (ring, boots, bow, gem, jewel, ...); derived from --equip if omitted")
    ap.add_argument("--base", default=None, help="base type filter (e.g. Shortbow)")
    ap.add_argument("--unique", default=None, help="unique item name")
    ap.add_argument("--rarity", default=None, choices=["normal", "magic", "rare", "unique", "nonunique"])
    ap.add_argument("--stat", action="append", default=[], help='e.g. "str>=8"; repeatable')
    ap.add_argument("--min-pdps", type=float, default=None)
    ap.add_argument("--min-dps", type=float, default=None)
    ap.add_argument("--min-aps", type=float, default=None)
    ap.add_argument("--min-ev", type=int, default=None)
    ap.add_argument("--min-es", type=int, default=None)
    ap.add_argument("--min-sockets", type=int, default=None)
    ap.add_argument("--config", default="campaign", choices=["campaign", "endgame", "slot", "none"])
    ap.add_argument("--penalty", type=int, default=None, help="override resistancePenalty for --config campaign")
    ap.add_argument("--objective", default="balanced", choices=["balanced", "dps", "ehp"],
                    help="ranking objective after evaluation")
    ap.add_argument("--weight-dps", type=float, default=0.4)
    ap.add_argument("--weight-ehp", type=float, default=0.6)
    ap.add_argument("--require-attrs", action="store_true",
                    help="keep only items where the character's attributes stay met")
    ap.add_argument("--limit", type=int, default=12, help="results to print (default 12)")
    ap.add_argument("--fetch", type=int, default=40,
                    help="listings to fetch from search and evaluate (default 40)")
    ap.add_argument("--list-only", action="store_true", help="search and list, skip PoB2 evaluation")
    ap.add_argument("--sort", default="score", choices=["score", "price", "dps", "ehp"])
    ap.add_argument("--rate-limits", default=DEFAULT_RATE_LIMITS,
                    help="Trade2 search caps as comma-separated limit:seconds "
                         f"sliding windows (default: {DEFAULT_RATE_LIMITS})")
    ap.add_argument("--save", default=None, help="report basename for reports/trade_find_<save>.json")
    args = ap.parse_args()

    args.league = C.league(args.league)
    if args.slot is None and args.equip:
        args.slot = C.poe2_slot()
    if args.slot and not args.equip:
        ap.error("--slot requires --equip")

    svc = None
    base = None
    cfg = None
    category = args.category
    if args.slot:
        svc = L.service()
        L.ensure_loaded(svc, args.slot)
        if not category:
            category = item_category(svc, args.slot, args.equip)
        cfg = evaluation_config(svc, args.slot, args.config, args.penalty)
        if cfg is not None:
            svc.set_config(cfg, slot=args.slot)
        base = L.summary(svc.get_stats(slot=args.slot))
        L.log(f"base {args.slot}/{args.equip}: dps={round(base['total_dps'] or 0):,} "
              f"ehp={round(base['total_ehp'] or 0):,} life={round(base['life'] or 0)} "
              f"res={round(base['fire_resist'])}/{round(base['cold_resist'])}/"
              f"{round(base['lightning_resist'])} attrs={base['attributes_met']} "
              f"mana/s={round(base['mana_net_sustain'] or 0,2)} cfg={args.config}")
    if args.max_level is None:
        if base is not None:
            args.max_level = int(base["level"])
        elif args.unique is None:
            # leave unrestricted for pure searches unless user asks
            args.max_level = None

    search_pacer = TradeSearchPacer(
        windows=parse_rate_windows(args.rate_limits),
        state_path=C.cache_dir() / "trade_search_pacer.json",
        log=L.log,
    )
    with Trade2Client() as client:
        stats = flat_stats(client)
        stat_specs = []
        for s in args.stat:
            tid, lo, hi, label = resolve_stat(s, stats)
            stat_specs.append((tid, lo, hi))
            L.log(f"stat {s!r} -> {tid} ({label}) min={lo} max={hi}")

        kwargs = dict(
            league=args.league,
            live=False,
            max_price=args.budget,
            price_currency=args.currency,
            category=category,
            base_type=args.base,
            unique_name=args.unique,
            rarity=args.rarity,
            max_level=args.max_level,
            stats=stat_specs or None,
            min_pdps=args.min_pdps,
            min_dps=args.min_dps,
            min_aps=args.min_aps,
            min_ev=args.min_ev,
            min_es=args.min_es,
            min_sockets=args.min_sockets,
        )
        # build_trade_link tries to resolve the natural stats itself; we already pass ids
        link = build_trade_link(**{k: v for k, v in kwargs.items() if v is not None})
        payload = link.trade2_query
        L.log("query:", json.dumps(payload["query"], ensure_ascii=False)[:600])

        search_pacer.wait()
        resp = client.search(payload, league=args.league, securable_only=True,
                             sort={"price": "asc"})
        L.log(f"matches={resp.total} url={resp.trade_url}")
        if not resp.result:
            L.log("no listings")
            return
        ids = resp.result[: max(args.limit, args.fetch)]
        raw = client.fetch(ids, query_id=resp.id, browser_url=resp.trade_url)
        listings = client.parse_listings(raw, league=args.league)
        listings.sort(key=lambda x: x.price_exalted)
        rows = [row_from_listing(l) for l in listings[: args.fetch]]

        evaluated = []
        if svc is not None and not args.list_only and base is not None:
            d0 = base["total_dps"] or 1.0
            e0 = base["total_ehp"] or 1.0
            for r in rows:
                try:
                    rep = svc.what_if(slot=args.slot, equip_items={args.equip: r["pob_text"]},
                                      set_config=cfg)
                    d = rep.model_dump(mode="json")
                except Exception as e:  # noqa: BLE001
                    r["error"] = str(e)
                    continue
                a = d.get("after_stats") or d.get("after") or {}
                dps = a.get("total_dps") or 0.0
                ehp = a.get("total_ehp") or 0.0
                r.update({
                    "attrs_met": a.get("attributes_met"),
                    "dps": round(dps), "dps_pct": round((dps / d0 - 1) * 100, 1),
                    "ehp": round(ehp), "ehp_pct": round((ehp / e0 - 1) * 100, 1),
                    "life": round(a.get("life") or 0),
                    "res": [round(a.get("fire_resist") or 0), round(a.get("cold_resist") or 0),
                            round(a.get("lightning_resist") or 0)],
                    "mana_s": round(a.get("mana_net_sustain") or 0, 2),
                })
                r["score"] = round(args.weight_dps * r["dps_pct"] + args.weight_ehp * r["ehp_pct"], 2)
                evaluated.append(r)
            if args.require_attrs and not base["attributes_met"]:
                evaluated = [r for r in evaluated if r.get("attrs_met")]

        show = evaluated if evaluated else rows
        if args.sort == "price":
            show.sort(key=lambda r: r["price_exalted"])
        elif args.sort == "dps" and evaluated:
            show.sort(key=lambda r: -r["dps"])
        elif args.sort == "ehp" and evaluated:
            show.sort(key=lambda r: -r["ehp"])
        elif evaluated:
            show.sort(key=lambda r: -r["score"])

        L.log(f"-- results ({len(show)} shown of {resp.total} matches):")
        for i, r in enumerate(show[: args.limit]):
            head = (f"#{i:<2} {r['name']:<26} {r['base']:<16} {r['price_amount']:g} {r['price_currency']}"
                    f" ~{r['price_exalted']:.1f}ex ilvl={r['ilvl']} req={r['req_level']}")
            if evaluated:
                head += (f" attrs={r.get('attrs_met')} dps={r.get('dps'):,} ({r.get('dps_pct'):+.1f}%) "
                         f"ehp={r.get('ehp'):,} ({r.get('ehp_pct'):+.1f}%) life={r.get('life')} "
                         f"res={r.get('res')} mana/s={r.get('mana_s')} score={r.get('score'):+.1f}")
            L.log(head)
            for m in r["mods"]:
                L.log(f"      {m}")

        tag = args.save or re.sub(r"[^a-z0-9]+", "_", ((args.slot or "search") + "_" +
                                  (args.equip or args.category or "any")).lower()).strip("_")
        report = {
            "league": args.league, "slot": args.slot, "equip": args.equip, "category": category,
            "budget_ex": args.budget, "config": args.config,
            "trade_url": resp.trade_url, "total_matches": resp.total,
            "query": payload["query"],
            "base": base if base else None,
            "results": show[: args.limit],
        }
        path = L.dump_json(report, f"trade_find_{tag}.json")
        L.log("saved", path, "url", resp.trade_url)


if __name__ == "__main__":
    main()
