"""Evaluate PoE2 items: tiered trade2 comparable pricing + optional PoB2 build-fit.

Pricing algorithm (per item):
  1. Same base type + rarity (+ unique name), **exact item level** and **exact numeric
     mod values** (clamped >= 0).
  2. Widen to ilvl +/-5 and effect values +/-10 (clamped >= 0).
  3. If fewer than `--min-matches` (default 10) analogs are found, widen only the
     effect tolerance while keeping ilvl capped at +/-10 (max level window):
     ilvl +/-10/effects +/-20 -> +/-40 -> +/-120.
  4. If still fewer than min: drop the least-important *explicit* mods one by one
     (ranking via `score_item_mods`) at the narrow window ilvl +/-5, effects +/-10.
     Base implicits are kept (base type already pins them), and rare items never drop
     below 3 explicit mods — otherwise the "analog" is not comparable.
  5. Then fall back to same base + rarity without stat filters, at ilvl +/-5 then
     +/-10 only; this anchors cheap low-level items to the real low-level market
     instead of a few price-fixed asks or distant-level analogs.
  6. Last resort: same base + rarity only (no ilvl filter).
  Stops at the first stage with at least `--min-matches` listings.

Pricing math:
  - Each listing gets a similarity weight: closer ilvl and closer rolls (relative
    difference across the item's matched stats) weigh more; exact roll/level = 1.0.
  - Median (and p25/p75) are similarity-weighted quantiles.
  - `confidence_pct` combines search-stage strictness, sample size, average
    similarity and price spread (IQR); it is a heuristic, not a guarantee.

Input:
  - English PoE2 Ctrl+C dump (one or more items separated by blank lines;
    `Item Class:`/`Rarity:` blocks), or a .py file with an ITEMS list of dicts
    containing `text` (used for pre-translated Russian dumps), or `--text`.

Optional build-fit:
  --slot <pob slot> runs PoB2 `what_if` for each item in its slot (rings in both
  Ring 1 and Ring 2) against the current character and prints DPS/EHP deltas.

Run:
  uv run --project <POE2BRAIN_HOME> python -I scripts/stash_price_eval.py \
      --items-py examples/items_template.py --no-pob
  ... --file items/dump_en.txt --slot <pob slot>
"""
import argparse
import importlib.util
import json
import math
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poe2_config as C  # noqa: E402

os.environ.setdefault("POE2BRAIN_CACHE_DIR", str(C.cache_dir()))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import sniper_lib as L  # noqa: E402
from trade_pacer import (  # noqa: E402
    DEFAULT_RATE_LIMITS,
    TradeSearchPacer,
    parse_rate_windows,
)
from trade_stats_overlay import load_bundle_with_latest_stats  # noqa: E402
from poe2brain.trade.item_parser import (  # noqa: E402
    parse_clipboard_item,
    parsed_item_to_pob2_text,
    resolve_trade_category,
)
from poe2brain.trade.trade2_client import Trade2Client  # noqa: E402
from poe2brain.trade.stat_matcher import (  # noqa: E402
    match_item_trade_mods,
    cap_unauth_stat_groups,
)
from poe2brain.trade.price_plan import score_item_mods  # noqa: E402

FETCH_N = 20
MIN_MATCHES_DEFAULT = 10
SEARCH_PACER: TradeSearchPacer | None = None

# (label, ilvl_tolerance, effect_tolerance)
STAGES = [
    ("exact", 0, 0),
    ("ilvl+-5_eff+-10", 5, 10),
    ("ilvl+-10_eff+-20", 10, 20),
    ("ilvl+-10_eff+-40", 10, 40),
    ("ilvl+-10_eff+-120", 10, 120),
]
BASE_POOL_ILVL_TOLS = (5, 10)  # never widen item level beyond +/-10

CATEGORY_TO_SLOTS = {
    "armour.helmet": ["Helmet"],
    "armour.chest": ["Body Armour"],
    "armour.gloves": ["Gloves"],
    "armour.boots": ["Boots"],
    "accessory.belt": ["Belt"],
    "accessory.amulet": ["Amulet"],
    "accessory.ring": ["Ring 1", "Ring 2"],
    "weapon.bow": ["Weapon 1"],
    "armour.quiver": ["Weapon 2"],
    "weapon.wand": ["Weapon 1"],
    "weapon.sceptre": ["Weapon 1"],
    "weapon.staff": ["Weapon 1"],
    "weapon.warstaff": ["Weapon 1"],
    "weapon.crossbow": ["Weapon 1"],
    "weapon.spear": ["Weapon 1"],
    "weapon.dagger": ["Weapon 1"],
    "weapon.claw": ["Weapon 1"],
    "weapon.flail": ["Weapon 1"],
}


def log(*a):
    print(*a, flush=True)


def load_items(text=None, file_path=None, items_py=None):
    """Return list of dicts with at least {'text': ..., 'label': ...}."""
    if items_py:
        spec = importlib.util.spec_from_file_location("_stash_items_mod", items_py)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        items = getattr(mod, "ITEMS")
        out = []
        for i, it in enumerate(items):
            if isinstance(it, str):
                it = {"text": it}
            label = it.get("name_ru") or it.get("name") or f"item#{i}"
            extra = {k: it.get(k) for k in ("num", "slot", "base", "req_level") if k in it}
            out.append({"text": it["text"], "label": label, **extra})
        return out
    raw = text
    if raw is None and file_path:
        raw = Path(file_path).read_text(encoding="utf-8")
    if raw is None:
        raise SystemExit("no input: pass --text, --file or --items-py")
    if "Класс предмета:" in raw or "Редкость:" in raw:
        raise SystemExit(
            "Russian Ctrl+C dump detected: translate each item to English PoE2 clipboard "
            "format first (see examples/items_template.py) or pass "
            "--items-py with a module exposing ITEMS = [{'text': '<english item>', ...}, ...]."
        )
    raw = raw.replace("\r\n", "\n")
    blocks = re.split(r"\n\s*\n(?=(?:Item Class:|Rarity:))", raw)
    out = []
    for b in blocks:
        b = b.strip()
        if not b:
            continue
        if not ("Rarity:" in b and ("Item Class:" in b or "--------" in b)):
            continue
        lines = b.splitlines()
        label = lines[2] if len(lines) > 2 and lines[1].startswith("Rarity:") else (
            lines[1] if len(lines) > 1 else b[:60])
        out.append({"text": b, "label": label})
    return out


def _num_bounds(value, tol, is_decimal, exact):
    if exact:
        lo = hi = value
    else:
        lo, hi = value - tol, value + tol
        if value >= 0:
            lo = max(0.0, lo)
            hi = max(0.0, hi)
        else:
            hi = min(0.0, hi)
            lo = min(0.0, lo)
    if is_decimal:
        return round(lo, 2), round(hi, 2)
    if exact:
        v = int(round(value))
        return v, v
    return int(math.floor(lo)), int(math.ceil(hi))


def effect_bounds(ms, tol, exact):
    if ms.value is None or ms.option_value is not None:
        return None, None
    return _num_bounds(float(ms.value), tol, ms.is_decimal, exact)


def _manual_stat_group(ms, lo, hi):
    """Build trade2 stat filter bypassing MatchedStat sign inversion (for negated lines)."""
    ids = [
        f"{tid}|{ms.option_value}" if (ms.option_value is not None and "|" not in tid) else tid
        for tid in ms.trade_ids
    ]

    def _f(tid):
        e = {"id": tid}
        if lo is not None or hi is not None:
            val = {}
            if lo is not None:
                val["min"] = lo
            if hi is not None:
                val["max"] = hi
            e["value"] = val
        return e

    if len(ids) == 1:
        return {"kind": "single", "filter": _f(ids[0])}
    return {
        "kind": "group",
        "group": {"type": "count", "value": {"min": 1},
                  "filters": [_f(tid) for tid in ids]},
    }


_NEG_WORDS_RE = re.compile(
    r"\b(?:reduced|less|fewer|decreased|lower|slower|smaller)\b", re.I
)


def _api_value_for_mod(mod, ms):
    """Value in the sign convention of the live trade2 stat filter.

    poe2brain marks `reduced X` lines as is_negated and can leave value=-N while
    the trade2 stat text itself is `#% reduced X` (expects +N).  For those lines
    derive the sign from the displayed direction vs the matched stat ref.
    """
    value = float(ms.value)
    if not ms.is_negated:
        return value
    raw_neg = bool(_NEG_WORDS_RE.search(mod.raw_text or ""))
    ref_neg = bool(_NEG_WORDS_RE.search(ms.ref or ""))
    return abs(value) if raw_neg == ref_neg else -abs(value)


def build_payload(item, matched_pairs, category, ilvl_tol, eff_tol, exact):
    rarity = item.rarity.value
    rarity_opt = rarity if rarity in ("rare", "magic", "normal", "unique") else "nonunique"
    type_filters = {
        "category": {"option": category or "accessory.ring"},
        "rarity": {"option": rarity_opt},
    }
    if item.item_level is not None:
        lo_ilvl = max(0, int(item.item_level) - ilvl_tol)
        hi_ilvl = int(item.item_level) + ilvl_tol
        type_filters["ilvl"] = {"min": lo_ilvl, "max": hi_ilvl}
    query = {
        "query": {
            "status": {"option": "securable"},
            "stats": [],
            "filters": {
                "type_filters": {"filters": type_filters},
                "misc_filters": {"filters": {
                    "corrupted": {"option": "true" if item.corrupted else "false"},
                    "mirrored": {"option": "true" if item.mirrored else "false"},
                }},
            },
        },
        "sort": {"price": "asc"},
    }
    if rarity == "unique" and item.name:
        query["query"]["name"] = item.name
    elif rarity == "unique" and item.base_type:
        query["query"]["type"] = item.base_type
    else:
        query["query"]["type"] = item.base_type

    and_filters = []
    extra_groups = []
    for mod, ms in matched_pairs:
        if ms.value is not None and ms.option_value is None:
            api_value = _api_value_for_mod(mod, ms)
            lo, hi = _num_bounds(api_value, eff_tol, ms.is_decimal, exact)
            if ms.is_negated:
                built = _manual_stat_group(ms, lo, hi)
            else:
                built = ms.to_trade_stat_group(min_override=lo, max_override=hi)
        else:
            built = ms.to_trade_stat_group()
        if built["kind"] == "single":
            and_filters.append(built["filter"])
        else:
            extra_groups.append(built["group"])
    cap_unauth_stat_groups(and_filters, extra_groups)
    if and_filters:
        query["query"]["stats"].append({"type": "and", "filters": and_filters})
    query["query"]["stats"].extend(extra_groups)
    return query


_NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")
_DOMAIN_SUFFIX_RE = re.compile(
    r"\s*\((?:implicit|explicit|fractured|crafted|rune|desecrated|augmented|enchant)\)\s*$",
    re.I,
)


def _norm_mod_text(text):
    s = _DOMAIN_SUFFIX_RE.sub("", (text or "").strip().lower())
    s = _NUM_RE.sub("#", s)
    return re.sub(r"\s+", " ", s).strip()


def _mod_numbers(text):
    return [float(x) for x in _NUM_RE.findall(text or "")]


def _mod_ref(mod):
    raw = getattr(mod, "raw_text", "") or ""
    return (_norm_mod_text(raw), _mod_numbers(raw), raw)


def _mod_refs_from_pairs(pairs):
    refs = []
    seen = set()
    for mod, _ms in pairs:
        raw = getattr(mod, "raw_text", "") or ""
        if raw in seen:
            continue
        seen.add(raw)
        refs.append(_mod_ref(mod))
    return refs


def _listing_mod_map(mod_lines):
    out = {}
    for line in mod_lines or []:
        out.setdefault(_norm_mod_text(line), []).append(_mod_numbers(line))
    return out


def _numbers_diff(item_nums, listing_nums):
    if not item_nums and not listing_nums:
        return 0.0
    if len(item_nums) != len(listing_nums):
        return 0.5
    diffs = []
    for a, b in zip(item_nums, listing_nums):
        denom = max(abs(a), abs(b), 1.0)
        diffs.append(min(1.0, abs(a - b) / denom))
    return sum(diffs) / len(diffs) if diffs else 0.0


def _best_ref_diff(mod_map, pat, nums):
    cands = mod_map.get(pat)
    if not cands:
        return None
    return min(_numbers_diff(nums, c) for c in cands)


def _annotate_listing_similarity(listing, item_ilvl, active_refs=(), soft_refs=()):
    """Attach similarity weight: closer ilvl and closer explicit rolls weigh more."""
    mod_map = _listing_mod_map(listing.get("mod_lines"))
    diffs = []
    active_pats = set()
    for pat, nums, _raw in active_refs:
        active_pats.add(pat)
        d = _best_ref_diff(mod_map, pat, nums)
        diffs.append(1.0 if d is None else d)
    for pat, nums, _raw in soft_refs:
        if pat in active_pats:
            continue
        d = _best_ref_diff(mod_map, pat, nums)
        if d is not None:
            diffs.append(d)
    stat_diff = sum(diffs) / len(diffs) if diffs else 0.0

    lvl = listing.get("ilvl")
    if lvl is None or item_ilvl is None:
        level_diff = 10
    else:
        level_diff = abs(int(lvl) - int(item_ilvl))
    level_penalty = level_diff / 10.0  # +/-10 ilvl is the widest search window
    weight = 1.0 / (1.0 + level_penalty + 1.5 * stat_diff)
    listing["level_diff"] = level_diff
    listing["stat_diff"] = round(stat_diff, 4)
    listing["similarity_weight"] = round(weight, 4)
    return listing


def _weighted_quantile(rows, q):
    rows = sorted(rows, key=lambda r: r[0])
    total_w = sum(w for _, w in rows)
    if total_w <= 0:
        rows = [(p, 1.0) for p, _ in rows]
        total_w = float(len(rows))
    cut = total_w * q
    cum = 0.0
    for price, weight in rows:
        cum += weight
        if cum >= cut - 1e-12:
            return price
    return rows[-1][0]


def _stage_confidence(label):
    if not label:
        return 0.5
    if label == "exact":
        return 1.0
    if label.startswith("drop_mods"):
        return 0.55
    if label.startswith("base_rarity_ilvl"):
        return 0.35
    if label == "base_only_no_stats_no_ilvl":
        return 0.15
    if label.endswith("eff+-10"):
        return 0.9
    if label.endswith("eff+-20"):
        return 0.75
    if label.endswith("eff+-40"):
        return 0.6
    if label.endswith("eff+-120"):
        return 0.45
    return 0.5


def summarize_prices(listings, rates, label=None):
    rows = []
    for l in listings:
        if l.get("price_exalted") is None:
            continue
        w = float(l.get("similarity_weight") or 1.0)
        rows.append((float(l["price_exalted"]), w))
    if not rows:
        return None
    prices = sorted(p for p, _ in rows)
    n = len(prices)

    p25 = _weighted_quantile(rows, 0.25)
    med = _weighted_quantile(rows, 0.50)
    p75 = _weighted_quantile(rows, 0.75)
    unweighted = prices[min(n - 1, max(0, round((n - 1) * 0.5)))]
    avg_sim = sum(w for _, w in rows) / len(rows)
    spread = (p75 - p25) / max(med, 1e-9)
    spread_score = 1.0 / (1.0 + max(0.0, spread))
    sample_score = min(1.0, n / 15.0)
    stage_score = _stage_confidence(label)
    confidence = round(100.0 * (
        0.35 * stage_score
        + 0.20 * sample_score
        + 0.25 * min(1.0, max(0.0, avg_sim))
        + 0.20 * spread_score
    ))
    chaos_unit = rates.get("chaos") or 10.913
    alch_unit = rates.get("alch") or 1.038
    return {
        "count": n,
        "min_ex": round(prices[0], 4),
        "p25_ex": round(p25, 4),
        "median_ex": round(med, 4),
        "p75_ex": round(p75, 4),
        "max_ex": round(prices[-1], 4),
        "unweighted_median_ex": round(unweighted, 4),
        "median_alch": round(med / alch_unit, 4),
        "median_chaos": round(med / chaos_unit, 4),
        "min_alch": round(prices[0] / alch_unit, 4),
        "min_chaos": round(prices[0] / chaos_unit, 4),
        "avg_similarity": round(avg_sim, 4),
        "confidence_pct": confidence,
        "confidence_components": {
            "stage": round(stage_score, 3),
            "sample": round(sample_score, 3),
            "similarity": round(avg_sim, 3),
            "spread": round(spread_score, 3),
        },
    }


def _rank_matched_pairs(parsed, matched_pairs, category):
    if not matched_pairs:
        return []
    try:
        scored = score_item_mods(parsed, matched_pairs, trade_category=category)
        ranked = sorted(scored, key=lambda sm: (sm.tier, sm.score), reverse=True)
        return [(sm.mod, sm.matched) for sm in ranked]
    except Exception:  # noqa: BLE001
        return list(matched_pairs)


def _search_attempt(client, payload, label, stage, ilvl, eff_tol, league,
                    active_refs=(), soft_refs=()):
    entry = {
        "stage": stage, "label": label, "ilvl": ilvl,
        "ilvl_range": payload["query"]["filters"]["type_filters"]["filters"].get("ilvl"),
        "effect_tol": eff_tol, "matched": None, "error": None,
    }
    try:
        if SEARCH_PACER is not None:
            SEARCH_PACER.wait()
        resp = client.search(payload, league=league, securable_only=True,
                             sort={"price": "asc"})
        total = resp.total
        listings = []
        if resp.result:
            raw = client.fetch(resp.result[:FETCH_N], query_id=resp.id,
                               browser_url=resp.trade_url)
            ls = client.parse_listings(raw, league=league)
            ls.sort(key=lambda x: x.price_exalted)
            for l in ls:
                listings.append(_annotate_listing_similarity({
                    "id": l.listing_id, "name": l.item_name, "base": l.base_type,
                    "price_amount": l.price_amount, "price_currency": l.price_currency,
                    "price_exalted": round(l.price_exalted, 4),
                    "ilvl": l.item_level,
                    "req_level": getattr(l, "required_level", None),
                    "account": l.account_name,
                    "indexed_at": l.indexed_at,
                    "mod_lines": list(getattr(l, "mod_lines", []) or []),
                }, ilvl, active_refs, soft_refs))
        summary = summarize_prices(listings, RATES, label=label)
        entry.update({"total_matches": total, "fetched": len(listings),
                      "summary": summary, "listings": listings})
        log(f"    stage {stage} {label:<40} total={total:<6} "
            f"fetched={len(listings):<2} summary="
            f"{summary and {k: summary[k] for k in ('median_alch','median_ex','median_chaos','count','confidence_pct')}}")
    except Exception as e:  # noqa: BLE001
        entry["error"] = repr(e)
        log(f"    stage {stage} {label:<40} ERR {e!r}")
        time.sleep(5)
    return entry


def price_item(client, parsed, matched_pairs, category, league, min_matches, delay):
    ilvl = parsed.item_level
    attempts = []
    chosen = None
    mod_refs = _mod_refs_from_pairs(matched_pairs)

    for idx, (label, ilvl_tol, eff_tol) in enumerate(STAGES):
        exact = ilvl_tol == 0 and eff_tol == 0
        payload = build_payload(parsed, matched_pairs, category, ilvl_tol, eff_tol, exact)
        entry = _search_attempt(client, payload, label, idx, ilvl, eff_tol, league,
                                active_refs=mod_refs, soft_refs=mod_refs)
        attempts.append(entry)
        total = entry.get("total_matches") or 0
        if (not entry.get("error") and total >= min_matches
                and entry.get("fetched", 0) >= min(min_matches, total)):
            chosen = entry
            break
        if delay:
            time.sleep(delay)

    # If even the widest numeric range did not yield enough analogs, drop
    # least-important explicit mods one by one (keeping the same base/rarity/
    # ilvl window and always keeping base implicits). For rare items never go
    # below 3 explicit mods: matching on only 1-2 mods on a rare is not a
    # comparable item, so use the base/rarity/ilvl pool instead.
    if chosen is None and matched_pairs:
        implicit_pairs = [
            (m, ms) for m, ms in matched_pairs
            if getattr(getattr(m, "domain", None), "value", None) == "implicit"
        ]
        explicit_pairs = [
            (m, ms) for m, ms in matched_pairs
            if getattr(getattr(m, "domain", None), "value", None) != "implicit"
        ]
        ranked = _rank_matched_pairs(parsed, explicit_pairs, category)
        min_keep = 1 if parsed.rarity.value in ("normal", "magic", "unique") else min(
            3, max(1, len(ranked)))
        drop_ilvl_tol, drop_eff_tol = STAGES[1][1], STAGES[1][2]
        for keep in range(len(ranked) - 1, min_keep - 1, -1):
            subset = implicit_pairs + ranked[:keep]
            label = (f"drop_mods_{keep}of{len(ranked)}explicit_"
                     f"ilvl+-{drop_ilvl_tol}_eff+-{drop_eff_tol}")
            payload = build_payload(parsed, subset, category,
                                    drop_ilvl_tol, drop_eff_tol, False)
            subset_refs = _mod_refs_from_pairs(subset)
            entry = _search_attempt(client, payload, label, len(attempts), ilvl,
                                    drop_eff_tol, league,
                                    active_refs=subset_refs, soft_refs=mod_refs)
            attempts.append(entry)
            total = entry.get("total_matches") or 0
            if (not entry.get("error") and total >= min_matches
                    and entry.get("fetched", 0) >= min(min_matches, total)):
                chosen = entry
                break
            if delay:
                time.sleep(delay)

    # Fallback before dropping ilvl entirely: same base + rarity, no stats,
    # at ilvl +/-5 then +/-10 only (never wider). This anchors low-level items
    # to the real low-level market instead of distant-level listings.
    if chosen is None:
        for ilvl_tol in BASE_POOL_ILVL_TOLS:
            label = f"base_rarity_ilvl+-{ilvl_tol}"
            payload = build_payload(parsed, [], category, ilvl_tol, 0, False)
            entry = _search_attempt(client, payload, label, len(attempts), ilvl, 0, league,
                                    active_refs=(), soft_refs=mod_refs)
            attempts.append(entry)
            total = entry.get("total_matches") or 0
            if (not entry.get("error") and total >= min_matches
                    and entry.get("fetched", 0) >= min(min_matches, total)):
                chosen = entry
                break
            if delay:
                time.sleep(delay)

    # Last resort: same base + rarity only (no stats / no ilvl filter).
    if chosen is None:
        label = "base_only_no_stats_no_ilvl"
        payload = build_payload(parsed, [], category, 0, 0, False)
        tf = payload["query"]["filters"]["type_filters"]["filters"]
        tf.pop("ilvl", None)
        entry = _search_attempt(client, payload, label, len(attempts), ilvl, None, league,
                                active_refs=(), soft_refs=mod_refs)
        attempts.append(entry)
        if (entry.get("total_matches") or 0) > 0 and entry.get("fetched", 0) > 0:
            chosen = entry
    return attempts, chosen

RATES = {"chaos": 10.913, "alch": 1.038}


def campaign_penalty(level):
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


def req_level_from_text(raw, parsed):
    if parsed.requirements.level:
        return parsed.requirements.level
    m = re.search(r"(?:^|\n)Level:\s*(\d+)", raw)
    return int(m.group(1)) if m else None


def inject_level_req(pob_text, level_req):
    if not level_req or "LevelReq:" in pob_text:
        return pob_text
    lines = pob_text.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("Item Level:"):
            lines.insert(i + 1, f"LevelReq: {level_req}")
            break
    return "\n".join(lines) + "\n"


class BuildFit:
    def __init__(self, slot):
        self.svc = L.service()
        L.ensure_loaded(self.svc, slot)
        self.slot = slot
        level = int(L.summary(self.svc.get_stats(slot=slot)).get("level") or 1)
        self.cfg = {
            "enemyIsBoss": "None", "enemyDistance": 10,
            "conditionEnemyShocked": False,
            "resistancePenalty": campaign_penalty(level),
        }
        self.svc.set_config(self.cfg, slot=slot)
        self.base = self._row(self.svc.get_stats(slot=slot))
        log(f"Build slot {slot}: level={level} DPS={self.base['dps']:,.0f} "
            f"EHP={self.base['ehp']:,.0f} life={self.base['life']} "
            f"res={self.base['res']} attrs={self.base['attrs_met']}")

    @staticmethod
    def _row(st):
        d = st.model_dump(mode="json") if hasattr(st, "model_dump") else st
        return {
            "dps": round(d.get("total_dps") or d.get("full_dps") or 0, 1),
            "ehp": round(d.get("total_ehp") or 0, 1),
            "life": round(d.get("life") or 0),
            "es": round(d.get("energy_shield") or 0),
            "evasion": round(d.get("evasion") or 0),
            "res": [round(d.get(k) or 0) for k in (
                "fire_resist", "cold_resist", "lightning_resist", "chaos_resist")],
            "mana": round(d.get("mana") or 0),
            "mana_s": round(d.get("mana_net_sustain") or 0, 2),
            "spirit": [d.get("spirit_total"), d.get("spirit_reserved")],
            "attrs_met": d.get("attributes_met"),
            "str_dex_int": [d.get("str_total"), d.get("dex_total"), d.get("int_total")],
            "req": [d.get("req_str"), d.get("req_dex"), d.get("req_int")],
        }

    def evaluate(self, pob_text, slots):
        base = self.base
        results = []
        for slot_name in slots:
            try:
                r = self.svc.what_if(slot=self.slot,
                                     equip_items={slot_name: pob_text},
                                     set_config=self.cfg)
                d = r.model_dump(mode="json")
                a = d.get("after_stats") or d.get("after") or {}
                row = self._row(a)
                row["slot"] = slot_name
                row["dps_pct"] = round((row["dps"] / (base["dps"] or 1) - 1) * 100, 2)
                row["ehp_pct"] = round((row["ehp"] / (base["ehp"] or 1) - 1) * 100, 2)
                results.append(row)
            except Exception as e:  # noqa: BLE001
                results.append({"slot": slot_name, "error": repr(e)})
        valid = [r for r in results if "error" not in r]
        best = max(valid, key=lambda r: (r["dps_pct"] + r["ehp_pct"],
                                         r.get("attrs_met") is True)) if valid else None
        return {"all_slots": results, "best": best}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", help="Raw English PoE2 item text (single item)")
    ap.add_argument("--file", help="Path to English Ctrl+C dump")
    ap.add_argument("--items-py", help="Python file exposing ITEMS list with 'text' keys")
    ap.add_argument("--league", default=None, help="trade league (default: POE2_LEAGUE)")
    ap.add_argument("--slot", default=None, help="PoB2 slot for fit eval (default: POE2_SLOT)")
    ap.add_argument("--no-pob", action="store_true")
    ap.add_argument("--min-matches", type=int, default=MIN_MATCHES_DEFAULT)
    ap.add_argument("--delay", type=float, default=None,
                    help="Pause between trade searches (default: POE2_REQUEST_DELAY or 0.3 s)")
    ap.add_argument("--rate-limits", default=DEFAULT_RATE_LIMITS,
                    help="Trade2 search caps as comma-separated limit:seconds "
                         f"sliding windows (default: {DEFAULT_RATE_LIMITS})")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--save", default="stash_price_eval")
    args = ap.parse_args()

    args.league = C.league(args.league)
    args.slot = None if args.no_pob else C.poe2_slot(args.slot)
    args.delay = C.request_delay(args.delay)

    items = load_items(args.text, args.file, args.items_py)
    if args.start or args.limit:
        end = args.start + args.limit if args.limit else None
        items = items[args.start:end]
    if not items:
        raise SystemExit("no items found in input")
    log(f"items: {len(items)} | league: {args.league} | min_matches: {args.min_matches}")

    global RATES
    try:
        from poe2brain.mcp.common import get_economy_service
        ref = get_economy_service().get_reference_rates(args.league)
        for k in ("chaos", "alch"):
            v = ref.rates_in_exalted.get(k)
            if v:
                RATES[k] = float(v)
        log(f"rates: 1 chaos={RATES['chaos']} ex, 1 alch={RATES['alch']} ex")
    except Exception as e:  # noqa: BLE001
        log(f"rates fallback: {e!r}")

    bundle = load_bundle_with_latest_stats(C.cache_dir())
    fit = None if (args.no_pob or not args.slot) else BuildFit(args.slot)
    global SEARCH_PACER
    SEARCH_PACER = TradeSearchPacer(
        windows=parse_rate_windows(args.rate_limits),
        state_path=C.cache_dir() / "trade_search_pacer.json",
        log=log,
    )

    out = {
        "league": args.league,
        "rates": dict(RATES),
        "min_matches": args.min_matches,
        "pob_slot": args.slot if fit else None,
        "pob_base": fit.base if fit else None,
        "items": [],
    }
    reports = C.reports_dir()
    reports.mkdir(parents=True, exist_ok=True)
    json_path = reports / f"{args.save}.json"

    def save():
        with open(json_path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)

    with Trade2Client() as client:
        for idx, raw_item in enumerate(items):
            text = raw_item["text"]
            label = raw_item.get("label") or f"item#{idx}"
            log(f"\n=== [{idx}] {label}")
            rec = {"index": idx, "label": label}
            try:
                parsed = parse_clipboard_item(text, bundle=bundle)
            except Exception as e:  # noqa: BLE001
                log(f"  parse error: {e!r}")
                rec["parse_error"] = repr(e)
                out["items"].append(rec)
                save()
                continue
            category = resolve_trade_category(parsed, bundle)
            explicit_like_count = sum(
                1 for m in parsed.mods
                if m.domain.value in ("explicit", "fractured", "desecrated", "crafted")
            )
            matched_pairs = match_item_trade_mods(
                parsed, trade_category=category,
                explicit_like_count=explicit_like_count,
                collapse_to_explicit=True, bundle=bundle,
            )
            rec["parsed"] = {
                "name": parsed.name, "base_type": parsed.base_type,
                "rarity": parsed.rarity.value, "item_level": parsed.item_level,
                "category": category, "mods": len(parsed.mods),
                "matched_mods": len(matched_pairs),
                "unrecognized_mods": parsed.unrecognized_mods,
                "requirements": parsed.requirements.model_dump(mode="json"),
            }
            if parsed.unrecognized_mods:
                log(f"  unrecognized mods: {parsed.unrecognized_mods}")
            log(f"  {parsed.rarity.value} {parsed.base_type} ilvl={parsed.item_level} "
                f"category={category} mods={len(parsed.mods)} matched={len(matched_pairs)}")

            attempts, chosen = price_item(
                client, parsed, matched_pairs, category, args.league,
                args.min_matches, args.delay,
            )
            rec["price_attempts"] = attempts
            rec["price"] = chosen
            if chosen and chosen.get("summary"):
                s = chosen["summary"]
                log(f"  PRICE [{chosen['label']}] n={s['count']} "
                    f"median: {s['median_alch']} alch / {s['median_ex']} ex / "
                    f"{s['median_chaos']} chaos "
                    f"(total matches={chosen['total_matches']}, "
                    f"conf={s.get('confidence_pct')}%, sim={s.get('avg_similarity')})")
            else:
                log("  PRICE: no analogs found")

            if fit is not None:
                slots = CATEGORY_TO_SLOTS.get(category) or []
                if slots:
                    pob_text = parsed_item_to_pob2_text(parsed)
                    lvl_req = req_level_from_text(text, parsed)
                    pob_text = inject_level_req(pob_text, lvl_req)
                    fit_res = fit.evaluate(pob_text, slots)
                    rec["pob"] = fit_res
                    best = fit_res.get("best")
                    if best:
                        log(f"  POB {best['slot']}: DPS {best['dps']:,.0f} "
                            f"({best['dps_pct']:+.1f}%) EHP {best['ehp']:,.0f} "
                            f"({best['ehp_pct']:+.1f}%) attrs={best['attrs_met']} "
                            f"res={best['res']}")
                else:
                    log(f"  POB: no slot mapping for category {category}")
            out["items"].append(rec)
            save()

    save()
    log(f"\nsaved {json_path}")


if __name__ == "__main__":
    main()
